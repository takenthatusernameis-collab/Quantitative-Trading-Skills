#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
Carry strategy on the committed ETF universe
(SPY / QQQ / IWM / EFA / EEM / TLT / GLD / DBC) vs the equal-weight
buy-and-hold benchmark.

STATUS: DATA-BLOCKED (was NOT IMPLEMENTED).

The CarryStrategy itself IS implemented in strategy_builder.py
(strategy_builder.py:2946, registered as "carry" at strategy_builder.py:3305).
It requires each asset's DataFrame to carry an ``annualized_carry`` column
(term-structure carry / roll yield / dividend yield), or a MultiIndex panel
with a ``carry`` field.

DATA GAP (verified against committed fixtures):
- No committed ETF fixture in assets/example_data/real_market_data/ supplies
  ``annualized_carry``. The canonical schema is
  ["date", "open", "high", "low", "close", "volume"]
  (PROVENANCE_ETF.json, generate_etf_universe.py:242). This holds for all of
  SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC (2608 rows, 2015-01-02 to 2024-12-31).
- ``annualized_carry`` exists only in the synthetic FX and futures fixtures
  (real_market_data/fx/*.csv, real_market_data/futures/*.csv), which are
  documented as SYNTHETIC, NOT real-market data, and NOT evidence of strategy
  performance (PROVENANCE_FX.json / PROVENANCE_FUTURES.json).
- Therefore CarryStrategy on the committed ETF panel would take the
  momentum-proxy fallback (strategy_builder.py:3043-3048: 12-month price
  return as carry), which "conflates carry with momentum". A test labeled
  "carry" using that fallback would be methodologically invalid and must not
  be run as a carry verdict.

SOURCING PLAN (to convert this placeholder into a real verdict):
1. Obtain real carry data per ETF, aligned to the committed date index
   (2015-01-02..2024-12-31, business days):
   - Equity ETFs (SPY/QQQ/IWM/EFA/EEM): dividend yield (annualized dividends
     / price) or a documented carry proxy, sourced from the data vendor, not
     fabricated.
   - Bond/commodity ETFs (TLT/GLD/DBC): roll yield / term-structure slope or
     the instrument's carry, likewise from a real source.
2. Add an ``annualized_carry`` column to each ETF CSV (schema becomes
   ["date","open","high","low","close","volume","annualized_carry"]) and
   record provenance in PROVENANCE_ETF.json, flagging the source and whether
   it is real or synthetic. Synthetic carry is inadmissible for a real-market
   carry verdict.
3. Update this file's ``_factory`` to build CarryStrategy from
   strategy_builder.registry (PARAM_GRID below) instead of raising
   NotImplementedError, then re-run under Protocol C (24m train / 12m test /
   12m step, net of 3 bps commission + 1 bps slippage) with the pre-registered
   falsification thresholds.
4. Do not fabricate results and do not tune to force SUPPORT; a null/NOT
   SUPPORTED verdict is a valid outcome.

Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION.md Appendix C:
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "carry_threshold": [0.0, 0.01, 0.02],
    "rebalance_freq": ["M"],
}

Protocol C: 24m train / 12m test / 12m step

Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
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
    # CarryStrategy IS implemented in strategy_builder.py, but this test remains
    # data-blocked: no committed ETF fixture supplies annualized_carry, and the
    # momentum-proxy fallback would conflate carry with momentum. Do not wire
    # CarryStrategy into _factory until real carry data is committed (see the
    # SOURCING PLAN in this file's docstring).
    raise NotImplementedError("Carry strategy data-blocked: committed ETF fixtures lack annualized_carry")


def _run():
    """Run the test - returns explicit not-implemented/data-blocked marker."""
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
    }, "Carry strategy data-blocked: committed ETF fixtures lack annualized_carry"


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
    print("Carry ETF test - NOT IMPLEMENTED (data-blocked: no annualized_carry in committed ETF fixtures)")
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
