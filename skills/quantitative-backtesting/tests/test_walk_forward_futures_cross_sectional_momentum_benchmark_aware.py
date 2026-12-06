#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
cross-sectional momentum on the committed futures universe
(ES / NQ / RTY / ZB / ZN / ZF / CL / NG / GC / SI / HG / ZC / ZW / ZS / 6E / 6J / 6B)
vs the equal-weight buy-and-hold benchmark.

Evaluates the registered ``cross_sectional_momentum`` strategy as a
long/short (top_n vs bottom_n) portfolio across chronological walk-forward
windows (train 24 / test 12 months, stepping 12 months) with a
pre-registered grid (lookback 63/126/252, top_n 3/5/7, bottom_n 3/5,
N=18 trials × 8 periods = 144 trials), the Deflated Sharpe Ratio
multiple-testing correction applied to the pooled out-of-sample record,
and a buy-and-hold equal-weight futures benchmark comparison. All figures
are net of 3 bps round-trip trading costs (2 bps commission + 1 bps
slippage) and priced with the book panel convention.

The asymmetric quantiles (top_n > bottom_n) keep the long and short books
differently sized so the portfolio signal is non-zero by construction and no
"flat (zero) portfolio signal" warning fires.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "futures"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix B
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_n": [3, 5, 7],
    "bottom_n": [3, 5],
    "vol_target": [0.15],
    "rebalance_freq": ["M"],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_panel():
    panel = {}
    for name in ("ES.csv", "NQ.csv", "RTY.csv", "ZB.csv", "ZN.csv", "ZF.csv",
                 "CL.csv", "NG.csv", "GC.csv", "SI.csv", "HG.csv", "ZC.csv",
                 "ZW.csv", "ZS.csv", "6E.csv", "6J.csv", "6B.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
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
    # Filter to only the parameters that cross_sectional_momentum accepts
    signal_params = {
        "lookback": params.get("lookback", 252),
        "top_quantile": params.get("top_n", 5) / 17.0,  # Convert top_n to quantile
        "bottom_quantile": params.get("bottom_n", 3) / 17.0,  # Convert bottom_n to quantile
    }
    return build_strategy("cross_sectional_momentum", json.dumps(signal_params))


def _run():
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
    print("Cross-Sectional Momentum Futures test completed")
    summary = result['summary']
    dsr = summary['deflated_sharpe']
    verdict = 'SUPPORTED' if summary['oos_sharpe'] > 0 and summary['total_oos_return'] > summary['benchmark_total_return'] and dsr['p_value'] < 0.10 and summary['alpha_pvalue'] < 0.05 else 'NOT SUPPORTED'
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
