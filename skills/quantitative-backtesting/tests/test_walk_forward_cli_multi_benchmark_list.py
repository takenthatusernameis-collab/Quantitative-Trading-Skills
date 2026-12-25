#!/usr/bin/env python3
"""CLI smoke test: ``walk_forward walk-forward`` with two ``--benchmark`` files
exercises the multi-benchmark list branch end-to-end and surfaces the
list-mode fields (``benchmark_count``, ``multiple_benchmarks``,
``benchmark_metrics``, aggregate ``deflated_alpha``) in
``walk_forward_summary.json``.

WHAT THIS IS
    A check on the *CLI wiring*, not on any strategy, security or market.

    The in-process ``walk_forward_analysis`` list branch is already covered by
    ``test_walk_forward_positive_control_synthetic_trending_panel.py`` (API
    level). Nothing asserted that the same list-mode fields survive the trip
    through the ``walk_forward walk-forward`` CLI and land in the artifact.
    This test closes that gap: two benchmark files are passed on the command
    line and the artifact must report both benchmarks plus the aggregate
    Deflated Alpha correction.

    It is machinery coverage only: no profitability claim, no real-data
    verdict, no tuning to force any outcome.

CONSTRUCTION
    Data: the committed ``sample_ohlcv.csv`` fixture (same as the existing
    walk-forward CLI regime test). Benchmarks: two valid OHLCV CSVs derived
    from that fixture, one uniformly scaled so they are distinct files but
    still date-aligned with the data. Offline, committed fixture + synthetic
    benchmarks only; no live network.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
WALK_FORWARD_CLI = SKILLS_DIR / "scripts" / "walk_forward.py"
SAMPLE_DATA = SKILLS_DIR / "assets" / "example_data" / "sample_ohlcv.csv"

MEANINGFUL_GRID = '{"fast_period": [5, 10], "slow_period": [20, 30]}'


def _write_benchmark(path: Path, scale: float = 1.0) -> None:
    """Write a valid OHLCV benchmark CSV.

    Uniformly scaling every OHLC column preserves the open/high/low/close
    ordering, so a scaled copy is still a valid benchmark and remains
    date-aligned with the data (same index, different values -> distinct
    checksum).
    """
    df = pd.read_csv(SAMPLE_DATA)
    for col in ("open", "high", "low", "close"):
        df[col] = df[col] * scale
    df.to_csv(path, index=False)


def _run_walk_forward_cli(benchmarks, output_dir: Path) -> subprocess.CompletedProcess:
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
    return subprocess.run(cmd, capture_output=True, text=True, timeout=900)


def test_walk_forward_cli_multi_benchmark_list_surfaces_list_mode_fields():
    """Two CLI benchmarks must produce a list-mode artifact: benchmark_count=2,
    multiple_benchmarks=True, two benchmark_metrics rows, and an aggregate
    deflated_alpha with per-benchmark corrected p-values."""
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_a.csv"
        b2 = tmpdir / "benchmark_b.csv"
        _write_benchmark(b1, scale=1.0)
        _write_benchmark(b2, scale=1.05)
        result = _run_walk_forward_cli([b1, b2], tmpdir)
        assert result.returncode == 0, (
            f"walk-forward CLI exited {result.returncode}\n"
            f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
        )
        artifact_path = tmpdir / "walk_forward_summary.json"
        assert artifact_path.is_file(), "walk_forward_summary.json not written"
        artifact = json.loads(artifact_path.read_text())
        assert "summary" in artifact, "artifact carries no summary"
        summary = artifact["summary"]

        # List-mode surface: both benchmarks are registered.
        assert summary.get("benchmark_count") == 2, (
            f"expected benchmark_count 2, got {summary.get('benchmark_count')!r}"
        )
        assert summary.get("multiple_benchmarks") is True, (
            f"expected multiple_benchmarks True, got {summary.get('multiple_benchmarks')!r}"
        )

        bm = summary.get("benchmark_metrics")
        assert isinstance(bm, list), f"benchmark_metrics must be a list, got {type(bm)}"
        assert len(bm) == 2, f"expected 2 benchmark_metrics rows, got {len(bm)}"
        for i, row in enumerate(bm):
            assert isinstance(row, dict), f"benchmark_metrics[{i}] not a dict"
            assert "alpha_pvalue_original" in row, (
                f"benchmark_metrics[{i}] missing alpha_pvalue_original"
            )
            assert "alpha_pvalue" in row, (
                f"benchmark_metrics[{i}] missing alpha_pvalue"
            )

        # Aggregate cross-benchmark correction must surface in the artifact.
        da = summary.get("deflated_alpha")
        assert isinstance(da, dict), f"deflated_alpha must be a dict, got {type(da)}"
        assert da.get("p_value") is not None, "deflated_alpha missing p_value"
        assert da.get("n_benchmarks") == 2, (
            f"expected deflated_alpha.n_benchmarks 2, got {da.get('n_benchmarks')!r}"
        )

        per_bench = summary.get("benchmark_total_return_common_window_per_benchmark")
        assert isinstance(per_bench, list), (
            "benchmark_total_return_common_window_per_benchmark must be a list, "
            f"got {type(per_bench).__name__}"
        )
        assert len(per_bench) == 2, (
            "expected 2 per-benchmark common-window diagnostics, "
            f"got {len(per_bench) if per_bench is not None else None}"
        )
        for i, diag in enumerate(per_bench):
            assert isinstance(diag, dict), f"per-benchmark diag[{i}] not a dict"
            for key in (
                "benchmark_total_return_common_window",
                "benchmark_common_window_start",
                "benchmark_common_window_end",
                "benchmark_common_window_n",
            ):
                assert key in diag, f"per-benchmark diag[{i}] missing {key}"
            assert isinstance(diag["benchmark_common_window_n"], int) and diag["benchmark_common_window_n"] > 0


if __name__ == "__main__":
    test_walk_forward_cli_multi_benchmark_list_surfaces_list_mode_fields()
    print("PASS  test_walk_forward_cli_multi_benchmark_list_surfaces_list_mode_fields")
    print("OK")
