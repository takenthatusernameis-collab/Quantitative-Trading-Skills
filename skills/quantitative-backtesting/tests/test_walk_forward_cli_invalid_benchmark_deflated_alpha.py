#!/usr/bin/env python3
"""CLI regression: a misaligned/degenerate benchmark must not disable the
Deflated Alpha correction for the valid benchmarks.

WHAT THIS IS
    A robustness test on the multi-benchmark walk-forward summary, not on any
    strategy, security or market. Both runs use the committed
    ``sample_ohlcv.csv`` fixture plus derived benchmark CSVs (offline, committed
    fixtures only; no live network). This is machinery coverage only: no
    profitability claim and no real-data verdict.

BUG THIS PINS
    ``_benchmark_list_alpha_correction`` used the number of *input* benchmarks
    as ``n_benchmarks`` while passing only the benchmarks with finite alphas as
    ``trial_alphas``. When one benchmark had no aligned returns, the two
    disagreed, the cross-sectional estimator's own
    ``len(trial_alphas) == n_benchmarks`` guard fired, and the helper silently
    fell back to Bonferroni for the valid benchmarks and omitted the aggregate
    entirely. The fix corrects over the valid-benchmark count
    (``n_benchmarks_valid``) while still reporting the input count.

    Test 1 covers a valid primary with an invalid middle benchmark: the
    aggregate must exist, use N=2, equal the primary benchmark's DAR, and the
    valid benchmarks must carry real DAR values (not Bonferroni-only).

    Test 2 covers an invalid primary benchmark: the primary-based aggregate
    must remain absent (no substitution of a later benchmark) while the valid
    benchmarks still receive DAR corrections.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
WALK_FORWARD_CLI = SKILLS_DIR / "scripts" / "walk_forward.py"
SAMPLE_DATA = SKILLS_DIR / "assets" / "example_data" / "sample_ohlcv.csv"

MEANINGFUL_GRID = '{"fast_period": [5, 10], "slow_period": [20, 30]}'
DISJOINT_SHIFT_DAYS = 2500


def _write_benchmark(path: Path, seed: int, shift_days: int = 0) -> None:
    df = pd.read_csv(SAMPLE_DATA)
    rng = np.random.default_rng(seed)
    close = 100.0 * np.cumprod(
        1.0 + rng.normal(0.0003, 0.01, len(df))
    )
    df["open"] = close * 0.999
    df["high"] = close * 1.002
    df["low"] = close * 0.998
    df["close"] = close
    df["volume"] = rng.integers(900000, 1100000, len(df))
    if shift_days:
        df["date"] = pd.to_datetime(df["date"]) + pd.Timedelta(days=shift_days)
    df.to_csv(path, index=False)


def _run_wf_cli(benchmarks, output_dir: Path) -> dict:
    cmd = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "walk-forward",
        "--data",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        MEANINGFUL_GRID,
        "--benchmark",
        *[str(b) for b in benchmarks],
        "--output",
        str(output_dir),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    assert result.returncode == 0, (
        f"walk-forward CLI exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
    )
    artifact_path = output_dir / "walk_forward_summary.json"
    assert artifact_path.is_file(), "walk_forward_summary.json not written"
    return json.loads(artifact_path.read_text())["summary"]


def _close(a, b, rel_tol=1e-9, abs_tol=1e-12) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(_close(a[k], b[k], rel_tol, abs_tol) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(_close(x, y, rel_tol, abs_tol) for x, y in zip(a, b))
    return a == b


def _assert_aggregate_matches_primary(aggregate: dict, primary_row: dict, label: str) -> None:
    for aggregate_key, row_key in (
        ("deflated_alpha_ratio", "deflated_alpha"),
        ("p_value", "alpha_pvalue"),
        ("alpha", "alpha"),
        ("expected_max_alpha", "expected_max_alpha"),
    ):
        assert aggregate_key in aggregate, f"{label}: aggregate missing {aggregate_key}"
        assert row_key in primary_row, f"{label}: primary row missing {row_key}"
        assert _close(aggregate[aggregate_key], primary_row[row_key]), (
            f"{label}: aggregate {aggregate_key}={aggregate[aggregate_key]!r} does not "
            f"match primary benchmark {row_key}={primary_row[row_key]!r}"
        )


def test_walk_forward_cli_invalid_middle_benchmark_keeps_deflated_alpha():
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_valid_first.csv"
        b2 = tmpdir / "benchmark_disjoint_middle.csv"
        b3 = tmpdir / "benchmark_valid_last.csv"
        _write_benchmark(b1, seed=99)
        _write_benchmark(b2, seed=7, shift_days=DISJOINT_SHIFT_DAYS)
        _write_benchmark(b3, seed=123)

        summary = _run_wf_cli([b1, b2, b3], tmpdir / "out")

        assert summary.get("benchmark_count") == 3
        assert summary.get("multiple_benchmarks") is True

        per_benchmark = summary.get("benchmark_metrics")
        assert isinstance(per_benchmark, list) and len(per_benchmark) == 3
        assert per_benchmark[1] is None, "expected the disjoint middle benchmark to be None"
        assert per_benchmark[0] is not None
        assert per_benchmark[2] is not None

        aggregate = summary.get("deflated_alpha")
        assert isinstance(aggregate, dict), (
            "a misaligned middle benchmark must not omit the aggregate Deflated Alpha"
        )
        assert aggregate.get("n_benchmarks") == 2, (
            "aggregate must use the valid-benchmark count, not the 3 inputs"
        )
        _assert_aggregate_matches_primary(aggregate, per_benchmark[0], "aggregate")

        assert summary.get("deflated_alpha_status") == "computed", (
            "valid primary must report status 'computed' when the aggregate is present, "
            f"got {summary.get('deflated_alpha_status')!r}"
        )
        assert summary.get("deflated_alpha_reason") is None, (
            "valid primary must report reason None when the aggregate is present, "
            f"got {summary.get('deflated_alpha_reason')!r}"
        )

        for label, row in (("first", per_benchmark[0]), ("last", per_benchmark[2])):
            assert row.get("deflated_alpha") is not None, (
                f"{label} benchmark must carry a cross-sectional DAR, not a Bonferroni-only fallback"
            )
            assert row.get("expected_max_alpha") is not None
            assert row.get("alpha_pvalue") is not None


def test_walk_forward_cli_invalid_primary_benchmark_does_not_fall_back():
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_disjoint_primary.csv"
        b2 = tmpdir / "benchmark_valid_second.csv"
        b3 = tmpdir / "benchmark_valid_third.csv"
        _write_benchmark(b1, seed=99, shift_days=DISJOINT_SHIFT_DAYS)
        _write_benchmark(b2, seed=7)
        _write_benchmark(b3, seed=123)

        summary = _run_wf_cli([b1, b2, b3], tmpdir / "out")

        assert summary.get("benchmark_count") == 3
        per_benchmark = summary.get("benchmark_metrics")
        assert isinstance(per_benchmark, list) and len(per_benchmark) == 3
        assert per_benchmark[0] is None, "expected the disjoint primary benchmark to be None"
        assert per_benchmark[1] is not None
        assert per_benchmark[2] is not None

        # The aggregate is defined for the primary (first) benchmark; an
        # invalid primary must not silently substitute a later benchmark.
        assert summary.get("deflated_alpha") is None, (
            "invalid primary must not fall back to a later benchmark's DAR"
        )

        assert summary.get("deflated_alpha_status") == "omitted", (
            "invalid primary must report status 'omitted', "
            f"got {summary.get('deflated_alpha_status')!r}"
        )
        assert summary.get("deflated_alpha_reason") == "invalid_primary", (
            "invalid primary must report reason 'invalid_primary', "
            f"got {summary.get('deflated_alpha_reason')!r}"
        )

        # The valid benchmarks still receive cross-sectional DAR corrections
        # under the valid-count family; only the primary-based aggregate is
        # absent.
        for label, row in (("second", per_benchmark[1]), ("third", per_benchmark[2])):
            assert row.get("deflated_alpha") is not None, (
                f"{label} benchmark must carry a cross-sectional DAR"
            )
            assert row.get("expected_max_alpha") is not None


if __name__ == "__main__":
    test_walk_forward_cli_invalid_middle_benchmark_keeps_deflated_alpha()
    test_walk_forward_cli_invalid_primary_benchmark_does_not_fall_back()
    print("PASS  test_walk_forward_cli_invalid_benchmark_deflated_alpha")
    print("OK")