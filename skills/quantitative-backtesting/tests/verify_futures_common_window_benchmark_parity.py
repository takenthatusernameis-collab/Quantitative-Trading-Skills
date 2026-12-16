#!/usr/bin/env python3
"""Standalone parity check for the common-OOS-window benchmark return across
the 5 committed futures benchmark-aware hypothesis classes.

Imports each class module directly, runs its pre-registered walk-forward
falsification (offline, committed fixtures only), recomputes each class's
equal-weight buy-and-hold benchmark return over the intersection (common
window) of all 5 realized OOS windows, and asserts the 5 recomputed values
are identical within 1e-12.

Exit 0 only if every class runs, every class returns NOT SUPPORTED, and the
common-window benchmark return is identical across all 5 classes. Mirrors the
runner's ALL NOT SUPPORTED gate in run_benchmark_aware_futures_suite.py.

Constraints honored: QUANT_ALLOW_HELDOUT unset (held-out 2024 excluded in the
fixtures themselves), offline/committed fixtures only, no V65, no weakening
of multiplicity/cost criteria (3 bps round-trip, DSR p>=0.10, alpha p>=0.05
thresholds untouched).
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

DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
COMMON_WINDOW_TOLERANCE = 1e-12


def load_module(module_name: str):
    module_path = TESTS_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def run_class(module):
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

    oos_returns = result.get("oos_returns")
    oos_window = oos_returns.index if oos_returns is not None else None

    benchmark = module._build_benchmark()
    benchmark_returns = benchmark["close"].pct_change()

    criteria = {
        "oos_sharpe_gt_zero": oos_sharpe > 0.0 if oos_sharpe is not None else False,
        "oos_total_return_gt_benchmark": (
            total_oos_return > benchmark_total_return
            if total_oos_return is not None and benchmark_total_return is not None
            else False
        ),
        "deflated_sharpe_pvalue_lt_0.10": (
            deflated_sharpe_pvalue < DSR_PVALUE_THRESHOLD
            if deflated_sharpe_pvalue is not None
            else False
        ),
        "benchmark_alpha_pvalue_lt_0.05": (
            alpha_pvalue < ALPHA_PVALUE_THRESHOLD if alpha_pvalue is not None else False
        ),
    }
    all_pass = all(criteria.values())
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    return {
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
    print("=" * 110)
    print("COMMON-OOS-WINDOW BENCHMARK PARITY CHECK — FUTURES UNIVERSE (5 CLASSES)")
    print("=" * 110)
    print()

    results = {}
    all_passed = True
    all_not_supported = True

    for module_name in CLASS_MODULES:
        print(f"Running {module_name} ...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class(module)
            results[module_name] = metrics
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] != "NOT SUPPORTED":
                all_not_supported = False
        except Exception as exc:
            print(f"FAILED: {exc}")
            results[module_name] = {"error": str(exc), "verdict": "ERROR"}
            all_passed = False
            all_not_supported = False

    oos_windows = [
        r["oos_window"]
        for r in results.values()
        if "error" not in r and r.get("oos_window") is not None and len(r["oos_window"]) > 0
    ]
    if oos_windows:
        common_window = oos_windows[0]
        for window in oos_windows[1:]:
            common_window = common_window.intersection(window)
        common_window = common_window.sort_values()
    else:
        common_window = pd.Index([])

    common_window_benchmark_returns = {}
    for module_name, r in results.items():
        if "error" in r:
            continue
        br = r["benchmark_returns"].reindex(common_window).dropna()
        common_window_benchmark_returns[module_name] = (
            float((1 + br).prod() - 1)
            if (len(common_window) > 0 and len(br) > 0)
            else None
        )

    common_values = [v for v in common_window_benchmark_returns.values() if v is not None]
    common_window_consistent = (
        len(common_values) == len(oos_windows)
        and len(common_values) > 0
        and all(abs(v - common_values[0]) < COMMON_WINDOW_TOLERANCE for v in common_values)
    )

    print()
    print("-" * 110)
    print(f"{'Class':<60} {'Verdict':>14} {'BM Common':>14}")
    print("-" * 110)
    for module_name in CLASS_MODULES:
        r = results[module_name]
        if "error" in r:
            print(f"{module_name:<60} {'ERROR':>14} {'ERROR':>14}")
        else:
            print(
                f"{module_name:<60} "
                f"{r['verdict']:>14} "
                f"{common_window_benchmark_returns.get(module_name):>14.6f}"
            )
    print("-" * 110)
    print()

    if len(common_window) > 0:
        print(
            f"Common OOS window (intersection of all 5 classes): "
            f"{common_window[0].date()} to {common_window[-1].date()} "
            f"({len(common_window)} bars)"
        )
        print(
            f"Common-window benchmark return: {common_values[0]:.6f} "
            f"(identical across all 5 classes: {common_window_consistent}, "
            f"tolerance {COMMON_WINDOW_TOLERANCE})"
        )
        max_spread = (
            max(common_values) - min(common_values) if len(common_values) > 1 else 0.0
        )
        print(f"Max inter-class spread: {max_spread:.2e}")
    print()

    failures = []
    if not all_passed:
        failures.append("one or more class tests failed to execute")
    if not all_not_supported:
        failures.append("one or more classes produced a SUPPORTED verdict")
    if not common_window_consistent:
        failures.append("common-window benchmark return is not identical across all 5 classes")

    if failures:
        print("PARITY CHECK FAILED:")
        for failure in failures:
            print(f"  - {failure}")
        print()
        return 1

    print("PARITY CHECK PASSED")
    print()
    print("All 5 futures classes ran and produced a NOT SUPPORTED verdict, and the")
    print("common-window benchmark return is identical across all 5 classes, so the")
    print("per-class benchmark comparisons are measured on a shared OOS window.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
