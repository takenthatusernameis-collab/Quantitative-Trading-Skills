#!/usr/bin/env python3
"""Regression guard: the consolidated suite runners must apply a SIGNED alpha
criterion.

The canonical ``scripts/run_benchmark_aware_{etf,futures}_suite.py`` runners
historically used a p-value-only alpha rule::

    "benchmark_alpha_pvalue_lt_0.05":
        alpha_pvalue < 0.05 if alpha_pvalue is not None else False

That would count a statistically significant NEGATIVE benchmark alpha as a
pass. The ``skills/quantitative-backtesting/tests/`` copies and the static
guard use the signed rule (alpha > 0 AND alpha_pvalue < 0.05), but the guard
only covered ``tests/``, so the canonical runners escaped it. This test pins
the behavioral consequence through the actual runner functions using stubs, so
a future revert to a p-value-only rule fails loudly.

No backtest is executed; the stubs supply the summary fields the runner reads.
"""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

TESTS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = TESTS_DIR.parent.parent.parent / "scripts"

RUNNERS = {
    "etf": SCRIPTS_DIR / "run_benchmark_aware_etf_suite.py",
    "futures": SCRIPTS_DIR / "run_benchmark_aware_futures_suite.py",
}


def _load_runner(name: str, path: Path):
    assert path.exists(), f"runner missing: {path}"
    spec = importlib.util.spec_from_file_location(f"_suite_runner_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class _MockModule:
    """Minimal stand-in for a hypothesis test module exposing ``_run()``."""

    def __init__(self, summary):
        self._summary = summary

    def _run(self):
        return {"summary": self._summary}, ""

    def _build_benchmark(self):
        return pd.DataFrame({"close": [100.0, 101.0, 102.0]})


def _summary(alpha, alpha_pvalue, *, oos_sharpe=1.0,
             total_oos_return=1.20, benchmark_total_return=0.50,
             dsr_pvalue=0.01):
    return {
        "oos_sharpe": oos_sharpe,
        "total_oos_return": total_oos_return,
        "benchmark_total_return": benchmark_total_return,
        "alpha": alpha,
        "alpha_pvalue": alpha_pvalue,
        "deflated_sharpe": {"p_value": dsr_pvalue, "n_trials": 10},
        "n_periods": 100,
        "periods_with_position": 80,
    }


@pytest.mark.parametrize("runner_name", sorted(RUNNERS))
@pytest.mark.parametrize(
    "alpha, alpha_pvalue, expected_verdict, expected_alpha_criterion",
    [
        # Significantly negative alpha with p < 0.05 must NOT pass.
        (-0.08, 0.04, "NOT SUPPORTED", False),
        # Significantly positive alpha with p < 0.05 must pass (control: the
        # sign is the discriminator, not an over-broad rejection).
        (0.08, 0.04, "SUPPORTED", True),
        # Missing alpha must fail safe.
        (None, 0.04, "NOT SUPPORTED", False),
        # Positive alpha but non-significant p must fail.
        (0.08, 0.20, "NOT SUPPORTED", False),
    ],
)
def test_suite_runner_alpha_criterion_is_signed(
    runner_name, alpha, alpha_pvalue, expected_verdict, expected_alpha_criterion
):
    runner = _load_runner(runner_name, RUNNERS[runner_name])
    metrics = runner.run_hypothesis_test(
        _MockModule(_summary(alpha, alpha_pvalue)), "PARAM_GRID_A"
    )
    assert metrics["verdict"] == expected_verdict, (
        f"{runner_name}: alpha={alpha}, p={alpha_pvalue} -> "
        f"{metrics['verdict']}, expected {expected_verdict}"
    )
    assert (
        metrics["criteria"]["benchmark_alpha_pvalue_lt_0.05"]
        is expected_alpha_criterion
    ), f"{runner_name}: alpha criterion misclassified for alpha={alpha}, p={alpha_pvalue}"


@pytest.mark.parametrize("runner_name", sorted(RUNNERS))
def test_suite_runner_does_not_use_p_value_only_alpha_rule(runner_name):
    source = RUNNERS[runner_name].read_text(encoding="utf-8")
    assert (
        "alpha_pvalue < 0.05 if alpha_pvalue is not None else False" not in source
    ), f"{runner_name}: p-value-only alpha rule still present"
    assert "float(alpha) > 0.0" in source, (
        f"{runner_name}: alpha criterion is not signed (missing alpha > 0)"
    )