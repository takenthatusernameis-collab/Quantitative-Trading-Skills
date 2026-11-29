#!/usr/bin/env python3
"""Executable guard for the panel-composition parameter-sweep verdict flip.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the cross-sectional momentum
parameter sweep (6 pre-registered settings around lookback=20, top_quantile=0.5,
bottom_quantile=0.5) is stable SUPPORTED for the MSFT/GOOGL pair but shows
verdict instability for the AAPL/MSFT/GOOGL triple: the advertised setting fails
while lookback=10 and lookback=30 pass (not pre-registered as primary).

This test builds both panels from the committed fixtures, runs the same
pre-registered ``run_param_sensitivity_sweep`` on each (one call per panel),
reads the returned per-setting rows, and asserts the documented flip so the
worked example cannot silently drift.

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
    PARAM_SENSITIVITY_GRID,
    run_param_sensitivity_sweep,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Verified baseline (committed fixtures, this tree). Pinned so the documented
# example cannot drift without this guard failing.
TRIPLE_ADVERTISED_SHARPE = -0.0609
SHARPE_TOL = 1e-3

# Exact triple parameter-sweep verdict sequence across PARAM_SENSITIVITY_GRID
# (advertised baseline, lookback=10, lookback=30, tighter quantiles,
# asymmetric long/short, lookback=15). The advertised rung (index 0) fails;
# lookback=10 (index 1) and lookback=30 (index 2) pass.
EXPECTED_TRIPLE_VERDICTS = [
    "NOT SUPPORTED",
    "SUPPORTED",
    "SUPPORTED",
    "NOT SUPPORTED",
    "NOT SUPPORTED",
    "NOT SUPPORTED",
]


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
        return run_param_sensitivity_sweep(data_path)


def test_panel_composition_param_sweep_flips_verdict():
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

    # Both sweeps cover the full pre-registered grid in order.
    assert len(pair_rows) == len(PARAM_SENSITIVITY_GRID), (
        f"pair sweep length {len(pair_rows)} != grid {len(PARAM_SENSITIVITY_GRID)}"
    )
    assert len(triple_rows) == len(PARAM_SENSITIVITY_GRID), (
        f"triple sweep length {len(triple_rows)} != grid {len(PARAM_SENSITIVITY_GRID)}"
    )

    # Pair: all verdicts SUPPORTED across the parameter grid (stable).
    pair_verdicts = [r["verdict"] for r in pair_rows]
    assert all(v == "SUPPORTED" for v in pair_verdicts), (
        f"pair parameter sweep verdicts: {pair_verdicts}"
    )

    # Triple: exact verdict sequence with the documented instability.
    triple_verdicts = [r["verdict"] for r in triple_rows]
    assert triple_verdicts == EXPECTED_TRIPLE_VERDICTS, (
        f"triple parameter sweep verdicts: {triple_verdicts}"
    )

    # Triple advertised setting (index 0) net Sharpe is negative (~ -0.0609).
    triple_advertised_sharpe = triple_rows[0]["sharpe_ratio"]
    assert triple_advertised_sharpe is not None and abs(
        triple_advertised_sharpe - TRIPLE_ADVERTISED_SHARPE
    ) <= SHARPE_TOL, (
        f"triple advertised Sharpe {triple_advertised_sharpe} not within "
        f"{SHARPE_TOL} of {TRIPLE_ADVERTISED_SHARPE}"
    )


if __name__ == "__main__":
    test_panel_composition_param_sweep_flips_verdict()
    print("OK")