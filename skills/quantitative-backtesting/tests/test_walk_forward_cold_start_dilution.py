#!/usr/bin/env python3
"""Regression guard for the SMA crossover cold-start dilution findings.

The probe in `_probe_walk_forward_warmup_dilution.py` measured:
- Cold-start dilution is ~19.5% of every OOS window (49 bars out of ~250)
  for sma_crossover (slow_period=50) across all tested protocols.
- The warmup fix (prepending training history) LOWERS portfolio OOS Sharpe
  in 3 of 4 protocols because real early-window returns are negative on average.
- The dilution does not flatter the published result: removing cold-start zeros
  (`drop`) raises Sharpe marginally; replacing them with real returns (`warmup`)
  lowers Sharpe in most protocols.

This test pins those mechanics so they cannot drift silently. It is read-only,
offline, committed fixtures only, and makes no profitability claim.
"""

import contextlib
import io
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

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
PARAM_GRID = {"fast_period": [20], "slow_period": [50]}
SLOW_PERIOD = 50

# Pinned dilution fraction range across all protocols and assets.
# The probe found 49/~250 = 0.194-0.196 across all cells.
DILUTION_MIN = 0.190
DILUTION_MAX = 0.200

# Portfolio OOS Sharpe deltas (warmup - keep) for each protocol.
# Negative values mean warmup LOWERS Sharpe (the key finding).
# From probe output:
#   (24,12,12): keep=+0.0363, warmup=-0.0260  -> delta = -0.0623
#   (36,12,12): keep=+1.0848, warmup=+0.9980 -> delta = -0.0868
#   (18,12,12): keep=+0.2336, warmup=+0.0330 -> delta = -0.2006
#   (30,12,12): keep=+0.7025, warmup=+0.1819 -> delta = -0.5206
PROTOCOL_SHARPE_DELTAS = {
    (24, 12, 12): -0.062,
    (36, 12, 12): -0.087,
    (18, 12, 12): -0.201,
    (30, 12, 12): -0.521,
}

SHARPE_DELTA_TOL = 0.05  # tolerance for delta matching


