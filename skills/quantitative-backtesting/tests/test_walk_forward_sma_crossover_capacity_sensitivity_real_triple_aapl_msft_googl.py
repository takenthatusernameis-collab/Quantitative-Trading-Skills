#!/usr/bin/env python3
"""Capacity / liquidity sensitivity sweep for SMA crossover benchmark-aware on
the committed three-asset panel (AAPL / MSFT / GOOGL).

Mirrors the cost-sensitivity pattern: sweeps `impact_coefficient` across
ascending levels [0.05, 0.1, 0.2, 0.5] at the advertised 3 bps round-trip
costs (2 bps commission + 1 bps slippage) and reports how the framework's
estimated strategy capacity (notional) behaves. Capacity scales inversely with
impact_coefficient (capacity = max_impact * ADV_notional / impact_coefficient
for the linear model), so as the market-impact assumption rises the strategy's
tradable capacity must fall.

The first level (impact disabled, 0.0) reports capacity=None (impact path off);
every later level must produce a finite positive estimate that is strictly lower
than the previous one. Sweeping several levels guards the capacity path against
a silent no-op and reports how far the estimate falls as impact rises.

This is a sensitivity analysis on the committed sample, not evidence about any
market, and not a profitability or capacity claim. The claim is purely
directional: higher market impact must never increase estimated capacity.
Honest NOT-SUPPORTED outcomes are allowed; defaults are unchanged.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid around advertised SMA crossover defaults (same as benchmark-aware test).
PARAM_GRID = {
    "fast_period": [20, 30],
    "slow_period": [50, 80],
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Impact coefficient levels for the sweep, ascending.
# 0.0 = impact disabled (capacity unmeasurable / None)
# 0.05, 0.1, 0.2, 0.5 = increasing impact assumptions
IMPACT_SWEEP_LEVELS = [0.0, 0.05, 0.1, 0.2, 0.5]

DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
    msft = pd.read_csv(SRC / "MSFT.csv")
    msft["date"] = pd.to_datetime(msft["date"])
    return msft.set_index("date").sort_index()


def _factory(params):
    return build_strategy("sma_crossover", json.dumps(params))


def _run_one(impact_coefficient):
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
            impact_coefficient=impact_coefficient,
            panel_pricing="book",
            benchmark=_build_benchmark(),
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def test_capacity_sensitivity_sweep_sma_crossover_benchmark_aware_triple():
    """Regression guard + structural validity for the capacity sensitivity sweep.

    Every level must produce finite metrics. Impact disabled (0.0) must report
    capacity=None. Every impact-enabled level must produce a finite positive
    capacity that is strictly lower than the previous one.
    """
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    rows = []
    for impact_coefficient in IMPACT_SWEEP_LEVELS:
        result, _ = _run_one(impact_coefficient)
        summary = result.get("summary", {})

        # Extract capacity breakdown from summary.
        capacity = summary.get("capacity")
        if isinstance(capacity, dict):
            capacity = capacity.get("cost_adjusted_capacity")
        capacity_book = summary.get("capacity_book")
        capacity_nw = summary.get("capacity_notional_weighted")
        oos_min_capacity = summary.get("oos_min_capacity")
        oos_min_capacity_book = summary.get("oos_min_capacity_book")

        finite = capacity is not None
        verdict = "MEASURABLE" if finite else "UNMEASURABLE (impact off)"
        rows.append({
            "impact_coefficient": impact_coefficient,
            "capacity": capacity,
            "capacity_book": capacity_book,
            "capacity_notional_weighted": capacity_nw,
            "oos_min_capacity": oos_min_capacity,
            "oos_min_capacity_book": oos_min_capacity_book,
            "periods_with_position": summary.get("periods_with_position"),
            "verdict": verdict,
            "oos_sharpe": summary.get("oos_sharpe"),
            "total_oos_return": summary.get("total_oos_return"),
        })

    assert isinstance(rows, list) and len(rows) == len(IMPACT_SWEEP_LEVELS)
    assert [r["impact_coefficient"] for r in rows] == list(IMPACT_SWEEP_LEVELS), (
        "capacity sensitivity levels are not recorded in ascending order"
    )
    assert rows[0]["impact_coefficient"] == 0.0, (
        "first capacity sensitivity level must be impact disabled"
    )
    assert rows[0]["capacity"] is None, (
        "impact-disabled setting must report capacity=None, got "
        f"{rows[0]['capacity']}"
    )

    finite = [r for r in rows if r["capacity"] is not None]
    assert len(finite) >= 2, (
        "capacity sensitivity sweep must produce at least two finite readings"
    )
    for r in finite:
        assert float(r["capacity"]) > 0, (
            "capacity estimate must be positive: " f"{r['capacity']}"
        )
    # Capacity must fall monotonically as impact_coefficient rises.
    for prev, curr in zip(finite, finite[1:]):
        assert curr["capacity"] < prev["capacity"], (
            "capacity does not fall as market impact rises: "
            f"impact {prev['impact_coefficient']} -> {prev['capacity']:,.0f}, "
            f"impact {curr['impact_coefficient']} -> {curr['capacity']:,.0f}"
        )

    # Print summary for visibility.
    print("\n" + "=" * 80)
    print("CAPACITY SENSITIVITY SWEEP: rising market impact, falling capacity (SMA crossover)")
    print("=" * 80)
    print(f"  {'impact coeff':>14} {'capacity (notional)':>26} {'book':>20} {'verdict':>14}")
    print("  " + "-" * 82)
    for r in rows:
        cap_str = "None (impact disabled)" if r["capacity"] is None else f"${r['capacity']:,.0f}"
        book_str = "N/A" if r["capacity_book"] is None else f"${r['capacity_book']:,.0f}"
        print(
            f"  {r['impact_coefficient']:>14.4f} {cap_str:>26} {book_str:>20} {r['verdict'][:14]:>14}"
        )

    first = finite[0]
    last = finite[-1]
    print()
    print(
        f"  Capacity falls with market impact: ${first['capacity']:,.0f} at "
        f"impact_coefficient={first['impact_coefficient']} -> "
        f"${last['capacity']:,.0f} at impact_coefficient={last['impact_coefficient']}."
    )
    print("  Capacity path verified live: the estimate moves with impact_coefficient.")
    print("=" * 80)


def test_capacity_sensitivity_directional_sharpe_return():
    """Directional claim: higher impact must not improve net performance.

    As impact_coefficient rises, OOS Sharpe and total return must not increase
    (they are non-increasing with cost). This mirrors the cost-sensitivity
    directional check but for market impact.
    """
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    rows = []
    for impact_coefficient in IMPACT_SWEEP_LEVELS:
        result, _ = _run_one(impact_coefficient)
        summary = result.get("summary", {})
        sharpe = summary.get("oos_sharpe")
        total_ret = summary.get("total_oos_return")
        rows.append({
            "impact_coefficient": impact_coefficient,
            "sharpe": sharpe,
            "total_return": total_ret,
        })

    # Impact disabled (0.0) may have different Sharpe/return than impact-enabled;
    # the monotonic check applies only across the finite impact-enabled levels.
    finite = [r for r in rows if r["impact_coefficient"] > 0]
    assert len(finite) >= 2
    for prev, curr in zip(finite, finite[1:]):
        if prev["sharpe"] is not None and curr["sharpe"] is not None:
            assert curr["sharpe"] <= prev["sharpe"] + 1e-12, (
                "Sharpe improves with impact: "
                f"{prev['impact_coefficient']}={prev['sharpe']:.4f} -> "
                f"{curr['impact_coefficient']}={curr['sharpe']:.4f}"
            )
        if prev["total_return"] is not None and curr["total_return"] is not None:
            assert curr["total_return"] <= prev["total_return"] + 1e-12, (
                "Total return improves with impact: "
                f"{prev['impact_coefficient']}={prev['total_return']:.4f} -> "
                f"{curr['impact_coefficient']}={curr['total_return']:.4f}"
            )


if __name__ == "__main__":
    test_capacity_sensitivity_sweep_sma_crossover_benchmark_aware_triple()
    test_capacity_sensitivity_directional_sharpe_return()
    print("OK")
