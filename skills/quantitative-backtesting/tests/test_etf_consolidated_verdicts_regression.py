#!/usr/bin/env python3
"""
Regression guard: pinned consolidated benchmark-aware OOS verdicts for the
pre-registered ETF universe (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC).

Re-runs each hypothesis class through scripts/run_benchmark_aware_etf_suite.py
and asserts:
  * the consolidated runner exits 0 (every implemented class executes without error)
  * Carry is NOT IMPLEMENTED (pre-registered Appendix C; not yet implemented offline)
  * the 4 implemented classes are each NOT SUPPORTED
  * every implemented class evaluates all 4 pre-registered criteria (none silently skipped)

This guards reproducibility of the ETF direction's verdict table so a silent
fixture swap, a walk_forward.py change, or a criterion change cannot flip a
verdict undetected. It does NOT pin fragile floating-point values.

No claim is made about any market or strategy performance; all verdicts are
honest NOT SUPPORTED / NOT IMPLEMENTED.

Run with: python3 skills/quantitative-backtesting/tests/test_etf_consolidated_verdicts_regression.py
"""

import importlib.util
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent.parent.parent / "scripts"
TESTS_DIR = Path(__file__).resolve().parent


def _load_by_path(module_name: str, path: Path):
    assert path.exists(), f"module missing: {path}"
    spec = importlib.util.spec_from_file_location(module_name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


# Load the scripts runner explicitly by path (a same-named module also lives
# under tests/; importing by path avoids ambiguity).
runner = _load_by_path("run_benchmark_aware_etf_suite", SCRIPTS_DIR / "run_benchmark_aware_etf_suite.py")

# Format: (display_name, test_module_name, strategy_key, param_grid_key)
HYPOTHESIS_CLASSES = [
    ("Cross-Sectional Momentum", "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware", "cross_sectional_momentum", "PARAM_GRID_A"),
    ("Time-Series Momentum", "test_walk_forward_etf_time_series_momentum_benchmark_aware", "time_series_momentum", "PARAM_GRID_B"),
    ("Carry", "test_walk_forward_etf_carry_benchmark_aware", "carry", "PARAM_GRID_C"),
    ("Volatility Risk Premium", "test_walk_forward_etf_volatility_risk_premium_benchmark_aware", "volatility_targeting", "PARAM_GRID_D"),
    ("Macro Regime Allocation", "test_walk_forward_etf_macro_regime_allocation_benchmark_aware", "sma_crossover", "PARAM_GRID_E"),
]

CRITERIA_KEYS = (
    "oos_sharpe_gt_zero",
    "oos_total_return_gt_benchmark",
    "deflated_sharpe_pvalue_lt_0.10",
    "benchmark_alpha_pvalue_lt_0.05",
)


def _load(module_name: str):
    module_path = TESTS_DIR / f"{module_name}.py"
    assert module_path.exists(), f"ETF hypothesis test module missing: {module_path}"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _implemented_classes():
    return [c for c in HYPOTHESIS_CLASSES if c[2] != "carry"]


def test_consolidated_runner_exits_zero():
    """The consolidated ETF suite must exit 0 (all classes run, no ERROR)."""
    rc = runner.main()
    assert rc == 0, f"consolidated ETF suite returned exit code {rc}, expected 0"


def test_carry_not_implemented():
    """Carry must be classified NOT IMPLEMENTED, never a fabricated NOT SUPPORTED."""
    module = _load("test_walk_forward_etf_carry_benchmark_aware")
    metrics = runner.run_hypothesis_test(module, "PARAM_GRID_C")
    assert metrics["verdict"] == "NOT IMPLEMENTED", f"Carry: expected NOT IMPLEMENTED, got {metrics['verdict']}"
    assert metrics.get("not_implemented") is True


def test_implemented_classes_all_not_supported():
    """Every implemented hypothesis class must yield an honest NOT SUPPORTED."""
    for display_name, module_name, strategy_key, grid_key in _implemented_classes():
        module = _load(module_name)
        metrics = runner.run_hypothesis_test(module, grid_key)
        assert metrics["verdict"] == "NOT SUPPORTED", (
            f"{display_name}: expected NOT SUPPORTED, got {metrics['verdict']}"
        )
        assert metrics.get("not_implemented") is False, f"{display_name}: not_implemented flag must be False"


def test_implemented_classes_evaluate_all_criteria():
    """Every implemented class must evaluate all 4 pre-registered criteria."""
    for display_name, module_name, strategy_key, grid_key in _implemented_classes():
        module = _load(module_name)
        metrics = runner.run_hypothesis_test(module, grid_key)
        criteria = metrics.get("criteria", {})
        assert set(criteria.keys()) == set(CRITERIA_KEYS), (
            f"{display_name}: criteria keys {sorted(criteria.keys())} != {sorted(CRITERIA_KEYS)}"
        )
        for key in CRITERIA_KEYS:
            assert key in criteria, f"{display_name}: criterion {key} missing (silently skipped)"


TEST_REGISTRY = [
    ("test_consolidated_runner_exits_zero", test_consolidated_runner_exits_zero),
    ("test_carry_not_implemented", test_carry_not_implemented),
    ("test_implemented_classes_all_not_supported", test_implemented_classes_all_not_supported),
    ("test_implemented_classes_evaluate_all_criteria", test_implemented_classes_evaluate_all_criteria),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            import traceback
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
