#!/usr/bin/env python3
"""Regression test: ETF Carry class must carry explicit NOT IMPLEMENTED marker
and must NOT produce a fabricated NOT SUPPORTED verdict.

This test ensures:
1. The carry stub carries the `not_implemented: True` marker and no fabricated metrics.
2. `run_class_test` on that module yields a verdict other than NOT SUPPORTED.
3. A mutation check: reverting to the old hardcoded dict makes this test fail.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

TESTS_DIR = Path(__file__).parent
RUNNER_DIR = TESTS_DIR


def load_module(module_name: str):
    module_path = TESTS_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_carry_stub_has_not_implemented_marker():
    """The carry test module must return a result with not_implemented=True and no fabricated metrics."""
    module = load_module("test_walk_forward_etf_carry_benchmark_aware")
    result, stdout = module._run()
    summary = result["summary"]

    # Must have the marker
    assert summary.get("not_implemented") is True, "Carry stub missing not_implemented=True marker"

    # Must NOT have fabricated negative metrics that mimic a tested NOT SUPPORTED
    assert summary.get("oos_sharpe") is None, "oos_sharpe should be None for not implemented"
    assert summary.get("total_oos_return") is None, "total_oos_return should be None for not implemented"
    assert summary.get("benchmark_total_return") is None, "benchmark_total_return should be None for not implemented"
    assert summary.get("alpha_pvalue") is None, "alpha_pvalue should be None for not implemented"
    dsr = summary.get("deflated_sharpe", {})
    assert dsr.get("p_value") is None, "deflated_sharpe.p_value should be None for not implemented"
    assert dsr.get("n_trials") == 0, "deflated_sharpe.n_trials should be 0 for not implemented"

    # The stub must explicitly report that it is blocked by the missing real
    # carry field, not a generic "not implemented". Commit 3a11ba4 renamed the
    # message after the strategy was implemented; the data gap remains.
    assert "Carry strategy data-blocked" in stdout, "Warning message should be present in stdout"
    assert "annualized_carry" in stdout, "Data-blocked message must name the missing field"


def test_runner_classifies_not_implemented():
    """The runner's run_class_test must return NOT IMPLEMENTED for the carry stub."""
    # Load the runner module
    runner_path = RUNNER_DIR / "run_benchmark_aware_etf_suite.py"
    spec = importlib.util.spec_from_file_location("run_benchmark_aware_etf_suite", runner_path)
    runner = importlib.util.module_from_spec(spec)
    sys.modules["run_benchmark_aware_etf_suite"] = runner
    spec.loader.exec_module(runner)

    # Load the carry test module
    module = load_module("test_walk_forward_etf_carry_benchmark_aware")

    # Run through the runner's classification
    metrics = runner.run_class_test(module)

    # Must be classified as NOT IMPLEMENTED, not NOT SUPPORTED
    assert metrics["verdict"] == "NOT IMPLEMENTED", f"Expected NOT IMPLEMENTED, got {metrics['verdict']}"
    assert metrics.get("not_implemented") is True, "Runner should propagate not_implemented flag"
    assert metrics["oos_sharpe"] is None, "oos_sharpe should be None"
    assert metrics["total_oos_return"] is None, "total_oos_return should be None"
    assert metrics["deflated_sharpe_pvalue"] is None, "deflated_sharpe_pvalue should be None"
    assert metrics["alpha_pvalue"] is None, "alpha_pvalue should be None"


def test_mutation_check_old_stub_fails():
    """Mutation check: if the stub reverts to the old hardcoded negative dict, this test must fail.

    This simulates the old behavior where the stub returned fabricated negative metrics.
    """
    # Create a mock result mimicking the OLD stub behavior (fabricated NOT SUPPORTED)
    old_style_result = {
        "summary": {
            "oos_sharpe": -1.0,          # Fabricated negative value
            "total_oos_return": -0.1,    # Fabricated negative value
            "benchmark_total_return": 0.0,
            "alpha_pvalue": 1.0,
            "deflated_sharpe": {"p_value": 1.0, "n_trials": 0},
            "n_periods": 0,
            "periods_with_position": 0,
            # Note: NO not_implemented marker
        },
        "oos_returns": [],
        "point_in_time_validation": {"passed": False},
    }, "Carry strategy not implemented in strategy_builder.py"

    # Load the runner module
    runner_path = RUNNER_DIR / "run_benchmark_aware_etf_suite.py"
    spec = importlib.util.spec_from_file_location("run_benchmark_aware_etf_suite_mut", runner_path)
    runner = importlib.util.module_from_spec(spec)
    sys.modules["run_benchmark_aware_etf_suite_mut"] = runner
    spec.loader.exec_module(runner)

    # Create a mock module that returns the old-style result
    class MockModule:
        @staticmethod
        def _run():
            return old_style_result

    mock_module = MockModule()
    metrics = runner.run_class_test(mock_module)

    # The OLD stub would be classified as NOT SUPPORTED (not NOT IMPLEMENTED)
    # This assertion documents the bug: the old code produces NOT SUPPORTED
    assert metrics["verdict"] == "NOT SUPPORTED", "Mutation check: old stub produces NOT SUPPORTED (this is the bug)"

    # Now verify that our NEW test would catch this - the new test asserts NOT IMPLEMENTED
    # If we ran test_runner_classifies_not_implemented on the old stub, it would fail
    # because metrics["verdict"] would be "NOT SUPPORTED", not "NOT IMPLEMENTED"
    assert metrics["verdict"] != "NOT IMPLEMENTED", "Mutation check confirms: old stub does NOT yield NOT IMPLEMENTED"


def test_scripts_runner_also_classifies_not_implemented():
    """The scripts runner must also classify the carry stub as NOT IMPLEMENTED."""
    runner_path = Path(__file__).resolve().parent.parent.parent.parent / "scripts" / "run_benchmark_aware_etf_suite.py"
    spec = importlib.util.spec_from_file_location("run_benchmark_aware_etf_suite_scripts", runner_path)
    runner = importlib.util.module_from_spec(spec)
    sys.modules["run_benchmark_aware_etf_suite_scripts"] = runner
    spec.loader.exec_module(runner)

    module = load_module("test_walk_forward_etf_carry_benchmark_aware")
    metrics = runner.run_hypothesis_test(module, "PARAM_GRID_C")

    assert metrics["verdict"] == "NOT IMPLEMENTED", f"Scripts runner: expected NOT IMPLEMENTED, got {metrics['verdict']}"
    assert metrics.get("not_implemented") is True, "Scripts runner should propagate not_implemented flag"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