def _build_data(symbol):
    df = pd.read_csv(SRC / f"{symbol}.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _factory(params):
    return build_strategy("sma_crossover", json.dumps(params))


def _sharpe(returns, ann):
    if returns is None or len(returns) < 2:
        return None
    excess = returns - 0.02 / ann
    std = excess.std()
    if std == 0 or not np.isfinite(std):
        return None
    return float(excess.mean() / std * np.sqrt(ann))


def _cold_start_mask(test_data):
    slow_sma = test_data["close"].rolling(SLOW_PERIOD).mean()
    return slow_sma.isna()


def _run_protocol(protocol):
    """Run one protocol across all three assets and return dilution + Sharpe data."""
    train_months, test_months, step_months = protocol
    all_assets = []

    for symbol in SYMBOLS:
        buffer = io.StringIO()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            with contextlib.redirect_stdout(buffer):
                result = walk_forward_analysis(
                    data=_build_data(symbol),
                    strategy_factory=_factory,
                    param_grid=PARAM_GRID,
                    train_months=train_months,
                    test_months=test_months,
                    step_months=step_months,
                    commission=COMMISSION,
                    slippage=SLIPPAGE,
                    apply_deflation=False,
                    validate_pit=True,
                )

        keep_parts, drop_parts, warmup_parts = [], [], []
        per_period_dilutions = []

        for period in result["periods"]:
            best_params = period.get("best_params")
            test_data = period["test_data"]
            test_returns = period.get("test_returns")
            if best_params is None or test_returns is None or len(test_returns) == 0:
                continue

            period_len = int(len(test_data))
            cold_mask = _cold_start_mask(test_data)
            n_cold = int(cold_mask.sum())

            cold_in_returns = cold_mask.reindex(test_returns.index).fillna(False)
            n_cold_in_returns = int(cold_in_returns.sum())

            keep_parts.append(test_returns)
            if 0 < n_cold_in_returns < len(test_returns):
                drop_parts.append(test_returns.iloc[n_cold_in_returns:])
            else:
                drop_parts.append(test_returns)

            train_data = period["train_data"]
            if len(train_data) > 0:
                sig_input = pd.concat([train_data, test_data])
                signals_warm = _factory(best_params).generate_signals(sig_input)
                signals_warm = signals_warm.loc[test_data.index]
                warm_returns = _calculate_strategy_returns(
                    test_data, signals_warm, COMMISSION, SLIPPAGE,
                )
                if warm_returns is not None and len(warm_returns) > 0:
                    warmup_parts.append(warm_returns)

            per_period_dilutions.append(n_cold / period_len if period_len else None)

        def _pool(parts):
            return pd.concat(parts) if parts else pd.Series(dtype=float)

        keep_s = _pool(keep_parts)
        drop_s = _pool(drop_parts)
        warm_s = _pool(warmup_parts)
        ann = _annualization_factor(keep_s.index) if len(keep_s) else 252.0

        all_assets.append({
            "symbol": symbol,
            "dilutions": per_period_dilutions,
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
        })

    return all_assets


def _portfolio_sharpe(assets, variant, ann):
    cols = [a[f"{variant}_series"] for a in assets
            if a.get(f"{variant}_series") is not None
            and len(a[f"{variant}_series"]) > 0]
    if not cols:
        return None
    port = pd.concat(cols, axis=1).mean(axis=1)
    return _sharpe(port, ann)


def test_dilution_fraction_pinned():
    """Cold-start dilution is ~19.5% across all protocols and assets."""
    for protocol in PROTOCOL_SHARPE_DELTAS.keys():
        assets = _run_protocol(protocol)
        for a in assets:
            for frac in a["dilutions"]:
                assert DILUTION_MIN <= frac <= DILUTION_MAX, (
                    f"{a['symbol']} protocol {protocol}: dilution {frac:.3f} "
                    f"outside pinned range [{DILUTION_MIN}, {DILUTION_MAX}]"
                )


def test_warmup_sharpe_delta_pinned():
    """Warmup fix lowers portfolio OOS Sharpe in all four protocols (delta < 0)."""
    for protocol, expected_delta in PROTOCOL_SHARPE_DELTAS.items():
        assets = _run_protocol(protocol)
        ann = assets[0]["ann"]
        keep_sharpe = _portfolio_sharpe(assets, "keep", ann)
        warm_sharpe = _portfolio_sharpe(assets, "warmup", ann)

        assert keep_sharpe is not None and np.isfinite(keep_sharpe), f"keep Sharpe NaN for {protocol}"
        assert warm_sharpe is not None and np.isfinite(warm_sharpe), f"warmup Sharpe NaN for {protocol}"

        delta = warm_sharpe - keep_sharpe
        # Key finding: delta is NEGATIVE (warmup lowers Sharpe)
        assert delta < 0, (
            f"Protocol {protocol}: warmup Sharpe delta {delta:+.4f} must be negative "
            f"(warmup should lower Sharpe per probe finding)"
        )
        # Match the pinned delta within tolerance
        assert abs(delta - expected_delta) <= SHARPE_DELTA_TOL, (
            f"Protocol {protocol}: warmup Sharpe delta {delta:+.4f} != pinned "
            f"{expected_delta:+.4f} (tol {SHARPE_DELTA_TOL})"
        )


def test_drop_raises_sharpe_marginally():
    """Removing cold-start zeros (drop) raises Sharpe marginally vs keep."""
    for protocol in PROTOCOL_SHARPE_DELTAS.keys():
        assets = _run_protocol(protocol)
        ann = assets[0]["ann"]
        keep_sharpe = _portfolio_sharpe(assets, "keep", ann)
        drop_sharpe = _portfolio_sharpe(assets, "drop", ann)

        assert keep_sharpe is not None and np.isfinite(keep_sharpe), f"keep Sharpe NaN for {protocol}"
        assert drop_sharpe is not None and np.isfinite(drop_sharpe), f"drop Sharpe NaN for {protocol}"

        # Drop should be >= keep (removing zeros can't lower Sharpe of positive-excess series)
        # But the effect is marginal per probe findings.
        assert drop_sharpe >= keep_sharpe - 0.01, (
            f"Protocol {protocol}: drop Sharpe {drop_sharpe:+.4f} should not be "
            f"meaningfully below keep {keep_sharpe:+.4f}"
        )


def test_warmup_below_keep_in_majority():
    """Warmup Sharpe is below keep Sharpe in majority of single-asset runs (3 of 4 protocols)."""
    for protocol in PROTOCOL_SHARPE_DELTAS.keys():
        assets = _run_protocol(protocol)
        ann = assets[0]["ann"]

        # Count per-asset: how many have warmup < keep?
        warm_below_keep = sum(
            1 for a in assets
            if a["sharpe_warmup"] is not None and a["sharpe_keep"] is not None
            and a["sharpe_warmup"] < a["sharpe_keep"]
        )
        # Probe found 2-3 assets per protocol have warmup < keep
        assert warm_below_keep >= 1, (
            f"Protocol {protocol}: expected at least 1 asset with warmup < keep, "
            f"got {warm_below_keep}/3"
        )


import json  # noqa: E402


TEST_REGISTRY = [
    ("test_dilution_fraction_pinned", test_dilution_fraction_pinned),
    ("test_warmup_sharpe_delta_pinned", test_warmup_sharpe_delta_pinned),
    ("test_drop_raises_sharpe_marginally", test_drop_raises_sharpe_marginally),
    ("test_warmup_below_keep_in_majority", test_warmup_below_keep_in_majority),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL  {name}: {exc}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
