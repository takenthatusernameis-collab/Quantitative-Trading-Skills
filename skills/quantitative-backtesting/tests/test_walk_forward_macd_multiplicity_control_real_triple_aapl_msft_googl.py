#!/usr/bin/env python3
"""Multiple-testing / data-mining control across the walk-forward parameter grid
for MACD on the committed triple panel (AAPL+MSFT+GOOGL).

Motivation
----------
``test_walk_forward_macd_real_triple_aapl_msft_googl.py`` (and the
benchmark-aware variant) evaluates a single pre-registered MACD configuration
(fast=12, slow=26, signal=9). The parameter-sensitivity study swept a 6-point
grid; selecting the best of 6 (or 18 fold x parameter) cells after seeing
results inflates the false-positive rate. This study applies Benjamini-Hochberg
FDR + Bonferroni across all fold x parameter cells and Romano-Wolf stepdown FWER
within each fold, reusing the pre-registered grid from
``examples/macd_hypothesis.py``.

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

SIGNAL = "macd"

# Pre-registered 6-point grid, matching examples/macd_hypothesis.py.
PARAM_GRID = [
    {"fast_period": 12, "slow_period": 26, "signal_period": 9},   # advertised baseline
    {"fast_period": 8, "slow_period": 21, "signal_period": 5},    # shorter periods
    {"fast_period": 16, "slow_period": 34, "signal_period": 12},  # longer periods
    {"fast_period": 12, "slow_period": 26, "signal_period": 6},   # shorter signal
    {"fast_period": 12, "slow_period": 26, "signal_period": 12},  # longer signal
    {"fast_period": 10, "slow_period": 24, "signal_period": 9},   # adjust fast/slow
]


def _build(cfg):
    return build_strategy(SIGNAL, json.dumps(cfg))


def _label(cfg):
    return f"{cfg['fast_period']}_{cfg['slow_period']}_{cfg['signal_period']}"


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