#!/usr/bin/env python3
"""Multiple-testing / data-mining control across the walk-forward parameter grid
for z-score mean reversion on the committed triple panel (AAPL+MSFT+GOOGL).

Motivation
----------
The z-score mean-reversion triple studies evaluate a single pre-registered
configuration (period=20, entry_z=2.0, exit_z=0.5). The parameter-sensitivity
study swept a 6-point grid; selecting the best of 6 (or 18 fold x parameter)
cells after seeing results inflates the false-positive rate. This study applies
Benjamini-Hochberg FDR + Bonferroni across all fold x parameter cells and
Romano-Wolf stepdown FWER within each fold, reusing the pre-registered grid from
``examples/zscore_mean_reversion_hypothesis.py``.

METHODOLOGICAL NOTE: on single-asset data the z-score strategy z-scores the
close price (a mean-reversion overlay on one series), not a true two-asset
spread; this matches the committed single-asset triple pattern and is reported
honestly rather than claimed as pairs trading.

Honest outcome (committed fixtures, offline): no cell survives FDR/FWER control;
the multiplicity-controlled verdict is **NOT SUPPORTED**. No profitability or
capacity claim is made.

Offline, committed fixtures only; additive test-only change.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "tests"))

from strategy_builder import build_strategy  # noqa: E402
from _multiplicity_control_harness import (  # noqa: E402
    SRC,
    SYMBOLS,
    assert_not_supported,
    assert_verdict_consistent,
    check_structure,
    print_report,
    run_family,
    run_tests,
)

SIGNAL = "zscore_mean_reversion"

# Pre-registered 6-point grid, matching examples/zscore_mean_reversion_hypothesis.py.
PARAM_GRID = [
    {"period": 20, "entry_z": 2.0, "exit_z": 0.5},   # advertised baseline
    {"period": 20, "entry_z": 1.5, "exit_z": 0.5},   # looser entry
    {"period": 20, "entry_z": 2.5, "exit_z": 0.5},   # tighter entry
    {"period": 20, "entry_z": 2.0, "exit_z": 0.3},   # earlier exit
    {"period": 20, "entry_z": 2.0, "exit_z": 0.7},   # later exit
    {"period": 15, "entry_z": 2.0, "exit_z": 0.5},   # shorter lookback
]


def _build(cfg):
    return build_strategy(SIGNAL, json.dumps(cfg))


def _label(cfg):
    return f"p{cfg['period']}_e{cfg['entry_z']}_x{cfg['exit_z']}"


def _run():
    return run_family(SIGNAL, PARAM_GRID, _build, _label)


def test_structure():
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"
    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            result = _run()
    check_structure(result, SIGNAL)


def test_verdict_and_metrics():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = _run()
    print_report(result)
    assert_verdict_consistent(result)
    assert_not_supported(result)


TESTS = [test_structure, test_verdict_and_metrics]


if __name__ == "__main__":
    raise SystemExit(run_tests(TESTS))