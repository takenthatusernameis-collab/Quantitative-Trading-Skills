#!/usr/bin/env python3
"""Directly executable parity check for the common-OOS-window benchmark return
across the 5 committed futures benchmark-aware hypothesis classes.

Imports each class module, recomputes each class's realized OOS window and
equal-weight buy-and-hold benchmark returns, intersects all 5 windows into a
single common window, recomputes each class's benchmark return over that
common window, and asserts all 5 values are identical within 1e-12.

Exit 0 only if every class runs, every class verdict is NOT SUPPORTED
(mirroring the consolidated runner's gate), and the common-window benchmark
return is identical across all 5 classes.

Constraints: QUANT_ALLOW_HELDOUT unset; offline/committed fixtures only; no
V65; verdicts remain NOT SUPPORTED; no commits unless asked.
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
    dsr = summary["deflated_sharpe"]

    oos_sharpe = summary.get("oos_sharpe")
    total_oos_return = summary.get("total_oos_return")
    benchmark_total_return = summary.get("benchmark_total_return")
    deflated_sharpe_pvalue = dsr.get("p_value")
    alpha_pvalue = summary.get("alpha_pvalue")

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
    all_pass = all(criteria.values())
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    oos_returns = result.get("oos_returns")
    oos_window = oos_returns.index if oos_returns is not None else None

    benchmark = module._build_benchmark()
    benchmark_returns = benchmark["close"].pct_change()

    return {
        "display_name": None,
        "oos_sharpe": oos_sharpe,
        "total_oos_return": total_oos_return,
        "benchmark_total_return": benchmark_total_return,
        "deflated_sharpe_pvalue": deflated_sharpe_pvalue,
        "alpha_pvalue": alpha_pvalue,
        "verdict": verdict,
        "criteria": criteria,
        "oos_window": oos_window,
        "benchmark_returns": benchmark_returns,
    }


def main():
    print("=" * 100)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — FUTURES UNIVERSE")
    print("=" * 100)
    print()

    results = {}
    all_passed = True
    all_not_supported = True

    for module_name in CLASS_MODULES:
        class_key = extract_class_name(module_name)
        display_name = DISPLAY_NAMES.get(class_key, class_key.replace("_", " ").title())
        print(f"Loading {display_name} ({class_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class_test(module)
            metrics["display_name"] = display_name
            results[class_key] = metrics
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] != "NOT SUPPORTED":
                all_not_supported = False
        except Exception as e:
            print(f"FAILED: {e}")
            results[class_key] = {
                "display_name": display_name,
                "error": str(e),
                "verdict": "ERROR",
            }
            all_passed = False
            all_not_supported = False

    # Common out-of-sample window: the intersection of every class's realized
    # OOS window.
    oos_windows = [
        r["oos_window"]
        for r in results.values()
        if "error" not in r and r.get("oos_window") is not None and len(r["oos_window"]) > 0
    ]
    if not oos_windows:
        print("FAIL: No realized OOS windows captured from any class.")
        return 1
    common_window = oos_windows[0]
    for window in oos_windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()

    # Common-window benchmark return per class, measured against that class's
    # own benchmark over the shared intersection window.
    common_window_benchmark_returns = {}
    for class_key, r in results.items():
        if "error" in r:
            continue
        br = r["benchmark_returns"].reindex(common_window).dropna()
        common_window_benchmark_returns[class_key] = (
            float((1 + br).prod() - 1) if (len(common_window) > 0 and len(br) > 0) else None
        )

    common_values = [v for v in common_window_benchmark_returns.values() if v is not None]
    common_window_consistent = (
        len(common_values) == len(oos_windows)
        and len(common_values) > 0
        and all(abs(v - common_values[0]) < TOLERANCE for v in common_values)
    )

    print()
    print("-" * 100)
    if len(common_window) > 0:
        print(
            f"Common OOS window (intersection of all {len(oos_windows)} classes): "
            f"{common_window[0].date()} to {common_window[-1].date()} "
            f"({len(common_window)} bars)"
        )
        print(
            f"Common-window benchmark return: {common_values[0]:.6f} "
            f"(identical across all {len(common_values)} classes: {common_window_consistent})"
        )
        for class_key in sorted(results.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
            r = results[class_key]
            if "error" in r:
                continue
            print(
                f"  {r['display_name']:<32} benchmark_common_window = "
                f"{common_window_benchmark_returns[class_key]:.6f}"
            )
    print("-" * 100)
    print()

    if all_passed and all_not_supported and common_window_consistent:
        print("ALL NOT SUPPORTED — common-window benchmark parity holds.")
        print()
        print("Every hypothesis class ran and produced a NOT SUPPORTED verdict, and")
        print("the common-window benchmark return is identical across all 5 classes")
        print(f"within tolerance {TOLERANCE}.")
        return 0
    else:
        if not all_passed:
            print("FAIL: One or more class tests failed to execute.")
        if not all_not_supported:
            print("FAIL: One or more classes produced a SUPPORTED verdict.")
        if not common_window_consistent:
            print("FAIL: Common-window benchmark return is not identical across all 5 classes.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
