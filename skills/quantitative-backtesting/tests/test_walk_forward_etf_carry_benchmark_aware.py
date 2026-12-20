#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
Carry strategy on the committed ETF universe
(SPY / QQQ / IWM / EFA / EEM / TLT / GLD / DBC) vs the equal-weight
buy-and-hold benchmark.

NOTE: Carry strategy is NOT YET IMPLEMENTED in strategy_builder.py.
This test is a placeholder that returns an explicit NOT IMPLEMENTED marker
until the carry strategy is implemented with yield/dividend data and its
own pre-registration.

Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION.md Appendix C:
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "carry_threshold": [0.0, 0.01, 0.02],
    "rebalance_freq": ["M"],
}

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION.md Appendix C
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "carry_threshold": [0.0, 0.01, 0.02],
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
    for name in ("SPY.csv", "QQQ.csv", "IWM.csv", "EFA.csv", "EEM.csv", "TLT.csv", "GLD.csv", "DBC.csv"):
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
    """Run the test - returns explicit NOT IMPLEMENTED marker for missing strategy."""
    # Return a structured result with explicit not_implemented marker
    return {
        "summary": {
            "not_implemented": True,
            "oos_sharpe": None,
            "total_oos_return": None,
            "benchmark_total_return": None,
            "alpha_pvalue": None,
            "deflated_sharpe": {"p_value": None, "n_trials": 0},
            "n_periods": 0,
            "periods_with_position": 0,
        },
        "oos_returns": [],
        "point_in_time_validation": {"passed": False},
    }, "Carry strategy not implemented in strategy_builder.py"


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
    print("Carry ETF test - NOT IMPLEMENTED")
    print(f"Output: {out}")
    summary = result['summary']
    if summary.get('not_implemented'):
        print("Verdict: NOT IMPLEMENTED")
    else:
        dsr = summary['deflated_sharpe']
        verdict = 'SUPPORTED' if summary['oos_sharpe'] > 0 and summary['total_oos_return'] > summary['benchmark_total_return'] and dsr['p_value'] < DSR_PVALUE_THRESHOLD and _benchmark_alpha_criterion_passes(summary) else 'NOT SUPPORTED'
        print(f"Verdict: {verdict}")
    print(f"OOS Sharpe: {summary.get('oos_sharpe')}")
    print(f"Total OOS Return: {summary.get('total_oos_return')}")
    print(f"Benchmark Return: {summary.get('benchmark_total_return')}")
    print(f"DSR p-value: {summary.get('deflated_sharpe', {}).get('p_value')}")
    print(f"Alpha p-value: {summary.get('alpha_pvalue')}")
