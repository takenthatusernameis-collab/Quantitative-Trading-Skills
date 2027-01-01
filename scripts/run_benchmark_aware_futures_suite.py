#!/usr/bin/env python3
"""Consolidated cross-family OOS verdict runner for benchmark-aware walk-forward
tests on the futures universe (ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B).

Imports and executes each hypothesis class test against the futures panel with
equal-weight buy-and-hold benchmark (monthly roll, equal notional), captures
each family's pinned oos_sharpe, total_oos_return, benchmark_total_return,
deflated_sharpe_pvalue, alpha_pvalue, and prints one comparison table with a
final consolidated verdict line (exit 0 only if every family is NOT SUPPORTED
and every test passes).
"""
import importlib.util
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "quantitative-backtesting" / "tests"

# Mapping of hypothesis classes to their test modules
# Format: (display_name, module_name, strategy_key, param_grid_key)
HYPOTHESIS_CLASSES = [
    (
        "Time-Series Momentum",
        "test_walk_forward_futures_time_series_momentum_benchmark_aware",
        "time_series_momentum",
        "PARAM_GRID_A",
    ),
    (
        "Cross-Sectional Momentum",
        "test_walk_forward_futures_cross_sectional_momentum_benchmark_aware",
        "cross_sectional_momentum",
        "PARAM_GRID_B",
    ),
    (
        "Carry",
        "test_walk_forward_futures_carry_benchmark_aware",
        "carry",
        "PARAM_GRID_C",
    ),
    (
        "Volatility Risk Premium",
        "test_walk_forward_futures_volatility_risk_premium_benchmark_aware",
        "volatility_targeting",
        "PARAM_GRID_D",
    ),
    (
        "Macro Regime Allocation",
        "test_walk_forward_futures_macro_regime_allocation_benchmark_aware",
        "sma_crossover",  # Uses SMA crossover conditioned on regime
        "PARAM_GRID_E",
    ),
]

# Pre-registered parameter grids from NEXT_DIRECTION_PREREGISTRATION_V3.md
PARAM_GRID_A = {
    "lookback": [63, 126, 252],
    "allow_short": [True, False],
    "vol_target": [0.10, 0.15, 0.20],
    "rebalance_freq": ["M"],
}

PARAM_GRID_B = {
    "lookback": [63, 126, 252],
    "top_n": [3, 5, 7],
    "bottom_n": [3, 5],
    "vol_target": [0.15],
    "rebalance_freq": ["M"],
}

PARAM_GRID_C = {
    "carry_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],
    "position_sizing": ["carry_weighted", "equal_weight", "vol_targeted"],
    "rebalance_freq": ["M"],
}

PARAM_GRID_D = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "carry", "combined"],
    "vol_overlay": ["realized_vol", "ewma_vol"],
}

PARAM_GRID_E = {
    "fast_period": [20, 50],
    "slow_period": [50, 100, 200],
    "regime_lookback": [63, 126],
    "regime_method": ["hmm", "trend_vol", "macro_proxy"],
    "sector_tilts": ["equity_rates_commodity_fx", "growth_inflation_quadrant"],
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
    prefix = "test_walk_forward_futures_"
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
        dsr = summary["deflated_sharpe"]

        oos_sharpe = summary.get("oos_sharpe")
        total_oos_return = summary.get("total_oos_return")
        benchmark_total_return = summary.get("benchmark_total_return")
        deflated_sharpe_pvalue = dsr.get("p_value")
        alpha = summary.get("alpha")
        alpha_pvalue = summary.get("alpha_pvalue")

        oos_returns = result.get("oos_returns")
        oos_window = oos_returns.index if oos_returns is not None else None
        benchmark = module._build_benchmark()
        benchmark_returns = benchmark["close"].pct_change()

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
            "oos_window": oos_window,
            "benchmark_returns": benchmark_returns,
            "verdict": verdict,
            "criteria": criteria,
            "n_trials": dsr.get("n_trials"),
            "n_periods": summary.get("n_periods"),
            "periods_with_position": summary.get("periods_with_position"),
            "error": None,
        }
    except Exception as e:
        return {
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "deflated_sharpe_pvalue": None,
            "alpha_pvalue": None,
            "oos_window": None,
            "benchmark_returns": None,
            "verdict": "ERROR",
            "criteria": {},
            "n_trials": None,
            "n_periods": None,
            "periods_with_position": None,
            "error": str(e),
        }


