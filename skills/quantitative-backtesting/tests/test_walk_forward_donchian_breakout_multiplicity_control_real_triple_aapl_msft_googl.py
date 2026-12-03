#!/usr/bin/env python3
"""Multiple-testing / data-mining control across the walk-forward parameter grid
for Donchian breakout on the committed triple panel (AAPL+MSFT+GOOGL).

Motivation
----------
``test_walk_forward_donchian_breakout_real_triple_aapl_msft_googl.py`` evaluates
a single pre-registered Donchian configuration (period=20, exit=10). The
parameter-sensitivity study swept a 6-point grid; selecting the best of 6 (or 18
fold x parameter) cells after seeing results inflates the false-positive rate.
This study applies Benjamini-Hochberg FDR + Bonferroni across all fold x
parameter cells and Romano-Wolf stepdown FWER within each fold, reusing the
pre-registered grid from ``examples/donchian_breakout_hypothesis.py``.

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

SIGNAL = "donchian_breakout"

# Pre-registered 6-point grid, matching examples/donchian_breakout_hypothesis.py.
PARAM_GRID = [
    {"period": 20, "exit_period": 10},   # advertised baseline
    {"period": 10, "exit_period": 5},    # shorter periods
    {"period": 40, "exit_period": 20},   # longer periods
    {"period": 20, "exit_period": 5},    # shorter exit
    {"period": 20, "exit_period": 20},   # longer exit
    {"period": 14, "exit_period": 7},    # different setting
]


def _build(cfg):
    return build_strategy(SIGNAL, json.dumps(cfg))


def _label(cfg):
    return f"p{cfg['period']}_x{cfg['exit_period']}"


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