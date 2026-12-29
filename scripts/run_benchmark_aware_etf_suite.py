#!/usr/bin/env python3
"""Consolidated cross-family OOS verdict runner for benchmark-aware walk-forward
tests on the ETF universe (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC).

Imports and executes each hypothesis class test against the ETF panel with
equal-weight buy-and-hold benchmark, captures each family's pinned
oos_sharpe, total_oos_return, benchmark_total_return,
deflated_sharpe_pvalue, alpha_pvalue, and prints one comparison table with a
final consolidated verdict line (exit 0 only if every implemented family is
NOT SUPPORTED and every test passes; NOT IMPLEMENTED families are reported
separately and do not count as tested).
"""
import importlib.util
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "quantitative-backtesting" / "tests"

# Mapping of hypothesis classes to their test modules
# Format: (display_name, module_name, strategy_key, param_grid_key)
HYPOTHESIS_CLASSES = [
    (
        "Cross-Sectional Momentum",
        "test_walk_forward_etf_cross_sectional_momentum_benchmark_aware",
        "cross_sectional_momentum",
        "PARAM_GRID_A",
    ),
    (
        "Time-Series Momentum",
        "test_walk_forward_etf_time_series_momentum_benchmark_aware",
        "time_series_momentum",
        "PARAM_GRID_B",
    ),
    (
        "Carry",
        "test_walk_forward_etf_carry_benchmark_aware",
        "carry",
        "PARAM_GRID_C",
    ),
    (
        "Volatility Risk Premium",
        "test_walk_forward_etf_volatility_risk_premium_benchmark_aware",
        "volatility_targeting",
        "PARAM_GRID_D",
    ),
    (
        "Macro Regime Allocation",
        "test_walk_forward_etf_macro_regime_allocation_benchmark_aware",
        "sma_crossover",  # Uses SMA crossover conditioned on regime
        "PARAM_GRID_E",
    ),
]

# Pre-registered parameter grids from NEXT_DIRECTION_PREREGISTRATION.md
PARAM_GRID_A = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.3, 0.4, 0.5],
    "bottom_quantile": [0.2],
    "risk_free_rate": [0.0],
}

PARAM_GRID_B = {
    "lookback": [63, 126, 252],
    "allow_short": [True, False],
}

PARAM_GRID_C = {
    "lookback": [63, 126, 252],
    "carry_threshold": [0.0, 0.01, 0.02],
    "rebalance_freq": ["M"],
}

PARAM_GRID_D = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "volatility_targeting"],
}

PARAM_GRID_E = {
    "fast_period": [20, 50],
    "slow_period": [50, 100, 200],
    "regime_lookback": [63, 126],
    "regime_method": ["hmm", "trend_vol"],
}

PARAM_GRIDS = {
    "PARAM_GRID_A": PARAM_GRID_A,
    "PARAM_GRID_B": PARAM_GRID_B,
    "PARAM_GRID_C": PARAM_GRID_C,
    "PARAM_GRID_D": PARAM_GRID_D,
    "PARAM_GRID_E": PARAM_GRID_E,
}


def extract_hypothesis_name(module_name: str) -> str:
    """Extract hypothesis class name from module name."""
    prefix = "test_walk_forward_etf_"
    suffix = "_benchmark_aware"
    if module_name.startswith(prefix) and module_name.endswith(suffix):
        return module_name[len(prefix):-len(suffix)].replace("_", " ").title()
    return module_name


def load_module(module_name: str):
    """Load a test module from the tests directory."""
    module_path = TESTS_DIR / f"{module_name}.py"
    if not module_path.exists():
        raise FileNotFoundError(f"Test module not found: {module_path}")
    spec = importlib.util.spec_from_file_location(module_name, module_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def run_hypothesis_test(module, param_grid_key: str):
    """Run a single hypothesis class test and extract key metrics."""
    try:
        run_result = module._run()
        # Handle both 2-tuple (result, stdout) and 3-tuple (result, stdout, warnings) returns
        if len(run_result) == 3:
            result, _, _ = run_result
        else:
            result, _ = run_result
        summary = result["summary"]

        # Check for explicit NOT IMPLEMENTED marker
        if summary.get("not_implemented"):
            return {
                "oos_sharpe": None,
                "total_oos_return": None,
                "benchmark_total_return": None,
                "deflated_sharpe_pvalue": None,
                "alpha_pvalue": None,
                "verdict": "NOT IMPLEMENTED",
                "criteria": {},
                "n_trials": summary.get("deflated_sharpe", {}).get("n_trials"),
                "n_periods": summary.get("n_periods"),
                "periods_with_position": summary.get("periods_with_position"),
                "error": None,
                "not_implemented": True,
            }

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
        # 4. alpha > 0 AND alpha_pvalue < 0.05 (signed: a significant
        #    negative alpha must not count as passing)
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
            "error": None,
            "not_implemented": False,
        }
    except Exception as e:
        return {
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "deflated_sharpe_pvalue": None,
            "alpha_pvalue": None,
            "verdict": "ERROR",
            "criteria": {},
            "n_trials": None,
            "n_periods": None,
            "periods_with_position": None,
            "error": str(e),
            "not_implemented": False,
        }


