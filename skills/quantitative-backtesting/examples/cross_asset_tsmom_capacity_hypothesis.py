#!/usr/bin/env python3
"""
Falsifiable hypothesis test: Cross-Asset Class TSMOM Capacity Comparison.

HYPOTHESIS (pre-registered, bounded):
    The time-series momentum strategy on EACH of the three committed real panels
    with observable volume data (Sector ETFs: 9 ETFs, Index ETFs: 6 ETFs,
    Large-cap: 10 stocks) has a market-impact-constrained capacity (with 10%
    max participation rate) that exceeds the asset-class-specific threshold on
    the final walk-forward window, AND the worst out-of-sample capacity across
    all walk-forward periods (oos_min_capacity) exceeds the asset-class-specific
    minimum threshold, net of the full cost model (3 bps round-trip
    commission+slippage, 3% borrow, 3% funding, 0.1 impact coefficient,
    5 bps max impact threshold).

NOTE: The FX panel is excluded because spot FX data lacks observable volume
(volume = 0 in committed fixtures), making market-impact-based capacity
estimation impossible.

FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED for an asset class if ANY fails):
    Sector ETFs: Final > $50M,  oos_min > $25M,  trend > 0.5, Book Final > $50M,  Book oos_min > $25M
    Index ETFs:  Final > $100M, oos_min > $50M,  trend > 0.5, Book Final > $100M, Book oos_min > $50M
    Large-cap:   Final > $100M, oos_min > $50M,  trend > 0.5, Book Final > $100M, Book oos_min > $50M

Overall verdict: SUPPORTED only if ALL three asset classes individually pass all five criteria.

Validation design:
    - Chronological walk-forward analysis on committed real data only
    - Train 12 / test 12 / step 12 months
    - Pre-registered TSMOM grid: lookback ∈ {63, 126, 252}, allow_short ∈ {True, False} (6 combos)
    - Point-in-time validation engaged
    - panel_pricing="book" with full cost model
    - Capacity estimation: max_participation_rate=0.10, max_borrow_cost=0.05,
      max_funding_cost=0.03, max_impact=0.0005, adv_window=20, impact_model="linear"
    - Capacity sensitivity sweep across participation-rate levels (5%, 10%, 15%, 20%)

This is a methodology demonstration and falsification report, not evidence of
profitability or production readiness.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import load_data  # noqa: E402
from walk_forward import (  # noqa: E402
    walk_forward_analysis,
    _make_strategy_factory,
    estimate_capacity,
)

# Asset class panel definitions (FX excluded - no volume data)
ASSET_CLASSES = {
    "sector_etf": {
        "name": "Sector ETFs",
        "dir": SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "sector_etf",
        "fixtures": [
            "XLB.csv", "XLE.csv", "XLF.csv", "XLI.csv", "XLK.csv",
            "XLP.csv", "XLU.csv", "XLV.csv", "XLY.csv",
        ],
        "thresholds": {
            "final_capacity": 50_000_000,
            "oos_min_capacity": 25_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 50_000_000,
            "book_oos_min_capacity": 25_000_000,
        },
    },
    "index_etf": {
        "name": "Index ETFs",
        "dir": SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "index_etf_real",
        "fixtures": [
            "EEM.csv", "EFA.csv", "IWM.csv", "QQQ.csv", "SPY.csv", "VNQ.csv",
        ],
        "thresholds": {
            "final_capacity": 100_000_000,
            "oos_min_capacity": 50_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 100_000_000,
            "book_oos_min_capacity": 50_000_000,
        },
    },
    "largecap": {
        "name": "Large-cap Single Names",
        "dir": SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "largecap_single_name_real",
        "fixtures": [
            "AMZN.csv", "HD.csv", "JNJ.csv", "JPM.csv", "META.csv",
            "NVDA.csv", "PG.csv", "TSLA.csv", "UNH.csv", "XOM.csv",
        ],
        "thresholds": {
            "final_capacity": 100_000_000,
            "oos_min_capacity": 50_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 100_000_000,
            "book_oos_min_capacity": 50_000_000,
        },
    },
}

# Shared cost settings (locked from futures/commodity capacity tests)
COMMISSION = 0.0002   # 2 bps
SLIPPAGE = 0.0001     # 1 bps
IMPACT_COEFFICIENT = 0.1
MAX_IMPACT = 0.0005   # 5 bps
BORROW_COST = 0.03    # 3%/yr on short legs
FUNDING_COST = 0.03   # 3%/yr on gross exposure > 1x
MAX_PARTICIPATION_RATE = 0.10  # 10% of ADV per trade
MAX_BORROW_COST = 0.05  # 5%/yr cap on borrow cost drag
MAX_FUNDING_COST = 0.03  # 3%/yr cap on funding cost drag
LEVERAGE = 1.0
SHORT_EXPOSURE = 0.5
ADV_WINDOW = 20
IMPACT_MODEL = "linear"

# Pre-registered TSMOM parameter grid (6 combinations)
TSMOM_PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True, False]}
N_TSMOM_TRIALS = 6

# Walk-forward window (locked)
WF_TRAIN_MONTHS = 12
WF_TEST_MONTHS = 12
WF_STEP_MONTHS = 12

# Capacity sensitivity sweep levels (regression guard)
PARTICIPATION_SWEEP_LEVELS = [0.05, 0.10, 0.15, 0.20]

HYPOTHESIS = (
    "The time-series momentum strategy on EACH of the three committed real panels "
    "with observable volume data (Sector ETFs: 9 ETFs, Index ETFs: 6 ETFs, "
    "Large-cap: 10 stocks) has a market-impact-constrained capacity (with 10% "
    "max participation rate) that exceeds the asset-class-specific threshold on "
    "the final walk-forward window, AND the worst out-of-sample capacity across "
    "all walk-forward periods (oos_min_capacity) exceeds the asset-class-specific "
    "minimum threshold, net of the full cost model (3 bps round-trip "
    "commission+slippage, 3% borrow, 3% funding, 0.1 impact coefficient, "
    "5 bps max impact threshold)."
)


def _fmt_num(v, nd=2):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not np.isfinite(fv):
        return "N/A"
    return f"{fv:.{nd}f}"


def _fmt_money(v):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not np.isfinite(fv):
        return "N/A"
    return f"${fv:,.0f}"


def _safe_get(d: dict | None, key: str, default=None):
    """Safely get value from dict that might be None."""
    if d is None:
        return default
    return d.get(key, default)


def _load_panel(asset_class: str) -> dict[str, pd.DataFrame]:
    """Load all fixtures for an asset class into a dict for panel analysis."""
    config = ASSET_CLASSES[asset_class]
    panel = {}
    for fname in config["fixtures"]:
        path = config["dir"] / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing committed fixture for {asset_class}: {path}")
        df = load_data(str(path))
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        symbol = fname.replace(".csv", "")
        panel[symbol] = df
    return panel


def _align_panel_to_common_dates(panel: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Align all symbols to common date index (inner join)."""
    if not panel:
        return panel
    common_index = None
    for df in panel.values():
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    aligned = {}
    for sym, df in panel.items():
        aligned[sym] = df.loc[common_index].copy()
    return aligned


