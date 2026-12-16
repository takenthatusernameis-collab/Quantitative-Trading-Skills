#!/usr/bin/env python3
"""Standalone parity check: the common-OOS-window benchmark return must be
identical across all 5 futures hypothesis classes.

Imports each benchmark-aware futures class module, recomputes its realized
out-of-sample window and its equal-weight buy-and-hold benchmark return over
the intersection (common) window of all 5 classes, and asserts all 5 common
benchmark returns are identical within 1e-12. Exit 0 only on pass.

This mirrors the inline common-window check in
run_benchmark_aware_futures_suite.py as a committed, directly executable
verification. Offline, committed fixtures only; no held-out data;
QUANT_ALLOW_HELDOUT stays unset.
"""
import importlib.util
import sys
from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).resolve().parent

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

TOLERANCE = 1e-12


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

    return {
        "oos_window": oos_window,
        "benchmark_returns": benchmark_returns,
        "oos_sharpe": summary.get("oos_sharpe"),
        "total_oos_return": summary.get("total_oos_return"),
        "benchmark_total_return": summary.get("benchmark_total_return"),
        "deflated_sharpe_pvalue": summary["deflated_sharpe"].get("p_value"),
        "alpha_pvalue": summary.get("alpha_pvalue"),
    }


def main():
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — FUTURES UNIVERSE")
    print("=" * 70)
    print()

    results = {}
    for module_name in CLASS_MODULES:
        class_key = module_name[len("test_walk_forward_futures_"):-len("_benchmark_aware")]
        display_name = DISPLAY_NAMES.get(class_key, class_key.replace("_", " ").title())
        print(f"Loading {display_name} ({class_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class_test(module)
            results[class_key] = {"display_name": display_name, **metrics}
            print("OK")
        except Exception as e:
            print(f"FAILED: {e}")
            return 1

    # Intersection of every class's realized OOS window.
    oos_windows = [r["oos_window"] for r in results.values() if r.get("oos_window") is not None and len(r["oos_window"]) > 0]
    if len(oos_windows) != len(results):
        print("FAIL: one or more classes returned an empty OOS window.")
        return 1
    common_window = oos_windows[0]
    for window in oos_windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()
    if len(common_window) == 0:
        print("FAIL: common OOS window is empty.")
        return 1

    # Benchmark return over the common window, per class.
    common_window_benchmark_returns = {}
    for class_key, r in results.items():
        br = r["benchmark_returns"].reindex(common_window).dropna()
        common_window_benchmark_returns[class_key] = (
            float((1 + br).prod() - 1) if len(br) > 0 else None
        )

    common_values = [v for v in common_window_benchmark_returns.values() if v is not None]
    consistent = (
        len(common_values) == len(results)
        and len(common_values) > 0
        and all(abs(v - common_values[0]) < TOLERANCE for v in common_values)
    )

    print()
    print(f"Common OOS window: {common_window[0].date()} to {common_window[-1].date()} ({len(common_window)} bars)")
    print(f"Common-window benchmark return: {common_values[0]:.6f}")
    print(f"Identical across all 5 classes (within {TOLERANCE}): {consistent}")
    print()
    for class_key in sorted(results.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
        r = results[class_key]
        print(
            f"  {r['display_name']:<32} common-window BM return = "
            f"{common_window_benchmark_returns[class_key]:.6f}"
        )
    print()

    if consistent:
        print("PARITY CHECK PASSED")
        return 0
    else:
        print("PARITY CHECK FAILED: common-window benchmark returns diverge across classes.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
