#!/usr/bin/env python3
"""Standalone parity check: common-OOS-window benchmark return across the 5
futures benchmark-aware hypothesis classes.

Imports each committed futures class module, runs its pre-registered
walk-forward test (offline, committed fixtures only), computes the
intersection of all 5 realized OOS windows, recomputes each class's
equal-weight buy-and-hold benchmark return over that common window, and
asserts all 5 values are identical within 1e-12.

Exit 0 only if all 5 classes run, all verdicts are NOT SUPPORTED, and the
common-window benchmark return is identical across all 5 classes.

Constraints: QUANT_ALLOW_HELDOUT unset; offline/committed fixtures only; no
V65; do not weaken multiplicity/cost criteria; verdicts remain NOT SUPPORTED.
"""
import importlib.util
import os
import sys
from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).parent

CLASS_MODULES = [
    "test_walk_forward_futures_cross_sectional_momentum_benchmark_aware",
    "test_walk_forward_futures_time_series_momentum_benchmark_aware",
    "test_walk_forward_futures_carry_benchmark_aware",
    "test_walk_forward_futures_volatility_risk_premium_benchmark_aware",
    "test_walk_forward_futures_macro_regime_allocation_benchmark_aware",
]

DISPLAY_NAMES = {
    "futures_cross_sectional_momentum": "Cross-Sectional Momentum",
    "futures_time_series_momentum": "Time-Series Momentum",
    "futures_carry": "Carry",
    "futures_volatility_risk_premium": "Volatility Risk Premium",
    "futures_macro_regime_allocation": "Macro Regime Allocation",
}


def extract_class_name(module_name: str) -> str:
    prefix = "test_walk_forward_futures_"
    suffix = "_benchmark_aware"
    if module_name.startswith(prefix) and module_name.endswith(suffix):
        return module_name[len(prefix):-len(suffix)]
    return module_name


def load_module(module_name: str):
    module_path = TESTS_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def run_class_test(module):
    run_result = module._run()
    if len(run_result) == 3:
        result, _, _ = run_result
    else:
        result, _ = run_result
    summary = result["summary"]

    oos_returns = result.get("oos_returns")
    oos_window = oos_returns.index if oos_returns is not None else None

    benchmark = module._build_benchmark()
    benchmark_returns = benchmark["close"].pct_change()

    dsr = summary["deflated_sharpe"]
    oos_sharpe = summary.get("oos_sharpe")
    total_oos_return = summary.get("total_oos_return")
    benchmark_total_return = summary.get("benchmark_total_return")
    deflated_sharpe_pvalue = dsr.get("p_value")
    alpha_pvalue = summary.get("alpha_pvalue")

    # Mirror run_benchmark_aware_futures_suite.py exactly: SUPPORT only when
    # every criterion passes, otherwise NOT SUPPORTED.
    criteria = {
        "oos_sharpe_gt_zero": oos_sharpe > 0.0 if oos_sharpe is not None else False,
        "oos_total_return_gt_benchmark": (
            total_oos_return > benchmark_total_return
            if total_oos_return is not None and benchmark_total_return is not None
            else False
        ),
        "deflated_sharpe_pvalue_lt_0.10": (
            deflated_sharpe_pvalue < 0.10 if deflated_sharpe_pvalue is not None else False
        ),
        "benchmark_alpha_pvalue_lt_0.05": (
            alpha_pvalue < 0.05 if alpha_pvalue is not None else False
        ),
    }
    verdict = "SUPPORTED" if all(criteria.values()) else "NOT SUPPORTED"

    return {
        "oos_window": oos_window,
        "benchmark_returns": benchmark_returns,
        "oos_sharpe": oos_sharpe,
        "total_oos_return": total_oos_return,
        "benchmark_total_return": benchmark_total_return,
        "deflated_sharpe_pvalue": deflated_sharpe_pvalue,
        "alpha_pvalue": alpha_pvalue,
        "verdict": verdict,
        "criteria": criteria,
    }


def main():
    os.environ.setdefault("QUANT_ALLOW_HELDOUT", "")
    if os.environ.get("QUANT_ALLOW_HELDOUT"):
        print("FAIL: QUANT_ALLOW_HELDOUT must be unset.")
        return 1

    print("=" * 100)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — FUTURES UNIVERSE")
    print("=" * 100)

    results = {}
    all_not_supported = True
    all_ran = True

    for module_name in CLASS_MODULES:
        class_key = extract_class_name(module_name)
        display_name = DISPLAY_NAMES.get(class_key, class_key.replace("_", " ").title())
        print(f"Running {display_name} ({class_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class_test(module)
            results[class_key] = {"display_name": display_name, **metrics}
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] != "NOT SUPPORTED":
                all_not_supported = False
        except Exception as e:
            print(f"FAILED: {e}")
            results[class_key] = {"display_name": display_name, "error": str(e), "verdict": "ERROR"}
            all_ran = False
            all_not_supported = False

    if not all_ran:
        print("\nFAIL: One or more class tests did not run.")
        return 1

    oos_windows = [
        r["oos_window"]
        for r in results.values()
        if r.get("oos_window") is not None and len(r["oos_window"]) > 0
    ]
    if len(oos_windows) != len(results):
        print("\nFAIL: Not all classes realized an OOS window.")
        return 1

    common_window = oos_windows[0]
    for window in oos_windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()

    common_window_benchmark_returns = {}
    for class_key, r in results.items():
        br = r["benchmark_returns"].reindex(common_window).dropna()
        common_window_benchmark_returns[class_key] = (
            float((1 + br).prod() - 1) if (len(common_window) > 0 and len(br) > 0) else None
        )

    common_values = list(common_window_benchmark_returns.values())
    consistent = (
        len(common_values) == 5
        and all(v is not None for v in common_values)
        and all(abs(v - common_values[0]) < 1e-12 for v in common_values)
    )

    print()
    if len(common_window) > 0:
        print(
            f"Common OOS window (intersection of all 5 classes): "
            f"{common_window[0].date()} to {common_window[-1].date()} "
            f"({len(common_window)} bars)"
        )
        print(f"Common-window benchmark return: {common_values[0]:.6f}")
        print(f"Identical across all 5 classes: {consistent}")
    print()

    if all_ran and all_not_supported and consistent:
        print("PARITY CHECK PASSED")
        return 0
    else:
        if not all_not_supported:
            print("FAIL: One or more classes produced a non-NOT-SUPPORTED verdict.")
        if not consistent:
            print("FAIL: Common-window benchmark return is not identical across all 5 classes.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
