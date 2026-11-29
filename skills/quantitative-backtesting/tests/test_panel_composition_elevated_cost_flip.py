#!/usr/bin/env python3
"""Executable guard for the panel-composition elevated-cost sensitivity contrast.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the elevated-cost confirmation sweep
(advertised 3bps, then 10/30/60bps round-trip) keeps the MSFT/GOOGL pair stable
SUPPORTED while the AAPL/MSFT/GOOGL triple stays stable NOT SUPPORTED.

This test builds both panels from the committed fixtures, runs the same
pre-registered ``run_elevated_cost_sweep`` on each (one call per panel), reads
the returned per-setting rows, and asserts the documented stability contrast so
the worked example cannot silently drift.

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
    ELEVATED_COST_SWEEP_LEVELS,
    run_elevated_cost_sweep,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Verified baseline (committed fixtures, this tree). Pinned so the documented
# example cannot drift without this guard failing.
TRIPLE_ADVERTISED_SHARPE = -0.0609
PAIR_ADVERTISED_SHARPE = 0.7699
SHARPE_TOL = 1e-3

# Exact elevated-cost sweep verdict sequences across ELEVATED_COST_SWEEP_LEVELS
# (advertised 3bps reference, then 10/30/60bps round-trip). Pair is stable
# SUPPORTED at every level; triple is stable NOT SUPPORTED at every level.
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
        return run_elevated_cost_sweep(data_path)


def test_panel_composition_elevated_cost_flips_verdict():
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

    # Both sweeps cover the full pre-registered elevated-cost grid in order.
    assert len(pair_rows) == len(ELEVATED_COST_SWEEP_LEVELS), (
        f"pair sweep length {len(pair_rows)} != levels "
        f"{len(ELEVATED_COST_SWEEP_LEVELS)}"
    )
    assert len(triple_rows) == len(ELEVATED_COST_SWEEP_LEVELS), (
        f"triple sweep length {len(triple_rows)} != levels "
        f"{len(ELEVATED_COST_SWEEP_LEVELS)}"
    )

    # Pair: all verdicts SUPPORTED across the elevated-cost sweep (stable).
    pair_verdicts = [r["verdict"] for r in pair_rows]
    assert pair_verdicts == EXPECTED_PAIR_VERDICTS, (
        f"pair elevated-cost sweep verdicts: {pair_verdicts}"
    )

    # Triple: all verdicts NOT SUPPORTED across the elevated-cost sweep (stable).
    triple_verdicts = [r["verdict"] for r in triple_rows]
    assert triple_verdicts == EXPECTED_TRIPLE_VERDICTS, (
        f"triple elevated-cost sweep verdicts: {triple_verdicts}"
    )

    # Advertised (first, 3bps reference) setting net Sharpe is pinned per panel.
    pair_advertised_sharpe = pair_rows[0]["sharpe_ratio"]
    assert pair_advertised_sharpe is not None and abs(
        pair_advertised_sharpe - PAIR_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"pair advertised Sharpe {pair_advertised_sharpe} not within "
        f"{SHARPE_TOL} of {PAIR_ADVERTISED_SHARPE}"
    )
    triple_advertised_sharpe = triple_rows[0]["sharpe_ratio"]
    assert triple_advertised_sharpe is not None and abs(
        triple_advertised_sharpe - TRIPLE_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"triple advertised Sharpe {triple_advertised_sharpe} not within "
        f"{SHARPE_TOL} of {TRIPLE_ADVERTISED_SHARPE}"
    )


if __name__ == "__main__":
    test_panel_composition_elevated_cost_flips_verdict()
    print("OK")