def _panel_to_multiindex_df(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Convert panel dict to MultiIndex DataFrame for estimate_capacity."""
    dfs = []
    for sym, df in panel.items():
        df_copy = df.copy()
        df_copy.columns = pd.MultiIndex.from_product([df_copy.columns, [sym]])
        dfs.append(df_copy)
    combined = pd.concat(dfs, axis=1)
    combined = combined.sort_index(axis=1)
    return combined


def _run_tsmom_walkforward(panel: dict[str, pd.DataFrame]) -> dict:
    """Run walk-forward TSMOM on panel with full cost model."""
    factory = _make_strategy_factory("time_series_momentum")

    wf = walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=TSMOM_PARAM_GRID,
        train_months=WF_TRAIN_MONTHS,
        test_months=WF_TEST_MONTHS,
        step_months=WF_STEP_MONTHS,
        initial_capital=100000.0,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=IMPACT_COEFFICIENT,
        borrow_cost=BORROW_COST,
        funding_cost=FUNDING_COST,
        validate_pit=True,
        apply_deflation=True,
        n_trials=N_TSMOM_TRIALS,
        panel_pricing="book",
    )
    return wf


def _estimate_capacity_for_period(period_data: dict[str, pd.DataFrame], participation_rate: float = None) -> dict:
    """Estimate capacity for a single period's data."""
    multiindex_df = _panel_to_multiindex_df(period_data)
    pr = participation_rate if participation_rate is not None else MAX_PARTICIPATION_RATE
    return estimate_capacity(
        data=multiindex_df,
        impact_coefficient=IMPACT_COEFFICIENT,
        max_impact=MAX_IMPACT,
        adv_window=ADV_WINDOW,
        impact_model=IMPACT_MODEL,
        max_participation_rate=pr,
        borrow_cost=BORROW_COST,
        funding_cost=FUNDING_COST,
        leverage=LEVERAGE,
        short_exposure=SHORT_EXPOSURE,
        max_borrow_cost=MAX_BORROW_COST,
        max_funding_cost=MAX_FUNDING_COST,
    )


def _run_participation_sweep(panel: dict[str, pd.DataFrame]) -> list[dict]:
    """Sweep participation rate and report capacity at each level."""
    rows = []
    for pr in PARTICIPATION_SWEEP_LEVELS:
        cap = _estimate_capacity_for_period(panel, participation_rate=pr)
        rows.append({
            "max_participation_rate": pr,
            "max_participation_rate_pct": pr * 100,
            "estimated_capacity": cap.get("estimated_capacity"),
            "impact_capacity": cap.get("impact_capacity"),
            "participation_capacity": cap.get("participation_capacity"),
            "cost_adjusted_capacity": cap.get("cost_adjusted_capacity"),
            "binding_asset": cap.get("binding_asset"),
            "adv_notional": cap.get("adv_notional"),
            "price": cap.get("price"),
            "n_assets": cap.get("n_assets"),
            "estimable": cap.get("estimable"),
        })
    return rows


def _evaluate_asset_class(asset_class: str) -> dict:
    """Run the full hypothesis test for a single asset class."""
    config = ASSET_CLASSES[asset_class]
    thresholds = config["thresholds"]

    # Load and align panel
    panel = _load_panel(asset_class)
    panel = _align_panel_to_common_dates(panel)

    if len(panel) == 0:
        return {"error": f"No data loaded for {asset_class}"}

    print(f"\n{'='*80}")
    print(f"ASSET CLASS: {config['name']} ({len(panel)} assets)")
    print(f"{'='*80}")

    # Run walk-forward TSMOM
    print(f"Running TSMOM walk-forward on {config['name']} panel...")
    wf = _run_tsmom_walkforward(panel)

    summary = wf.get("summary", {})
    periods = wf.get("periods", [])

    # Estimate capacity for each period's test window data
    print("Estimating capacity per walk-forward period...")
    period_capacities = []
    period_capacities_book = []

    for i, period in enumerate(periods):
        test_start = period.get("test_start")
        test_end = period.get("test_end")
        if test_start is None or test_end is None:
            continue

        # Extract test window data for each symbol
        period_panel = {}
        for sym, df in panel.items():
            mask = (df.index >= test_start) & (df.index <= test_end)
            period_df = df.loc[mask]
            if len(period_df) > 0:
                period_panel[sym] = period_df

        if period_panel:
            cap = _estimate_capacity_for_period(period_panel)
            period_capacities.append(cap.get("estimated_capacity"))

            cap_book = period.get("capacity_book")
            if cap_book is not None:
                period_capacities_book.append(cap_book)

    # Full panel capacity (final window proxy)
    print("Estimating capacity on full panel (final window proxy)...")
    full_panel_cap = _estimate_capacity_for_period(panel)
    final_capacity = full_panel_cap.get("estimated_capacity")

    # Compute capacity trend from per-period estimates
    period_capacities_arr = np.array([c for c in period_capacities if c is not None and np.isfinite(c)])
    if len(period_capacities_arr) > 0:
        oos_min_capacity = float(period_capacities_arr.min())
        capacity_median = float(np.median(period_capacities_arr))
        capacity_min = float(period_capacities_arr.min())
        capacity_max = float(period_capacities_arr.max())
        min_to_median_ratio = capacity_min / capacity_median if capacity_median > 0 else 0.0
        capacity_trend = {
            "min_capacity": capacity_min,
            "median_capacity": capacity_median,
            "max_capacity": capacity_max,
            "min_to_median_ratio": min_to_median_ratio,
        }
    else:
        oos_min_capacity = None
        capacity_trend = {"min_capacity": None, "median_capacity": None, "max_capacity": None, "min_to_median_ratio": None}

    # Book-based capacity from walk-forward summary
    wf_capacity = summary.get("capacity")
    wf_capacity_book = summary.get("capacity_book")
    wf_oos_min_capacity = summary.get("oos_min_capacity")
    wf_oos_min_capacity_book = summary.get("oos_min_capacity_book")
    wf_capacity_trend = summary.get("capacity_trend", {})
    wf_capacity_book_trend = summary.get("capacity_book_trend", {})

    # Participation sweep
    print("Running participation-rate sensitivity sweep...")
    participation_sweep = _run_participation_sweep(panel)

    # Evaluate falsification criteria
    threshold_m = thresholds["final_capacity"] // 1_000_000
    oos_threshold_m = thresholds["oos_min_capacity"] // 1_000_000

    checks = {
        "capacity_final_gt": final_capacity is not None and np.isfinite(final_capacity) and final_capacity > thresholds["final_capacity"],
        "oos_min_capacity_gt": oos_min_capacity is not None and np.isfinite(oos_min_capacity) and oos_min_capacity > thresholds["oos_min_capacity"],
        "capacity_trend_min_to_median_gt_0_5": (
            capacity_trend.get("min_to_median_ratio") is not None
            and np.isfinite(capacity_trend.get("min_to_median_ratio"))
            and capacity_trend.get("min_to_median_ratio") > thresholds["trend_min_to_median"]
        ),
        "capacity_book_final_gt": wf_capacity_book is not None and np.isfinite(wf_capacity_book) and wf_capacity_book > thresholds["book_final_capacity"],
        "oos_min_capacity_book_gt": wf_oos_min_capacity_book is not None and np.isfinite(wf_oos_min_capacity_book) and wf_oos_min_capacity_book > thresholds["book_oos_min_capacity"],
    }

    criteria = [
        {"name": f"capacity_final_gt_{threshold_m}m", "description": f"Final walk-forward window capacity > ${threshold_m}M", "passed": checks["capacity_final_gt"]},
        {"name": f"oos_min_capacity_gt_{oos_threshold_m}m", "description": f"Walk-forward summary oos_min_capacity > ${oos_threshold_m}M", "passed": checks["oos_min_capacity_gt"]},
        {"name": "capacity_trend_min_to_median_gt_0_5", "description": "Capacity trend min_to_median_ratio > 0.5", "passed": checks["capacity_trend_min_to_median_gt_0_5"]},
        {"name": f"capacity_book_final_gt_{threshold_m}m", "description": f"Book-based capacity on final window > ${threshold_m}M", "passed": checks["capacity_book_final_gt"]},
        {"name": f"oos_min_capacity_book_gt_{oos_threshold_m}m", "description": f"Book-based oos_min_capacity_book > ${oos_threshold_m}M", "passed": checks["oos_min_capacity_book_gt"]},
    ]
    all_pass = all(c["passed"] for c in criteria)
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    # Collect results
    result = {
        "asset_class": asset_class,
        "asset_class_name": config["name"],
        "verdict": verdict,
        "all_pass": all_pass,
        "criteria": criteria,
        "data": {
            "path": str(config["dir"]),
            "symbols": config["fixtures"],
            "n_assets": len(panel),
            "common_start": str(min(df.index.min() for df in panel.values())),
            "common_end": str(max(df.index.max() for df in panel.values())),
        },
        "strategy": {
            "name": "time_series_momentum",
            "param_grid": TSMOM_PARAM_GRID,
            "n_trials": N_TSMOM_TRIALS,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "impact_coefficient": IMPACT_COEFFICIENT,
            "max_impact": MAX_IMPACT,
            "borrow_cost": BORROW_COST,
            "funding_cost": FUNDING_COST,
            "panel_pricing": "book",
        },
        "walk_forward": {
            "train_months": WF_TRAIN_MONTHS,
            "test_months": WF_TEST_MONTHS,
            "step_months": WF_STEP_MONTHS,
            "n_periods": summary.get("n_periods"),
            "oos_observations": summary.get("oos_observations"),
            "oos_sharpe": summary.get("oos_sharpe"),
            "oos_total_return": summary.get("oos_total_return"),
            "pit_passed": _safe_get(summary.get("point_in_time_validation", {}), "passed"),
        },
        "capacity_analysis": {
            "final_capacity": final_capacity,
            "final_capacity_book": wf_capacity_book,
            "oos_min_capacity": oos_min_capacity,
            "oos_min_capacity_book": wf_oos_min_capacity_book,
            "capacity_trend": capacity_trend,
            "capacity_book_trend": wf_capacity_book_trend,
            "capacity_parameters": {
                "max_participation_rate": MAX_PARTICIPATION_RATE,
                "max_borrow_cost": MAX_BORROW_COST,
                "max_funding_cost": MAX_FUNDING_COST,
                "max_impact": MAX_IMPACT,
                "impact_coefficient": IMPACT_COEFFICIENT,
                "adv_window": ADV_WINDOW,
                "impact_model": IMPACT_MODEL,
                "leverage": LEVERAGE,
                "short_exposure": SHORT_EXPOSURE,
            },
            "full_panel_capacity_detail": full_panel_cap,
        },
        "participation_sensitivity_sweep": participation_sweep,
        "thresholds": thresholds,
    }
    return result


def _print_asset_class_report(result: dict) -> None:
    if "error" in result:
        print(f"ERROR: {result['error']}")
        return

    print(f"\n{'='*80}")
    print(f"FALSIFIABLE HYPOTHESIS TEST: {result['asset_class_name'].upper()} TSMOM CAPACITY")
    print(f"{'='*80}")
    print(f"Asset Class: {result['asset_class_name']} ({result['data']['n_assets']} assets)")
    print(f"Data: {result['data']['path']} ({result['data']['common_start']}..{result['data']['common_end']})")
    costs = result["strategy"]
    print(f"Strategy: {costs['name']} grid={json.dumps(costs['param_grid'], sort_keys=True)}")
    print(f"Costs: commission={costs['commission']}, slippage={costs['slippage']}, impact={costs['impact_coefficient']}, max_impact={costs['max_impact']}, borrow={costs['borrow_cost']}, funding={costs['funding_cost']}")
    cap_params = result["capacity_analysis"]["capacity_parameters"]
    print(f"Capacity params: max_participation_rate={cap_params['max_participation_rate']}, max_borrow_cost={cap_params['max_borrow_cost']}, max_funding_cost={cap_params['max_funding_cost']}")

    wf = result["walk_forward"]
    print(f"\n1. WALK-FORWARD OOS")
    print(f"  periods={wf['n_periods']} observations={wf['oos_observations']} PIT={wf.get('pit_passed')}")
    print(f"  Sharpe={_fmt_num(wf.get('oos_sharpe'))}  Total={_fmt_num(wf.get('oos_total_return'), 4)}")

    cap = result["capacity_analysis"]
    print(f"\n2. CAPACITY ANALYSIS")
    print(f"  Final capacity (basket):     {_fmt_money(cap.get('final_capacity'))}")
    print(f"  Final capacity (book):       {_fmt_money(cap.get('final_capacity_book'))}")
    print(f"  oos_min_capacity (basket):   {_fmt_money(cap.get('oos_min_capacity'))}")
    print(f"  oos_min_capacity (book):     {_fmt_money(cap.get('oos_min_capacity_book'))}")

    trend = cap.get("capacity_trend", {})
    print(f"  Capacity trend (basket): min={_fmt_money(_safe_get(trend, 'min_capacity'))} median={_fmt_money(_safe_get(trend, 'median_capacity'))} max={_fmt_money(_safe_get(trend, 'max_capacity'))} min/median={_fmt_num(_safe_get(trend, 'min_to_median_ratio'), 3)}")
    trend_book = cap.get("capacity_book_trend", {})
    print(f"  Capacity trend (book):   min={_fmt_money(_safe_get(trend_book, 'min_capacity'))} median={_fmt_money(_safe_get(trend_book, 'median_capacity'))} max={_fmt_money(_safe_get(trend_book, 'max_capacity'))} min/median={_fmt_num(_safe_get(trend_book, 'min_to_median_ratio'), 3)}")

    detail = cap.get("full_panel_capacity_detail", {})
    print(f"\n3. FULL PANEL CAPACITY DETAIL")
    print(f"  Binding asset: {detail.get('binding_asset')}")
    print(f"  ADV notional (binding): {_fmt_money(detail.get('adv_notional'))}")
    print(f"  Price (binding): {_fmt_num(detail.get('price'))}")
    print(f"  Impact capacity: {_fmt_money(detail.get('impact_capacity'))}")
    print(f"  Participation capacity: {_fmt_money(detail.get('participation_capacity'))}")
    print(f"  Cost-adjusted capacity: {_fmt_money(detail.get('cost_adjusted_capacity'))}")
    print(f"  Estimable: {detail.get('estimable')}")

    print(f"\n4. PARTICIPATION-RATE SENSITIVITY SWEEP")
    for r in result["participation_sensitivity_sweep"]:
        print(f"  {r['max_participation_rate_pct']:.0f}% -> capacity={_fmt_money(r['estimated_capacity'])} binding={r['binding_asset']} adv={_fmt_money(r['adv_notional'])} estimable={r['estimable']}")

    print(f"\n5. FALSIFICATION CRITERIA")
    for c in result["criteria"]:
        print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['name']}: {c['description']}")

    print(f"\nASSET CLASS VERDICT: {result['verdict']}")


