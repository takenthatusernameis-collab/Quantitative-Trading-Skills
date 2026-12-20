#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
Volatility Risk Premium strategy on the committed ETF universe
(SPY / QQQ / IWM / EFA / EEM / TLT / GLD / DBC) vs the equal-weight
buy-and-hold benchmark.

Uses the VolatilityTargeting overlay (implemented) with base strategy as
TSMOM or standalone vol targeting. The VolatilityRiskPremium is a conceptual
strategy class that uses volatility targeting to capture the variance risk
premium.

Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION.md Appendix D:
PARAM_GRID = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "volatility_targeting"],
}

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd
import numpy as np

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy, VolatilityTargeting, TimeSeriesMomentumStrategy, StrategyConfig

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION.md Appendix D
PARAM_GRID = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "volatility_targeting"],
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
    for name in ("SPY.csv", "QQQ.csv", "IWM.csv", "EFA.csv", "EEM.csv", "TLT.csv", "GLD.csv", "DBC.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all ETF constituents."""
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
    """Build VolatilityTargeting strategy with specified base strategy."""
    target_vol = params.get("target_vol", 0.15)
    lookback = params.get("lookback", 63)
    base_strategy_name = params.get("base_strategy", "time_series_momentum")

    # Build base strategy
    if base_strategy_name == "time_series_momentum":
        base_config = StrategyConfig(
            name="time_series_momentum",
            parameters={"lookback": lookback, "allow_short": False},
            description="TSMOM base for vol targeting"
        )
        base_strategy = TimeSeriesMomentumStrategy(base_config)
    else:  # "volatility_targeting" - standalone mode with direction base
        base_strategy = None  # Will use _standalone_base in VolatilityTargeting

    # Create VolatilityTargeting config
    vt_config = StrategyConfig(
        name="volatility_targeting",
        parameters={
            "target_vol": target_vol,
            "lookback": lookback,
        },
        description="Volatility targeting overlay"
    )

    return VolatilityTargeting(vt_config, base_strategy=base_strategy)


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
    print("Volatility Risk Premium ETF test completed")
    summary = result['summary']
    dsr = summary['deflated_sharpe']
    verdict = 'SUPPORTED' if summary['oos_sharpe'] > 0 and summary['total_oos_return'] > summary['benchmark_total_return'] and dsr['p_value'] < DSR_PVALUE_THRESHOLD and _benchmark_alpha_criterion_passes(summary) else 'NOT SUPPORTED'
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
