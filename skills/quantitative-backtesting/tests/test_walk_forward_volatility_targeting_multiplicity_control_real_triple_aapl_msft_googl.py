#!/usr/bin/env python3
"""Multiple-testing / data-mining control across the walk-forward parameter grid
for volatility targeting on the committed triple panel (AAPL+MSFT+GOOGL).

Motivation
----------
The volatility-targeting triple studies evaluate a single pre-registered
configuration (target_vol=0.15, lookback=63). The parameter-sensitivity study
swept a 6-point grid; selecting the best of 6 (or 18 fold x parameter) cells
after seeing results inflates the false-positive rate. This study applies
Benjamini-Hochberg FDR + Bonferroni across all fold x parameter cells and
Romano-Wolf stepdown FWER within each fold, reusing the pre-registered grid from
``examples/volatility_targeting_hypothesis.py``. Volatility targeting is a
position-sizing overlay; the standalone base direction is used (no registered
base strategy), so the test measures whether *any* target-vol/lookback choice
produces a real effect net of advertised costs.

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

SIGNAL = "volatility_targeting"

# Pre-registered 6-point grid, matching examples/volatility_targeting_hypothesis.py.
PARAM_GRID = [
    {"target_vol": 0.15, "lookback": 63},   # advertised baseline
    {"target_vol": 0.10, "lookback": 63},   # lower target vol
    {"target_vol": 0.20, "lookback": 63},   # higher target vol
    {"target_vol": 0.15, "lookback": 50},   # shorter lookback
    {"target_vol": 0.15, "lookback": 100},  # longer lookback
    {"target_vol": 0.10, "lookback": 50},   # different setting
]


def _build(cfg):
    return build_strategy(SIGNAL, json.dumps(cfg))


def _label(cfg):
    return f"v{cfg['target_vol']}_l{cfg['lookback']}"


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