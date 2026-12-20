#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
volatility-managed cross-sectional sector momentum on the committed
REAL-market US sector SPDR ETF universe (XLK, XLF, XLE, XLV, XLI, XLY,
XLP, XLU, XLB) vs the equal-weight buy-and-hold benchmark.

Uses the same cross-sectional momentum signal (long top_quantile / short
bottom_quantile sectors by trailing return, monthly rebalance, equal
notional within each book) wrapped in a VolatilityTargeting overlay that
scales net exposure to a fixed annualized target (target_vol 0.10 / 0.15)
using trailing realized volatility, testing whether risk management
improves risk-adjusted OOS performance vs. the benchmark.

Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V6.md Appendix B:
lookback [63, 126, 252] × top_quantile [0.3, 0.4] × bottom_quantile
[0.2] × target_vol [0.10, 0.15] × risk_free_rate [0.0] = 12 trials per
walk-forward period.

Protocol C: 24m train / 12m test / 12m step. Net of 3 bps round-trip
costs, book panel pricing, deflation applied, point-in-time validation
enabled. Held-out period 2024-01-01..2025-12-31 EXCLUDED.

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
from strategy_builder import (
    build_strategy,
    CrossSectionalMomentum,
    StrategyConfig,
    VolatilityTargeting,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "sector_etf"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V6.md Appendix B
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.3, 0.4],
    "bottom_quantile": [0.2],
    "target_vol": [0.10, 0.15],
    "risk_free_rate": [0.0],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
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
    """Equal-weight buy-and-hold benchmark of all sector ETF constituents."""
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
    """Build VolatilityTargeting(CrossSectionalMomentum) from params."""
    lookback = params.get("lookback", 252)
    top_quantile = params.get("top_quantile", 0.4)
    bottom_quantile = params.get("bottom_quantile", 0.2)
    target_vol = params.get("target_vol", 0.15)

    base_config = StrategyConfig(
        name="cross_sectional_momentum",
        parameters={
            "lookback": lookback,
            "top_quantile": top_quantile,
            "bottom_quantile": bottom_quantile,
            "risk_free_rate": params.get("risk_free_rate", 0.0),
        },
        description="Cross-sectional momentum base for vol targeting",
    )
    base_strategy = CrossSectionalMomentum(base_config)

    vt_config = StrategyConfig(
        name="volatility_targeting",
        parameters={
            "target_vol": target_vol,
            "lookback": lookback,
        },
        description="Volatility targeting overlay on cross-sectional momentum",
    )
    return VolatilityTargeting(vt_config, base_strategy=base_strategy)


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


def _benchmark_alpha_criterion_passes(summary):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Skill vs the benchmark requires alpha > 0 as well as p < 0.05.
    """
    alpha = summary.get("alpha")
    pval = summary.get("alpha_pvalue")
    return alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD


if __name__ == "__main__":
    result, out, caught = _run()
    print("Volatility-Managed Sector Momentum benchmark-aware test completed")
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    verdict = (
        "SUPPORTED"
        if summary["oos_sharpe"] > 0
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
        else "NOT SUPPORTED"
    )
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
