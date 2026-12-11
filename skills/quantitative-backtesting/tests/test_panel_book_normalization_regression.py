#!/usr/bin/env python3
"""Regression guard: per-asset panel books must be portfolio weights.

``StrategyBase.generate_target_weights`` contracts that the book is a set of
portfolio weights: ``sum(|w|) <= 1`` per row and the net exposure ``sum(w)``
matches the scalar signal from ``generate_signals`` (strategy_builder.py
docstring). Per-asset strategies whose signal is the cross-sectional mean of
per-asset positions (+1/0/-1 units) must therefore expose ``position / N``
weights, not the raw per-asset units. Returning the raw units silently
leverages every book-priced panel backtest by up to ``N``x (gross exposure
up to ``N``), which inflates beta/volatility and can compound a
positive-Sharpe series to a -100% total return (observed on
crypto_real_expanded in V59/V60).

This guard pins the contract on a deterministic synthetic 10-asset panel:
for every mean-of-per-asset-positions strategy, ``sum(w)`` must equal the
scalar signal on every defined bar. Unit-position strategies must also
satisfy ``sum(|w|) <= 1``; volatility-sized strategies may reach the 2x
per-asset cap divided by N, i.e. ``sum(|w|) <= 2``.

``multi_pair_zscore_mean_reversion`` is covered here too: each of the
45 pairs on this panel is an equal-weight sleeve (aggregate book divided
by the pair count), so gross stays <= 1 and the dollar-neutral book's net
exposure 0 matches its flat scalar signal. Before that normalization the
raw summed per-pair books reached gross 24 on this panel.

DualMomentum is a documented exception to ``sum(w) == signal`` (book fully
invested in selected names, gross == 1.0, deliberately more invested than
its scalar signal ``n_selected / n_assets``). It is covered below by its own
guard pinning exactly that documented relationship -- long-only, gross ==
net in {0, 1}, net == 1{signal > 0}, selected names held equally at
``1 / n_selected`` -- so the exception cannot drift silently into a
different (or leveraged) book. ``zscore_mean_reversion`` (single-pair book,
gross 1.0 by construction) and ``kelly_criterion`` return no book on an N>2
panel, so they are not covered here.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from strategy_builder import build_strategy

N_ASSETS = 10
N_BARS = 300

# strategies whose signal is the mean of per-asset unit positions
UNIT_POSITION_STRATEGIES = [
    "sma_crossover",
    "ema_crossover",
    "macd",
    "bollinger_bands",
    "rsi_mean_reversion",
    "donchian_breakout",
    "time_series_momentum",
    "fx_carry_mean_reversion",
    "cross_sectional_momentum",
    "cross_sectional_mean_reversion",
    "cross_sectional_low_volatility",
    "multi_pair_zscore_mean_reversion",
]

# strategies whose signal is the mean of volatility/carry-sized per-asset
# positions (per-asset cap 2x, so gross may reach 2.0 after normalization)
SIZED_POSITION_STRATEGIES = [
    "volatility_managed_momentum",
    "volatility_targeting",
    "carry",
]


def _synthetic_panel() -> dict:
    rng = np.random.default_rng(0)
    idx = pd.bdate_range("2020-01-01", periods=N_BARS)
    data = {}
    for i in range(N_ASSETS):
        close = pd.Series(
            100.0 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, N_BARS))), index=idx
        )
        df = pd.DataFrame(
            {
                "open": close,
                "high": close * 1.01,
                "low": close * 0.99,
                "close": close,
                "volume": 1_000_000.0,
                "annualized_carry": pd.Series(
                    rng.normal(0.02, 0.01, N_BARS), index=idx
                ),
            },
            index=idx,
        )
        data[f"S{i}"] = df
    return data


PANEL = _synthetic_panel()


def _assert_book_matches_signal(strategy_name: str, max_gross: float) -> None:
    strategy = build_strategy(strategy_name)
    weights = strategy.generate_target_weights(PANEL)
    assert weights is not None, f"{strategy_name}: expected a target book"
    assert set(weights.columns) == set(PANEL), (
        f"{strategy_name}: book columns {list(weights.columns)} != panel symbols"
    )
    gross = weights.abs().sum(axis=1)
    assert gross.max() <= max_gross + 1e-12, (
        f"{strategy_name}: gross exposure {gross.max():.4f} exceeds {max_gross}; "
        "book weights are per-asset units, not portfolio weights"
    )
    signal = strategy.generate_signals(PANEL)
    net = weights.sum(axis=1)
    common = signal.reindex(net.index)
    mask = common.notna() & net.notna()
    assert mask.sum() > 0, f"{strategy_name}: no overlapping signal/book bars"
    max_diff = (net[mask] - common[mask]).abs().max()
    assert max_diff <= 1e-9, (
        f"{strategy_name}: sum(w) differs from scalar signal by {max_diff:.6f}; "
        "book and signal must describe the same portfolio"
    )


@pytest.mark.parametrize("strategy_name", UNIT_POSITION_STRATEGIES)
def test_unit_position_panel_book_is_portfolio_weights(strategy_name):
    _assert_book_matches_signal(strategy_name, max_gross=1.0)


@pytest.mark.parametrize("strategy_name", SIZED_POSITION_STRATEGIES)
def test_sized_position_panel_book_matches_signal(strategy_name):
    _assert_book_matches_signal(strategy_name, max_gross=2.0)


DUAL_MOMENTUM_PARAMS = [
    {},
    {"lookback": 20, "top_quantile": 0.5, "risk_free_rate": 0.0},
]


@pytest.mark.parametrize("params", DUAL_MOMENTUM_PARAMS)
def test_dual_momentum_book_is_documented_exception(params):
    strategy = build_strategy("dual_momentum", json.dumps(params))
    weights = strategy.generate_target_weights(PANEL)
    assert weights is not None, "dual_momentum: expected a target book"
    assert set(weights.columns) == set(PANEL), (
        f"dual_momentum: book columns {list(weights.columns)} != panel symbols"
    )
    assert float(weights.min().min()) >= 0.0, "dual_momentum: book must be long-only"

    signal = strategy.generate_signals(PANEL).reindex(weights.index)
    net = weights.sum(axis=1)
    gross = weights.abs().sum(axis=1)
    invested = net > 1e-12

    assert invested.any(), "dual_momentum: guard panel produced no invested row (vacuous)"
    assert (~invested).any(), "dual_momentum: guard panel produced no cash row (vacuous)"
    assert (gross.max() <= 1.0 + 1e-12), (
        f"dual_momentum: gross exposure {gross.max():.6f} exceeds 1.0"
    )
    assert np.allclose(gross, net, atol=1e-9), (
        "dual_momentum: long-only book must have gross == net"
    )
    assert set(np.round(net[invested], 9)) == {1.0}, (
        "dual_momentum: invested rows must be fully invested (net == 1.0)"
    )
    assert np.allclose(net, (signal > 0).astype(float), atol=1e-9), (
        "dual_momentum: net must be 1{signal > 0}, per its documented book"
    )
    assert ((net >= signal - 1e-9) & (signal >= -1e-9)).all(), (
        "dual_momentum: book must be at least as invested as the scalar signal"
    )
    assert (net > signal + 1e-9).any(), (
        "dual_momentum: documented book/signal exception was not exercised"
    )

    n_nonzero = (weights.abs() > 1e-12).sum(axis=1)
    assert np.allclose(signal, n_nonzero / N_ASSETS, atol=1e-9), (
        "dual_momentum: scalar signal must be n_selected / n_assets on this panel"
    )
    for _, row in weights[invested].iterrows():
        nonzero = row[row.abs() > 1e-12]
        assert np.allclose(nonzero, nonzero.iloc[0], atol=1e-12), (
            "dual_momentum: selected names must be held equally"
        )
        assert abs(float(nonzero.sum()) - 1.0) <= 1e-9, (
            "dual_momentum: invested row weights must sum to 1.0"
        )


def test_dual_momentum_single_asset_book_is_none():
    strategy = build_strategy("dual_momentum", json.dumps({"lookback": 20}))
    single_asset = next(iter(PANEL.values()))
    assert strategy.generate_target_weights(single_asset) is None


def test_dual_momentum_multiindex_book_matches_dict_book():
    params = {"lookback": 20, "top_quantile": 0.5, "risk_free_rate": 0.0}
    strategy = build_strategy("dual_momentum", json.dumps(params))
    frames = []
    for symbol, frame in PANEL.items():
        multi = frame.copy()
        multi.columns = pd.MultiIndex.from_product([frame.columns, [symbol]])
        frames.append(multi)
    multiindex_panel = pd.concat(frames, axis=1).sort_index(axis=1)
    dict_weights = strategy.generate_target_weights(PANEL)
    multiindex_weights = strategy.generate_target_weights(multiindex_panel)
    assert multiindex_weights is not None
    aligned = multiindex_weights.reindex(columns=dict_weights.columns)
    assert np.allclose(aligned.to_numpy(), dict_weights.to_numpy(), atol=1e-12), (
        "dual_momentum: MultiIndex and dict panel books must be identical"
    )