def main():
    print("=" * 120)
    print("CONSOLIDATED BENCHMARK-AWARE WALK-FORWARD ETF UNIVERSE OOS VERDICTS")
    print("=" * 120)
    print()
    print("Configuration: 8-ETF panel (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC) vs Equal-Weight Buy-and-Hold Benchmark")
    print("Costs: 3 bps round-trip (2 bps commission + 1 bps slippage)")
    print("Pricing: panel_pricing='book', apply_deflation=True, validate_pit=True")
    print("Walk-forward: Protocol C (train 24 months / test 12 months / step 12 months)")
    print("Held-out period: 2024-01-01 to 2024-12-31 (excluded from all walk-forward windows)")
    print()

    results = {}
    all_passed = True
    all_not_supported = True
    implemented_count = 0
    not_implemented_count = 0

    for display_name, module_name, strategy_key, param_grid_key in HYPOTHESIS_CLASSES:
        print(f"Running {display_name} ({strategy_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_hypothesis_test(module, param_grid_key)
            results[strategy_key] = {"display_name": display_name, **metrics}
            if metrics.get("not_implemented"):
                print(f"OK (verdict: NOT IMPLEMENTED)")
                not_implemented_count += 1
            else:
                print(f"OK (verdict: {metrics['verdict']})")
                implemented_count += 1
                if metrics["verdict"] != "NOT SUPPORTED":
                    all_not_supported = False
        except Exception as e:
            print(f"FAILED: {e}")
            results[strategy_key] = {
                "display_name": display_name,
                "error": str(e),
                "verdict": "ERROR",
                "not_implemented": False,
            }
            all_passed = False
            all_not_supported = False

    print()
    print("=" * 120)
    print("CROSS-HYPOTHESIS OOS COMPARISON TABLE")
    print("=" * 120)
    print()

    # Print table header
    header = (
        f"{'Hypothesis Class':<30} {'OOS Sharpe':>10} {'OOS Return':>12} {'BM Return':>12} "
        f"{'DSR p-val':>10} {'Alpha p-val':>11} {'Verdict':>14}"
    )
    print(header)
    print("-" * len(header))

    # Print each hypothesis class's results
    for display_name, _, strategy_key, _ in HYPOTHESIS_CLASSES:
        r = results.get(strategy_key, {"display_name": display_name, "verdict": "MISSING", "not_implemented": False})
        if "error" in r and r["error"] is not None:
            print(f"{r['display_name']:<30} {'ERROR':>10} {'ERROR':>12} {'ERROR':>12} {'ERROR':>10} {'ERROR':>11} {'ERROR':>14}")
        elif r.get("verdict") == "MISSING":
            print(f"{display_name:<30} {'MISSING':>10} {'MISSING':>12} {'MISSING':>12} {'MISSING':>10} {'MISSING':>11} {'MISSING':>14}")
        elif r.get("not_implemented"):
            print(
                f"{r['display_name']:<30} "
                f"{'N/A':>10} "
                f"{'N/A':>12} "
                f"{'N/A':>12} "
                f"{'N/A':>10} "
                f"{'N/A':>11} "
                f"{r['verdict']:>14}"
            )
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
    if all_passed and all_not_supported and not_implemented_count == 0:
        print("ALL NOT SUPPORTED")
        print()
        print("Every hypothesis class's benchmark-aware walk-forward test passed and produced")
        print("a NOT SUPPORTED verdict. No strategy beats the equal-weight ETF buy-and-hold")
        print("benchmark after multiple-testing correction (DSR p≥0.10) and")
        print("benchmark alpha correction (α p≥0.05).")
        return 0
    elif all_passed and all_not_supported and not_implemented_count > 0:
        print(f"ALL IMPLEMENTED CLASSES NOT SUPPORTED ({implemented_count}/{implemented_count + not_implemented_count})")
        print()
        print(f"Every implemented hypothesis class ({implemented_count}) passed and produced a NOT SUPPORTED verdict.")
        print(f"{not_implemented_count} class(es) not implemented (marked NOT IMPLEMENTED, not counted as tested).")
        print("No implemented strategy beats the equal-weight ETF buy-and-hold")
        print("benchmark after multiple-testing correction (DSR p≥0.10) and")
        print("benchmark alpha correction (α p≥0.05).")
        return 0
    else:
        if not all_passed:
            print("ERROR: One or more hypothesis class tests failed to execute.")
        if not all_not_supported:
            print("WARNING: One or more implemented hypothesis classes produced a SUPPORTED verdict.")
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
