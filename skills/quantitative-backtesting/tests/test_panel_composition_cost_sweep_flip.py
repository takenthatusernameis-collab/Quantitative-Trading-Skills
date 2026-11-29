#!/usr/bin/env python3
"""Executable guard for the panel-composition cost-sweep verdict flip.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the cross-sectional momentum cost
sweep is stable SUPPORTED for the MSFT/GOOGL pair but flips to NOT SUPPORTED
for the AAPL/MSFT/GOOGL triple at the advertised 3 bps round-trip (2 comm + 1
slip).

This test builds both panels from the committed fixtures, runs the same
pre-registered ``run_hypothesis_test`` on each, reads the ``cost_sweep`` field
(already returned by ``run_hypothesis_test`` — zero extra subprocess cost), and
asserts the documented flip so the worked example cannot silently drift.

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
    run_hypothesis_test,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Verified baseline (committed fixtures, this tree). Pinned so the documented
# example cannot drift without this guard failing.
TRIPLE_ADVERTISED_SHARPE = -0.0609
SHARPE_TOL = 1e-3

# Cost sweep levels from COST_SWEEP_LEVELS in the hypothesis module (commission_bps)
COST_SWEEP_COMMISSION_BPS = [0, 1, 2, 5, 10]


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


def _run(data_path: Path, label: str) -> dict:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return run_hypothesis_test(data_path, label)


def test_panel_composition_cost_sweep_flips_verdict():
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
        pair = _run(pair_path, "panel-composition pair (MSFT/GOOGL)")
        triple = _run(triple_path, "panel-composition triple (AAPL/MSFT/GOOGL)")

    # Extract cost_sweep verdicts and Sharpe ratios
    pair_cost_sweep = pair["cost_sweep"]
    triple_cost_sweep = triple["cost_sweep"]

    # Verify cost sweep levels match expected commission_bps
    pair_comm_bps = [r["commission_bps"] for r in pair_cost_sweep]
    triple_comm_bps = [r["commission_bps"] for r in triple_cost_sweep]
    assert pair_comm_bps == COST_SWEEP_COMMISSION_BPS, f"pair cost sweep levels: {pair_comm_bps}"
    assert triple_comm_bps == COST_SWEEP_COMMISSION_BPS, f"triple cost sweep levels: {triple_comm_bps}"

    # Pair: all verdicts SUPPORTED across the sweep
    pair_verdicts = [r["verdict"] for r in pair_cost_sweep]
    assert all(v == "SUPPORTED" for v in pair_verdicts), f"pair cost sweep verdicts: {pair_verdicts}"

    # Triple: verdict flip at advertised 2+1 bp level (index 2, commission_bps=2)
    triple_verdicts = [r["verdict"] for r in triple_cost_sweep]
    expected_triple_verdicts = ["SUPPORTED", "SUPPORTED", "NOT SUPPORTED", "NOT SUPPORTED", "NOT SUPPORTED"]
    assert triple_verdicts == expected_triple_verdicts, f"triple cost sweep verdicts: {triple_verdicts}"

    # Triple net Sharpe at advertised 2+1 bp level (index 2) is negative (~ -0.0609)
    triple_advertised_sharpe = triple_cost_sweep[2]["sharpe_ratio"]
    assert triple_advertised_sharpe is not None and abs(triple_advertised_sharpe - TRIPLE_ADVERTISED_SHARPE) <= SHARPE_TOL, (
        f"triple advertised Sharpe {triple_advertised_sharpe} not within {SHARPE_TOL} of {TRIPLE_ADVERTISED_SHARPE}"
    )


if __name__ == "__main__":
    test_panel_composition_cost_sweep_flips_verdict()
    print("OK")