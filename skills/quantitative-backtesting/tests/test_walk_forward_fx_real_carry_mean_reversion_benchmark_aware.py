#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
FX Carry with Mean-Reversion Filter on the committed REAL-market FX spot
universe (EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, USDCAD, NZDUSD,
EURGBP, EURJPY, AUDJPY) vs the equal-weight buy-and-hold benchmark.

Evaluates the registered ``fx_carry_mean_reversion`` strategy as a
long/short portfolio across chronological walk-forward windows
(train 24 / test 12 months, stepping 12 months — Protocol C) with a
pre-registered grid (carry_lookback 126/252, zscore_lookback 20/60,
zscore_entry 1.0/2.0, zscore_exit 0.0/0.5, risk_free_rate 0.0,
allow_short True, position_sizing carry_weighted = 8 trials per
walk-forward period), the Deflated Sharpe Ratio multiple-testing
correction applied to the pooled out-of-sample record, and a buy-and-hold
equal-weight FX benchmark comparison. All figures are net of 1 bps
round-trip trading costs and priced with the book panel convention.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows per NEXT_DIRECTION_PREREGISTRATION_V7.md.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

Known limitation: Real FX fixtures from Yahoo Finance do not include
interest-rate differentials. The carry signal is proxied by the 12-month
price return (momentum proxy). This conflates carry with momentum and
weakens the test of the genuine carry hypothesis. A true carry test would
require real interest-rate differential data.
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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "fx_real"

COMMISSION = 0.00005   # 0.5 bps per trade (half of 1 bps round-trip)
SLIPPAGE = 0.00005     # 0.5 bps per trade (half of 1 bps round-trip)

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V7.md Appendix A
PARAM_GRID = {
    "carry_lookback": [126, 252],
    "zscore_lookback": [20, 60],
    "zscore_entry": [1.0, 2.0],
    "zscore_exit": [0.0, 0.5],
    "risk_free_rate": [0.0],
    "allow_short": [True],
    "position_sizing": ["carry_weighted"],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

FX_SYMBOLS = (
    "EURUSD.csv", "USDJPY.csv", "GBPUSD.csv", "USDCHF.csv", "AUDUSD.csv",
    "USDCAD.csv", "NZDUSD.csv", "EURGBP.csv", "EURJPY.csv", "AUDJPY.csv",
)


def _build_panel():
    panel = {}
    for name in FX_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    # Align to common index (inner join) to handle slight row count differences
    # due to different holiday calendars
    common_index = None
    for df in panel.values():
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    for sym in panel:
        panel[sym] = panel[sym].reindex(common_index)
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all FX constituents."""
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
    return build_strategy("fx_carry_mean_reversion", json.dumps(params))


def _run():
    import warnings

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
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
    return result, buffer.getvalue(), caught


if __name__ == "__main__":
    result, out, caught = _run()
    print("FX Carry Mean-Reversion benchmark-aware test completed")
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    verdict = (
        "SUPPORTED"
        if summary["oos_sharpe"] > 0
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < 0.10
        and summary["alpha_pvalue"] < 0.05
        else "NOT SUPPORTED"
    )
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
