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
import math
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
    alpha = summary.get("alpha")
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
            alpha is not None
            and alpha_pvalue is not None
            and float(alpha) > 0.0
            and float(alpha_pvalue) < 0.05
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
        "alpha": alpha,
        "verdict": verdict,
        "criteria": criteria,
        "oos_window": oos_window,
        "benchmark_returns": benchmark_returns,
    }


def evaluate_parity(results, errors, expected_classes):
    """Pure parity contract over already-computed per-class results.

    results: dict class_key -> {"oos_window", "benchmark_returns",
        "benchmark_total_return", "verdict"}
    errors: dict class_key -> Exception raised while executing that class
    expected_classes: list of class_key to check

    Returns {"ok", "spread", "issues", "common_window",
             "common_window_benchmark_returns"}.
    """
    issues = []
    if not expected_classes:
        return {
            "ok": False,
            "spread": None,
            "issues": ["no expected classes configured"],
            "common_window": None,
            "common_window_benchmark_returns": {},
        }

    for class_key in expected_classes:
        if class_key in errors:
            issues.append(f"execution failed for {class_key}: {errors[class_key]}")

    for class_key in expected_classes:
        if class_key not in results:
            issues.append(f"missing class results for {class_key}")

    valid_results = {}
    for class_key in expected_classes:
        if class_key in errors or class_key not in results:
            continue
        r = results[class_key]
        if r.get("verdict") != "NOT SUPPORTED":
            issues.append(
                f"{class_key} is not NOT SUPPORTED (verdict: {r.get('verdict')})"
            )
        else:
            valid_results[class_key] = r

    oos_windows = [
        r["oos_window"]
        for r in valid_results.values()
        if r.get("oos_window") is not None
    ]
    common_window = None
    if not oos_windows or any(len(window) == 0 for window in oos_windows):
        return {
            "ok": False,
            "spread": None,
            "issues": issues + ["common OOS window is empty"],
            "common_window": common_window,
            "common_window_benchmark_returns": {},
        }
    common_window = oos_windows[0]
    for window in oos_windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()
    if len(common_window) == 0:
        return {
            "ok": False,
            "spread": None,
            "issues": issues + ["common OOS window is empty"],
            "common_window": common_window,
            "common_window_benchmark_returns": {},
        }

    common_window_benchmark_returns = {}
    for class_key, r in valid_results.items():
        br = r["benchmark_returns"].reindex(common_window).dropna()
        if len(br) == 0:
            continue
        value = float((1 + br).prod() - 1)
        if not math.isfinite(value):
            issues.append(f"non-finite common-window benchmark return for {class_key}")
            continue
        common_window_benchmark_returns[class_key] = value

    values = list(common_window_benchmark_returns.values())
    spread = (max(values) - min(values)) if values else None
    consistent = (
        len(values) == len(oos_windows)
        and len(values) > 0
        and all(abs(v - values[0]) < TOLERANCE for v in values)
    )
    if not consistent:
        issues.append(
            f"common-window benchmark returns differ by {spread} "
            f"(tolerance {TOLERANCE})"
        )

    return {
        "ok": len(issues) == 0,
        "spread": spread,
        "issues": issues,
        "common_window": common_window,
        "common_window_benchmark_returns": common_window_benchmark_returns,
    }


def main():
    print("=" * 100)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — FUTURES UNIVERSE")
    print("=" * 100)
    print()

    results = {}
    errors = {}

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
        except Exception as e:
            print(f"FAILED: {e}")
            errors[class_key] = e

    expected_classes = [extract_class_name(module_name) for module_name in CLASS_MODULES]
    report = evaluate_parity(results, errors, expected_classes)

    print()
    print("-" * 100)
    common_window = report["common_window"]
    cw_returns = report["common_window_benchmark_returns"]
    if common_window is not None and len(common_window) > 0:
        print(
            f"Common OOS window (intersection of all {len(expected_classes)} classes): "
            f"{common_window[0].date()} to {common_window[-1].date()} "
            f"({len(common_window)} bars)"
        )
        if cw_returns:
            values = list(cw_returns.values())
            identical = len(values) > 0 and all(
                abs(v - values[0]) < TOLERANCE for v in values
            )
            print(
                f"Common-window benchmark return: {values[0]:.6f} "
                f"(identical across all {len(values)} classes: {identical})"
            )
        for class_key in sorted(
            cw_returns.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)
        ):
            print(
                f"  {DISPLAY_NAMES.get(class_key, class_key.replace('_', ' ').title()):<32} "
                f"benchmark_common_window = {cw_returns[class_key]:.6f}"
            )
    print("-" * 100)
    print()

    if report["ok"]:
        print("ALL NOT SUPPORTED — common-window benchmark parity holds.")
        print()
        print("Every hypothesis class ran and produced a NOT SUPPORTED verdict, and")
        print("the common-window benchmark return is identical across all 5 classes")
        print(f"within tolerance {TOLERANCE}.")
        return 0
    else:
        for issue in report["issues"]:
            print(f"FAIL: {issue}")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
