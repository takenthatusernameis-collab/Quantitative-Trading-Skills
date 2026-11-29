#!/usr/bin/env python3
"""Executable guard for the panel-composition benchmark-aware sensitivity contrast.

The worked example ``examples/cross_sectional_momentum_panel_composition.md``
documents in its "Sensitivity summary" that the benchmark-aware test (4 criteria
vs MSFT buy-and-hold, 6 trials) is NOT SUPPORTED for BOTH panels: the pair
passes only the Sharpe criterion, the triple fails all four.

This test builds both panels from committed fixtures, calls
``run_benchmark_aware_hypothesis_test`` once per panel, and asserts the documented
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
    BENCHMARK_CRITERIA,
    run_benchmark_aware_hypothesis_test,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

EXPECTED_CRITERIA_NAMES = [c[0] for c in BENCHMARK_CRITERIA]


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


def test_panel_composition_benchmark_aware_flip():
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

        assert pair_result["verdict"] == "NOT SUPPORTED", pair_result["verdict"]
        assert triple_result["verdict"] == "NOT SUPPORTED", triple_result["verdict"]

        pair_criteria = pair_result["criteria"]
        triple_criteria = triple_result["criteria"]

        assert len(pair_criteria) == 4, len(pair_criteria)
        assert len(triple_criteria) == 4, len(triple_criteria)
        assert [c["name"] for c in pair_criteria] == EXPECTED_CRITERIA_NAMES
        assert [c["name"] for c in triple_criteria] == EXPECTED_CRITERIA_NAMES

        pair_passed = {c["name"] for c in pair_criteria if c["passed"]}
        triple_passed = {c["name"] for c in triple_criteria if c["passed"]}
        assert pair_passed == {"oos_sharpe_gt_zero"}, pair_passed
        assert triple_passed == set(), triple_passed


def __main__():
    test_panel_composition_benchmark_aware_flip()
    print("OK")


if __name__ == "__main__":
    __main__()
