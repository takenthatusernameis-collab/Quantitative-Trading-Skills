#!/usr/bin/env python3
"""
Falsifiable hypothesis test: Sector-ETF Cross-Sectional Momentum Capacity Under Realistic Liquidity Constraints.

HYPOTHESIS (pre-registered, bounded; see NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md):
    The cross-sectional momentum strategy on the committed sector_etf panel
    (9 liquid sector ETFs) has a market-impact-constrained capacity (with 10%
    max participation rate) that exceeds $50M notional on the final
    walk-forward window, AND the worst out-of-sample capacity across all
    walk-forward periods (oos_min_capacity) exceeds $25M notional, net of the
    full cost model (2 bps commission + 1 bps slippage, 3% borrow, 3% funding,
    0.1 impact coefficient, 5 bps max impact threshold).

FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):
    1. Final walk-forward window capacity (impact + participation-rate constrained) > $50M
    2. Walk-forward summary oos_min_capacity > $25M
    3. Capacity trend min_to_median_ratio > 0.5
    4. Book-based capacity on final window > $50M
    5. Book-based oos_min_capacity_book > $25M

This measures CAPACITY/liquidity only. It is not a profitability or
production-readiness test, and a SUPPORTED capacity outcome does not imply a
profitable or production-ready strategy. No held-out evaluation; committed
real fixtures only; no carry proxy / no fabricated data.
"""

from __future__ import annotations

import json
import sys
import warnings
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
    _capacity_trend_from_series,
    validate_point_in_time,
)

# The engine's per-asset PIT screening (walk_forward.py:917-919) probes each
# asset singly, which warns "falling back to rolling quantile momentum".
# That is a diagnostic probe, not the walk-forward signal: the real walk-forward
# runs on the full 9-asset dict (true cross-sectional momentum). Suppress only
# that known-benign message so it is not misread as a signal fallback.
warnings.filterwarnings(
    "ignore",
    message="CrossSectionalMomentum used with single-asset data.*",
)

SECTOR_ETF_FIXTURES = [
    "XLB.csv", "XLE.csv", "XLF.csv", "XLI.csv",
    "XLK.csv", "XLP.csv", "XLU.csv", "XLV.csv", "XLY.csv",
]
SECTOR_ETF_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "sector_etf"

# ETF multiplier = 1 (volume is shares; close is $/share; volume*close = notional).
# No futures contract multipliers apply to ETFs.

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

# Pre-registered CSMOM parameter grid (3 combinations). top/bottom quantile
# held fixed as single-value lists so the only free dimension is lookback.
CSMOM_PARAM_GRID = {"lookback": [63, 126, 252], "top_quantile": [0.4], "bottom_quantile": [0.2]}
N_CSMOM_TRIALS = 3

# Walk-forward window (locked)
WF_TRAIN_MONTHS = 12
WF_TEST_MONTHS = 12
WF_STEP_MONTHS = 12


def _oos_observation_count(periods) -> int:
    """Total OOS bars across walk-forward test windows (derived per period)."""
    total = 0
    for p in periods:
        tr = p.get("test_returns")
        if tr is not None:
            try:
                total += len(tr)
            except TypeError:
                total += 1
    return total

# Capacity sensitivity sweep levels (regression guard)
PARTICIPATION_SWEEP_LEVELS = [0.05, 0.10, 0.15, 0.20]

HYPOTHESIS = (
    "The cross-sectional momentum strategy on the committed sector_etf panel "
    "(9 liquid sector ETFs) has a market-impact-constrained capacity "
    "(with 10% max participation rate) that exceeds $50M notional on the final "
    "walk-forward window, AND the worst out-of-sample capacity across all "
    "walk-forward periods (oos_min_capacity) exceeds $25M notional, net of the "
    "full cost model (2 bps commission + 1 bps slippage, 3% borrow, 3% funding, "
    "0.1 impact coefficient, 5 bps max impact threshold)."
)

