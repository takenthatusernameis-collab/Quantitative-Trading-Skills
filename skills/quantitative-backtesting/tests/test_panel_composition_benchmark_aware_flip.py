#!/usr/bin/env python3
"""Executable guard for the panel-composition benchmark-aware sensitivity contrast.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the benchmark-aware cross-sectional
momentum test (4 criteria vs MSFT buy-and-hold, 6 trials) is NOT SUPPORTED for
BOTH the MSFT/GOOGL pair and the AAPL/MSFT/GOOGL triple: the pair passes only
the ``oos_sharpe_gt_zero`` criterion, the triple passes none. This guard pins
that contrast so the worked example cannot silently drift.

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
    run_benchmark_aware_hypothesis_test,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"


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


def _run(data_path: Path) -> dict:
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return run_benchmark_aware_hypothesis_test(data_path)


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
        pair_result = _run(pair_path)
        triple_result = _run(triple_path)

    assert isinstance(pair_result, dict)
    assert isinstance(triple_result, dict)

    assert pair_result["verdict"] == "NOT SUPPORTED", (
        f"pair benchmark-aware verdict: {pair_result['verdict']}"
    )
    assert triple_result["verdict"] == "NOT SUPPORTED", (
        f"triple benchmark-aware verdict: {triple_result['verdict']}"
    )

    assert len(pair_result["criteria"]) == 4, (
        f"pair criteria count: {len(pair_result['criteria'])}"
    )
    assert len(triple_result["criteria"]) == 4, (
        f"triple criteria count: {len(triple_result['criteria'])}"
    )

    criterion_names = {name for name, _, _ in BENCHMARK_CRITERIA}
    assert {c["name"] for c in pair_result["criteria"]} == criterion_names
    assert {c["name"] for c in triple_result["criteria"]} == criterion_names

    pair_passed = [c["name"] for c in pair_result["criteria"] if c["passed"]]
    triple_passed = [c["name"] for c in triple_result["criteria"] if c["passed"]]
    assert pair_passed == ["oos_sharpe_gt_zero"], (
        f"pair passed criteria: {pair_passed}"
    )
    assert triple_passed == [], f"triple passed criteria: {triple_passed}"


if __name__ == "__main__":
    test_panel_composition_benchmark_aware_flips_verdict()
    print("OK")