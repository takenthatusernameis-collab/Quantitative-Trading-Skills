#!/usr/bin/env python3
"""CLI test: per-benchmark CPCV results are order-invariant; the aggregate
Deflated Alpha tracks the primary (first) benchmark.

WHAT THIS IS
    A robustness check on the CLI wiring and the cross-benchmark Deflated Alpha
    correction, not on any strategy, security or market.

    ``_benchmark_list_alpha_correction`` defines the aggregate ``deflated_alpha``
    for the primary (first) benchmark, so swapping the benchmark order
    legitimately swaps which per-benchmark DAR surfaces as the aggregate. What
    must be order-invariant is the set of per-benchmark results; what must hold
    in each ordering is that the aggregate equals that ordering's primary
    benchmark's per-benchmark stats.

    An earlier version of this test used two uniformly scaled copies of the
    same fixture. Uniform scaling preserves percentage returns, so those
    benchmarks were return-identical and the aggregate-invariance assertion
    passed without exercising order dependence. This version uses two
    deterministic, distinct price paths so the primaries have different DARs;
    it then asserts (a) the per-benchmark rows are the same multiset in both
    orders, (b) each ordering's aggregate equals its primary row's DAR fields,
    and (c) the two aggregates differ, so the test cannot silently regress to
    a vacuous pass.

    Both runs use the committed ``sample_ohlcv.csv`` fixture and derived
    benchmark CSVs (offline, committed fixtures only; no live network). This is
    machinery coverage only: no profitability claim and no real-data verdict.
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


def _write_benchmark(path: Path, seed: int, drift: float, vol: float) -> None:
    """Write a valid, date-aligned benchmark CSV with a distinct return path.

    Uniformly scaling OHLC preserves returns, so scaled copies are
    return-identical and cannot expose order dependence. This instead builds a
    deterministic random-walk price path on the sample fixture's dates, with
    drift/volatility chosen so the two benchmarks have genuinely different
    performance and Deflated Alpha values.
    """
    df = pd.read_csv(SAMPLE_DATA)
    rng = np.random.default_rng(seed)
    close = 100.0 * np.cumprod(1.0 + rng.normal(drift, vol, len(df)))
    df["open"] = close * 0.999
    df["high"] = close * 1.002
    df["low"] = close * 0.998
    df["close"] = close
    df["volume"] = rng.integers(900000, 1100000, len(df))
    df.to_csv(path, index=False)


def _run_cpcv_cli(benchmarks, output_dir: Path) -> dict:
    cmd = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "cpcv",
        "--data",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        MEANINGFUL_GRID,
        "--n-splits",
        "5",
        "--test-size",
        "0.2",
        "--benchmark",
        *[str(b) for b in benchmarks],
        "--output",
        str(output_dir),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    assert result.returncode == 0, (
        f"cpcv CLI exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
    )
    artifact_path = output_dir / "cpcv_summary.json"
    assert artifact_path.is_file(), "cpcv_summary.json not written"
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


def _rows_equal_multiset(left, right) -> bool:
    if len(left) != len(right):
        return False
    unused = list(right)
    for row in left:
        for i, candidate in enumerate(unused):
            if _close(row, candidate):
                unused.pop(i)
                break
        else:
            return False
    return True


def _assert_aggregate_matches_primary(aggregate: dict, primary_row: dict, label: str) -> None:
    """Assert the aggregate DAR equals the primary benchmark's per-benchmark DAR."""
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


def test_cpcv_cli_benchmark_order_invariance():
    """Per-benchmark results are order-invariant; each aggregate tracks its
    ordering's primary benchmark, and distinct primaries make the aggregates
    differ so the test is not vacuous."""
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_a.csv"
        b2 = tmpdir / "benchmark_b.csv"
        _write_benchmark(b1, seed=99, drift=0.0003, vol=0.01)
        _write_benchmark(b2, seed=7, drift=-0.0002, vol=0.015)

        forward = _run_cpcv_cli([b1, b2], tmpdir / "forward")
        reverse = _run_cpcv_cli([b2, b1], tmpdir / "reverse")

        # List-mode surface is order-independent.
        assert forward.get("benchmark_count") == 2
        assert reverse.get("benchmark_count") == 2
        assert forward.get("multiple_benchmarks") is True
        assert reverse.get("multiple_benchmarks") is True

        # Per-benchmark rows are the same set, independent of order.
        fwd_rows = forward.get("benchmark_metrics")
        rev_rows = reverse.get("benchmark_metrics")
        assert isinstance(fwd_rows, list) and isinstance(rev_rows, list)
        assert len(fwd_rows) == len(rev_rows) == 2
        assert _rows_equal_multiset(fwd_rows, rev_rows), (
            "per-benchmark metrics depend on benchmark order"
        )

        # The aggregate is the primary (first) benchmark's Deflated Alpha, so
        # each ordering's aggregate must equal that ordering's primary row.
        fwd_da = forward.get("deflated_alpha")
        rev_da = reverse.get("deflated_alpha")
        assert isinstance(fwd_da, dict), "forward aggregate deflated_alpha must be a dict"
        assert isinstance(rev_da, dict), "reverse aggregate deflated_alpha must be a dict"
        assert fwd_da.get("n_benchmarks") == 2, (
            f"expected aggregate deflated_alpha.n_benchmarks 2, got {fwd_da.get('n_benchmarks')!r}"
        )
        assert rev_da.get("n_benchmarks") == 2
        _assert_aggregate_matches_primary(fwd_da, fwd_rows[0], "forward")
        _assert_aggregate_matches_primary(rev_da, rev_rows[0], "reverse")

        # The two primaries have different DARs/p-values, so the aggregates
        # differ across orderings and the test is actually exercising order
        # dependence rather than passing on identical benchmarks.
        assert not _close(
            fwd_da["deflated_alpha_ratio"],
            rev_da["deflated_alpha_ratio"],
        ), "primaries have identical aggregate DARs; order invariance is not exercised"
        assert not _close(
            fwd_da["p_value"],
            rev_da["p_value"],
        ), "primaries have identical corrected p-values; order invariance is not exercised"


if __name__ == "__main__":
    test_cpcv_cli_benchmark_order_invariance()
    print("PASS  test_cpcv_cli_benchmark_order_invariance")
    print("OK")