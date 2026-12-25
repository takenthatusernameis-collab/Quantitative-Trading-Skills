#!/usr/bin/env python3
"""Consolidated out-of-sample benchmark-aware falsification runner for the
committed futures universe (ES / NQ / RTY / ZB / ZN / ZF / CL / NG / GC / SI /
HG / ZC / ZW / ZS / 6E / 6J / 6B).

Imports and executes each pre-registered futures hypothesis-class walk-forward
benchmark-aware test (offline, committed fixtures only), captures each class's
pinned oos_sharpe, total_oos_return, benchmark_total_return,
deflated_sharpe_pvalue, alpha_pvalue, and prints one comparison table with a
final ALL NOT SUPPORTED line (exit 0 only if every class runs and every class
is NOT SUPPORTED).

This runner executes the pre-registered grids locked in
NEXT_DIRECTION_PREREGISTRATION_V3.md Appendices A-E against the committed
futures fixtures with 3 bps round-trip costs (2 bps commission + 1 bps slippage)
applied per contract notional, book panel pricing, deflation applied, and
point-in-time validation enabled. It does not tune parameters and does not
touch the held-out period (final 12 months, 2024-01-01 to 2024-12-31).
"""
import importlib.util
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
    dsr = summary["deflated_sharpe"]

    oos_sharpe = summary.get("oos_sharpe")
    total_oos_return = summary.get("total_oos_return")
    benchmark_total_return = summary.get("benchmark_total_return")
    deflated_sharpe_pvalue = dsr.get("p_value")
    alpha = summary.get("alpha")
    alpha_pvalue = summary.get("alpha_pvalue")

    # Realized out-of-sample window for this class (the index of the pooled
    # OOS returns, after warmup/NaN drops). Classes with different lookbacks
    # or warmup conventions realize different windows, which is why their
    # paired benchmark_total_return figures are not cross-class comparable.
    oos_returns = result.get("oos_returns")
    oos_window = oos_returns.index if oos_returns is not None else None

    # Each class's own equal-weight buy-and-hold benchmark (identical across
    # the 5 futures classes, but read from the class module so the common
    # window is measured against exactly what each class used).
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

    return {
        "oos_sharpe": oos_sharpe,
        "total_oos_return": total_oos_return,
        "benchmark_total_return": benchmark_total_return,
        "deflated_sharpe_pvalue": deflated_sharpe_pvalue,
        "alpha_pvalue": alpha_pvalue,
        "verdict": verdict,
        "criteria": criteria,
        "n_trials": dsr.get("n_trials"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
        "oos_window": oos_window,
        "benchmark_returns": benchmark_returns,
    }


def main():
    print("=" * 120)
    print("CONSOLIDATED BENCHMARK-AWARE WALK-FORWARD OOS VERDICTS — FUTURES UNIVERSE")
    print("=" * 120)
    print()
    print("Universe: ES / NQ / RTY / ZB / ZN / ZF / CL / NG / GC / SI / HG / ZC / ZW / ZS / 6E / 6J / 6B (equal-weight buy-and-hold benchmark)")
    print("Fixtures: committed synthetic futures universe (2015-01-02 to 2024-12-31), held-out 2024 excluded")
    print("Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per contract notional")
    print("Pricing: panel_pricing='book', apply_deflation=True, validate_pit=True")
    print("Protocol C: train 24m / test 12m / step 12m")
    print("Criteria for SUPPORT: oos_sharpe > 0, total return > benchmark, DSR p < 0.10, alpha p < 0.05")
    print()

    results = {}
    all_passed = True
    all_not_supported = True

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
            results[class_key] = {
                "display_name": display_name,
                "error": str(e),
                "verdict": "ERROR",
            }
            all_passed = False
            all_not_supported = False

    # Common out-of-sample window: the intersection of every class's realized
    # OOS window. Benchmark returns compounded over this single window are
    # comparable across classes, unlike each class's paired benchmark_total_return
    # (measured on its own realized window via inner join in walk_forward.py).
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
        r["benchmark_total_return_common_window"] = common_window_benchmark_returns[class_key]

    # Test: the common-window benchmark return must be identical across all 5
    # classes (same benchmark, same window). Any divergence indicates a
    # measurement or window-alignment defect.
    common_values = [v for v in common_window_benchmark_returns.values() if v is not None]
    common_window_consistent = (
        len(common_values) == len(oos_windows)
        and len(common_values) > 0
        and all(abs(v - common_values[0]) < 1e-12 for v in common_values)
    )

    print()
    print("=" * 120)
    print("FUTURES UNIVERSE OOS COMPARISON TABLE")
    print("=" * 120)
    print()

    header = (
        f"{'Hypothesis Class':<32} {'OOS Sharpe':>10} {'OOS Return':>12} {'BM Return':>12} "
        f"{'BM Common':>12} {'DSR p-val':>10} {'Alpha p-val':>11} {'Verdict':>14}"
    )
    print(header)
    print("-" * len(header))

    for class_key in sorted(results.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
        r = results[class_key]
        if "error" in r:
            print(f"{r['display_name']:<32} {'ERROR':>10} {'ERROR':>12} {'ERROR':>12} {'ERROR':>12} {'ERROR':>10} {'ERROR':>11} {'ERROR':>14}")
        else:
            print(
                f"{r['display_name']:<32} "
                f"{r['oos_sharpe']:>10.4f} "
                f"{r['total_oos_return']:>12.4f} "
                f"{r['benchmark_total_return']:>12.4f} "
                f"{r['benchmark_total_return_common_window']:>12.4f} "
                f"{r['deflated_sharpe_pvalue']:>10.4f} "
                f"{r['alpha_pvalue']:>11.4f} "
                f"{r['verdict']:>14}"
            )

    print("-" * len(header))
    print()
    if len(common_window) > 0:
        print(
            f"Common OOS window (intersection of all 5 classes): "
            f"{common_window[0].date()} to {common_window[-1].date()} "
            f"({len(common_window)} bars)"
        )
        print(
            f"Common-window benchmark return: {common_values[0]:.6f} "
            f"(identical across all 5 classes: {common_window_consistent})"
        )
    print()

    if all_passed and all_not_supported and common_window_consistent:
        print("ALL NOT SUPPORTED")
        print()
        print("Every hypothesis class ran and produced a NOT SUPPORTED verdict. No")
        print("strategy beats the equal-weight buy-and-hold futures benchmark after")
        print("multiple-testing correction (DSR p>=0.10) and benchmark alpha")
        print("correction (alpha p>=0.05) net of 3 bps round-trip costs per contract notional.")
        print("The common-window benchmark return is identical across all 5 classes,")
        print("so the per-class BM Return figures are comparable on a shared OOS window.")
        return 0
    else:
        if not all_passed:
            print("ERROR: One or more class tests failed to execute.")
        if not all_not_supported:
            print("WARNING: One or more classes produced a SUPPORTED verdict.")
        if not common_window_consistent:
            print("FAIL: Common-window benchmark return is not identical across all 5 classes.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
