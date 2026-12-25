#!/usr/bin/env python3
"""Standalone parity check: common-OOS-window benchmark return across the 5
crypto benchmark-aware hypothesis classes.

Imports each committed crypto class module, runs its pre-registered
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
import math
import os
import sys
from pathlib import Path

import pandas as pd

TESTS_DIR = Path(__file__).parent

CLASS_MODULES = [
    "test_walk_forward_crypto_cross_sectional_momentum_benchmark_aware",
    "test_walk_forward_crypto_time_series_momentum_benchmark_aware",
    "test_walk_forward_crypto_carry_benchmark_aware",
    "test_walk_forward_crypto_volatility_risk_premium_benchmark_aware",
    "test_walk_forward_crypto_macro_regime_allocation_benchmark_aware",
]

DISPLAY_NAMES = {
    "crypto_cross_sectional_momentum": "Cross-Sectional Momentum",
    "crypto_time_series_momentum": "Time-Series Momentum",
    "crypto_carry": "Carry",
    "crypto_volatility_risk_premium": "Volatility Risk Premium",
    "crypto_macro_regime_allocation": "Macro Regime Allocation",
}

TOLERANCE = 1e-12


def extract_class_name(module_name: str) -> str:
    prefix = "test_walk_forward_crypto_"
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
    alpha = summary.get("alpha")
    alpha_pvalue = summary.get("alpha_pvalue")

    # Mirror run_benchmark_aware_crypto_suite.py exactly: SUPPORT only when
    # every criterion passes, otherwise NOT SUPPORTED.
    criteria = {
        "oos_sharpe_gt_zero": oos_sharpe > 0.0 if oos_sharpe is not None else False,
        "oos_total_return_gt_benchmark": (
            total_oos_return > benchmark_total_return
            if total_oos_return is not None and benchmark_total_return is not None
            else False
        ),
        "deflated_sharpe_pvalue_lt_0.10": (
            deflated_sharpe_pvalue < 0.10
            if deflated_sharpe_pvalue is not None
            else False
        ),
        "benchmark_alpha_pvalue_lt_0.05": (
            alpha is not None
            and alpha_pvalue is not None
            and float(alpha) > 0.0
            and float(alpha_pvalue) < 0.05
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
        "alpha": alpha,
        "verdict": verdict,
        "criteria": criteria,
    }


def evaluate_parity(results, errors, expected_classes):
    """Structured parity report; never raises."""
    issues = []
    if not expected_classes:
        issues.append("no expected classes configured")
        return {"ok": False, "issues": issues, "spread": None, "common_window": None}

    for class_key in expected_classes:
        if class_key in errors:
            issues.append(f"execution failed for {class_key}: {errors[class_key]}")
        if class_key not in results:
            issues.append(f"missing class results for {class_key}")

    if issues:
        return {"ok": False, "issues": issues, "spread": None, "common_window": None}

    oos_windows = [
        results[k]["oos_window"]
        for k in expected_classes
        if results[k].get("oos_window") is not None
    ]
    if len(oos_windows) != len(expected_classes):
        issues.append("not all classes realized an OOS window")
        return {"ok": False, "issues": issues, "spread": None, "common_window": None}

    common_window = oos_windows[0].sort_values()
    for window in oos_windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()

    if len(common_window) == 0:
        issues.append("common OOS window is empty")
        return {"ok": False, "issues": issues, "spread": None, "common_window": None}

    common_values = {}
    for class_key in expected_classes:
        br = results[class_key]["benchmark_returns"].reindex(common_window).dropna()
        if len(br) == 0:
            issues.append(f"no benchmark returns over common window for {class_key}")
            continue
        value = float((1 + br).prod() - 1)
        if not math.isfinite(value):
            issues.append(f"non-finite common-window benchmark return for {class_key}")
        common_values[class_key] = value

    if issues:
        return {
            "ok": False,
            "issues": issues,
            "spread": None,
            "common_window": common_window,
        }

    values = [common_values[k] for k in expected_classes if k in common_values]
    if len(values) != len(expected_classes):
        issues.append("missing common-window benchmark values")
        return {
            "ok": False,
            "issues": issues,
            "spread": None,
            "common_window": common_window,
        }

    spread = max(values) - min(values)
    consistent = all(abs(v - values[0]) < TOLERANCE for v in values)
    if not consistent:
        issues.append(
            f"common-window benchmark return values differ by {spread:.3e} "
            f"(tolerance {TOLERANCE})"
        )

    for class_key in expected_classes:
        if results[class_key]["verdict"] != "NOT SUPPORTED":
            issues.append(f"{class_key} produced a non-NOT-SUPPORTED verdict")

    return {
        "ok": len(issues) == 0,
        "issues": issues,
        "spread": spread,
        "common_window": common_window,
        "common_values": common_values,
    }


def main():
    if os.environ.get("QUANT_ALLOW_HELDOUT"):
        print("FAIL: QUANT_ALLOW_HELDOUT must be unset.")
        return 1

    print("=" * 100)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — CRYPTO UNIVERSE")
    print("=" * 100)

    results = {}
    errors = {}

    for module_name in CLASS_MODULES:
        class_key = extract_class_name(module_name)
        display_name = DISPLAY_NAMES.get(class_key, class_key.replace("_", " ").title())
        print(f"Running {display_name} ({class_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class_test(module)
            results[class_key] = {"display_name": display_name, **metrics}
            print(f"OK (verdict: {metrics['verdict']})")
        except Exception as e:
            print(f"FAILED: {e}")
            errors[class_key] = str(e)

    expected_classes = [extract_class_name(m) for m in CLASS_MODULES]
    report = evaluate_parity(results, errors, expected_classes)

    print()
    cw = report.get("common_window")
    if cw is not None and len(cw) > 0:
        print(
            f"Common OOS window (intersection of all 5 classes): "
            f"{cw[0].date()} to {cw[-1].date()} ({len(cw)} bars)"
        )
        if report.get("common_values") is not None:
            first = next(iter(report["common_values"].values()))
            print(f"Common-window benchmark return: {first:.6f}")
            print(
                f"Max pairwise spread: {report['spread']:.3e} (tolerance {TOLERANCE})"
            )
    print()

    if report["ok"]:
        print("PARITY CHECK PASSED")
        return 0
    else:
        for issue in report["issues"]:
            print(f"FAIL: {issue}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
