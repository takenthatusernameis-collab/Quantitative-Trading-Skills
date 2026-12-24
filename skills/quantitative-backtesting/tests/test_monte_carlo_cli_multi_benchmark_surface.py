#!/usr/bin/env python3
"""CLI smoke test: ``walk_forward monte-carlo`` with two ``--benchmark`` files
exercises the multi-benchmark list branch end-to-end and surfaces the
list-mode benchmark metrics in ``tear_sheet_summary.json``.

WHAT THIS IS
    A check on the *CLI wiring*, not on any strategy, security or market.

    The in-process Monte Carlo list branch is already covered at the API
    level. Nothing asserted that the per-benchmark metrics and the aggregate
    Deflated Alpha correction survive the trip through the
    ``walk_forward monte-carlo`` CLI and land in the tear-sheet summary
    artifact. This test closes that gap: two benchmark files are passed on
    the command line and ``tear_sheet_summary.json`` must report both
    benchmarks plus the aggregate Deflated Alpha correction.

    Note the artifact contract is deliberately narrower than the
    ``monte_carlo_results.json`` summary: the tear-sheet summary carries
    ``benchmark_metrics`` (a list) and ``deflated_alpha`` (a dict), but it
    does not carry the summary-level ``benchmark_count`` /
    ``multiple_benchmarks`` keys. Those are asserted on the MC results
    summary by ``test_monte_carlo_cli_multi_benchmark_list.py``, not here.
    This test asserts only fields that actually exist in the tear-sheet
    summary; do not add summary-key assertions for this artifact.

    It is machinery coverage only: no profitability claim, no real-data
    verdict, no tuning to force any outcome.

CONSTRUCTION
    Data: the committed ``sample_ohlcv.csv`` fixture. Benchmarks: two valid
    OHLCV CSVs derived from that fixture, one uniformly scaled so they are
    distinct files but still date-aligned with the data. Offline, committed
    fixture + synthetic benchmarks only; no live network. ``--n-simulations``
    is kept small so the test runs in seconds.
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


def _run_monte_carlo_cli(benchmarks, output_dir: Path) -> subprocess.CompletedProcess:
    cmd = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "monte-carlo",
        "--data",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        MEANINGFUL_GRID,
        "--benchmark",
        *[str(b) for b in benchmarks],
        "--n-simulations",
        "200",
        "--n-trials",
        "4",
        "--output",
        str(output_dir),
    ]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=900)


def test_monte_carlo_cli_multi_benchmark_surface_in_tear_sheet_summary():
    """Two CLI benchmarks must put both benchmark_metrics rows and the
    aggregate deflated_alpha correction into tear_sheet_summary.json."""
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_a.csv"
        b2 = tmpdir / "benchmark_b.csv"
        _write_benchmark(b1, scale=1.0)
        _write_benchmark(b2, scale=1.05)
        result = _run_monte_carlo_cli([b1, b2], tmpdir)
        assert result.returncode == 0, (
            f"monte-carlo CLI exited {result.returncode}\n"
            f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
        )
        artifact_path = tmpdir / "tear_sheet_summary.json"
        assert artifact_path.is_file(), "tear_sheet_summary.json not written"
        artifact = json.loads(artifact_path.read_text())

        # List-mode surface in the tear-sheet summary: both benchmarks are
        # registered as separate per-benchmark metric rows.
        bm = artifact.get("benchmark_metrics")
        assert isinstance(bm, list), (
            f"benchmark_metrics must be a list, got {type(bm)}"
        )
        assert len(bm) == 2, f"expected 2 benchmark_metrics rows, got {len(bm)}"
        for i, row in enumerate(bm):
            assert isinstance(row, dict), f"benchmark_metrics[{i}] not a dict"
            assert "alpha_pvalue_original" in row, (
                f"benchmark_metrics[{i}] missing alpha_pvalue_original"
            )
            assert "alpha_pvalue" in row, (
                f"benchmark_metrics[{i}] missing alpha_pvalue"
            )

        # Aggregate cross-benchmark correction must surface in the same
        # tear-sheet summary artifact.
        da = artifact.get("deflated_alpha")
        assert isinstance(da, dict), f"deflated_alpha must be a dict, got {type(da)}"
        assert da.get("p_value") is not None, "deflated_alpha missing p_value"
        assert da.get("n_benchmarks") == 2, (
            f"expected deflated_alpha.n_benchmarks 2, got {da.get('n_benchmarks')!r}"
        )


if __name__ == "__main__":
    test_monte_carlo_cli_multi_benchmark_surface_in_tear_sheet_summary()
    print("PASS  test_monte_carlo_cli_multi_benchmark_surface_in_tear_sheet_summary")
    print("OK")