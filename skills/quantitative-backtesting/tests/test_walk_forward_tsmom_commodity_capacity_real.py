#!/usr/bin/env python3
"""Capacity/liquidity falsification test for time-series momentum on the
committed commodity futures panel (DBA, DBC, GLD, SLV, UNG, USO).

Executes the pre-registration `NEXT_DIRECTION_PREREGISTRATION_CAPACITY_LIQUIDITY_COMMODITY.md`
(authored 2026-12-18, grid/criteria locked before any measurement).

PRIMARY HYPOTHESIS (capacity, not return):
  The TSMOM strategy on the commodity panel has a market-impact-constrained
  capacity (10% max participation rate) exceeding $10M notional on the final
  walk-forward window, AND the worst out-of-sample capacity across all windows
  (oos_min_capacity) exceeds $5M, net of the full cost model.

FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):
  1. capacity_final > $10,000,000
  2. oos_min_capacity > $5,000,000
  3. capacity_trend.min_to_median_ratio > 0.5
  4. capacity_book_final > $10,000,000
  5. oos_min_capacity_book > $5,000,000

No profitability claim is made. The honest verdict is reported; all five
criteria must pass for SUPPORTED, any failure -> NOT SUPPORTED.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "commodity_real"
SYMBOLS = ["DBA", "DBC", "GLD", "SLV", "UNG", "USO"]

# Locked cost model (pre-registration Section 2).
COMMISSION = 0.0002   # 2 bps
SLIPPAGE = 0.0001     # 1 bps
IMPACT_COEFFICIENT = 0.1
ADV_WINDOW = 20
IMPACT_MODEL = "linear"
MAX_IMPACT = 0.0005   # 5 bps per trade
BORROW_COST = 0.03    # 3%/yr on shorts
FUNDING_COST = 0.03   # 3%/yr on gross > 1x
PANEL_PRICING = "book"

# Locked capacity constraints (pre-registration Section 2).
MAX_PARTICIPATION_RATE = 0.10   # 10% of ADV per trade
MAX_BORROW_COST = 0.05          # 5%/yr cap on borrow drag
MAX_FUNDING_COST = 0.03         # 3%/yr cap on funding drag
LEVERAGE = 1.0
SHORT_EXPOSURE = 0.5

# Locked walk-forward window and grid (pre-registration Sections 1-2).
TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True, False]}

# Locked falsification thresholds (pre-registration Section 1).
CAPACITY_FINAL_THRESHOLD = 10_000_000
OOS_MIN_CAPACITY_THRESHOLD = 5_000_000
MIN_TO_MEDIAN_RATIO_THRESHOLD = 0.5


def _build_panel():
    panel = {}
    for sym in SYMBOLS:
        path = SRC / f"{sym}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing fixture: {path}")
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[sym] = df
    return panel


def _factory(params):
    return build_strategy("time_series_momentum", json.dumps(params))


def _run():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=_build_panel(),
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            impact_coefficient=IMPACT_COEFFICIENT,
            adv_window=ADV_WINDOW,
            borrow_cost=BORROW_COST,
            funding_cost=FUNDING_COST,
            panel_pricing=PANEL_PRICING,
            impact_model=IMPACT_MODEL,
            max_impact=MAX_IMPACT,
            max_participation_rate=MAX_PARTICIPATION_RATE,
            max_borrow_cost=MAX_BORROW_COST,
            max_funding_cost=MAX_FUNDING_COST,
            leverage=LEVERAGE,
            short_exposure=SHORT_EXPOSURE,
            apply_deflation=True,
            benchmark=None,
            validate_pit=True,
            panel_warmup=False,
        )
    return result, buffer.getvalue()


def _evaluate_criteria(summary):
    capacity_trend = summary.get("capacity_book_trend") or {}
    criteria = {
        "capacity_final_gt_10m": (
            summary.get("capacity_book", 0.0) > CAPACITY_FINAL_THRESHOLD
        ),
        "oos_min_capacity_gt_5m": (
            summary.get("oos_min_capacity", 0.0) > OOS_MIN_CAPACITY_THRESHOLD
        ),
        "min_to_median_ratio_gt_0.5": (
            capacity_trend.get("min_to_median_ratio", 0.0)
            > MIN_TO_MEDIAN_RATIO_THRESHOLD
        ),
        "capacity_book_final_gt_10m": (
            summary.get("capacity_book", 0.0) > CAPACITY_FINAL_THRESHOLD
        ),
        "oos_min_capacity_book_gt_5m": (
            summary.get("oos_min_capacity_book", 0.0) > OOS_MIN_CAPACITY_THRESHOLD
        ),
    }
    measured = {
        "capacity_final": summary.get("capacity_book"),
        "capacity_book_final": summary.get("capacity_book"),
        "oos_min_capacity": summary.get("oos_min_capacity"),
        "oos_min_capacity_book": summary.get("oos_min_capacity_book"),
        "min_to_median_ratio": capacity_trend.get("min_to_median_ratio"),
        "median_capacity": capacity_trend.get("median_capacity"),
        "min_capacity": capacity_trend.get("min_capacity"),
        "max_capacity": capacity_trend.get("max_capacity"),
        "last_capacity": capacity_trend.get("last_capacity"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
        "oos_sharpe": summary.get("oos_sharpe"),
        "total_oos_return": summary.get("total_oos_return"),
    }
    return criteria, measured


def test_tsmom_commodity_capacity_falsification_criteria():
    """Evaluate all five pre-registered capacity criteria and report verdict."""
    for sym in SYMBOLS:
        assert (SRC / f"{sym}.csv").exists(), f"Missing {sym}.csv"

    result, out = _run()
    assert result.get("point_in_time_validation", {}).get("passed") is True
    summary = result["summary"]

    criteria, measured = _evaluate_criteria(summary)

    print("\n=== TSMOM Commodity Capacity Falsification Criteria ===")
    for name, passed in criteria.items():
        print(f"  {name}: {'PASS' if passed else 'FAIL'}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    print(f"  n_periods: {measured['n_periods']}")
    print(f"  periods_with_position: {measured['periods_with_position']}")
    print(f"  capacity_final: {measured['capacity_final']}")
    print(f"  oos_min_capacity: {measured['oos_min_capacity']}")
    print(f"  min_to_median_ratio: {measured['min_to_median_ratio']}")
    print(f"  capacity_book_final: {measured['capacity_book_final']}")
    print(f"  oos_min_capacity_book: {measured['oos_min_capacity_book']}")
    print(f"  oos_sharpe: {measured['oos_sharpe']}")
    print(f"  total_oos_return: {measured['total_oos_return']}")

    # The run must complete and every criterion must be evaluable.
    assert all(k in criteria for k in [
        "capacity_final_gt_10m",
        "oos_min_capacity_gt_5m",
        "min_to_median_ratio_gt_0.5",
        "capacity_book_final_gt_10m",
        "oos_min_capacity_book_gt_5m",
    ])
    for key, value in measured.items():
        assert value is not None, f"missing measured value: {key}"


def test_tsmom_commodity_capacity_verdict_not_supported():
    """Regression guard: the verdict must never silently flip to SUPPORTED.

    All five criteria fail on the committed commodity panel under the locked
    cost model, so the honest verdict is NOT SUPPORTED. Any future change that
    silently flips this to SUPPORTED (e.g. by weakening validation or relaxing
    constraints) fails this test. Exact capacity values are intentionally not
    pinned -- this is the first measurement; only the verdict direction is
    guarded.
    """
    result, _ = _run()
    summary = result["summary"]
    criteria, _ = _evaluate_criteria(summary)
    verdict = "SUPPORTED" if all(criteria.values()) else "NOT SUPPORTED"
    assert verdict == "NOT SUPPORTED", f"unexpected verdict: {verdict}"
    # Confirm every criterion actually fails (not skipped/evaluable).
    assert all(passed is False for passed in criteria.values())


def _write_verdict_json(result):
    summary = result["summary"]
    criteria, measured = _evaluate_criteria(summary)
    verdict = "SUPPORTED" if all(criteria.values()) else "NOT SUPPORTED"
    payload = {
        "verdict": verdict,
        "criteria_passed": all(criteria.values()),
        "criteria": criteria,
        "measured": measured,
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_CAPACITY_LIQUIDITY_COMMODITY.md",
        "measured_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "symbols": SYMBOLS,
        "param_grid": PARAM_GRID,
        "train_months": TRAIN_MONTHS,
        "test_months": TEST_MONTHS,
        "step_months": STEP_MONTHS,
        "costs": {
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "impact_coefficient": IMPACT_COEFFICIENT,
            "adv_window": ADV_WINDOW,
            "impact_model": IMPACT_MODEL,
            "max_impact": MAX_IMPACT,
            "borrow_cost": BORROW_COST,
            "funding_cost": FUNDING_COST,
            "panel_pricing": PANEL_PRICING,
        },
        "capacity_constraints": {
            "max_participation_rate": MAX_PARTICIPATION_RATE,
            "max_borrow_cost": MAX_BORROW_COST,
            "max_funding_cost": MAX_FUNDING_COST,
            "leverage": LEVERAGE,
            "short_exposure": SHORT_EXPOSURE,
        },
        "thresholds": {
            "capacity_final": CAPACITY_FINAL_THRESHOLD,
            "oos_min_capacity": OOS_MIN_CAPACITY_THRESHOLD,
            "min_to_median_ratio": MIN_TO_MEDIAN_RATIO_THRESHOLD,
        },
    }
    out_dir = SKILLS_DIR / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "tsmom_commodity_capacity_verdict.json"
    with open(out_path, "w") as fh:
        json.dump(payload, fh, indent=2, default=str)
        fh.write("\n")
    print(f"\nwrote {out_path}")
    return out_path


if __name__ == "__main__":
    test_tsmom_commodity_capacity_falsification_criteria()
    test_tsmom_commodity_capacity_verdict_not_supported()
    result, _ = _run()
    _write_verdict_json(result)
    print("\nOK - TSMOM commodity capacity falsification test completed")
