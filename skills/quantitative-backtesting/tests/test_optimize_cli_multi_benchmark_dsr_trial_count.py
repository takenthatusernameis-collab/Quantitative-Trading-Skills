#!/usr/bin/env python3
"""CLI regression guard: the ``optimize`` path with two benchmarks and
``--deflate`` discloses the multi-benchmark list surface per combination and
reports the full grid size as the Deflated Sharpe Ratio trial count.

WHAT THIS IS
    A check on the optimization wiring and its multiple-testing disclosure,
    not on any strategy, security, market or profitability claim.

    ``parameter_optimization.json`` is a ranked list of per-combination
    records. With more than one benchmark each record must carry
    ``benchmark_metrics`` (one row per benchmark) plus the cross-benchmark
    Deflated Alpha (``deflated_alpha`` with its ``n_benchmarks``). No existing
    CLI test asserted that surface for the optimize path.

    With ``--deflate``, each combination's ``deflated_sharpe`` must use the
    number of grid combinations actually evaluated as ``n_trials``. A
    regression to ``n_trials=1`` would silently drop the multiple-testing
    correction from parameter selection, so the count is pinned to the grid
    size rather than merely checked for presence.

CONSTRUCTION
    Data: the committed ``sample_ohlcv.csv`` fixture. Benchmarks: two valid
    OHLCV CSVs derived from that fixture, each uniformly scaled so they are
    distinct, date-aligned, and preserve the OHLC ordering. Offline, committed
    fixtures only; no live network.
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

MEANINGFUL_GRID = {"fast_period": [5, 10], "slow_period": [20, 30]}
EXPECTED_COMBOS = 4


def _write_benchmark(path: Path, scale: float = 1.0) -> None:
    """Write a valid OHLCV benchmark derived from the sample fixture.

    Uniformly scaling every OHLC column preserves the open/high/low/close
    ordering and keeps the dates aligned with the data, so the result is a
    distinct, valid benchmark rather than an exact duplicate of the asset.
    """
    df = pd.read_csv(SAMPLE_DATA)
    for col in ("open", "high", "low", "close"):
        df[col] = df[col] * scale
    df.to_csv(path, index=False)


def _run_optimize_cli(benchmarks, output_dir: Path) -> subprocess.CompletedProcess:
    cmd = [
        sys.executable,
        str(WALK_FORWARD_CLI),
        "optimize",
        "--data",
        str(SAMPLE_DATA),
        "--strategy",
        "sma_crossover",
        "--param-grid",
        json.dumps(MEANINGFUL_GRID),
        "--deflate",
        "--benchmark",
        *[str(b) for b in benchmarks],
        "--output",
        str(output_dir),
    ]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=900)


def test_optimize_cli_multi_benchmark_discloses_list_surface_and_trial_count():
    """Two benchmarks must appear per combination, and the DSR must use the
    full grid size as its trial count under --deflate."""
    assert SAMPLE_DATA.exists(), f"missing committed fixture {SAMPLE_DATA}"
    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        b1 = tmpdir / "benchmark_a.csv"
        b2 = tmpdir / "benchmark_b.csv"
        _write_benchmark(b1, scale=1.0)
        _write_benchmark(b2, scale=1.05)
        result = _run_optimize_cli([b1, b2], tmpdir)
        assert result.returncode == 0, (
            f"optimize CLI exited {result.returncode}\n"
            f"stdout:\n{result.stdout[-3000:]}\nstderr:\n{result.stderr[-3000:]}"
        )

        ranking_path = tmpdir / "parameter_optimization.json"
        assert ranking_path.is_file(), "parameter_optimization.json not written"
        ranking = json.loads(ranking_path.read_text())
        assert isinstance(ranking, list), "ranking artifact must be a list"
        assert len(ranking) == EXPECTED_COMBOS, (
            f"expected {EXPECTED_COMBOS} combinations, got {len(ranking)}"
        )

        for i, row in enumerate(ranking):
            assert isinstance(row, dict), f"ranking[{i}] not a dict"

            bm = row.get("benchmark_metrics")
            assert isinstance(bm, list), (
                f"ranking[{i}] benchmark_metrics must be a list, got {type(bm)}"
            )
            assert len(bm) == 2, (
                f"ranking[{i}] expected 2 benchmark_metrics rows, got {len(bm)}"
            )
            for j, bench in enumerate(bm):
                assert isinstance(bench, dict), (
                    f"ranking[{i}].benchmark_metrics[{j}] not a dict"
                )
                assert "alpha_pvalue_original" in bench, (
                    f"ranking[{i}].benchmark_metrics[{j}] missing alpha_pvalue_original"
                )
                assert "alpha_pvalue" in bench, (
                    f"ranking[{i}].benchmark_metrics[{j}] missing alpha_pvalue"
                )

            dar = row.get("deflated_alpha")
            assert isinstance(dar, dict), (
                f"ranking[{i}] deflated_alpha must be a dict, got {type(dar)}"
            )
            assert dar.get("n_benchmarks") == 2, (
                f"ranking[{i}] expected deflated_alpha.n_benchmarks 2, "
                f"got {dar.get('n_benchmarks')!r}"
            )

            dsr = row.get("deflated_sharpe")
            assert isinstance(dsr, dict), (
                f"ranking[{i}] deflated_sharpe must be a dict, got {type(dsr)}"
            )
            assert dsr.get("n_trials") == EXPECTED_COMBOS, (
                f"ranking[{i}] expected deflated_sharpe.n_trials "
                f"{EXPECTED_COMBOS} (full grid), got {dsr.get('n_trials')!r}"
            )
            assert dsr.get("p_value") is not None, (
                f"ranking[{i}] deflated_sharpe missing p_value"
            )
            assert isinstance(dsr.get("n_observations"), int) and dsr["n_observations"] > 0, (
                f"ranking[{i}] deflated_sharpe missing positive n_observations"
            )

        # The artifact is a ranking: the first row must be the best Sharpe.
        sharpes = [row["sharpe_ratio"] for row in ranking]
        assert ranking[0]["sharpe_ratio"] == max(sharpes), (
            "parameter_optimization.json is not sorted by Sharpe (first row is not the max)"
        )


if __name__ == "__main__":
    test_optimize_cli_multi_benchmark_discloses_list_surface_and_trial_count()
    print("PASS  test_optimize_cli_multi_benchmark_discloses_list_surface_and_trial_count")
    print("OK")