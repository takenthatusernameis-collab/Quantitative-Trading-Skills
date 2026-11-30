#!/usr/bin/env python3
"""Read-only probe: quantify the panel walk-forward cold-start (warmup-restart) dilution.

Motivation
----------
``walk_forward_analysis`` computes the out-of-sample signal on the test window
ALONE (``scripts/walk_forward.py:970`` ``test_signals = strategy.generate_signals(test_data)``).
For panel strategies with lookback periods (cross-sectional: 252, time-series: 252,
dual momentum: 252), the first ``lookback`` bars of every OOS window have undefined
returns, so the strategy stays flat (signal 0) and those bars enter ``test_returns``
as ``0.0``. They are not dropped, so every OOS window carries a leading run of
zero-return bars that dilute the reported Sharpe.

The CPCV-style path (``scripts/walk_forward.py:4385-4407``) instead prepends
history (``sig_input = pd.concat([warmup_data, window_data])``) so the early bars
carry real signals. This probe measures the size of that asymmetry WITHOUT
changing any published number:

* per OOS period, the leading cold-start flat bars vs the period length
  (the dilution fraction), and
* the pooled OOS Sharpe computed three ways:
    - ``keep``  : current published convention (cold-start flat bars kept as 0.0)
    - ``drop``  : the leading cold-start flat bars removed from the record
    - ``warmup``: signals regenerated with full prior history prepended (the fix)

This is a ``_probe_*`` module (NOT a ``test_*``), so pytest does not collect it.
It is strictly read-only: it never writes ``results/*.json``, never mutates the
committed fixtures, and never imports or changes ``walk_forward.py`` behaviour.
Run foreground from the skill dir::

    cd skills/quantitative-backtesting
    python3 tests/_probe_panel_walk_forward_warmup_dilution.py

Offline, committed fixtures only.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import (  # noqa: E402
    walk_forward_analysis,
    _calculate_strategy_returns,
)
from strategy_builder import build_strategy  # noqa: E402
from utils import _annualization_factor  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL", "MSFT", "GOOGL")

COMMISSION = 0.0002   # 2 bps per trade (shipped default)
SLIPPAGE = 0.0001     # 1 bps per trade (shipped default)

# Panel strategy parameter grids (using lookbacks that work with all train windows)
STRATEGY_GRIDS = {
    "cross_sectional_momentum": {"lookback": [10, 20, 50, 100, 252], "top_quantile": [0.4], "bottom_quantile": [0.2]},
    "time_series_momentum": {"lookback": [126, 252], "allow_short": [False]},
    "dual_momentum": {"lookback": [126, 252], "top_quantile": [0.5]},
}

# Anchor protocol (the pinned single-protocol baseline). The other three
# informative 12-month-test protocols are reported for robustness at no extra
# risk (still read-only, still no published number touched).
INFORMATIVE_PROTOCOLS = [(24, 12, 12), (36, 12, 12), (18, 12, 12), (30, 12, 12)]


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[Path(name).stem] = df
    return panel


def _factory(strategy, params):
    def f(p):
        return build_strategy(strategy, json.dumps(p))
    return f


def _sharpe(returns, ann):
    """Annualized Sharpe with the same 2% risk-free convention the tests use."""
    if returns is None or len(returns) < 2:
        return None
    excess = returns - 0.02 / ann
    std = excess.std()
    if std == 0 or not np.isfinite(std):
        return None
    return float(excess.mean() / std * np.sqrt(ann))


def _cold_start_mask(test_data, lookback):
    """Boolean Series: True where the lookback return is still NaN (cold-start flat).

    For panel data (MultiIndex or dict), we check the first asset's close prices.
    """
    if isinstance(test_data.columns, pd.MultiIndex):
        close = test_data["close"].iloc[:, 0]  # first asset
    else:
        # dict panel converted to MultiIndex by walk_forward_analysis
        close = test_data["close"].iloc[:, 0]
    returns = close.pct_change(lookback)
    return returns.isna()


def _run_strategy_protocol(strategy_name, grid, protocol):
    """Run walk-forward for one strategy/protocol and measure cold-start dilution.

    Returns per-period dilution rows plus the three pooled return series
    (``keep`` / ``drop`` / ``warmup``) and their Sharpes.
    """
    train_months, test_months, step_months = protocol

    buf = io.StringIO()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        with contextlib.redirect_stdout(buf):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory(strategy_name, grid),
                param_grid=grid,
                train_months=train_months,
                test_months=test_months,
                step_months=step_months,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                apply_deflation=False,
                validate_pit=True,
            )

    per_period = []
    keep_parts, drop_parts, warmup_parts = [], [], []

    for i, period in enumerate(result["periods"]):
        best_params = period.get("best_params")
        test_data = period["test_data"]
        test_returns = period.get("test_returns")
        if best_params is None or test_returns is None or len(test_returns) == 0:
            continue

        # Use the actual lookback selected for this period
        lookback = best_params.get("lookback", 252)
        period_len = int(len(test_data))
        cold_mask = _cold_start_mask(test_data, lookback)
        n_cold = int(cold_mask.sum())

        # Leading cold-start flat bars actually present in the return record
        cold_in_returns = cold_mask.reindex(test_returns.index).fillna(False)
        n_cold_in_returns = int(cold_in_returns.sum())

        keep_parts.append(test_returns)                       # published
        if 0 < n_cold_in_returns < len(test_returns):
            drop_parts.append(test_returns.iloc[n_cold_in_returns:])
        else:
            drop_parts.append(test_returns)

        # warmup = regenerate signals with full prior history prepended, then
        # price the same test window (the CPCV-style fix, read-only).
        train_data = period["train_data"]
        if len(train_data) > 0:
            sig_input = pd.concat([train_data, test_data])
            signals_warm = _factory(strategy_name, grid)(best_params).generate_signals(sig_input)
            signals_warm = signals_warm.loc[test_data.index]
            warm_returns = _calculate_strategy_returns(
                test_data, signals_warm, COMMISSION, SLIPPAGE,
                panel_pricing="book",
            )
            if warm_returns is not None and len(warm_returns) > 0:
                warmup_parts.append(warm_returns)

        per_period.append({
            "period_index": i,
            "test_start": str(test_data.index[0].date()),
            "period_len": period_len,
            "lookback": lookback,
            "n_cold_bars": n_cold,
            "n_cold_in_returns": n_cold_in_returns,
            "dilution_fraction": (n_cold / period_len) if period_len else None,
            "n_returns": int(len(test_returns)),
        })

    def _pool(parts):
        return pd.concat(parts) if parts else pd.Series(dtype=float)

    keep_s = _pool(keep_parts)
    drop_s = _pool(drop_parts)
    warm_s = _pool(warmup_parts)
    ann = _annualization_factor(keep_s.index) if len(keep_s) else 252.0

    return {
        "strategy": strategy_name,
        "per_period": per_period,
        "keep_series": keep_s,
        "drop_series": drop_s,
        "warmup_series": warm_s,
        "sharpe_keep": _sharpe(keep_s, ann),
        "sharpe_drop": _sharpe(drop_s, ann),
        "sharpe_warmup": _sharpe(warm_s, ann),
        "n_keep": int(len(keep_s)),
        "n_drop": int(len(drop_s)),
        "n_warmup": int(len(warm_s)),
        "ann": ann,
    }


def _fmt(x):
    if x is None or not np.isfinite(x):
        return "n/a"
    return f"{x:+.4f}"


def main() -> int:
    print("=" * 78)
    print("PANEL WALK-FORWARD COLD-START DILUTION PROBE  [read-only]")
    print(f"strategies={list(STRATEGY_GRIDS.keys())}  "
          f"costs={COMMISSION*1e4:.0f}bps+{SLIPPAGE*1e4:.0f}bps  "
          f"triple={SYMBOLS}")
    print("=" * 78)

    for protocol in INFORMATIVE_PROTOCOLS:
        print(f"\n### protocol train/test/step = {protocol}")
        strategy_results = {}
        for strategy_name, grid in STRATEGY_GRIDS.items():
            res = _run_strategy_protocol(strategy_name, grid, protocol)
            strategy_results[strategy_name] = res
            ann = res["ann"]
            print(f"\n  {strategy_name}  ann={ann}")
            print(f"  {'period':>7}{'test_start':>12}{'lookback':>9}{'cold/len':>14}{'dilution':>10}{'n_ret':>7}")
            for pp in res["per_period"]:
                frac = pp["dilution_fraction"]
                frac_s = f"{frac:.3f}" if frac is not None else "n/a"
                print(f"  {pp['period_index']:>7}{pp['test_start']:>12}"
                      f"{pp['lookback']:>9}"
                      f"{str(pp['n_cold_bars'])+'/'+str(pp['period_len']):>14}"
                      f"{frac_s:>10}{pp['n_returns']:>7}")

        # Portfolio Sharpe (equal-weight across strategies)
        print(f"  PORTFOLIO OOS Sharpe (equal-weight strategies)")
        for variant in ("keep", "drop", "warmup"):
            cols = [r[f"{variant}_series"] for r in strategy_results.values()
                    if r.get(f"{variant}_series") is not None and len(r[f"{variant}_series"]) > 0]
            if cols:
                port = pd.concat(cols, axis=1).mean(axis=1)
                port_sharpe = _sharpe(port, ann)
                print(f"    {variant:>7}: {_fmt(port_sharpe)}")
            else:
                print(f"    {variant:>7}: n/a")

        for strategy_name, res in strategy_results.items():
            print(f"    {strategy_name:<28} keep={_fmt(res['sharpe_keep'])}"
                  f"  drop={_fmt(res['sharpe_drop'])}"
                  f"  warmup={_fmt(res['sharpe_warmup'])}"
                  f"  (n keep/drop/warm = {res['n_keep']}/{res['n_drop']}/{res['n_warmup']})")

    print("\n" + "=" * 78)
    print("Reading: 'keep' is the published convention (cold-start 0.0 bars kept).")
    print("'drop' removes the leading cold-start flat bars. 'warmup' prepends full")
    print("prior history so those bars carry real signals (the CPCV-style fix).")
    print("No published number is changed; no results/*.json written.")
    print("=" * 78)
    return 0


if __name__ == "__main__":
    sys.exit(main())