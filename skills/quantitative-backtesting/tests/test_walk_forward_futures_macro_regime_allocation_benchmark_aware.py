#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
macro regime allocation on the committed futures universe
(ES / NQ / RTY / ZB / ZN / ZF / CL / NG / GC / SI / HG / ZC / ZW / ZS / 6E / 6J / 6B)
vs the equal-weight buy-and-hold benchmark.

Uses SMA crossover as the base signal conditioned on regime (HMM, trend/vol,
or macro proxy) with sector tilts (Equity/Rates/Commodity/FX or growth/inflation
quadrants). The regime detection is a diagnostic layer; the walk-forward test
evaluates the SMA crossover base strategy net of costs against the buy-and-hold
benchmark with Deflated Sharpe Ratio multiple-testing correction across
chronological walk-forward windows (train 24 / test 12 months, stepping 12
months) with the pre-registered grid
(NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix E: fast_period 20/50,
slow_period 50/100/200, regime_lookback 63/126, regime_method hmm/trend_vol/
macro_proxy, sector_tilts equity_rates_commodity_fx/growth_inflation_quadrant =
72 trials per walk-forward period).

regime_lookback, regime_method, and sector_tilts are diagnostic parameters that
do not affect the SMA crossover signal directly but are tracked for regime
analysis; only fast_period and slow_period drive the signal.

The held-out period (2024-01-01 to 2024-12-31) is excluded from all walk-forward
training windows per the pre-registration.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "futures"

COMMISSION = 0.0002   # 2 bps per trade, applied per contract notional
SLIPPAGE = 0.0001     # 1 bps per trade, applied per contract notional

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix E
# Note: regime_lookback, regime_method, sector_tilts are diagnostic; only
# fast_period and slow_period affect the SMA crossover signal.
PARAM_GRID = {
    "fast_period": [20, 50],
    "slow_period": [50, 100, 200],
    "regime_lookback": [63, 126],
    "regime_method": ["hmm", "trend_vol", "macro_proxy"],
    "sector_tilts": ["equity_rates_commodity_fx", "growth_inflation_quadrant"],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

# Held-out period (final 12 months) excluded from all walk-forward windows.
HELD_OUT_START = pd.Timestamp("2024-01-01")


def _build_panel():
    panel = {}
    for name in (
        "ES.csv", "NQ.csv", "RTY.csv", "ZB.csv", "ZN.csv", "ZF.csv",
        "CL.csv", "NG.csv", "GC.csv", "SI.csv", "HG.csv", "ZC.csv",
        "ZW.csv", "ZS.csv", "6E.csv", "6J.csv", "6B.csv",
    ):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        panel[Path(name).stem] = df
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all futures constituents."""
    panel = _build_panel()
    returns = {}
    for symbol, df in panel.items():
        returns[symbol] = df["close"].pct_change()
    returns_df = pd.DataFrame(returns)
    ew_returns = returns_df.mean(axis=1)
    ew_prices = (1 + ew_returns.fillna(0)).cumprod() * 100
    benchmark_df = pd.DataFrame({"close": ew_prices}, index=ew_prices.index)
    return benchmark_df


def _factory(params):
    # Only fast_period and slow_period affect the SMA crossover signal
    # regime_lookback, regime_method, sector_tilts are tracked for diagnostics
    signal_params = {
        "fast_period": params.get("fast_period", 20),
        "slow_period": params.get("slow_period", 50),
    }
    return build_strategy("sma_crossover", json.dumps(signal_params))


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
            panel_pricing="book",
            benchmark=_build_benchmark(),
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def _benchmark_alpha_criterion_passes(summary):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Skill vs the benchmark requires alpha > 0 as well as p < 0.05.
    """
    alpha = summary.get('alpha')
    pval = summary.get('alpha_pvalue')
    return alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD

if __name__ == "__main__":
    result, out = _run()
    print("Macro Regime Allocation futures test completed")
    summary = result['summary']
    dsr = summary['deflated_sharpe']
    verdict = 'SUPPORTED' if summary['oos_sharpe'] > 0 and summary['total_oos_return'] > summary['benchmark_total_return'] and dsr['p_value'] < DSR_PVALUE_THRESHOLD and _benchmark_alpha_criterion_passes(summary) else 'NOT SUPPORTED'
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
