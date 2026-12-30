#!/usr/bin/env python3
"""Regression test: CarryStrategy must not silently substitute the momentum proxy.

The 12-month price-return proxy conflates carry with momentum. It is therefore
an explicit opt-in (``allow_momentum_proxy=true``), never the default. Without
``annualized_carry`` and without that opt-in, signal generation must raise.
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


def _ohlc(periods=300, seed=0):
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2020-01-01", periods=periods)
    close = pd.Series(
        100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods))), index=index
    )
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": 1_000_000.0,
        },
        index=index,
    )


def _panel():
    return {"A": _ohlc(), "B": _ohlc(seed=1)}


def _params(**overrides):
    params = {
        "carry_lookback": 21,
        "carry_threshold": 0.0,
        "allow_short": True,
    }
    params.update(overrides)
    return params


def test_missing_carry_raises_by_default_single_asset():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="annualized_carry"):
        strategy.generate_signals(_ohlc())


def test_missing_carry_raises_by_default_panel():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="annualized_carry"):
        strategy.generate_signals(_panel())


def test_missing_carry_error_names_opt_in():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="allow_momentum_proxy"):
        strategy.generate_signals(_ohlc())


def test_proxy_opt_in_matches_explicit_column_single_asset():
    df = _ohlc()
    opt_in = build_strategy("carry", json.dumps(_params(allow_momentum_proxy=True)))
    explicit = build_strategy("carry", json.dumps(_params()))
    pd.testing.assert_series_equal(
        opt_in.generate_signals(df),
        explicit.generate_signals(
            df.assign(annualized_carry=df["close"].pct_change(252))
        ),
    )


def test_proxy_opt_in_matches_explicit_column_panel():
    opt_in = build_strategy("carry", json.dumps(_params(allow_momentum_proxy=True)))
    explicit = build_strategy("carry", json.dumps(_params()))
    explicit_panel = {
        symbol: df.assign(annualized_carry=df["close"].pct_change(252))
        for symbol, df in _panel().items()
    }
    pd.testing.assert_series_equal(
        opt_in.generate_signals(_panel()),
        explicit.generate_signals(explicit_panel),
    )


def _multiindex_panel(carry_field="annualized_carry"):
    """MultiIndex panel whose first level is ``carry_field`` plus ``close``."""
    rng_a = np.random.default_rng(0)
    rng_b = np.random.default_rng(1)
    idx = pd.bdate_range("2020-01-01", periods=300)
    close_a = pd.Series(
        100.0 * np.exp(np.cumsum(rng_a.normal(0.0, 0.01, 300))), index=idx
    )
    close_b = pd.Series(
        100.0 * np.exp(np.cumsum(rng_b.normal(0.0, 0.01, 300))), index=idx
    )
    carry = close_a.pct_change(252).to_frame("A").join(
        close_b.pct_change(252).rename("B")
    )
    columns = pd.MultiIndex.from_tuples(
        [(carry_field, "A"), (carry_field, "B"), ("close", "A"), ("close", "B")]
    )
    return pd.DataFrame(
        np.column_stack([carry["A"].values, carry["B"].values, close_a.values, close_b.values]),
        index=idx,
        columns=columns,
    )


def _drop_carry_columns(data: pd.DataFrame) -> pd.DataFrame:
    return data.drop(
        columns=pd.MultiIndex.from_tuples([("annualized_carry", "A"), ("annualized_carry", "B")])
    )


def test_multiindex_annualized_carry_panel_generates_signals():
    strategy = build_strategy("carry", json.dumps(_params()))
    signals = strategy.generate_signals(_multiindex_panel("annualized_carry"))
    assert isinstance(signals, pd.Series)
    assert len(signals) > 0


def test_multiindex_carry_alias_is_true_carry_not_proxy():
    """The documented MultiIndex ``carry`` alias is true carry: it works without
    ``allow_momentum_proxy`` and matches the ``annualized_carry`` column exactly.
    """
    strategy = build_strategy("carry", json.dumps(_params()))
    alias_signals = strategy.generate_signals(_multiindex_panel("carry"))
    explicit_signals = strategy.generate_signals(_multiindex_panel("annualized_carry"))
    pd.testing.assert_series_equal(alias_signals, explicit_signals)


def test_multiindex_carry_alias_generates_target_weights():
    strategy = build_strategy("carry", json.dumps(_params()))
    weights = strategy.generate_target_weights(_multiindex_panel("carry"))
    assert weights is not None


def test_multiindex_missing_carry_raises_in_signals():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="annualized_carry|carry"):
        strategy.generate_signals(_drop_carry_columns(_multiindex_panel("annualized_carry")))


def test_multiindex_missing_carry_raises_in_target_weights():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="annualized_carry|carry"):
        strategy.generate_target_weights(_drop_carry_columns(_multiindex_panel("annualized_carry")))


def _multiindex_panel_both_fields():
    """MultiIndex panel carrying both the canonical and alias carry levels."""
    rng_a = np.random.default_rng(0)
    rng_b = np.random.default_rng(1)
    idx = pd.bdate_range("2020-01-01", periods=300)
    close_a = pd.Series(
        100.0 * np.exp(np.cumsum(rng_a.normal(0.0, 0.01, 300))), index=idx
    )
    close_b = pd.Series(
        100.0 * np.exp(np.cumsum(rng_b.normal(0.0, 0.01, 300))), index=idx
    )
    carry_a = close_a.pct_change(252)
    carry_b = close_b.pct_change(252)
    columns = pd.MultiIndex.from_tuples(
        [
            ("annualized_carry", "A"),
            ("annualized_carry", "B"),
            ("carry", "A"),
            ("carry", "B"),
            ("close", "A"),
            ("close", "B"),
        ]
    )
    return pd.DataFrame(
        np.column_stack(
            [
                carry_a.values,
                carry_b.values,
                carry_a.values,
                carry_b.values,
                close_a.values,
                close_b.values,
            ]
        ),
        index=idx,
        columns=columns,
    )


def test_multiindex_both_carry_fields_raises_in_signals():
    """The documented 'exactly one' contract is enforced: ambiguous input is an
    error, not a silent precedence of one carry field over the other."""
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="both 'annualized_carry' and 'carry'"):
        strategy.generate_signals(_multiindex_panel_both_fields())


def test_multiindex_both_carry_fields_raises_in_target_weights():
    strategy = build_strategy("carry", json.dumps(_params()))
    with pytest.raises(ValueError, match="both 'annualized_carry' and 'carry'"):
        strategy.generate_target_weights(_multiindex_panel_both_fields())