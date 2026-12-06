#!/usr/bin/env python3
"""Consolidated out-of-sample benchmark-aware falsification runner for the
committed futures universe (17 liquid contracts across Equity, Rates, Commodity, FX).

Imports and executes each pre-registered futures hypothesis-class walk-forward
benchmark-aware test (offline, committed fixtures only), captures each class's
pinned oos_sharpe, total_oos_return, benchmark_total_return,
deflated_sharpe_pvalue, alpha_pvalue, and prints one comparison table.

A class whose strategy is not yet implemented is reported as NOT IMPLEMENTED
(not as NOT SUPPORTED): an unbuilt strategy has not been tested and must not be
counted as falsified. The runner prints "ALL NOT SUPPORTED" only when every
class actually ran and was falsified; otherwise it prints an honest PARTIAL
summary naming the NOT IMPLEMENTED classes.

This runner executes the pre-registered grids locked in
NEXT_DIRECTION_PREREGISTRATION_V3.md Appendices A–E against the committed futures
fixtures with 3 bps round-trip costs, book panel pricing, deflation applied,
and point-in-time validation enabled. It does not tune parameters and does not
touch the held-out period (final 12 months, 2024-01-01 to 2024-12-31).
"""
import importlib.util
import sys
from pathlib import Path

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

    # A class whose strategy is not implemented yet is NOT the same as one that
    # was tested and falsified. Report it distinctly with null metrics.
    if summary.get("status") == "NOT_IMPLEMENTED":
        return {
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "deflated_sharpe_pvalue": None,
            "alpha_pvalue": None,
            "verdict": "NOT IMPLEMENTED",
            "criteria": {},
            "n_trials": 0,
            "n_periods": summary.get("n_periods"),
            "periods_with_position": summary.get("periods_with_position"),
        }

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
    }


def main():
    print("=" * 120)
    print("CONSOLIDATED BENCHMARK-AWARE WALK-FORWARD OOS VERDICTS — FUTURES UNIVERSE")
    print("=" * 120)
    print()
    print("Universe: ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B (equal-weight buy-and-hold benchmark)")
    print("Fixtures: committed synthetic futures universe (2015-01-02 to 2024-12-31), held-out 2024 excluded")
    print("Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per contract notional")
    print("Pricing: panel_pricing='book', apply_deflation=True, validate_pit=True")
    print("Protocol C: train 24m / test 12m / step 12m")
    print("Criteria for SUPPORT: oos_sharpe > 0, total return > benchmark, DSR p < 0.10, alpha p < 0.05")
    print()

    results = {}
    all_passed = True
    all_not_supported = True
    not_implemented = []

    for module_name in CLASS_MODULES:
        class_key = extract_class_name(module_name)
        display_name = DISPLAY_NAMES.get(class_key, class_key.replace("_", " ").title())

        print(f"Running {display_name} ({class_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_class_test(module)
            results[class_key] = {"display_name": display_name, **metrics}
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] == "NOT IMPLEMENTED":
                not_implemented.append(display_name)
            elif metrics["verdict"] != "NOT SUPPORTED":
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

    print()
    print("=" * 120)
    print("FUTURES UNIVERSE OOS COMPARISON TABLE")
    print("=" * 120)
    print()

    header = (
        f"{'Hypothesis Class':<32} {'OOS Sharpe':>10} {'OOS Return':>12} {'BM Return':>12} "
        f"{'DSR p-val':>10} {'Alpha p-val':>11} {'Verdict':>14}"
    )
    print(header)
    print("-" * len(header))

    for class_key in sorted(results.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
        r = results[class_key]
        if "error" in r:
            print(f"{r['display_name']:<32} {'ERROR':>10} {'ERROR':>12} {'ERROR':>12} {'ERROR':>10} {'ERROR':>11} {'ERROR':>14}")
        elif r["verdict"] == "NOT IMPLEMENTED":
            print(f"{r['display_name']:<32} {'n/a':>10} {'n/a':>12} {'n/a':>12} {'n/a':>10} {'n/a':>11} {'NOT IMPLEMENTED':>14}")
        else:
            print(
                f"{r['display_name']:<32} "
                f"{r['oos_sharpe']:>10.4f} "
                f"{r['total_oos_return']:>12.4f} "
                f"{r['benchmark_total_return']:>12.4f} "
                f"{r['deflated_sharpe_pvalue']:>10.4f} "
                f"{r['alpha_pvalue']:>11.4f} "
                f"{r['verdict']:>14}"
            )

    print("-" * len(header))
    print()

    n_supported = sum(1 for r in results.values() if r.get("verdict") == "SUPPORTED")
    n_not_supported = sum(1 for r in results.values() if r.get("verdict") == "NOT SUPPORTED")

    if not all_passed:
        print("ERROR: One or more class tests failed to execute.")
        print()
        return 1

    if not_implemented:
        # Honest partial result: some classes were not falsified because their
        # strategy is not implemented. This is NOT a full ALL NOT SUPPORTED.
        print(
            f"PARTIAL: {n_not_supported} NOT SUPPORTED, "
            f"{len(not_implemented)} NOT IMPLEMENTED ({', '.join(not_implemented)})."
        )
        print()
        print("The NOT IMPLEMENTED classes were not tested and are NOT falsified;")
        print("they must not be reported as NOT SUPPORTED until their strategies")
        print("are implemented and evaluated out-of-sample.")
        if n_supported > 0:
            print(f"WARNING: {n_supported} class(es) produced a SUPPORTED verdict.")
            return 1
        return 0

    if all_not_supported:
        print("ALL NOT SUPPORTED")
        print()
        print("Every hypothesis class ran and produced a NOT SUPPORTED verdict. No")
        print("strategy beats the equal-weight buy-and-hold futures benchmark after")
        print("multiple-testing correction (DSR p>=0.10) and benchmark alpha")
        print("correction (alpha p>=0.05) net of 3 bps round-trip costs.")
        return 0
    else:
        print("WARNING: One or more classes produced a SUPPORTED verdict.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
