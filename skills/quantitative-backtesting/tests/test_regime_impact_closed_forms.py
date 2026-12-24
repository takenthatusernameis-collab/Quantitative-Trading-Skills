#!/usr/bin/env python3
"""Regression guard for regime-aware market-impact closed forms.

Pins the sqrt market-impact closed form for the panel and book pricing paths,
default (equal-weighted) and notional-weighted aggregation, across single-asset
and panel inputs. Deterministic, offline, no committed fixtures required.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from utils import book_market_impact_cost, market_impact_cost  # noqa: E402

PERIODS = 6
DATES = pd.date_range("2020-01-01", periods=PERIODS, freq="B")
SYMBOLS = ["AAA", "BBB", "CCC"]
CLOSE = pd.DataFrame(
    {sym: np.full(PERIODS, px) for sym, px in zip(SYMBOLS, [100.0, 200.0, 50.0])},
    index=DATES,
)
VOLUME = pd.DataFrame(
    {sym: np.full(PERIODS, vol) for sym, vol in zip(SYMBOLS, [1_000_000.0, 2_000_000.0, 500_000.0])},
    index=DATES,
)
RAW_RETURNS = pd.Series(np.zeros(PERIODS), index=DATES)
POSITION_CHANGES = pd.Series([0.0, 1.0, 0.0, 0.5, 0.0, 1.0], index=DATES)
COEFFICIENT = 0.5
INITIAL_CAPITAL = 100_000.0
ADV_WINDOW = 20

REGIMES = pd.Series(
    ["high_vol", "low_vol", "high_vol", "high_vol", "low_vol", "low_vol"], index=DATES
)
REGIME_COEFFS = {"high_vol": 1.0, "low_vol": 0.1}

EQUITY = INITIAL_CAPITAL * (1 + RAW_RETURNS).cumprod()
N_ASSETS = len(SYMBOLS)
PER_ASSET_NOTIONAL = (POSITION_CHANGES * EQUITY) / N_ASSETS
ADV_NOTIONAL = VOLUME.rolling(window=ADV_WINDOW, min_periods=1).mean() * CLOSE
PARTICIPATION = PER_ASSET_NOTIONAL.values[:, None] / ADV_NOTIONAL.values
PERIOD_COEFF = REGIMES.map(REGIME_COEFFS).fillna(COEFFICIENT).values


def _expected_panel(participation, period_coeff, aggregation="panel"):
    if aggregation == "notional-weighted":
        return (
            period_coeff[:, None]
            * np.sqrt(participation)
            * (PER_ASSET_NOTIONAL.values[:, None] / EQUITY.values[:, None])
        ).sum(axis=1)
    return (period_coeff[:, None] * np.sqrt(participation)).mean(axis=1)


def _book_inputs():
    held_book = pd.DataFrame(
        {
            "AAA": [0.5, 0.5, 0.5, -0.5, -0.5, 0.5],
            "BBB": [-0.5, -0.5, -0.5, 0.5, 0.5, -0.5],
            "CCC": [0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        },
        index=DATES,
    )
    traded_weight = held_book.diff().abs()
    traded_notional = traded_weight.mul(EQUITY, axis=0)
    participation_b = (traded_notional / ADV_NOTIONAL).fillna(0).values
    return held_book, traded_weight, participation_b


def _expected_book(participation_b, period_coeff, aggregation="panel", traded_weight=None):
    if aggregation == "notional-weighted":
        return (
            period_coeff[:, None]
            * np.sqrt(participation_b)
            * traded_weight.fillna(0.0).values
        ).sum(axis=1)
    return (period_coeff[:, None] * np.sqrt(participation_b)).mean(axis=1)


def test_panel_sqrt_default_aggregation_regime_aware():
    res = market_impact_cost(
        POSITION_CHANGES,
        RAW_RETURNS,
        CLOSE,
        VOLUME,
        is_panel=True,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    expected = _expected_panel(PARTICIPATION, PERIOD_COEFF, "panel")
    assert np.allclose(res.values, expected, atol=1e-12)


def test_panel_sqrt_notional_weighted_regime_aware():
    res = market_impact_cost(
        POSITION_CHANGES,
        RAW_RETURNS,
        CLOSE,
        VOLUME,
        is_panel=True,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        impact_aggregation="notional-weighted",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    expected = _expected_panel(PARTICIPATION, PERIOD_COEFF, "notional-weighted")
    assert np.allclose(res.values, expected, atol=1e-12)


def test_book_sqrt_default_aggregation_regime_aware():
    held_book, traded_weight, participation_b = _book_inputs()
    res = book_market_impact_cost(
        held_book=held_book,
        raw_returns=RAW_RETURNS,
        close=CLOSE,
        volume=VOLUME,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    expected = _expected_book(participation_b, PERIOD_COEFF, "panel", traded_weight)
    assert np.allclose(res.values, expected, atol=1e-12)


def test_book_sqrt_notional_weighted_regime_aware():
    held_book, traded_weight, participation_b = _book_inputs()
    res = book_market_impact_cost(
        held_book=held_book,
        raw_returns=RAW_RETURNS,
        close=CLOSE,
        volume=VOLUME,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        impact_aggregation="notional-weighted",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    expected = _expected_book(
        participation_b, PERIOD_COEFF, "notional-weighted", traded_weight
    )
    assert np.allclose(res.values, expected, atol=1e-12)


def test_single_asset_sqrt_default_aggregation_regime_aware():
    res = market_impact_cost(
        POSITION_CHANGES,
        RAW_RETURNS,
        CLOSE["AAA"],
        VOLUME["AAA"],
        is_panel=False,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    adv_notional_s = VOLUME["AAA"].rolling(window=ADV_WINDOW, min_periods=1).mean() * CLOSE["AAA"]
    participation_s = (POSITION_CHANGES * EQUITY) / adv_notional_s
    expected = PERIOD_COEFF * np.sqrt(participation_s)
    assert np.allclose(res.values, expected.values, atol=1e-12)


def test_single_asset_sqrt_notional_weighted_regime_aware():
    res = market_impact_cost(
        POSITION_CHANGES,
        RAW_RETURNS,
        CLOSE["AAA"],
        VOLUME["AAA"],
        is_panel=False,
        impact_coefficient=COEFFICIENT,
        adv_window=ADV_WINDOW,
        initial_capital=INITIAL_CAPITAL,
        impact_model="sqrt",
        impact_aggregation="notional-weighted",
        regimes=REGIMES,
        regime_impact_coefficients=REGIME_COEFFS,
    )
    adv_notional_s = VOLUME["AAA"].rolling(window=ADV_WINDOW, min_periods=1).mean() * CLOSE["AAA"]
    participation_s = (POSITION_CHANGES * EQUITY) / adv_notional_s
    expected = PERIOD_COEFF * np.sqrt(participation_s) * POSITION_CHANGES
    assert np.allclose(res.values, expected.values, atol=1e-12)
