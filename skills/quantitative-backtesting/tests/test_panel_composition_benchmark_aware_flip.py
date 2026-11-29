#!/usr/bin/env python3
"""Executable guard for the panel-composition benchmark-aware sensitivity contrast.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the benchmark-aware test
(4 criteria vs MSFT buy-and-hold, 6 trials) yields NOT SUPPORTED for BOTH
panels: the pair passes only the Sharpe criterion, the triple fails all four.

This test builds both panels from the committed fixtures, calls
``run_benchmark_aware_hypothesis_test`` once per panel (default
``benchmark_path=BENCHMARK_FILE="MSFT.csv"``, ``n_trials=N_TRIALS=6``),
and asserts the documented contrast so the worked example cannot silently drift.

Verdicts are falsification outcomes, never profitability claims. Offline,
committed fixtures only; no live network.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "examples"))

from cross_sectional_momentum_hypothesis import (  # noqa: E402
    BENCHMARK_CRITERIA,
    BENCHMARK_FILE,
    N_TRIALS,
    run_benchmark_aware_hypothesis_test,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Verified baseline (committed fixtures, this tree). Pinned so the documented
# example cannot drift without this guard failing.
PAIR_ADVERTISED_SHARPE = 0.7699
TRIPLE_ADVERTISED_SHARPE = -0.0609
SHARPE_TOL = 1e-3

# Expected criterion pass/fail maps at the advertised (3bps) setting.
# Pair: passes only oos_sharpe_gt_zero.
# Triple: passes none (all four criteria failed).
EXPECTED_PAIR_CRITERIA_PASSED = {
    "oos_sharpe_gt_zero": True,
    "oos_total_return_gt_benchmark": False,
    "deflated_sharpe_pvalue_lt_0.10": False,
    "benchmark_alpha_pvalue_lt_0.05": False,
}
EXPECTED_TRIPLE_CRITERIA_PASSED = {
    "oos_sharpe_gt_zero": False,
    "oos_total_return_gt_benchmark": False,
    "deflated_sharpe_pvalue_lt_0.10": False,
    "benchmark_alpha_pvalue_lt_0.05": False,
}


def _build_panel_csv(dest: Path, names, out_name: str) -> Path:
    frames = []
    for name in names:
        frame = pd.read_csv(SRC / name)
        frame["symbol"] = Path(name).stem
        frames.append(frame)
    combined = pd.concat(frames, ignore_index=True)
    out = dest / out_name
    combined.to_csv(out, index=False)
    return out


def _run_benchmark_aware(data_path: Path) -> dict:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return run_benchmark_aware_hypothesis_test(
            data_path,
            benchmark_path=BENCHMARK_FILE,
            n_trials=N_TRIALS,
        )


def test_panel_composition_benchmark_aware_flips_verdict():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists(), f"missing committed fixture {name}"

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        pair_path = _build_panel_csv(
            d, ("MSFT.csv", "GOOGL.csv"), "msft_googl_pair.csv"
        )
        triple_path = _build_panel_csv(
            d, ("AAPL.csv", "MSFT.csv", "GOOGL.csv"), "aapl_msft_googl_triple.csv"
        )
        pair_result = _run_benchmark_aware(pair_path)
        triple_result = _run_benchmark_aware(triple_path)

    # Both panels: overall verdict is NOT SUPPORTED.
    assert pair_result["verdict"] == "NOT SUPPORTED", (
        f"pair benchmark-aware verdict: {pair_result['verdict']}"
    )
    assert triple_result["verdict"] == "NOT SUPPORTED", (
        f"triple benchmark-aware verdict: {triple_result['verdict']}"
    )

    # Extract per-criterion pass/fail from results.
    def _criteria_passed_map(result):
        return {c["name"]: c["passed"] for c in result["criteria"]}

    pair_criteria = _criteria_passed_map(pair_result)
    triple_criteria = _criteria_passed_map(triple_result)

    # Pair: passes exactly oos_sharpe_gt_zero (the other three fail).
    assert pair_criteria == EXPECTED_PAIR_CRITERIA_PASSED, (
        f"pair criteria passed map: {pair_criteria}"
    )

    # Triple: passes none (all four criteria False).
    assert triple_criteria == EXPECTED_TRIPLE_CRITERIA_PASSED, (
        f"triple criteria passed map: {triple_criteria}"
    )

    # Advertised Sharpe is pinned per panel (from the benchmark-aware run).
    pair_sharpe = pair_result["observed"].get("sharpe_ratio")
    assert pair_sharpe is not None and abs(
        pair_sharpe - PAIR_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"pair advertised Sharpe {pair_sharpe} not within "
        f"{SHARPE_TOL} of {PAIR_ADVERTISED_SHARPE}"
    )
    triple_sharpe = triple_result["observed"].get("sharpe_ratio")
    assert triple_sharpe is not None and abs(
        triple_sharpe - TRIPLE_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"triple advertised Sharpe {triple_sharpe} not within "
        f"{SHARPE_TOL} of {TRIPLE_ADVERTISED_SHARPE}"
    )

    # Number of parameter trials reported to Deflated Sharpe machinery.
    assert pair_result["observed"].get("n_trials") == N_TRIALS
    assert triple_result["observed"].get("n_trials") == N_TRIALS


if __name__ == "__main__":
    test_panel_composition_benchmark_aware_flips_verdict()
    print("OK")