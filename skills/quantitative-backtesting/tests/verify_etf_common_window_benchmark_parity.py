#!/usr/bin/env python3
"""Directly executable parity check for the common-OOS-window benchmark return
across the four implemented ETF benchmark-aware hypothesis classes plus the
not-implemented Carry stub.

Imports each class module, recomputes each implemented class's realized OOS
window and equal-weight buy-and-hold benchmark returns, intersects the four
implemented windows into a single common window, recomputes each class's
benchmark return over that common window, and asserts all four values are
identical within 1e-12. The Carry stub must remain explicitly NOT IMPLEMENTED
with no fabricated metrics; it is excluded from the parity intersection.

Exit 0 only if every implemented class runs, every implemented verdict is
NOT SUPPORTED, the Carry stub is NOT IMPLEMENTED without fabricated metrics,
and the common-window benchmark return is identical across all four classes.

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
    "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware",
    "test_walk_forward_etf_time_series_momentum_benchmark_aware",
    "test_walk_forward_etf_volatility_risk_premium_benchmark_aware",
    "test_walk_forward_etf_macro_regime_allocation_benchmark_aware",
    "test_walk_forward_etf_carry_benchmark_aware",
]

DISPLAY_NAMES = {
    "cross_sectional_momentum": "Cross-Sectional Momentum",
    "time_series_momentum": "Time-Series Momentum",
    "volatility_risk_premium": "Volatility Risk Premium",
    "macro_regime_allocation": "Macro Regime Allocation",
    "carry": "Carry",
}

NOT_IMPLEMENTED_CLASSES = {"carry"}
TOLERANCE = 1e-12


def extract_class_name(module_name: str) -> str:
    prefix = "test_walk_forward_etf_"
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

    if summary.get("not_implemented"):
        return {
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "deflated_sharpe_pvalue": None,
            "alpha_pvalue": None,
            "verdict": "NOT IMPLEMENTED",
            "criteria": {},
            "oos_window": None,
            "benchmark_returns": None,
            "not_implemented": True,
        }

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
        "not_implemented": False,
    }


def _has_fabricated_metrics(result):
    if not result.get("not_implemented"):
        return False
    return any(
        result.get(key) is not None
        for key in (
            "oos_sharpe",
            "total_oos_return",
            "benchmark_total_return",
            "deflated_sharpe_pvalue",
            "alpha_pvalue",
        )
    )


def evaluate_parity(results, errors, expected_classes, not_implemented_classes=frozenset()):
    issues = []
    if not expected_classes:
        return {
            "ok": False,
            "spread": None,
            "issues": ["no expected classes configured"],
            "common_window": None,
            "common_window_benchmark_returns": {},
            "implemented_classes": [],
            "not_implemented_classes": [],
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
        if _has_fabricated_metrics(r):
            issues.append(f"{class_key} is marked NOT IMPLEMENTED but carries fabricated metrics")
            continue
        if r.get("verdict") == "NOT IMPLEMENTED":
            if class_key in not_implemented_classes:
                continue
            issues.append(f"{class_key} is NOT IMPLEMENTED but is not an allowed not-implemented class")
            continue
        if r.get("verdict") != "NOT SUPPORTED":
            issues.append(f"{class_key} is not NOT SUPPORTED (verdict: {r.get('verdict')})")
            continue
        valid_results[class_key] = r

    implemented_classes = sorted(valid_results)
    if not implemented_classes:
        issues.append("no implemented (NOT SUPPORTED) classes available for parity")
        return {
            "ok": False,
            "spread": None,
            "issues": issues,
            "common_window": None,
            "common_window_benchmark_returns": {},
            "implemented_classes": implemented_classes,
            "not_implemented_classes": sorted(not_implemented_classes & set(expected_classes)),
        }

    oos_windows = [
        r["oos_window"]
        for r in valid_results.values()
        if r.get("oos_window") is not None
    ]
    if len(oos_windows) != len(implemented_classes) or any(
        len(window) == 0 for window in oos_windows
    ):
        return {
            "ok": False,
            "spread": None,
            "issues": issues + ["common OOS window is empty"],
            "common_window": None,
            "common_window_benchmark_returns": {},
            "implemented_classes": implemented_classes,
            "not_implemented_classes": sorted(not_implemented_classes & set(expected_classes)),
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
            "common_window": None,
            "common_window_benchmark_returns": {},
            "implemented_classes": implemented_classes,
            "not_implemented_classes": sorted(not_implemented_classes & set(expected_classes)),
        }

    common_window_benchmark_returns = {}
    for class_key, r in valid_results.items():
        br = r["benchmark_returns"].reindex(common_window).dropna()
        if len(br) == 0:
            issues.append(f"empty common-window benchmark returns for {class_key}")
            continue
        value = float((1 + br).prod() - 1)
        if not math.isfinite(value):
            issues.append(f"non-finite common-window benchmark return for {class_key}")
            continue
        common_window_benchmark_returns[class_key] = value

    values = list(common_window_benchmark_returns.values())
    spread = (max(values) - min(values)) if values else None
    consistent = (
        len(values) == len(implemented_classes)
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
        "implemented_classes": implemented_classes,
        "not_implemented_classes": sorted(not_implemented_classes & set(expected_classes)),
    }


def main():
    print("=" * 100)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — ETF UNIVERSE")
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
    report = evaluate_parity(
        results,
        errors,
        expected_classes,
        not_implemented_classes=NOT_IMPLEMENTED_CLASSES,
    )

    print()
    print("-" * 100)
    common_window = report["common_window"]
    cw_returns = report["common_window_benchmark_returns"]
    implemented = report["implemented_classes"]
    not_implemented = report["not_implemented_classes"]
    if common_window is not None and len(common_window) > 0:
        print(
            f"Common OOS window (intersection of {len(implemented)} implemented classes): "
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
                f"(identical across all {len(values)} implemented classes: {identical})"
            )
        for class_key in sorted(cw_returns.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
            print(
                f"  {DISPLAY_NAMES.get(class_key, class_key.replace('_', ' ').title()):<32} "
                f"benchmark_common_window = {cw_returns[class_key]:.6f}"
            )
    if not_implemented:
        print(
            f"Not implemented (excluded from parity): "
            + ", ".join(DISPLAY_NAMES.get(k, k) for k in not_implemented)
        )
    print("-" * 100)
    print()

    if report["ok"]:
        print(
            f"ALL IMPLEMENTED CLASSES NOT SUPPORTED ({len(implemented)}/"
            f"{len(expected_classes)}) — common-window benchmark parity holds."
        )
        print()
        print(
            f"Every implemented hypothesis class ({len(implemented)}) ran and produced a "
            "NOT SUPPORTED verdict, the not-implemented class(es) carry no fabricated "
            f"metrics, and the common-window benchmark return is identical across all "
            f"{len(implemented)} implemented classes within tolerance {TOLERANCE}."
        )
        return 0
    else:
        for issue in report["issues"]:
            print(f"FAIL: {issue}")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())