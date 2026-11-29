#!/usr/bin/env python3
"""Executable guard for the panel-composition verdict flip.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents that adding AAPL to the committed real-market panel flips the
cross-sectional momentum falsification verdict from SUPPORTED (MSFT/GOOGL pair,
Sharpe 0.7699) to NOT SUPPORTED (AAPL/MSFT/GOOGL triple, Sharpe -0.0609).

Those numbers were previously asserted only by two separate test files, with no
single guard pinning the *flip* itself. This test builds both panels from the
committed fixtures, runs the same pre-registered ``run_hypothesis_test`` on each,
and asserts the documented flip so the worked example cannot silently drift.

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

# Verified baseline (committed fixtures, this tree). Pinned to 1e-3 so the
# documented example cannot drift without this guard failing.
PAIR_SHARPE = 0.7699
TRIPLE_SHARPE = -0.0609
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


def _criteria_map(result: dict) -> dict:
    return {c["name"]: c["passed"] for c in result["criteria"]}


def test_panel_composition_flips_verdict():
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

    # The flip itself: adding AAPL changes the falsification outcome.
    assert pair["verdict"] == "SUPPORTED", pair["verdict"]
    assert triple["verdict"] == "NOT SUPPORTED", triple["verdict"]

    # Documented Sharpe values, pinned within tolerance.
    pair_sharpe = pair["observed"]["sharpe_ratio"]
    triple_sharpe = triple["observed"]["sharpe_ratio"]
    assert pair_sharpe is not None and abs(pair_sharpe - PAIR_SHARPE) <= SHARPE_TOL, pair_sharpe
    assert triple_sharpe is not None and abs(triple_sharpe - TRIPLE_SHARPE) <= SHARPE_TOL, triple_sharpe

    # The triple fails the Sharpe criterion but still passes positive return;
    # the pair passes both. This is the mechanism behind the flip.
    pair_crit = _criteria_map(pair)
    triple_crit = _criteria_map(triple)
    assert pair_crit == {
        "oos_sharpe_gt_zero": True,
        "oos_total_return_positive": True,
    }, pair_crit
    assert triple_crit == {
        "oos_sharpe_gt_zero": False,
        "oos_total_return_positive": True,
    }, triple_crit


if __name__ == "__main__":
    test_panel_composition_flips_verdict()
    print("OK")