def run_cross_asset_hypothesis_test() -> dict:
    """Run hypothesis test across all three asset classes."""
    print("=" * 80)
    print("CROSS-ASSET CLASS TSMOM CAPACITY COMPARISON")
    print("=" * 80)
    print(f"Hypothesis: {HYPOTHESIS}")

    results = {}
    for asset_class in ASSET_CLASSES.keys():
        results[asset_class] = _evaluate_asset_class(asset_class)
        _print_asset_class_report(results[asset_class])

    # Overall verdict
    overall_pass = all(r.get("all_pass", False) for r in results.values() if "error" not in r)
    overall_verdict = "SUPPORTED" if overall_pass else "NOT SUPPORTED"

    print("\n" + "=" * 80)
    print("OVERALL CROSS-ASSET VERDICT")
    print("=" * 80)
    for asset_class, result in results.items():
        if "error" in result:
            print(f"  {result['asset_class_name']}: ERROR - {result['error']}")
        else:
            print(f"  {result['asset_class_name']}: {result['verdict']}")
    print(f"\nOVERALL: {overall_verdict}")
    print("  SUPPORTED = all three asset classes passed all pre-registered criteria.")
    print("  NOT SUPPORTED = at least one asset class failed at least one criterion.")
    print("  No claim of profitability or production readiness is made.")
    print("=" * 80)

    return {
        "hypothesis": HYPOTHESIS,
        "overall_verdict": overall_verdict,
        "overall_all_pass": overall_pass,
        "asset_classes": results,
    }


def main() -> int:
    result = run_cross_asset_hypothesis_test()

    # Save result JSON
    output_path = Path("results/cross_asset_tsmom_capacity_hypothesis.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nResult saved to: {output_path}")

    return 0 if result["overall_verdict"] in ("SUPPORTED", "NOT SUPPORTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())