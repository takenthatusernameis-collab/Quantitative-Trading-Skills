#!/usr/bin/env python3
"""
Impact-model sensitivity for CSMOM capacity on `sector_etf`.

PRE-REGISTRATION (locked before measurement; see
NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY.md):
    Nine-arm full factorial over impact_coefficient x max_impact on the
    committed sector_etf panel (9 sector ETFs), holding the CSMOM grid,
    cost model, walk-forward, and all other capacity parameters fixed.
    Arm A5 (0.10 / 5 bps) reproduces the session-301 locked configuration
    exactly and is the internal consistency check.

QUESTION: is the session-301 impact-binding / NOT SUPPORTED conclusion
robust to impact-model tightness, or is ~$19M capacity an artifact of the
0.1 coefficient / 5 bps max impact?

This measures CAPACITY/liquidity robustness only. It is not a profitability
or production-readiness test, and a SUPPORTED/ROBUST capacity outcome does
not imply a profitable or production-ready strategy. No held-out evaluation;
committed real fixtures only; no carry proxy / no fabricated data. Not a
V-number; the 65/65 falsification chain is unchanged.

Each arm re-runs the full pipeline (walk-forward + per-period capacity
estimation + full-panel capacity detail + participation sweep) with that
arm's impact parameters, because the engine's book-mode max_impact block
scales positions by (max_impact * ADV) / (equity * impact_coefficient)
(walk_forward.py:3919), so the impact model affects both backtest
positions and the capacity estimate.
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
BORROW_COST = 0.03    # 3%/yr on short legs
FUNDING_COST = 0.03   # 3%/yr on gross exposure > 1x
MAX_PARTICIPATION_RATE = 0.10  # 10% of ADV per trade (fixed across arms)
MAX_BORROW_COST = 0.05  # 5%/yr cap on borrow cost drag
MAX_FUNDING_COST = 0.03  # 3%/yr cap on funding cost drag
LEVERAGE = 1.0
SHORT_EXPOSURE = 0.5
ADV_WINDOW = 20
IMPACT_MODEL = "linear"

# Pre-registered CSMOM parameter grid (3 combinations).
CSMOM_PARAM_GRID = {"lookback": [63, 126, 252], "top_quantile": [0.4], "bottom_quantile": [0.2]}
N_CSMOM_TRIALS = 3

# Walk-forward window (locked)
WF_TRAIN_MONTHS = 12
WF_TEST_MONTHS = 12
WF_STEP_MONTHS = 12

# Impact grid (locked before measurement): full factorial, 9 arms.
# A5 (0.10 / 0.0005) is the session-301 baseline.
IMPACT_GRID = [
    ("A1", 0.05, 0.00025),
    ("A2", 0.05, 0.0005),
    ("A3", 0.05, 0.0010),
    ("A4", 0.10, 0.00025),
    ("A5", 0.10, 0.0005),
    ("A6", 0.10, 0.0010),
    ("A7", 0.20, 0.00025),
    ("A8", 0.20, 0.0005),
    ("A9", 0.20, 0.0010),
]
BASELINE_ARM = "A5"

# Capacity sensitivity sweep levels (regression guard, per arm)
PARTICIPATION_SWEEP_LEVELS = [0.05, 0.10, 0.15, 0.20]

# Pre-registered thresholds (identical to session 301 for cross-arm comparability)
CAPACITY_FINAL_THRESHOLD = 50_000_000
CAPACITY_OOS_MIN_THRESHOLD = 25_000_000
TREND_MIN_TO_MEDIAN_THRESHOLD = 0.5

BASELINE_FINAL_CAPACITY = 18_944_129
BASELINE_OOS_MIN_CAPACITY = 11_040_228
BASELINE_TREND_RATIO = 0.790

HYPOTHESIS = (
    "The cross-sectional momentum strategy on the committed sector_etf panel "
    "(9 liquid sector ETFs) has an impact-binding, capacity-below-threshold "
    "conclusion that is robust across the pre-registered impact_coefficient x "
    "max_impact grid (A1-A9), with arm A5 (0.10 / 5 bps) reproducing the "
    "session-301 locked configuration exactly."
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


def _load_sector_etf_panel() -> dict[str, pd.DataFrame]:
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
    if not panel:
        return panel
    common_index = None
    for df in panel.values():
        common_index = df.index if common_index is None else common_index.intersection(df.index)
    common_index = common_index.sort_values()
    return {sym: df.loc[common_index].copy() for sym, df in panel.items()}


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


def _run_csmom_walkforward(panel: dict[str, pd.DataFrame], impact_coefficient: float, max_impact: float) -> dict:
    factory = _make_strategy_factory("cross_sectional_momentum")
    return walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=CSMOM_PARAM_GRID,
        train_months=WF_TRAIN_MONTHS,
        test_months=WF_TEST_MONTHS,
        step_months=WF_STEP_MONTHS,
        initial_capital=100000.0,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=impact_coefficient,
        max_impact=max_impact,
        borrow_cost=BORROW_COST,
        funding_cost=FUNDING_COST,
        validate_pit=True,
        apply_deflation=True,
        n_trials=N_CSMOM_TRIALS,
        panel_pricing="book",
    )


def _estimate_capacity_for_period(period_data: dict[str, pd.DataFrame], impact_coefficient: float, max_impact: float, participation_rate: float = None) -> dict:
    multiindex_df = _panel_to_multiindex_df_for_capacity(period_data)
    pr = participation_rate if participation_rate is not None else MAX_PARTICIPATION_RATE
    return estimate_capacity(
        data=multiindex_df,
        impact_coefficient=impact_coefficient,
        max_impact=max_impact,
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


def _run_participation_sweep(panel: dict[str, pd.DataFrame], impact_coefficient: float, max_impact: float) -> list[dict]:
    rows = []
    for pr in PARTICIPATION_SWEEP_LEVELS:
        cap = _estimate_capacity_for_period(panel, impact_coefficient, max_impact, participation_rate=pr)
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


def _oos_observation_count(periods) -> int:
    total = 0
    for p in periods:
        tr = p.get("test_returns")
        if tr is not None:
            try:
                total += len(tr)
            except TypeError:
                total += 1
    return total


def run_arm(panel: dict[str, pd.DataFrame], arm_id: str, impact_coefficient: float, max_impact: float) -> dict:
    print(f"\n{'='*70}")
    print(f"ARM {arm_id}: impact_coefficient={impact_coefficient}, max_impact={max_impact} ({max_impact*1e4:.1f} bps)")
    print(f"{'='*70}")

    wf = _run_csmom_walkforward(panel, impact_coefficient, max_impact)
    summary = wf.get("summary", {})
    periods = wf.get("periods", [])

    # Capacity per walk-forward period test window
    period_capacities = []
    for period in periods:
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
            cap = _estimate_capacity_for_period(period_panel, impact_coefficient, max_impact)
            period_capacities.append(cap.get("estimated_capacity"))

    # Full-panel capacity (final window proxy)
    full_panel_cap = _estimate_capacity_for_period(panel, impact_coefficient, max_impact)
    final_capacity = full_panel_cap.get("estimated_capacity")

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

    wf_capacity_book = summary.get("capacity_book")
    wf_oos_min_capacity_book = summary.get("oos_min_capacity_book")
    wf_capacity_trend = summary.get("capacity_trend", {})
    wf_capacity_book_trend = summary.get("capacity_book_trend", {})

    # Participation sweep
    participation_sweep = _run_participation_sweep(panel, impact_coefficient, max_impact)

    pit = validate_point_in_time(_panel_to_multiindex_df_for_capacity(panel)).get("passed")

    arm_result = {
        "arm": arm_id,
        "impact_coefficient": impact_coefficient,
        "max_impact": max_impact,
        "max_impact_bps": max_impact * 1e4,
        "is_baseline": arm_id == BASELINE_ARM,
        "walk_forward": {
            "n_periods": summary.get("n_periods"),
            "oos_observations": _oos_observation_count(periods),
            "oos_sharpe": summary.get("oos_sharpe"),
            "oos_total_return": summary.get("total_oos_return"),
            "pit_passed": pit,
        },
        "capacity_analysis": {
            "final_capacity": final_capacity,
            "final_capacity_book": wf_capacity_book,
            "oos_min_capacity": oos_min_capacity,
            "oos_min_capacity_book": wf_oos_min_capacity_book,
            "capacity_trend": capacity_trend,
            "capacity_book_trend": wf_capacity_book_trend,
            "full_panel_capacity_detail": full_panel_cap,
        },
        "participation_sensitivity_sweep": participation_sweep,
    }
    return arm_result


def _arm_checks(arm: dict) -> dict:
    ca = arm["capacity_analysis"]
    fp = ca.get("full_panel_capacity_detail", {})
    trend = ca.get("capacity_trend", {}) or {}
    final = ca.get("final_capacity")
    oos_min = ca.get("oos_min_capacity")
    impact_cap = fp.get("impact_capacity")
    participation_cap = fp.get("participation_capacity")
    trend_ratio = trend.get("min_to_median_ratio")
    # Baseline reproduces session 301: compare whole-dollar rounded values
    # (the session-301 artifact reports whole dollars) within float tolerance.
    baseline_repro = (
        arm["is_baseline"]
        and final is not None and np.isfinite(final)
        and round(float(final)) == BASELINE_FINAL_CAPACITY
        and oos_min is not None and np.isfinite(oos_min)
        and round(float(oos_min)) == BASELINE_OOS_MIN_CAPACITY
        and trend_ratio is not None and np.isfinite(trend_ratio)
        and round(float(trend_ratio), 3) == BASELINE_TREND_RATIO
        and fp.get("binding_asset") == "XLB"
        and impact_cap is not None and participation_cap is not None
        and float(impact_cap) < float(participation_cap)
    ) if arm["is_baseline"] else None
    return {
        "c1_baseline_reproduces_session301": baseline_repro,
        "c2_impact_binds_every_arm": (
            impact_cap is not None and participation_cap is not None
            and np.isfinite(impact_cap) and np.isfinite(participation_cap)
            and float(impact_cap) < float(participation_cap)
        ),
        "c3_not_supported_every_arm": (
            final is not None and np.isfinite(final) and float(final) <= CAPACITY_FINAL_THRESHOLD
        ),
        "c4_oos_min_below_25m_every_arm": (
            oos_min is not None and np.isfinite(oos_min) and float(oos_min) <= CAPACITY_OOS_MIN_THRESHOLD
        ),
    }


def _monotonicity_checks(arms: list[dict]) -> dict:
    """Adjacent-arm monotonicity: capacity non-increasing in impact_coefficient
    at fixed max_impact; non-decreasing in max_impact at fixed impact_coefficient."""
    by_coef = {}
    by_cap = {}
    for a in arms:
        ca = a["capacity_analysis"]
        final = ca.get("final_capacity")
        by_coef.setdefault(a["max_impact"], []).append((a["impact_coefficient"], final))
        by_cap.setdefault(a["impact_coefficient"], []).append((a["max_impact"], final))
    coef_ok = True
    cap_ok = True
    details = []
    for cap_level, pairs in by_coef.items():
        pairs = sorted(pairs, key=lambda x: x[0])  # ascending coefficient
        for (c1, v1), (c2, v2) in zip(pairs, pairs[1:]):
            ok = (v1 is None or v2 is None) or (float(v1) >= float(v2))  # higher coef -> lower/equal capacity
            coef_ok = coef_ok and ok
            details.append({"dimension": "impact_coefficient", "fixed": f"max_impact={cap_level}", "from": c1, "to": c2, "from_cap": v1, "to_cap": v2, "non_increasing": ok})
    for coef_level, pairs in by_cap.items():
        pairs = sorted(pairs, key=lambda x: x[0])  # ascending max_impact
        for (m1, v1), (m2, v2) in zip(pairs, pairs[1:]):
            ok = (v1 is None or v2 is None) or (float(v1) <= float(v2))  # higher max_impact -> higher/equal capacity
            cap_ok = cap_ok and ok
            details.append({"dimension": "max_impact", "fixed": f"impact_coefficient={coef_level}", "from": m1, "to": m2, "from_cap": v1, "to_cap": v2, "non_decreasing": ok})
    return {"c5_monotonicity": coef_ok and cap_ok, "details": details}


def run_grid(panel: dict[str, pd.DataFrame]) -> dict:
    arms = []
    for arm_id, impact_coefficient, max_impact in IMPACT_GRID:
        arm = run_arm(panel, arm_id, impact_coefficient, max_impact)
        arm["checks"] = _arm_checks(arm)
        arms.append(arm)

    mono = _monotonicity_checks(arms)

    # Aggregate verdict
    all_checks_pass = True
    per_arm_verdict = {}
    for arm in arms:
        checks = arm["checks"]
        relevant = [v for k, v in checks.items() if v is not None and k != "c1_baseline_reproduces_session301"]
        baseline_ok = checks.get("c1_baseline_reproduces_session301") if arm["is_baseline"] else True
        arm_pass = baseline_ok and all(relevant)
        per_arm_verdict[arm["arm"]] = "PASS" if arm_pass else "FAIL"
        all_checks_pass = all_checks_pass and arm_pass
    all_checks_pass = all_checks_pass and mono["c5_monotonicity"]

    verdict = "ROBUST" if all_checks_pass else "NOT ROBUST"

    return {
        "hypothesis": HYPOTHESIS,
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY.md",
        "base_experiment": "NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_CAPACITY.md / results/cross_asset_tsmom_capacity_hypothesis.json",
        "verdict": verdict,
        "all_checks_pass": all_checks_pass,
        "criteria": {
            "c1_baseline_reproduces_session301": "Baseline arm A5 (0.10 / 5 bps) reproduces session 301 exactly (final $18,944,129; oos_min $11,040,228; trend 0.790; XLB binding; impact binds)",
            "c2_impact_binds_every_arm": "impact_capacity < participation_capacity at every arm (constraint never shifts to participation/liquidity)",
            "c3_not_supported_every_arm": "final basket capacity <= $50M at every arm (NOT SUPPORTED holds everywhere)",
            "c4_oos_min_below_25m_every_arm": "oos_min basket capacity <= $25M at every arm",
            "c5_monotonicity": "capacity non-increasing in impact_coefficient at fixed max_impact; non-decreasing in max_impact at fixed coefficient",
        },
        "per_arm_checks": per_arm_verdict,
        "monotonicity": mono,
        "data": {
            "path": str(SECTOR_ETF_DIR),
            "symbols": SECTOR_ETF_FIXTURES,
            "n_assets": len(panel),
            "common_start": str(min(df.index.min() for df in panel.values())),
            "common_end": str(max(df.index.max() for df in panel.values())),
        },
        "fixed_parameters": {
            "strategy": "cross_sectional_momentum",
            "param_grid": CSMOM_PARAM_GRID,
            "n_trials": N_CSMOM_TRIALS,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "borrow_cost": BORROW_COST,
            "funding_cost": FUNDING_COST,
            "panel_pricing": "book",
            "contract_multiplier": 1.0,
            "max_participation_rate": MAX_PARTICIPATION_RATE,
            "adv_window": ADV_WINDOW,
            "impact_model": IMPACT_MODEL,
            "leverage": LEVERAGE,
            "short_exposure": SHORT_EXPOSURE,
            "max_borrow_cost": MAX_BORROW_COST,
            "max_funding_cost": MAX_FUNDING_COST,
            "walk_forward": {"train_months": WF_TRAIN_MONTHS, "test_months": WF_TEST_MONTHS, "step_months": WF_STEP_MONTHS},
            "thresholds": {
                "capacity_final_gt": CAPACITY_FINAL_THRESHOLD,
                "capacity_oos_min_gt": CAPACITY_OOS_MIN_THRESHOLD,
                "trend_min_to_median_gt": TREND_MIN_TO_MEDIAN_THRESHOLD,
            },
        },
        "arms": arms,
        "participation_sweep_levels": PARTICIPATION_SWEEP_LEVELS,
    }


def _print_report(result: dict) -> None:
    print("\n" + "=" * 80)
    print("IMPACT-MODEL SENSITIVITY: CSMOM CAPACITY ON sector_etf (ARMS A1-A9)")
    print("=" * 80)
    print(f"Pre-registration: {result['pre_registration']}")
    print(f"Data: {result['data']['path']} ({result['data']['n_assets']} assets, {result['data']['common_start']}..{result['data']['common_end']})")
    fp = result["fixed_parameters"]
    print(f"Fixed: strategy={fp['strategy']} grid={json.dumps(fp['param_grid'], sort_keys=True)}")
    print(f"Costs: commission={fp['commission']}, slippage={fp['slippage']}, borrow={fp['borrow_cost']}, funding={fp['funding_cost']}")
    print(f"Fixed capacity: max_participation={fp['max_participation_rate']}, adv_window={fp['adv_window']}, model={fp['impact_model']}, leverage={fp['leverage']}, short={fp['short_exposure']}")
    print(f"WF: train={fp['walk_forward']['train_months']}m / test={fp['walk_forward']['test_months']}m / step={fp['walk_forward']['step_months']}m")
    print(f"Thresholds: final > ${fp['thresholds']['capacity_final_gt']:,}, oos_min > ${fp['thresholds']['capacity_oos_min_gt']:,}, trend min/median > {fp['thresholds']['trend_min_to_median_gt']}")

    print(f"\nPer-arm results (baseline A5 = session-301 locked config):")
    print(f"{'Arm':<5} {'coef':<6} {'maxImp(bps)':<12} {'finalCap':<16} {'oosMin':<16} {'trend':<8} {'binding':<8} {'impactCap':<16} {'partCap':<16} {'OOSsharpe':<10} {'PIT':<5} {'check'}")
    for a in result["arms"]:
        ca = a["capacity_analysis"]
        fpdet = ca.get("full_panel_capacity_detail", {})
        trend = ca.get("capacity_trend", {}) or {}
        wf = a["walk_forward"]
        print(f"{a['arm']:<5} {a['impact_coefficient']:<6} {a['max_impact_bps']:<12.1f} "
              f"{_fmt_money(ca.get('final_capacity')):<16} {_fmt_money(ca.get('oos_min_capacity')):<16} "
              f"{_fmt_num(trend.get('min_to_median_ratio'),3):<8} {str(fpdet.get('binding_asset')):<8} "
              f"{_fmt_money(fpdet.get('impact_capacity')):<16} {_fmt_money(fpdet.get('participation_capacity')):<16} "
              f"{_fmt_num(wf.get('oos_sharpe')):<10} {str(wf.get('pit_passed')):<5} {result['per_arm_checks'][a['arm']]}")

    print(f"\nBaseline consistency (c1): A5 == session 301? "
          f"{result['per_arm_checks']['A5']} (final {_fmt_money(result['arms'][4]['capacity_analysis']['final_capacity'])}, "
          f"oos_min {_fmt_money(result['arms'][4]['capacity_analysis']['oos_min_capacity'])}, "
          f"trend {_fmt_num(result['arms'][4]['capacity_analysis']['capacity_trend']['min_to_median_ratio'],3)})")

    print(f"\nCriteria:")
    for name, desc in result["criteria"].items():
        arm_passes = all(result["per_arm_checks"][arm] for arm in result["per_arm_checks"]) if name == "c5_monotonicity" else None
        print(f"  [{'PASS' if result['all_checks_pass'] else 'FAIL'}] {name}: {desc}")

    print(f"\nMonotonicity detail:")
    for d in result["monotonicity"]["details"]:
        print(f"  {d['dimension']} (fixed {d['fixed']}): {d['from']}->{d['to']} | cap {_fmt_money(d['from_cap'])} -> {_fmt_money(d['to_cap'])} | {'OK' if d['non_increasing'] or d['non_decreasing'] else 'VIOLATED'}")

    print("\n" + "=" * 80)
    print(f"VERDICT: {result['verdict']}")
    print("  ROBUST    = all pre-registered criteria pass across the grid; the impact-binding NOT SUPPORTED")
    print("              conclusion is not an artifact of the 0.1 / 5 bps configuration.")
    print("  NOT ROBUST= any criterion fails (e.g., a looser impact model crosses $50M or shifts the binding")
    print("              constraint); the session-301 conclusion is configuration-sensitive.")
    print("  CAPACITY ONLY: not a profitability or production-readiness claim; not a V-number.")
    print("=" * 80)


def main() -> int:
    panel = _load_sector_etf_panel()
    panel = _align_panel_to_common_dates(panel)

    result = run_grid(panel)

    # Save result JSON
    output_path = Path("results/cross_asset_tsmom_capacity_impact_sensitivity.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nResult saved to: {output_path}")

    return 0 if result["verdict"] in ("ROBUST", "NOT ROBUST") else 1


if __name__ == "__main__":
    raise SystemExit(main())