CRITERIA = [
    ("capacity_final_gt_50m", "Final walk-forward window capacity (impact + participation-rate constrained) > $50M"),
    ("oos_min_capacity_gt_25m", "Walk-forward summary oos_min_capacity > $25M"),
    ("capacity_trend_min_to_median_gt_0_5", "Capacity trend min_to_median_ratio > 0.5"),
    ("capacity_book_final_gt_50m", "Book-based capacity on final window > $50M"),
    ("oos_min_capacity_book_gt_25m", "Book-based oos_min_capacity_book > $25M"),
]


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


def _load_sector_etf_panel() -> dict[str, pd.DataFrame]:
    """Load all 9 sector ETF fixtures into a dict for panel analysis."""
    panel = {}
    for fname in SECTOR_ETF_FIXTURES:
        path = SECTOR_ETF_DIR / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing committed sector_etf fixture: {path}")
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


def _panel_to_multiindex_df_for_capacity(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Convert panel dict to MultiIndex DataFrame for capacity estimation.

    ETF multiplier is 1: volume is in shares and close is in $/share, so the
    default ADV-notional (volume * close) is already correct. No contract
    multiplier is applied (unlike futures).
    """
    dfs = []
    for sym, df in panel.items():
        df_copy = df.copy()
        df_copy.columns = pd.MultiIndex.from_product([df_copy.columns, [sym]])
        dfs.append(df_copy)
    combined = pd.concat(dfs, axis=1)
    combined = combined.sort_index(axis=1)
    return combined


def _run_csmom_walkforward(panel: dict[str, pd.DataFrame]) -> dict:
    """Run walk-forward CSMOM on panel with full cost model."""
    factory = _make_strategy_factory("cross_sectional_momentum")

    wf = walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=CSMOM_PARAM_GRID,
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
        n_trials=N_CSMOM_TRIALS,
        panel_pricing="book",
    )
    return wf


def _estimate_capacity_for_period(period_data: dict[str, pd.DataFrame], participation_rate: float = None) -> dict:
    """Estimate capacity for a single period's data (ETF multiplier = 1)."""
    multiindex_df = _panel_to_multiindex_df_for_capacity(period_data)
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


def run_hypothesis_test() -> dict:
    # Load and align sector_etf panel
    panel = _load_sector_etf_panel()
    panel = _align_panel_to_common_dates(panel)

    # Run walk-forward CSMOM
    print("Running CSMOM walk-forward on sector_etf panel...")
    wf = _run_csmom_walkforward(panel)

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

    # Full panel capacity (final window = last period's data, or full panel as proxy)
    print("Estimating capacity on full panel (final window proxy)...")
    full_panel_cap = _estimate_capacity_for_period(panel)
    final_capacity = full_panel_cap.get("estimated_capacity")

    # Compute capacity trend and oos_min_capacity from per-period estimates (ETF multiplier=1)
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

    # Book-based capacity from walk-forward summary (these don't have contract multipliers applied;
    # for ETFs multiplier=1 so this is correct)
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
    checks = {
        "capacity_final_gt_50m": final_capacity is not None and np.isfinite(final_capacity) and final_capacity > 50_000_000,
        "oos_min_capacity_gt_25m": oos_min_capacity is not None and np.isfinite(oos_min_capacity) and oos_min_capacity > 25_000_000,
        "capacity_trend_min_to_median_gt_0_5": (
            capacity_trend.get("min_to_median_ratio") is not None
            and np.isfinite(capacity_trend.get("min_to_median_ratio"))
            and capacity_trend.get("min_to_median_ratio") > 0.5
        ),
        "capacity_book_final_gt_50m": wf_capacity_book is not None and np.isfinite(wf_capacity_book) and wf_capacity_book > 50_000_000,
        "oos_min_capacity_book_gt_25m": wf_oos_min_capacity_book is not None and np.isfinite(wf_oos_min_capacity_book) and wf_oos_min_capacity_book > 25_000_000,
    }

    criteria = [
        {"name": name, "description": desc, "passed": checks[name]}
        for name, desc in CRITERIA
    ]
    all_pass = all(c["passed"] for c in criteria)
    verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

    # Collect results
    result = {
        "hypothesis": HYPOTHESIS,
        "verdict": verdict,
        "all_pass": all_pass,
        "criteria": criteria,
        "data": {
            "path": str(SECTOR_ETF_DIR),
            "symbols": SECTOR_ETF_FIXTURES,
            "n_assets": len(panel),
            "common_start": str(min(df.index.min() for df in panel.values())),
            "common_end": str(max(df.index.max() for df in panel.values())),
        },
        "strategy": {
            "name": "cross_sectional_momentum",
            "param_grid": CSMOM_PARAM_GRID,
            "n_trials": N_CSMOM_TRIALS,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "impact_coefficient": IMPACT_COEFFICIENT,
            "max_impact": MAX_IMPACT,
            "borrow_cost": BORROW_COST,
            "funding_cost": FUNDING_COST,
            "panel_pricing": "book",
            "contract_multiplier": 1.0,
        },
        "walk_forward": {
            "train_months": WF_TRAIN_MONTHS,
            "test_months": WF_TEST_MONTHS,
            "step_months": WF_STEP_MONTHS,
            "n_periods": summary.get("n_periods"),
            "oos_observations": _oos_observation_count(periods),
            "oos_sharpe": summary.get("oos_sharpe"),
            # This engine version exposes total_oos_return (not oos_total_return) at
            # the summary top level; pit_passed is not carried there, so validate
            # the actual aligned panel directly (deterministic, cheap).
            "oos_total_return": summary.get("total_oos_return"),
            "pit_passed": (validate_point_in_time(_panel_to_multiindex_df_for_capacity(panel)).get("passed")),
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
    }
    return result


def _print_report(result: dict) -> None:
    print("=" * 80)
    print("FALSIFIABLE HYPOTHESIS TEST: SECTOR-ETF CROSS-SECTIONAL MOMENTUM CAPACITY / LIQUIDITY")
    print("=" * 80)
    print(f"Hypothesis: {result['hypothesis']}")
    print(f"Data: {result['data']['path']} ({result['data']['n_assets']} assets, {result['data']['common_start']}..{result['data']['common_end']})")
    costs = result["strategy"]
    print(f"Strategy: {costs['name']} grid={json.dumps(costs['param_grid'], sort_keys=True)}")
    print(f"Costs: commission={costs['commission']}, slippage={costs['slippage']}, impact={costs['impact_coefficient']}, max_impact={costs['max_impact']}, borrow={costs['borrow_cost']}, funding={costs['funding_cost']}")
    print(f"Capacity params: max_participation_rate={result['capacity_analysis']['capacity_parameters']['max_participation_rate']}, max_borrow_cost={result['capacity_analysis']['capacity_parameters']['max_borrow_cost']}, max_funding_cost={result['capacity_analysis']['capacity_parameters']['max_funding_cost']}")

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
    print(f"  Capacity trend (basket): min={_fmt_money(trend.get('min_capacity'))} median={_fmt_money(trend.get('median_capacity'))} max={_fmt_money(trend.get('max_capacity'))} min/median={_fmt_num(trend.get('min_to_median_ratio'), 3)}")
    trend_book = cap.get("capacity_book_trend", {})
    print(f"  Capacity trend (book):   min={_fmt_money(trend_book.get('min_capacity'))} median={_fmt_money(trend_book.get('median_capacity'))} max={_fmt_money(trend_book.get('max_capacity'))} min/median={_fmt_num(trend_book.get('min_to_median_ratio'), 3)}")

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

    print("\n" + "=" * 80)
    print(f"VERDICT: {result['verdict']}")
    print("  SUPPORTED = all pre-registered criteria passed on this sample/configuration.")
    print("  NOT SUPPORTED = at least one criterion failed; this is a falsification outcome.")
    print("  CAPACITY ONLY: not a profitability or production-readiness claim.")
    print("=" * 80)


def main() -> int:
    result = run_hypothesis_test()
    _print_report(result)

    # Save result JSON
    output_path = Path("results/sector_etf_csmom_capacity_hypothesis.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nResult saved to: {output_path}")

    return 0 if result["verdict"] in ("SUPPORTED", "NOT SUPPORTED") else 1


if __name__ == "__main__":
    raise SystemExit(main())