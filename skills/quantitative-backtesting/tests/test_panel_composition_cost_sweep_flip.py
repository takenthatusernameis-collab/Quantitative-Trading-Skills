#!/usr/bin/env python3
"""Executable guard for the panel-composition cost-sweep verdict flip.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents that the cross-sectional momentum cost sweep stays SUPPORTED for the
MSFT/GOOGL pair but flips to NOT SUPPORTED for the AAPL/MSFT/GOOGL triple at
the advertised 3 bps round-trip (2 comm + 1 slip).

``run_hypothesis_test`` already returns ``cost_sweep`` (one entry per level, with
``commission_bps``, ``slippage_bps``, ``sharpe_ratio``, ``total_return``,
``criteria``, ``verdict``), so one call per panel pins the flip with no extra
subprocess cost.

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

TRIPLE_NET_SHARPE = -0.0609
SHARPE_TOL = 1e-3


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


def test_panel_composition_cost_sweep_flips():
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

    pair_sweep = pair["cost_sweep"]
    triple_sweep = triple["cost_sweep"]

    assert all(s["verdict"] == "SUPPORTED" for s in pair_sweep), pair_sweep
    assert [s["commission_bps"] for s in triple_sweep] == [0.0, 1.0, 2.0, 5.0, 10.0], triple_sweep
    assert [s["verdict"] for s in triple_sweep] == [
        "SUPPORTED", "SUPPORTED", "NOT SUPPORTED", "NOT SUPPORTED", "NOT SUPPORTED"
    ], triple_sweep

    # Triple net Sharpe at the advertised 2+1 bp level (commission_bps == 2) is negative.
    triple_2bp = next(s for s in triple_sweep if s["commission_bps"] == 2.0)
    assert triple_2bp["sharpe_ratio"] is not None
    assert abs(triple_2bp["sharpe_ratio"] - TRIPLE_NET_SHARPE) <= SHARPE_TOL, triple_2bp["sharpe_ratio"]


if __name__ == "__main__":
    test_panel_composition_cost_sweep_flips()
    print("OK")