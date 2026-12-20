#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
time-series momentum (TSMOM) on the committed REAL-market US sector
SPDR ETF universe (XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB) vs the
equal-weight buy-and-hold benchmark.

Evaluates the registered ``time_series_momentum`` strategy as a multi-asset
(equal-weighted per-symbol signal) portfolio across chronological walk-forward
windows (train 24 / test 12 months, stepping 12 months — Protocol C) with a
pre-registered lookback grid (63, 126, 252 trading days) and allow_short
[True, False] (N=6 trials per walk-forward period), the Deflated Sharpe Ratio
multiple-testing correction applied to the pooled out-of-sample record, and a
buy-and-hold equal-weight sector-ETF benchmark comparison. All figures are net
of 3 bps round-trip trading costs (2 bps commission + 1 bps slippage) and
priced with the book panel convention.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows per NEXT_DIRECTION_PREREGISTRATION_V6.md.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "sector_etf"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

PARAM_GRID = {
    "lookback": [63, 126, 252],
    "allow_short": [True, False],
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

SECTOR_SYMBOLS = (
    "XLK.csv", "XLF.csv", "XLE.csv", "XLV.csv", "XLI.csv",
    "XLY.csv", "XLP.csv", "XLU.csv", "XLB.csv",
)


def _build_panel():
    panel = {}
    for name in SECTOR_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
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
    print("Time-Series Momentum sector ETF test completed")
    summary = result['summary']
    dsr = summary['deflated_sharpe']
    verdict = (
        'SUPPORTED'
        if summary['oos_sharpe'] > 0
        and summary['total_oos_return'] > summary['benchmark_total_return']
        and dsr['p_value'] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
        else 'NOT SUPPORTED'
    )
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")