#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
carry (interest-rate differential) on the committed FX universe
(EURUSD / USDJPY / GBPUSD / USDCHF / AUDUSD / USDCAD / USDCNY / EURGBP / EURJPY / AUDJPY)
vs the equal-weight buy-and-hold benchmark.

Evaluates the registered ``carry`` strategy (interest-rate differential carry
signal using the per-asset ``annualized_carry`` column) as a cross-sectional
carry portfolio across chronological walk-forward windows
(train 24 / test 12 months, stepping 12 months) with the pre-registered grid
(NEXT_DIRECTION_PREREGISTRATION_V5.md Appendix C: yield_lookback 21/63/126,
carry_threshold 0.0/0.005/0.01, position_sizing carry_weighted/equal_weight/
vol_targeted, rebalance_freq monthly = 27 trials per walk-forward period), the
Deflated Sharpe Ratio multiple-testing correction applied to the pooled
out-of-sample record, and a buy-and-hold equal-weight FX benchmark comparison.
All figures are net of 2 bps round-trip trading costs (1 bps commission +
1 bps slippage) applied per notional, priced with the book panel convention.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "fx"

COMMISSION = 0.0001   # 1 bps per trade, applied per notional
SLIPPAGE = 0.0001     # 1 bps per trade, applied per notional

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V5.md Appendix C
PARAM_GRID = {
    "yield_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],
    "position_sizing": ["carry_weighted", "equal_weight", "vol_targeted"],
    "rebalance_freq": ["M"],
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
        "EURUSD.csv", "USDJPY.csv", "GBPUSD.csv", "USDCHF.csv", "AUDUSD.csv",
        "USDCAD.csv", "USDCNY.csv", "EURGBP.csv", "EURJPY.csv", "AUDJPY.csv",
    ):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        panel[Path(name).stem] = df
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
    # Map yield_lookback to carry_lookback for the strategy
    mapped_params = params.copy()
    if "yield_lookback" in mapped_params:
        mapped_params["carry_lookback"] = mapped_params.pop("yield_lookback")
    return build_strategy("carry", json.dumps(mapped_params))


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
    print("Carry FX test completed")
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
