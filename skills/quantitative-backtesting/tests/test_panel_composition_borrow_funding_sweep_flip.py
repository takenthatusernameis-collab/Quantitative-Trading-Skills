#!/usr/bin/env python3
"""Executable guard for the panel-composition borrow/funding sweep stability contrast.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the cross-sectional momentum
borrow/funding cost sweep (0..5%/yr) is stable SUPPORTED for the MSFT/GOOGL pair
but stable NOT SUPPORTED for the AAPL/MSFT/GOOGL triple (degrades further as
cost rises).

This test builds both panels from the committed fixtures, runs the same
pre-registered ``run_borrow_funding_cost_sweep`` on each (one call per panel),
reads the returned per-setting rows, and asserts the documented stability
contrast so the worked example cannot silently drift.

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
    BORROW_FUNDING_COST_SWEEP_LEVELS,
    run_borrow_funding_cost_sweep,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Verified baseline (committed fixtures, this tree). Pinned so the documented
# example cannot drift without this guard failing.
TRIPLE_ADVERTISED_SHARPE = -0.0609
SHARPE_TOL = 1e-3

# Exact borrow/funding sweep verdict sequences across BORROW_FUNDING_COST_SWEEP_LEVELS.
# Pair is stable SUPPORTED at every level; triple is stable NOT SUPPORTED at every
# level (degrades further as cost rises).
EXPECTED_PAIR_VERDICTS = ["SUPPORTED"] * 4
EXPECTED_TRIPLE_VERDICTS = ["NOT SUPPORTED"] * 4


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


def _run(data_path: Path) -> list:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return run_borrow_funding_cost_sweep(data_path)


def test_panel_composition_borrow_funding_sweep_flips_verdict():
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
        pair_rows = _run(pair_path)
        triple_rows = _run(triple_path)

    # Both sweeps cover the full pre-registered level grid in order.
    assert len(pair_rows) == len(BORROW_FUNDING_COST_SWEEP_LEVELS), (
        f"pair sweep length {len(pair_rows)} != levels "
        f"{len(BORROW_FUNDING_COST_SWEEP_LEVELS)}"
    )
    assert len(triple_rows) == len(BORROW_FUNDING_COST_SWEEP_LEVELS), (
        f"triple sweep length {len(triple_rows)} != levels "
        f"{len(BORROW_FUNDING_COST_SWEEP_LEVELS)}"
    )

    # Pair: all verdicts SUPPORTED across the sweep (stable).
    pair_verdicts = [r["verdict"] for r in pair_rows]
    assert pair_verdicts == EXPECTED_PAIR_VERDICTS, (
        f"pair borrow/funding sweep verdicts: {pair_verdicts}"
    )

    # Triple: all verdicts NOT SUPPORTED across the sweep (stable, degrades further).
    triple_verdicts = [r["verdict"] for r in triple_rows]
    assert triple_verdicts == EXPECTED_TRIPLE_VERDICTS, (
        f"triple borrow/funding sweep verdicts: {triple_verdicts}"
    )

    # Triple advertised (frictionless) setting net Sharpe is negative (~ -0.0609).
    triple_advertised_sharpe = triple_rows[0]["sharpe_ratio"]
    assert triple_advertised_sharpe is not None and abs(
        triple_advertised_sharpe - TRIPLE_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"triple advertised Sharpe {triple_advertised_sharpe} not within "
        f"{SHARPE_TOL} of {TRIPLE_ADVERTISED_SHARPE}"
    )


if __name__ == "__main__":
    test_panel_composition_borrow_funding_sweep_flips_verdict()
    print("OK")