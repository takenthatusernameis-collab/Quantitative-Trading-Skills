#!/usr/bin/env python3
"""End-to-end machinery check: CarryStrategy through walk_forward_analysis
with panel book pricing on a synthetic annualized_carry panel.

WHAT THIS IS
    A check on the *test machinery*, not on any strategy, security or market.

    CarryStrategy was recently hardened so that it never silently substitutes
    the 12-month price-return momentum proxy: it requires ``annualized_carry``
    (or the documented MultiIndex ``carry`` alias) and raises by default. This
    test drives that machinery end-to-end through ``walk_forward_analysis``
    with ``panel_pricing="book"`` on a synthetic panel that carries an
    ``annualized_carry`` column per asset, proving the carry strategy, the
    book-pricing engine, and the Deflated Sharpe correction compose correctly.

    Synthetic only, deterministic (seeded), offline, no live network, no
    engine changes, no tuning. NOT evidence about any security or market.

OBSERVATION (not a regression): walk_forward_analysis wraps the per-period
book construction in ``try/except Exception`` (walk_forward.py:938-941) so a
carry strategy missing ``annualized_carry`` degrades to ``total_oos_return=None``
rather than raising. The strategy itself still raises directly
(test_carry_strategy_requires_explicit_carry.py); this test only covers the
happy path with valid carry data.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "tests"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

PARAM_GRID = {"carry_threshold": [0.0], "carry_lookback": [21]}


def _ohlc_with_carry(periods=500, seed=0, carry=0.02):
    """One asset's OHLCV plus a constant annualized_carry column."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2020-01-01", periods=periods)
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods)))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": 1_000_000.0,
            "annualized_carry": carry,
        },
        index=index,
    )


def _panel():
    """Two-asset panel with opposing carry signs so the long/short book is
    exercised (A carries positive, B carries negative)."""
    return {
        "A": _ohlc_with_carry(seed=0, carry=0.02),
        "B": _ohlc_with_carry(seed=1, carry=-0.01),
    }


def _factory(params):
    return build_strategy("carry", json.dumps(params))


def _run(panel):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=12,
            test_months=3,
            step_months=3,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def test_carry_walk_forward_book_runs_end_to_end():
    """walk_forward_analysis with panel_pricing="book" must complete on a
    synthetic annualized_carry panel and surface a well-formed summary."""
    result, out = _run(_panel())
    summary = result["summary"]

    assert isinstance(result, dict)
    assert "summary" in result
    assert summary.get("panel_pricing") == "book"
    assert summary.get("periods_with_position", 0) >= 1, "carry book should take positions"
    assert summary.get("total_oos_return") is not None
    assert summary.get("n_periods", 0) >= 1
    dsr = summary.get("deflated_sharpe") or {}
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials", 0) >= 1


def test_carry_book_diagnostic_is_present():
    """In book mode the engine surfaces the per-asset book diagnostic for a
    carry strategy that exposes a per-asset target book."""
    result, _ = _run(_panel())
    diag = result["summary"].get("book_diagnostic")
    assert diag is not None, "book diagnostic must be present for a book-priced panel"
    assert diag.get("gross_book") is not None
    assert diag.get("net_exposure") is not None
    assert diag.get("cost_basis") == "book"
    # The carry strategy trades both legs, so turnover should be nonzero.
    assert diag.get("gross_turnover", 0.0) > 0.0


def _multiindex_panel(carry_field, periods=500, seed=0):
    """Single MultiIndex OHLCV panel with per-asset carry under the given
    column name (the documented bare ``carry`` alias or the explicit
    ``annualized_carry``). Both panels carry identical OHLCV and carry values
    so they are directly comparable end-to-end."""
    index = pd.bdate_range("2020-01-01", periods=periods)
    columns, data = [], {}
    for i, (symbol, carry) in enumerate((("A", 0.02), ("B", -0.01))):
        rng = np.random.default_rng(seed + i)
        close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods)))
        open_ = close * (1.0 + rng.normal(0.0, 0.002, periods))
        high = np.maximum(open_, close) * (1.0 + np.abs(rng.normal(0.0, 0.002, periods)))
        low = np.minimum(open_, close) * (1.0 - np.abs(rng.normal(0.0, 0.002, periods)))
        volume = np.full(periods, 1_000_000.0)
        for level, values in (
            ("open", open_),
            ("high", high),
            ("low", low),
            ("close", close),
            ("volume", volume),
            (carry_field, np.full(periods, carry)),
        ):
            columns.append((level, symbol))
            data[(level, symbol)] = values
    return pd.DataFrame(
        np.column_stack([data[c] for c in columns]),
        index=index,
        columns=pd.MultiIndex.from_tuples(columns),
    )


def test_carry_multiindex_alias_runs_end_to_end_and_matches_explicit():
    """The documented bare MultiIndex ``carry`` alias must drive the same
    book-priced walk-forward result as the explicit ``annualized_carry``
    column. This covers engine composition (the alias survives into the
    book-priced path); the unit-level proof that the alias is true carry and
    not a momentum proxy lives in
    test_carry_strategy_requires_explicit_carry.py."""
    alias_result, _ = _run(_multiindex_panel("carry"))
    explicit_result, _ = _run(_multiindex_panel("annualized_carry"))

    alias_summary = alias_result["summary"]
    explicit_summary = explicit_result["summary"]

    assert alias_summary.get("panel_pricing") == "book"
    assert alias_summary.get("periods_with_position", 0) >= 1
    assert alias_summary.get("total_oos_return") is not None
    alias_diagnostic = alias_summary.get("book_diagnostic") or {}
    assert alias_diagnostic.get("cost_basis") == "book"
    assert alias_diagnostic.get("gross_turnover", 0.0) > 0.0
    assert (alias_summary.get("deflated_sharpe") or {}).get("p_value") is not None

    # Same OHLCV and carry values, different column label: results must match.
    assert explicit_summary.get("total_oos_return") is not None
    assert alias_summary["total_oos_return"] == pytest.approx(
        explicit_summary["total_oos_return"], rel=0.0, abs=0.0
    )
    assert (alias_summary.get("deflated_sharpe") or {}).get("p_value") == pytest.approx(
        (explicit_summary.get("deflated_sharpe") or {}).get("p_value"),
        rel=0.0,
        abs=0.0,
    )


def test_carry_strategy_raises_without_annualized_carry():
    """The carry strategy itself raises on missing ``annualized_carry`` (no
    silent momentum proxy) — direct call, mirroring the unit-test contract."""
    strategy = build_strategy("carry", json.dumps({"carry_lookback": 21, "carry_threshold": 0.0, "allow_short": True}))
    panel_no_carry = {
        symbol: df.drop(columns=["annualized_carry"]) for symbol, df in _panel().items()
    }
    with pytest.raises(ValueError, match="annualized_carry"):
        strategy.generate_target_weights(panel_no_carry)


if __name__ == "__main__":
    test_carry_walk_forward_book_runs_end_to_end()
    test_carry_book_diagnostic_is_present()
    test_carry_multiindex_alias_runs_end_to_end_and_matches_explicit()
    test_carry_strategy_raises_without_annualized_carry()
    print("OK")
