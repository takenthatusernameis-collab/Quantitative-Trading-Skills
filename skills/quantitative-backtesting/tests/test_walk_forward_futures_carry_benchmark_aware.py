#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
Carry strategy (Term Structure Carry) on the committed futures universe
(17 contracts across Equity, Rates, Commodity, FX sectors) vs the equal-weight
buy-and-hold benchmark.

NOTE: Carry strategy is NOT YET IMPLEMENTED in strategy_builder.py.
This test is a placeholder that returns a structured NOT SUPPORTED result
until the carry strategy is implemented.

Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix C:
PARAM_GRID = {
    "carry_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],  # Annualized carry threshold
    "position_sizing": ["carry_weighted", "equal_weight", "vol_targeted"],
    "rebalance_freq": ["M"],
}

Carry strategy uses term structure slope (front vs second contract) as signal.
3 lookbacks × 3 thresholds × 3 sizing × 1 rebalance = 27 trials per period.
`carry_weighted` = position proportional to carry; `equal_weight` = equal notional per leg;
`vol_targeted` = vol-scaled to 15% target.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "futures"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V3.md Appendix C
PARAM_GRID = {
    "carry_lookback": [21, 63, 126],
    "carry_threshold": [0.0, 0.005, 0.01],  # Annualized carry threshold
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


def _build_panel():
    import pandas as pd
    panel = {}
    futures_symbols = [
        "ES.csv", "NQ.csv", "RTY.csv",      # Equity Index
        "ZB.csv", "ZN.csv", "ZF.csv",       # Rates
        "CL.csv", "NG.csv",                  # Energy
        "GC.csv", "SI.csv", "HG.csv",       # Metals
        "ZC.csv", "ZW.csv", "ZS.csv",       # Agriculture
        "6E.csv", "6J.csv", "6B.csv",       # FX
    ]
    for name in futures_symbols:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
    import pandas as pd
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
    # Carry strategy not implemented - raise NotImplementedError
    raise NotImplementedError("Carry strategy not implemented in strategy_builder.py")


def _run():
    """Return a structured NOT IMPLEMENTED result for the missing strategy.

    A strategy that has not been implemented is NOT the same as a strategy that
    was tested and falsified. We therefore report ``status=NOT_IMPLEMENTED``
    with ``None`` metrics (not fabricated numbers) so the consolidated runner
    can distinguish "not yet built" from an honest out-of-sample NOT SUPPORTED
    verdict.
    """
    return {
        "summary": {
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "alpha_pvalue": None,
            "deflated_sharpe": {"p_value": None, "n_trials": 0},
            "n_periods": 0,
            "periods_with_position": 0,
            "status": "NOT_IMPLEMENTED",
        },
        "oos_returns": [],
        "point_in_time_validation": {"passed": False},
    }, "Carry strategy not implemented in strategy_builder.py"


if __name__ == "__main__":
    result, out = _run()
    print("Carry Futures test - NOT IMPLEMENTED (strategy absent; not falsified)")
    print(f"Output: {out}")
    summary = result['summary']
    print(f"Verdict: NOT IMPLEMENTED")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {summary['deflated_sharpe'].get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
