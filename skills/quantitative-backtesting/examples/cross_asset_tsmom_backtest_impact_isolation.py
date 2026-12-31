#!/usr/bin/env python3
"""
Cross-asset TSMOM backtest-impact isolation sensitivity.

PRE-REGISTRATION (locked before measurement; see
PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md):
    Nine-arm full factorial over impact_coefficient x max_impact on each of
    the three committed real panels (sector ETFs 9, index ETFs 6, large-cap 10),
    with the TSMOM walk-forward BACKTEST RECOMPUTED per arm at that arm's
    impact parameters (panel_pricing="book", max_impact cap active), rather
    than held fixed at the committed base (0.10 / 5 bps) as in the completed
    fixed-backtest sensitivity. Arm A5 (0.10 / 5 bps) is the committed base
    case and must reproduce results/cross_asset_tsmom_capacity_hypothesis.json
    exactly and match the fixed-backtest record's A5 arm.

QUESTION: is the committed impact-binding / NOT SUPPORTED conclusion robust
when the walk-forward backtest itself responds to impact-model tightness, or
is the recorded capacity an artifact of holding the backtest fixed at 0.10 /
5 bps?

This measures CAPACITY/liquidity isolation robustness only. It is not a
profitability or production-readiness test, and an ISOLATION ROBUST capacity
outcome does not imply a profitable or production-ready strategy. No held-out
evaluation; committed real fixtures only; no carry proxy / no fabricated data.
Not a V-number. The committed NOT SUPPORTED verdict is never changed.
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import load_data  # noqa: E402
from walk_forward import (  # noqa: E402
    walk_forward_analysis,
    _make_strategy_factory,
    estimate_capacity,
)

# The engine's per-asset PIT screening (walk_forward.py:917-919) probes each
# asset singly, which warns "falling back to rolling quantile momentum".
# That is a diagnostic probe, not the walk-forward signal: the real walk-forward
# runs on the full panel (true time-series momentum). Suppress only that
# known-benign message so it is not misread as a signal fallback.
warnings.filterwarnings(
    "ignore",
    message="TimeSeriesMomentum used with single-asset data.*",
)

# Asset class panel definitions (FX excluded - no volume data).
ASSET_CLASSES = {
    "sector_etf": {
        "name": "Sector ETFs",
        "dir": "skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf",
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
        "dir": "skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real",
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
        "dir": "skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real",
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

# Shared cost settings (locked from the committed cross-asset base experiment).
COMMISSION = 0.0002   # 2 bps
SLIPPAGE = 0.0001     # 1 bps
BORROW_COST = 0.03    # 3%/yr on short legs
FUNDING_COST = 0.03   # 3%/yr on gross exposure > 1x
MAX_PARTICIPATION_RATE = 0.10  # 10% of ADV per trade
MAX_BORROW_COST = 0.05  # 5%/yr cap on borrow cost drag
MAX_FUNDING_COST = 0.03  # 3%/yr cap on funding cost drag
LEVERAGE = 1.0
SHORT_EXPOSURE = 0.5
ADV_WINDOW = 20
IMPACT_MODEL = "linear"

# Pre-registered TSMOM parameter grid (6 combinations).
TSMOM_PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True, False]}
N_TSMOM_TRIALS = 6

# Walk-forward window (locked).
WF_TRAIN_MONTHS = 12
WF_TEST_MONTHS = 12
WF_STEP_MONTHS = 12

# Capacity sensitivity sweep levels (regression guard, per arm).
PARTICIPATION_SWEEP_LEVELS = [0.05, 0.10, 0.15, 0.20]

# Pre-registered impact grid (locked before measurement): full factorial, 9 arms.
# A5 (0.10 / 0.0005) is the committed base case.
IMPACT_GRID = [
    ("A1", 0.05, 0.0003),
    ("A2", 0.05, 0.0005),
    ("A3", 0.05, 0.0010),
    ("A4", 0.10, 0.0003),
    ("A5", 0.10, 0.0005),
    ("A6", 0.10, 0.0010),
    ("A7", 0.20, 0.0003),
    ("A8", 0.20, 0.0005),
    ("A9", 0.20, 0.0010),
]
BASELINE_ARM = "A5"
BASELINE_COEFFICIENT = 0.10
BASELINE_MAX_IMPACT = 0.0005

# Tolerance for A5 base-reproduction and A5 walk-forward match to the fixed
# backtest record (same deterministic computation -> bit-identical expected).
CLOSE_RTOL = 1e-12
CLOSE_ATOL = 1e-6

BASE_RESULT_PATH = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
FIXED_RECORD_PATH = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_impact_sensitivity"
    / "record.json"
)
DEFAULT_OUTPUT_DIR = (
    REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation"
)

HYPOTHESIS = (
    "The cross-asset class TSMOM capacity conclusion recorded in "
    "results/cross_asset_tsmom_capacity_hypothesis.json (all three classes "
    "NOT SUPPORTED, impact-binding) remains an ISOLATION ROBUST capacity "
    "conclusion when the walk-forward backtest is recomputed at each arm's "
    "impact_coefficient x max_impact (9 arms x 3 classes = 27 arm-runs), with "
    "arm A5 (0.10 / 5 bps) reproducing the committed JSON per class and "
    "matching the completed fixed-backtest record's A5 arm."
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


def _close(actual, expected, rtol=CLOSE_RTOL, atol=CLOSE_ATOL):
    if actual is None or expected is None:
        return actual is expected
    try:
        return bool(np.isclose(float(actual), float(expected), rtol=rtol, atol=atol))
    except Exception:
        return False


def _load_panel(asset_class: str) -> dict[str, pd.DataFrame]:
    config = ASSET_CLASSES[asset_class]
    panel = {}
    for fname in config["fixtures"]:
        path = REPO_ROOT / config["dir"] / fname
        if not path.exists():
            raise FileNotFoundError(f"Missing committed fixture for {asset_class}: {path}")
        df = load_data(str(path))
        if not isinstance(df.index, pd.DatetimeIndex):
            df.index = pd.to_datetime(df.index)
        df = df.sort_index()
        panel[fname.replace(".csv", "")] = df
    return panel


def _align_panel_to_common_dates(panel: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    if not panel:
        return panel
    common_index = None
    for df in panel.values():
        common_index = df.index if common_index is None else common_index.intersection(df.index)
    common_index = common_index.sort_values()
    return {sym: df.loc[common_index].copy() for sym, df in panel.items()}


def _panel_to_multiindex_df(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    dfs = []
    for sym, df in panel.items():
        df_copy = df.copy()
        df_copy.columns = pd.MultiIndex.from_product([df_copy.columns, [sym]])
        dfs.append(df_copy)
    combined = pd.concat(dfs, axis=1)
    combined = combined.sort_index(axis=1)
    return combined


def _run_tsmom_walkforward(
    panel: dict[str, pd.DataFrame],
    impact_coefficient: float,
    max_impact: float,
) -> dict:
    """Walk-forward recomputed at the arm's impact parameters.

    Unlike the fixed-backtest sensitivity, the backtest itself runs at
    (impact_coefficient, max_impact) with panel_pricing="book", so the
    book-mode max_impact position cap is active and OOS Sharpe / book capacity
    / book trend vary per arm. This is the quantity under test: does
    recomputing the backtest change the capacity conclusion?
    """
    factory = _make_strategy_factory("time_series_momentum")
    return walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=TSMOM_PARAM_GRID,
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
        n_trials=N_TSMOM_TRIALS,
        panel_pricing="book",
    )


def _estimate_capacity_for_period(
    period_data: dict[str, pd.DataFrame],
    impact_coefficient: float,
    max_impact: float,
    participation_rate: float | None = None,
) -> dict:
    multiindex_df = _panel_to_multiindex_df(period_data)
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


def _run_participation_sweep(
    panel: dict[str, pd.DataFrame],
    impact_coefficient: float,
    max_impact: float,
) -> list[dict]:
    rows = []
    for pr in PARTICIPATION_SWEEP_LEVELS:
        cap = _estimate_capacity_for_period(
            panel, impact_coefficient, max_impact, participation_rate=pr
        )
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


def _load_committed_baselines() -> dict[str, dict]:
    committed = json.loads(BASE_RESULT_PATH.read_text(encoding="utf-8"))
    baselines = {}
    for asset_class, entry in committed["asset_classes"].items():
        ca = entry["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        baselines[asset_class] = {
            "final_capacity": ca["final_capacity"],
            "oos_min_capacity": ca["oos_min_capacity"],
            "trend_ratio": ca["capacity_trend"]["min_to_median_ratio"],
            "final_capacity_book": ca["final_capacity_book"],
            "oos_min_capacity_book": ca["oos_min_capacity_book"],
            "book_trend_n_periods": ca["capacity_book_trend"]["n_periods"],
            "oos_sharpe": entry["walk_forward"]["oos_sharpe"],
            "n_periods": entry["walk_forward"]["n_periods"],
            "binding_asset": detail["binding_asset"],
            "impact_capacity": detail["impact_capacity"],
            "participation_capacity": detail["participation_capacity"],
        }
    return baselines


def _load_fixed_record() -> dict:
    return json.loads(FIXED_RECORD_PATH.read_text(encoding="utf-8"))


def _fixed_arm_lookup(fixed_record: dict) -> dict[tuple[str, str], dict]:
    lookup = {}
    for asset_class, res in fixed_record["asset_classes"].items():
        for arm_id, arm in res["arms"].items():
            lookup[(asset_class, arm_id)] = arm
    return lookup


def _baseline_reproduction(arm: dict, expected: dict) -> dict:
    ca = arm["capacity_analysis"]
    detail = ca["full_panel_capacity_detail"]
    wf = arm["walk_forward"]
    checks = {
        "final_capacity": _close(ca["final_capacity"], expected["final_capacity"]),
        "oos_min_capacity": _close(ca["oos_min_capacity"], expected["oos_min_capacity"]),
        "trend_ratio": _close(
            ca["capacity_trend"]["min_to_median_ratio"], expected["trend_ratio"]
        ),
        "final_capacity_book": _close(ca["final_capacity_book"], expected["final_capacity_book"]),
        "oos_min_capacity_book": _close(
            ca["oos_min_capacity_book"], expected["oos_min_capacity_book"]
        ),
        "book_trend_n_periods": (
            ca["capacity_book_trend"].get("n_periods") == expected["book_trend_n_periods"]
        ),
        "oos_sharpe": _close(wf["oos_sharpe"], expected["oos_sharpe"]),
        "n_periods": wf["n_periods"] == expected["n_periods"],
        "binding_asset": detail["binding_asset"] == expected["binding_asset"],
        "impact_capacity": _close(detail["impact_capacity"], expected["impact_capacity"]),
        "participation_capacity": _close(
            detail["participation_capacity"], expected["participation_capacity"]
        ),
    }
    mismatches = [name for name, ok in checks.items() if not ok]
    return {
        "reproduced": not mismatches,
        "checks": checks,
        "mismatches": mismatches,
    }


def _arm_checks(
    arm: dict,
    expected_baseline: dict | None,
) -> dict:
    ca = arm["capacity_analysis"]
    detail = ca["full_panel_capacity_detail"]
    thresholds = arm["_thresholds"]
    final = ca["final_capacity"]
    oos_min = ca["oos_min_capacity"]
    trend = ca["capacity_trend"]["min_to_median_ratio"]
    final_book = ca["final_capacity_book"]
    oos_min_book = ca["oos_min_capacity_book"]

    impact_cap = detail.get("impact_capacity")
    participation_cap = detail.get("participation_capacity")
    c2 = (
        impact_cap is not None
        and participation_cap is not None
        and np.isfinite(impact_cap)
        and np.isfinite(participation_cap)
        and float(impact_cap) < float(participation_cap)
    )

    c3 = final is not None and np.isfinite(final) and float(final) <= thresholds["final_capacity"]
    c4 = oos_min is not None and np.isfinite(oos_min) and float(oos_min) <= thresholds["oos_min_capacity"]
    c5 = trend is not None and np.isfinite(trend) and float(trend) > thresholds["trend_min_to_median"]
    c6 = final_book is not None and np.isfinite(final_book) and float(final_book) <= thresholds["book_final_capacity"]
    c7 = oos_min_book is not None and np.isfinite(oos_min_book) and float(oos_min_book) <= thresholds["book_oos_min_capacity"]
    c8 = (not c3) and (not c4) and bool(c5) and (not c6) and (not c7)

    c1 = None
    if arm["is_baseline"]:
        reproduction = _baseline_reproduction(arm, expected_baseline)
        c1 = reproduction["reproduced"]
        arm["baseline_reproduction"] = reproduction

    return {
        "c1_baseline_reproduces_base_json": c1,
        "c2_impact_binds": bool(c2),
        "c3_final_at_or_below_threshold": bool(c3),
        "c4_oos_min_at_or_below_threshold": bool(c4),
        "c5_trend_above_min": bool(c5),
        "c6_book_final_at_or_below_threshold": bool(c6),
        "c7_book_oos_min_at_or_below_threshold": bool(c7),
        "c8_would_support_all_five": bool(c8),
    }


def _monotonicity_checks(arms: list[dict]) -> dict:
    """Capacity non-increasing in impact_coefficient at fixed max_impact;
    non-decreasing in max_impact at fixed impact_coefficient."""
    by_coef = {}
    by_cap = {}
    for a in arms:
        final = a["capacity_analysis"]["final_capacity"]
        by_coef.setdefault(a["max_impact"], []).append((a["impact_coefficient"], final))
        by_cap.setdefault(a["impact_coefficient"], []).append((a["max_impact"], final))

    coef_ok = True
    cap_ok = True
    details = []
    for cap_level, pairs in by_coef.items():
        pairs = sorted(pairs, key=lambda x: x[0])
        for (c1, v1), (c2, v2) in zip(pairs, pairs[1:]):
            ok = (v1 is None or v2 is None) or (float(v1) >= float(v2))
            coef_ok = coef_ok and ok
            details.append({
                "dimension": "impact_coefficient",
                "fixed": f"max_impact={cap_level}",
                "from": c1,
                "to": c2,
                "from_capacity": v1,
                "to_capacity": v2,
                "non_increasing": bool(ok),
            })
    for coef_level, pairs in by_cap.items():
        pairs = sorted(pairs, key=lambda x: x[0])
        for (m1, v1), (m2, v2) in zip(pairs, pairs[1:]):
            ok = (v1 is None or v2 is None) or (float(v1) <= float(v2))
            cap_ok = cap_ok and ok
            details.append({
                "dimension": "max_impact",
                "fixed": f"impact_coefficient={coef_level}",
                "from": m1,
                "to": m2,
                "from_capacity": v1,
                "to_capacity": v2,
                "non_decreasing": bool(ok),
            })
    return {"c5_monotonicity": bool(coef_ok and cap_ok), "details": details}


def _isolation_delta(new_val, fixed_val) -> float | None:
    if new_val is None or fixed_val is None:
        return None
    try:
        return float(new_val) - float(fixed_val)
    except (TypeError, ValueError):
        return None


def _run_arm(
    panel: dict[str, pd.DataFrame],
    asset_class: str,
    arm_id: str,
    impact_coefficient: float,
    max_impact: float,
    expected_baseline: dict | None,
    fixed_arm: dict | None,
) -> dict:
    is_baseline = arm_id == BASELINE_ARM
    print(f"\n{'=' * 78}")
    print(f"{asset_class} | {arm_id} | coef={impact_coefficient} | max_impact={max_impact * 1e4:.1f} bps")
    print(f"{'=' * 78}")

    wf = _run_tsmom_walkforward(panel, impact_coefficient, max_impact)
    summary = wf.get("summary", {})
    periods = wf.get("periods", [])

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

    full_panel_cap = _estimate_capacity_for_period(panel, impact_coefficient, max_impact)
    final_capacity = full_panel_cap.get("estimated_capacity")

    period_capacities_arr = np.array(
        [c for c in period_capacities if c is not None and np.isfinite(c)]
    )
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
        capacity_trend = {
            "min_capacity": None,
            "median_capacity": None,
            "max_capacity": None,
            "min_to_median_ratio": None,
        }

    participation_sweep = _run_participation_sweep(panel, impact_coefficient, max_impact)

    arm = {
        "arm_id": arm_id,
        "asset_class": asset_class,
        "impact_arm": arm_id,
        "impact_coefficient": impact_coefficient,
        "max_impact": max_impact,
        "max_impact_bps": max_impact * 1e4,
        "is_baseline": is_baseline,
        "walk_forward": {
            "n_periods": summary.get("n_periods"),
            "oos_observations": _oos_observation_count(periods),
            "oos_sharpe": summary.get("oos_sharpe"),
            "oos_total_return": summary.get("oos_total_return"),
            "pit_passed": summary.get("point_in_time_validation", {}).get("passed"),
            "capacity_book": summary.get("capacity_book"),
            "capacity_book_trend": summary.get("capacity_book_trend", {}),
        },
        "capacity_analysis": {
            "final_capacity": final_capacity,
            "final_capacity_book": summary.get("capacity_book"),
            "oos_min_capacity": oos_min_capacity,
            "oos_min_capacity_book": summary.get("oos_min_capacity_book"),
            "capacity_trend": capacity_trend,
            "capacity_book_trend": summary.get("capacity_book_trend", {}),
            "capacity_parameters": {
                "max_participation_rate": MAX_PARTICIPATION_RATE,
                "max_borrow_cost": MAX_BORROW_COST,
                "max_funding_cost": MAX_FUNDING_COST,
                "max_impact": max_impact,
                "impact_coefficient": impact_coefficient,
                "adv_window": ADV_WINDOW,
                "impact_model": IMPACT_MODEL,
                "leverage": LEVERAGE,
                "short_exposure": SHORT_EXPOSURE,
            },
            "full_panel_capacity_detail": full_panel_cap,
        },
        "participation_sensitivity_sweep": participation_sweep,
        "isolation": {},
    }
    arm["_thresholds"] = ASSET_CLASSES[asset_class]["thresholds"]
    arm["checks"] = _arm_checks(arm, expected_baseline)
    arm.pop("_thresholds", None)

    # Isolation comparison vs the completed fixed-backtest record.
    if fixed_arm is not None:
        f_wf = fixed_arm.get("walk_forward", {})
        f_ca = fixed_arm.get("capacity_analysis", {})
        f_detail = f_ca.get("full_panel_capacity_detail", {})
        nw = arm["walk_forward"]
        nca = arm["capacity_analysis"]
        ndetail = nca["full_panel_capacity_detail"]
        arm["isolation"] = {
            "fixed_arm_id": fixed_arm["arm_id"],
            "oos_sharpe_delta": _isolation_delta(nw.get("oos_sharpe"), f_wf.get("oos_sharpe")),
            "oos_sharpe_match": _close(nw.get("oos_sharpe"), f_wf.get("oos_sharpe")),
            "n_periods_match": nw.get("n_periods") == f_wf.get("n_periods"),
            "final_capacity_book_delta": _isolation_delta(
                nca.get("final_capacity_book"), f_ca.get("final_capacity_book")
            ),
            "final_capacity_book_match": _close(
                nca.get("final_capacity_book"), f_ca.get("final_capacity_book")
            ),
            "oos_min_capacity_book_delta": _isolation_delta(
                nca.get("oos_min_capacity_book"), f_ca.get("oos_min_capacity_book")
            ),
            "oos_min_capacity_book_match": _close(
                nca.get("oos_min_capacity_book"), f_ca.get("oos_min_capacity_book")
            ),
            "book_trend_n_periods_match": (
                nca.get("capacity_book_trend", {}).get("n_periods")
                == f_ca.get("capacity_book_trend", {}).get("n_periods")
            ),
            "final_capacity_delta": _isolation_delta(
                nca.get("final_capacity"), f_ca.get("final_capacity")
            ),
            "final_capacity_match": _close(nca.get("final_capacity"), f_ca.get("final_capacity")),
            "oos_min_capacity_delta": _isolation_delta(
                nca.get("oos_min_capacity"), f_ca.get("oos_min_capacity")
            ),
            "oos_min_capacity_match": _close(nca.get("oos_min_capacity"), f_ca.get("oos_min_capacity")),
            "trend_ratio_delta": _isolation_delta(
                nca.get("capacity_trend", {}).get("min_to_median_ratio"),
                f_ca.get("capacity_trend", {}).get("min_to_median_ratio"),
            ),
            "impact_capacity_delta": _isolation_delta(
                ndetail.get("impact_capacity"), f_detail.get("impact_capacity")
            ),
            "participation_capacity_delta": _isolation_delta(
                ndetail.get("participation_capacity"), f_detail.get("participation_capacity")
            ),
            "criteria_match": all(
                arm["checks"][k] == fixed_arm.get("checks", {}).get(k)
                for k in (
                    "c2_impact_binds",
                    "c3_final_at_or_below_threshold",
                    "c4_oos_min_at_or_below_threshold",
                    "c5_trend_above_min",
                    "c6_book_final_at_or_below_threshold",
                    "c7_book_oos_min_at_or_below_threshold",
                    "c8_would_support_all_five",
                )
            ),
        }
    return arm


def _run_grid(
    panels: dict[str, dict[str, pd.DataFrame]],
    classes: list[str],
    arms: list[str],
    baselines: dict[str, dict],
    fixed_record: dict,
) -> dict:
    fixed_lookup = _fixed_arm_lookup(fixed_record)
    class_results = {}
    flat_arms = []
    for asset_class in classes:
        expected = baselines.get(asset_class)
        class_arms = []
        for arm_id, coef, max_impact in IMPACT_GRID:
            if arm_id not in arms:
                continue
            fixed_arm = fixed_lookup.get((asset_class, arm_id))
            arm = _run_arm(
                panels[asset_class],
                asset_class,
                arm_id,
                coef,
                max_impact,
                expected,
                fixed_arm,
            )
            class_arms.append(arm)
            flat_arms.append(arm)

        monotone = _monotonicity_checks(class_arms)
        base_arms = [a for a in class_arms if a["is_baseline"]]
        c1 = len(base_arms) == 1 and base_arms[0]["checks"]["c1_baseline_reproduces_base_json"]
        # c1b: A5 recomputed walk-forward matches the fixed-backtest record's A5.
        base_arm = base_arms[0] if base_arms else None
        fixed_base = fixed_lookup.get((asset_class, BASELINE_ARM))
        c1b = False
        if base_arm is not None and fixed_base is not None:
            iso = base_arm.get("isolation", {})
            c1b = bool(
                iso.get("oos_sharpe_match")
                and iso.get("n_periods_match")
                and iso.get("final_capacity_book_match")
                and iso.get("oos_min_capacity_book_match")
                and iso.get("book_trend_n_periods_match")
            )
        c2 = all(a["checks"]["c2_impact_binds"] for a in class_arms)
        c3 = all(not a["checks"]["c8_would_support_all_five"] for a in class_arms)
        c4 = monotone["c5_monotonicity"]
        checks = {
            "c1_baseline_reproduces_base_json": bool(c1),
            "c1b_a5_matches_fixed_record": bool(c1b),
            "c2_impact_binds_every_arm": bool(c2),
            "c3_no_arm_would_support": bool(c3),
            "c4_monotonicity": bool(c4),
        }
        first_failure = next(
            (name for name, ok in checks.items() if not ok), None
        )
        class_results[asset_class] = {
            "asset_class_name": ASSET_CLASSES[asset_class]["name"],
            "thresholds": ASSET_CLASSES[asset_class]["thresholds"],
            "arms": {a["arm_id"]: a for a in class_arms},
            "checks": checks,
            "first_failure": first_failure,
            "verdict": "ISOLATION_ROBUST" if all(checks.values()) else "ISOLATION_SENSITIVE",
            "monotonicity": monotone,
        }

    overall_checks = {
        "c1_all_classes_baseline_reproduce": all(
            class_results[c]["checks"]["c1_baseline_reproduces_base_json"] for c in classes
        ),
        "c1b_all_classes_a5_match_fixed_record": all(
            class_results[c]["checks"]["c1b_a5_matches_fixed_record"] for c in classes
        ),
        "c2_all_classes_impact_bind": all(
            class_results[c]["checks"]["c2_impact_binds_every_arm"] for c in classes
        ),
        "c3_no_class_arm_would_support": all(
            class_results[c]["checks"]["c3_no_arm_would_support"] for c in classes
        ),
        "c4_all_classes_monotonic": all(
            class_results[c]["checks"]["c4_monotonicity"] for c in classes
        ),
    }
    overall_first_failure = next(
        (name for name, ok in overall_checks.items() if not ok), None
    )
    if overall_first_failure is None:
        for asset_class in classes:
            if class_results[asset_class]["first_failure"] is not None:
                overall_first_failure = f"{asset_class}:{class_results[asset_class]['first_failure']}"
                break

    return {
        "hypothesis": HYPOTHESIS,
        "pre_registration": "PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md",
        "base_experiment": "results/cross_asset_tsmom_capacity_hypothesis.json",
        "fixed_backtest_record": "results/cross_asset_tsmom_impact_sensitivity/record.json",
        "grid": {
            "impact_coefficients": [0.05, 0.10, 0.20],
            "max_impacts_bps": [3, 5, 10],
            "impact_arms": [aid for aid, _, _ in IMPACT_GRID],
            "asset_classes": classes,
            "n_impact_arms": len(IMPACT_GRID),
            "n_asset_classes": len(classes),
            "n_arm_runs": len(flat_arms),
            "complete_grid": len(classes) == 3 and len(arms) == 9,
            "tsmom_param_grid": TSMOM_PARAM_GRID,
            "n_tsmom_combinations": N_TSMOM_TRIALS,
            "walk_forward": {
                "train_months": WF_TRAIN_MONTHS,
                "test_months": WF_TEST_MONTHS,
                "step_months": WF_STEP_MONTHS,
            },
        },
        "fixed_parameters": {
            "strategy": "time_series_momentum",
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
            "participation_sweep_levels": PARTICIPATION_SWEEP_LEVELS,
            "close_rtol": CLOSE_RTOL,
            "close_atol": CLOSE_ATOL,
            "thresholds_note": "Per-class thresholds are recorded under asset_classes.<class>.thresholds.",
        },
        "data": {
            asset_class: {
                "asset_class_name": ASSET_CLASSES[asset_class]["name"],
                "dir": ASSET_CLASSES[asset_class]["dir"],
                "symbols": ASSET_CLASSES[asset_class]["fixtures"],
                "n_assets": len(panels[asset_class]),
                "common_start": str(min(df.index.min() for df in panels[asset_class].values())),
                "common_end": str(max(df.index.max() for df in panels[asset_class].values())),
            }
            for asset_class in classes
        },
        "asset_classes": class_results,
        "overall_checks": overall_checks,
        "overall_first_failure": overall_first_failure,
        "overall_verdict": "ISOLATION_ROBUST" if overall_first_failure is None else "ISOLATION_SENSITIVE",
        "arms": flat_arms,
    }


def _print_report(result: dict) -> None:
    print("\n" + "=" * 100)
    print("CROSS-ASSET TSMOM BACKTEST-IMPACT ISOLATION SENSITIVITY")
    print("=" * 100)
    print(f"Pre-registration: {result['pre_registration']}")
    print(f"Base experiment:  {result['base_experiment']}")
    print(f"Fixed record:     {result['fixed_backtest_record']}")
    print(f"Grid: {result['grid']['n_impact_arms']} impact arms x "
          f"{result['grid']['n_asset_classes']} classes = {result['grid']['n_arm_runs']} arm-runs")
    fp = result["fixed_parameters"]
    print(f"Fixed: strategy={fp['strategy']} grid={json.dumps(fp.get('tsmom_param_grid', TSMOM_PARAM_GRID), sort_keys=True)}")
    print(f"Costs: commission={fp['commission']}, slippage={fp['slippage']}, "
          f"borrow={fp['borrow_cost']}, funding={fp['funding_cost']}, model={fp['impact_model']}")
    print(f"Capacity: participation={fp['max_participation_rate']}, adv_window={fp['adv_window']}, "
          f"leverage={fp['leverage']}, short={fp['short_exposure']}")
    print(f"Walk-forward recomputed per arm at arm impact params (book pricing, max_impact cap active).")

    print(f"\n{'Class':<12} {'Arm':<4} {'coef':<6} {'maxImp(bps)':<12} {'finalCap':<18} "
          f"{'oosMin':<18} {'trend':<8} {'binding':<8} {'impactCap':<18} {'partCap':<18} {'wouldSup':<9} {'impactBinds':<12} {'A5matchFix':<10}")
    for arm in result["arms"]:
        ca = arm["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        trend = ca["capacity_trend"]
        iso = arm.get("isolation", {})
        a5match = ""
        if arm["is_baseline"]:
            a5match = "True" if iso.get("oos_sharpe_match") else "False"
        print(f"{arm['asset_class']:<12} {arm['arm_id']:<4} {arm['impact_coefficient']:<6} "
              f"{arm['max_impact_bps']:<12.1f} {_fmt_money(ca['final_capacity']):<18} "
              f"{_fmt_money(ca['oos_min_capacity']):<18} "
              f"{_fmt_num(trend['min_to_median_ratio'], 3):<8} {str(detail.get('binding_asset')):<8} "
              f"{_fmt_money(detail.get('impact_capacity')):<18} "
              f"{_fmt_money(detail.get('participation_capacity')):<18} "
              f"{str(arm['checks']['c8_would_support_all_five']):<9} {str(arm['checks']['c2_impact_binds']):<12} {a5match:<10}")

    print("\nPer-class verdicts:")
    for asset_class, res in result["asset_classes"].items():
        print(f"  {asset_class:<12} {res['verdict']:<20} checks={res['checks']} first_failure={res['first_failure']}")
    print(f"\nOVERALL: {result['overall_verdict']} (first_failure={result['overall_first_failure']})")
    print("  ISOLATION_ROBUST = A5 reproduces committed JSON, A5 matches fixed record,")
    print("    impact binds every arm, no arm would support, monotonicity holds.")
    print("  ISOLATION_SENSITIVE = at least one condition fails; first failure reported.")
    print("  Committed NOT SUPPORTED verdict unchanged. Capacity only; not profitability.")
    print("  Non-A5 isolation deltas vs fixed record are in record.json/summary.md.")


def _write_summary(result: dict, path: Path) -> None:
    lines = [
        "# Cross-Asset TSMOM Backtest-Impact Isolation Sensitivity",
        "",
        f"Pre-registration: `{result['pre_registration']}`",
        f"Base experiment: `{result['base_experiment']}`",
        f"Fixed backtest record: `{result['fixed_backtest_record']}`",
        f"Grid: {result['grid']['n_impact_arms']} impact arms x "
        f"{result['grid']['n_asset_classes']} classes = {result['grid']['n_arm_runs']} arm-runs",
        "",
        "## Design",
        "",
        "The walk-forward backtest is recomputed per arm at that arm's "
        "`impact_coefficient` x `max_impact` (panel_pricing=`book`, max_impact "
        "cap active), unlike the completed fixed-backtest sensitivity which held "
        "the backtest at the committed base (0.10 / 5 bps) for all arms.",
        "",
        "## Fixed parameters",
        "",
        f"- Strategy: `{result['fixed_parameters']['strategy']}` "
        f"(TSMOM grid {json.dumps(TSMOM_PARAM_GRID, sort_keys=True)}, 6 combos)",
        f"- Costs: commission {COMMISSION}, slippage {SLIPPAGE}, borrow {BORROW_COST}, "
        f"funding {FUNDING_COST}, pricing `book`",
        f"- Capacity: linear impact, 20-bar ADV, 10% max participation, "
        f"leverage {LEVERAGE}, short exposure {SHORT_EXPOSURE}",
        f"- Walk-forward: {WF_TRAIN_MONTHS}/{WF_TEST_MONTHS}/{WF_STEP_MONTHS} months (recomputed per arm)",
        f"- Participation sweep levels: {PARTICIPATION_SWEEP_LEVELS}",
        f"- Match tolerance: rtol={CLOSE_RTOL}, atol={CLOSE_ATOL}",
        "",
        "## Arm results",
        "",
        "| Class | Arm | coef | maxImp(bps) | final capacity | oos_min capacity | trend | binding | impact capacity | participation capacity | would support | impact binds | A5 matches fixed |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for arm in result["arms"]:
        ca = arm["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        iso = arm.get("isolation", {})
        a5match = ""
        if arm["is_baseline"]:
            a5match = "True" if iso.get("oos_sharpe_match") else "False"
        lines.append(
            "| {cls} | {arm} | {coef} | {bps} | {final} | {oos} | {trend} | {binding} | {impact} | {part} | {would} | {binds} | {a5} |".format(
                cls=arm["asset_class"],
                arm=arm["arm_id"],
                coef=arm["impact_coefficient"],
                bps=arm["max_impact_bps"],
                final=_fmt_money(ca["final_capacity"]),
                oos=_fmt_money(ca["oos_min_capacity"]),
                trend=_fmt_num(ca["capacity_trend"]["min_to_median_ratio"], 3),
                binding=detail.get("binding_asset"),
                impact=_fmt_money(detail.get("impact_capacity")),
                part=_fmt_money(detail.get("participation_capacity")),
                would=arm["checks"]["c8_would_support_all_five"],
                binds=arm["checks"]["c2_impact_binds"],
                a5=a5match,
            )
        )

    lines += ["", "## Per-class verdicts", ""]
    for asset_class, res in result["asset_classes"].items():
        lines.append(f"### `{asset_class}` — {res['verdict']}")
        lines.append("")
        lines.append(f"- Checks: `{json.dumps(res['checks'], sort_keys=True)}`")
        lines.append(f"- First failure: `{res['first_failure']}`")
        lines.append(f"- Monotonicity: `{json.dumps(res['monotonicity'], sort_keys=True, default=str)[:2000]}`")
        lines.append("")

    lines += [
        "## Overall",
        "",
        f"**{result['overall_verdict']}** (first failure: `{result['overall_first_failure']}`)",
        "",
        "ISOLATION_ROBUST requires A5 reproduction, A5 match to the fixed record, "
        "impact binding in every arm, no arm would support the hypothesis, and "
        "monotonicity. ISOLATION_SENSITIVE reports the first failure. The "
        "committed NOT SUPPORTED verdict is not changed by this sensitivity.",
        "",
        "## Isolation deltas vs fixed-backtest record",
        "",
        "Non-A5 arms report OOS Sharpe / book-capacity / criteria deltas versus "
        "the completed fixed-backtest record. These deltas measure the "
        "isolation sensitivity (the backtest responds to impact parameters) and "
        "do not by themselves flip the verdict; the verdict rests on A5 "
        "reproduction, A5 fixed-record match, and the recomputed capacity "
        "checks (impact binds / no support / monotonicity).",
        "",
        "## Scientific limits",
        "",
        "Capacity/liquidity isolation robustness only. Not a profitability, "
        "capacity-threshold adequacy, or production-readiness result. No held-out "
        "evaluation, no new data, no carry proxy or fabricated data, and no "
        "V-number. An ISOLATION ROBUST capacity label is not a trading "
        "recommendation.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Cross-asset TSMOM backtest-impact isolation sensitivity (pre-registered)."
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for record.json and summary.md.",
    )
    parser.add_argument(
        "--classes",
        default="sector_etf,index_etf,largecap",
        help="Comma-separated asset classes (default: all three).",
    )
    parser.add_argument(
        "--arms",
        default=",".join(aid for aid, _, _ in IMPACT_GRID),
        help="Comma-separated impact arm IDs (default: all nine).",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress per-arm progress output.")
    args = parser.parse_args()

    classes = [c.strip() for c in args.classes.split(",") if c.strip()]
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    unknown_classes = [c for c in classes if c not in ASSET_CLASSES]
    unknown_arms = [a for a in arms if a not in {aid for aid, _, _ in IMPACT_GRID}]
    if unknown_classes:
        parser.error(f"Unknown asset classes: {unknown_classes}")
    if unknown_arms:
        parser.error(f"Unknown impact arms: {unknown_arms}")
    if not classes or not arms:
        parser.error("At least one class and one arm are required.")

    if not BASE_RESULT_PATH.exists():
        raise FileNotFoundError(f"Committed base result not found: {BASE_RESULT_PATH}")
    if not FIXED_RECORD_PATH.exists():
        raise FileNotFoundError(f"Fixed backtest record not found: {FIXED_RECORD_PATH}")
    baselines = _load_committed_baselines()
    fixed_record = _load_fixed_record()

    panels = {
        asset_class: _align_panel_to_common_dates(_load_panel(asset_class))
        for asset_class in classes
    }

    result = _run_grid(panels, classes, arms, baselines, fixed_record)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    record_path = output_dir / "record.json"
    summary_path = output_dir / "summary.md"
    with open(record_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)
    _write_summary(result, summary_path)

    if not args.quiet:
        _print_report(result)
    print(f"\nRecord saved to: {record_path}")
    print(f"Summary saved to: {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