def common_window_benchmark(results, hypothesis_classes):
    """Return the intersection OOS window, per-class benchmark returns, and a
    consistency flag.

    The common-window benchmark must be identical across all hypothesis classes
    because every class uses the same equal-weight buy-and-hold benchmark. A
    missing/empty window or any divergent value is inconsistent rather than
    silently skipped, so the runner cannot print ALL NOT SUPPORTED while its
    shared-window comparison is invalid.
    """
    keys = [strategy_key for _, _, strategy_key, _ in hypothesis_classes]
    windows = [
        r.get("oos_window")
        for r in results.values()
        if r.get("oos_window") is not None and len(r["oos_window"]) > 0
    ]
    if len(windows) != len(keys) or len(windows) == 0:
        return None, {}, False

    common_window = windows[0]
    for window in windows[1:]:
        common_window = common_window.intersection(window)
    common_window = common_window.sort_values()

    values = {}
    for key in keys:
        benchmark_returns = results.get(key, {}).get("benchmark_returns")
        if benchmark_returns is None:
            values[key] = None
            continue
        aligned = benchmark_returns.reindex(common_window).dropna()
        values[key] = float((1 + aligned).prod() - 1) if len(aligned) > 0 else None

    values_list = [v for v in values.values() if v is not None]
    consistent = (
        len(values_list) == len(keys)
        and len(values_list) > 0
        and all(abs(v - values_list[0]) < 1e-12 for v in values_list)
    )
    return common_window, values, consistent


def main():
    print("=" * 120)
    print("CONSOLIDATED BENCHMARK-AWARE WALK-FORWARD FUTURES UNIVERSE OOS VERDICTS")
    print("=" * 120)
    print()
    print("Configuration: 17-Futures panel (ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B) vs Equal-Weight Buy-and-Hold Benchmark (monthly roll, equal notional)")
    print("Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per contract notional")
    print("Pricing: panel_pricing='book', apply_deflation=True, validate_pit=True")
    print("Walk-forward: Protocol C (train 24 months / test 12 months / step 12 months)")
    print("Held-out period: 2024-01-01 to 2024-12-31 (excluded from all walk-forward windows)")
    print("Fixtures: SYNTHETIC (4-factor model, seed=12345) - NOT real-market data")
    print()

    results = {}
    all_passed = True
    all_not_supported = True

    for display_name, module_name, strategy_key, param_grid_key in HYPOTHESIS_CLASSES:
        print(f"Running {display_name} ({strategy_key})...", end=" ", flush=True)
        try:
            module = load_module(module_name)
            metrics = run_hypothesis_test(module, param_grid_key)
            results[strategy_key] = {"display_name": display_name, **metrics}
            print(f"OK (verdict: {metrics['verdict']})")
            if metrics["verdict"] != "NOT SUPPORTED":
                all_not_supported = False
        except Exception as e:
            print(f"FAILED: {e}")
            results[strategy_key] = {
                "display_name": display_name,
                "error": str(e),
                "verdict": "ERROR",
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
        r = results.get(strategy_key, {"display_name": display_name, "verdict": "MISSING"})
        if "error" in r and r["error"] is not None:
            print(f"{r['display_name']:<30} {'ERROR':>10} {'ERROR':>12} {'ERROR':>12} {'ERROR':>10} {'ERROR':>11} {'ERROR':>14}")
        elif r.get("verdict") == "MISSING":
            print(f"{display_name:<30} {'MISSING':>10} {'MISSING':>12} {'MISSING':>12} {'MISSING':>10} {'MISSING':>11} {'MISSING':>14}")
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

    # Common-OOS-window benchmark comparison
    print("=" * 120)
    print("COMMON-OOS-WINDOW BENCHMARK COMPARISON")
    print("=" * 120)
    common_window, common_values, common_window_consistent = common_window_benchmark(
        results, HYPOTHESIS_CLASSES
    )
    if common_window is not None and len(common_window) > 0:
        print(f"Common OOS window: {common_window[0].date()} to {common_window[-1].date()} ({len(common_window)} bars)")
        vals = list(common_values.values())
        if vals:
            print(
                f"Common-window benchmark return: {vals[0]:.6f} "
                f"(spread {max(vals)-min(vals):.3e}, "
                f"identical across all 5 classes: {common_window_consistent})"
            )
            for display_name, _, strategy_key, _ in HYPOTHESIS_CLASSES:
                if strategy_key in common_values:
                    print(f"  {display_name:<30} {common_values[strategy_key]:.6f}")
        else:
            print("Common-window benchmark return: unavailable")
    else:
        print("Common OOS window: unavailable (missing or empty OOS window for one or more classes)")
    print()

    # Final verdict line
    if all_passed and all_not_supported and common_window_consistent:
        print("ALL NOT SUPPORTED")
        print()
        print("Every hypothesis class's benchmark-aware walk-forward test passed and produced")
        print("a NOT SUPPORTED verdict. No strategy beats the equal-weight futures buy-and-hold")
        print("benchmark after multiple-testing correction (DSR p≥0.10) and")
        print("benchmark alpha correction (α p≥0.05).")
        return 0
    else:
        if not all_passed:
            print("ERROR: One or more hypothesis class tests failed to execute.")
        if not all_not_supported:
            print("WARNING: One or more hypothesis classes produced a SUPPORTED verdict.")
        if not common_window_consistent:
            print(
                "FAIL: Common-window benchmark return is not identical across all 5 classes, "
                "or a class OOS window is missing/empty."
            )
        print()
        return 1


if __name__ == "__main__":
    sys.exit(main())
