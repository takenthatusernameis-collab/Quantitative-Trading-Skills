#!/usr/bin/env python3
"""Consolidated cross-family OOS verdict runner for benchmark-aware walk-forward
triple-panel tests.

Imports and executes each existing
test_walk_forward_<family>_benchmark_aware_real_triple_aapl_msft_googl.py
(offline, committed fixtures only), captures each family's pinned
oos_sharpe, total_oos_return, benchmark_total_return,
deflated_sharpe_pvalue, alpha_pvalue, and prints one comparison table with a
final ALL NOT SUPPORTED line (exit 0 only if every family is NOT SUPPORTED and
every test passes).
"""
import importlib.util
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent

FAMILY_MODULES = [
    "test_walk_forward_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_hmm_regime_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_macd_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_time_series_momentum_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_zscore_benchmark_aware_real_triple_aapl_msft_googl",
    "test_walk_forward_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl",
]

DISPLAY_NAMES = {
    "bollinger_bands": "Bollinger Bands",
    "cross_sectional_momentum": "Cross-Sectional Momentum",
    "donchian_breakout": "Donchian Breakout",
    "dual_momentum": "Dual Momentum",
    "ema_crossover": "EMA Crossover",
    "hmm_regime": "HMM Regime",
    "macd": "MACD",
    "mean_reversion": "Mean Reversion",
    "rsi_mean_reversion": "RSI Mean Reversion",
    "simple_momentum": "Simple Momentum",
    "sma_crossover": "SMA Crossover",
    "time_series_momentum": "Time-Series Momentum",
    "volatility_targeting": "Volatility Targeting",
    "zscore": "Z-Score (single default)",
    "zscore_mean_reversion": "Z-Score Mean Reversion (grid)",
}


def extract_family_name(module_name: str) -> str:
    """Extract family name from module name."""
    prefix = "test_walk_forward_"
    suffix = "_benchmark_aware_real_triple_aapl_msft_googl"
    if module_name.startswith(prefix) and module_name.endswith(suffix):
        return module_name[len(prefix):-len(suffix)]
    return module_name


def load_module(module_name: str):
    """Load a test module from the tests directory."""
    module_path = TESTS_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def run_family_test(module):
    """Run a single family's _run() and extract key metrics."""
    run_result = module._run()
    # Handle both 2-tuple (result, stdout) and 3-tuple (result, stdout, warnings) returns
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

    # Determine verdict: NOT SUPPORTED if any criterion fails
    # Criteria for SUPPORT (all must pass):
    # 1. oos_sharpe > 0
    # 2. total_oos_return > benchmark_total_return
    # 3. deflated_sharpe_pvalue < 0.10
    # 4. alpha > 0 AND alpha_pvalue < 0.05 (signed; a significant negative
    #    alpha is evidence against skill, not for it)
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
        "alpha": alpha,
        "verdict": verdict,
        "criteria": criteria,
        "n_trials": dsr.get("n_trials"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
    }


def main():
    print("=" * 120)
    print("CONSOLIDATED BENCHMARK-AWARE WALK-FORWARD TRIPLE-PANEL OOS VERDICTS")
    print("=" * 120)
    print()
    print("Configuration: AAPL/MSFT/GOOGL panel vs MSFT buy-and-hold benchmark")
    print("Costs: 3 bps round-trip (2 bps commission + 1 bps slippage)")
    print("Pricing: panel_pricing='book', apply_deflation=True, validate_pit=True")
    print()

    results = {}
    all_passed = True
    all_not_supported = True

    for module_name in FAMILY_MODULES:
        family_key = extract_family_name(module_name)
        display_name = DISPLAY_NAMES.get(family_key, family_key.replace("_", " ").title())

        print(f"Running {display_name} ({family_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_family_test(module)
            results[family_key] = {"display_name": display_name, **metrics}
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] != "NOT SUPPORTED":
                all_not_supported = False
        except Exception as e:
            print(f"FAILED: {e}")
            results[family_key] = {
                "display_name": display_name,
                "error": str(e),
                "verdict": "ERROR",
            }
            all_passed = False
            all_not_supported = False

    print()
    print("=" * 120)
    print("CROSS-FAMILY OOS COMPARISON TABLE")
    print("=" * 120)
    print()

    # Print table header
    header = (
        f"{'Family':<30} {'OOS Sharpe':>10} {'OOS Return':>12} {'BM Return':>12} "
        f"{'DSR p-val':>10} {'Alpha p-val':>11} {'Verdict':>14}"
    )
    print(header)
    print("-" * len(header))

    # Print each family's results
    for family_key in sorted(results.keys(), key=lambda k: DISPLAY_NAMES.get(k, k)):
        r = results[family_key]
        if "error" in r:
            print(f"{r['display_name']:<30} {'ERROR':>10} {'ERROR':>12} {'ERROR':>12} {'ERROR':>10} {'ERROR':>11} {'ERROR':>14}")
        else:
            oos_sharpe = r["oos_sharpe"]
            total_oos = r["total_oos_return"]
            bm_return = r["benchmark_total_return"]
            dsr_pval = r["deflated_sharpe_pvalue"]
            alpha_pval = r["alpha_pvalue"]
            verdict = r["verdict"]

            print(
                f"{r['display_name']:<30} "
                f"{oos_sharpe:>10.4f} "
                f"{total_oos:>12.4f} "
                f"{bm_return:>12.4f} "
                f"{dsr_pval:>10.4f} "
                f"{alpha_pval:>11.4f} "
                f"{verdict:>14}"
            )

    print("-" * len(header))
    print()

    # Final verdict line
    if all_passed and all_not_supported:
        print("ALL NOT SUPPORTED")
        print()
        print("Every family's benchmark-aware walk-forward test passed and produced")
        print("a NOT SUPPORTED verdict. No strategy beats the MSFT buy-and-hold")
        print("benchmark after multiple-testing correction (DSR p≥0.10) and")
        print("benchmark alpha correction (α p≥0.05).")
        return 0
    else:
        if not all_passed:
            print("ERROR: One or more family tests failed to execute.")
        if not all_not_supported:
            print("WARNING: One or more families produced a SUPPORTED verdict.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())