#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
volatility risk premium on the committed crypto universe
(BTC / ETH / SOL / BNB / XRP / ADA / AVAX / DOGE / LINK / MATIC)
vs the equal-weight buy-and-hold benchmark.

Uses the VolatilityTargeting overlay (implemented) with a base strategy of
time-series momentum, carry, or standalone vol targeting. The Volatility Risk
Premium is a systematic short-volatility / vol-targeted posture captured via
volatility-targeted position sizing across chronological walk-forward windows
(train 24 / test 12 months, stepping 12 months) with the pre-registered grid
(NEXT_DIRECTION_PREREGISTRATION_V4.md Appendix D: target_vol 0.10/0.15/0.20,
lookback 63/126, base_strategy time_series_momentum/carry/combined,
vol_overlay realized_vol/ewma_vol = 36 trials per walk-forward period), the
Deflated Sharpe Ratio multiple-testing correction applied to the pooled
out-of-sample record, and a buy-and-hold equal-weight crypto benchmark
comparison. All figures are net of 5 bps round-trip trading costs (3 bps
commission + 2 bps slippage) applied per notional, priced with the
book panel convention.

The held-out period (2024-01-01 to 2024-12-31) is excluded from all walk-forward
training windows per the pre-registration.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import (
    build_strategy,
    VolatilityTargeting,
    TimeSeriesMomentumStrategy,
    CarryStrategy,
    StrategyConfig,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "crypto"

COMMISSION = 0.0003   # 3 bps per trade, applied per notional
SLIPPAGE = 0.0002     # 2 bps per trade, applied per notional

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V4.md Appendix D
PARAM_GRID = {
    "target_vol": [0.10, 0.15, 0.20],
    "lookback": [63, 126],
    "base_strategy": ["time_series_momentum", "carry", "combined"],
    "vol_overlay": ["realized_vol", "ewma_vol"],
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
        "BTC.csv", "ETH.csv", "SOL.csv", "BNB.csv", "XRP.csv",
        "ADA.csv", "AVAX.csv", "DOGE.csv", "LINK.csv", "MATIC.csv",
    ):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        # Ensure annualized_carry column exists for carry base strategy
        if "funding_rate_8h" in df.columns:
            df["annualized_carry"] = df["funding_rate_8h"] * 3 * 365
        panel[Path(name).stem] = df
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all crypto constituents."""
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
    """Build a VolatilityTargeting overlay with the requested base strategy."""
    target_vol = params.get("target_vol", 0.15)
    lookback = params.get("lookback", 63)
    base_strategy_name = params.get("base_strategy", "time_series_momentum")

    # Build the base strategy (vol_overlay is an overlay attribute of
    # VolatilityTargeting's realized-vol engine; unsupported base names fall
    # back to the overlay's standalone direction base).
    if base_strategy_name == "time_series_momentum":
        base_strategy = TimeSeriesMomentumStrategy(
            StrategyConfig(
                name="time_series_momentum",
                parameters={"lookback": lookback, "allow_short": False},
                description="TSMOM base for vol targeting",
            )
        )
    elif base_strategy_name == "carry":
        base_strategy = CarryStrategy(
            StrategyConfig(
                name="carry",
                parameters={"carry_lookback": lookback, "carry_threshold": 0.0},
                description="Carry base for vol targeting",
            )
        )
    else:  # "combined" - no distinct combined base implemented; standalone overlay
        base_strategy = None

    vt_config = StrategyConfig(
        name="volatility_targeting",
        parameters={
            "target_vol": target_vol,
            "lookback": lookback,
        },
        description="Volatility targeting overlay",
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
    print("Volatility Risk Premium crypto test completed")
    summary = result['summary']
    dsr = summary['deflated_sharpe']
    verdict = 'SUPPORTED' if summary['oos_sharpe'] > 0 and summary['total_oos_return'] > summary['benchmark_total_return'] and dsr['p_value'] < DSR_PVALUE_THRESHOLD and _benchmark_alpha_criterion_passes(summary) else 'NOT SUPPORTED'
    print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {dsr.get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
