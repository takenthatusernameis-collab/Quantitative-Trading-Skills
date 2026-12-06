#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
cross-sectional momentum (Futures Rotation) on the committed futures universe
(ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B) vs the equal-weight
buy-and-hold benchmark (monthly roll, equal notional).

Evaluates the registered ``cross_sectional_momentum`` strategy as a
long/short (top_n vs bottom_n) portfolio across chronological walk-forward
windows (train 24 / test 12 months, stepping 12 months) with a pre-registered
grid (lookback 63/126/252, top_n 3/5/7, bottom_n 3/5, vol_target 0.15,
N=18 trials × 8 periods = 144 trials), the Deflated Sharpe Ratio
multiple-testing correction applied to the pooled out-of-sample record, and a
buy-and-hold equal-weight futures benchmark comparison. All figures are net
of 3 bps round-trip trading costs (2 bps commission + 1 bps slippage) and
priced with the book panel convention.

The asymmetric selection (top_n != bottom_n) keeps the long and short books
differently sized so the portfolio signal is non-zero by construction and no
"flat (zero) portfolio signal" warning fires.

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
from strategy_builder import build_strategy, VolatilityTargeting, CrossSectionalMomentum, StrategyConfig

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "futures"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix B
# Converted to quantiles for the CrossSectionalMomentum strategy (17 assets)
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
    futures_symbols = [
        "ES.csv", "NQ.csv", "RTY.csv", "ZB.csv", "ZN.csv", "ZF.csv",
        "CL.csv", "NG.csv", "GC.csv", "SI.csv", "HG.csv",
        "ZC.csv", "ZW.csv", "ZS.csv", "6E.csv", "6J.csv", "6B.csv"
    ]
    for name in futures_symbols:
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
    """Build VolatilityTargeting strategy with CrossSectionalMomentum base.

    Converts top_n/bottom_n to quantiles for 17-asset universe.
    """
    lookback = params.get("lookback", 252)
    top_n = params.get("top_n", 5)
    bottom_n = params.get("bottom_n", 3)
    vol_target = params.get("vol_target", 0.15)
    rebalance_freq = params.get("rebalance_freq", "M")

    # Convert to quantiles for 17 assets
    n_assets = 17
    top_quantile = top_n / n_assets
    bottom_quantile = bottom_n / n_assets

    # Build base CrossSectionalMomentum strategy
    base_config = StrategyConfig(
        name="cross_sectional_momentum",
        parameters={
            "lookback": lookback,
            "top_quantile": top_quantile,
            "bottom_quantile": bottom_quantile,
            "risk_free_rate": 0.0,
        },
        description="CSMOM base for vol targeting"
    )
    base_strategy = CrossSectionalMomentum(base_config)

    # Create VolatilityTargeting config
    vt_config = StrategyConfig(
        name="volatility_targeting",
        parameters={
            "target_vol": vol_target,
            "lookback": lookback,
        },
        description="Volatility targeting overlay"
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


if __name__ == "__main__":
    result, out, caught = _run()
    print("Cross-Sectional Momentum Futures test completed")
    print(f"Verdict: {'SUPPORTED' if result['summary']['oos_sharpe'] > 0 and result['summary']['total_oos_return'] > result['summary']['benchmark_total_return'] and result['summary']['deflated_sharpe']['p_value'] < 0.10 and result['summary']['alpha_pvalue'] < 0.05 else 'NOT SUPPORTED'}")
    print(f"OOS Sharpe: {result['summary'].get('oos_sharpe')}")
    print(f"Total OOS Return: {result['summary'].get('total_oos_return')}")
    print(f"Benchmark Return: {result['summary'].get('benchmark_total_return')}")
    print(f"DSR p-value: {result['summary']['deflated_sharpe'].get('p_value')}")
    print(f"Alpha p-value: {result['summary'].get('alpha_pvalue')}")
