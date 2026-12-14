#!/usr/bin/env python3
"""Liquidity-event capacity validation on MSFT/GOOGL fixtures (§8.3, addendum §12).

Extension of the AAPL-only §11 slice (session 260/261,
``test_liquidity_event_capacity_validation_real_aapl.py``, unchanged)
to the two remaining committed single-name fixtures, on identical
locked scope. Pre-registered hypothesis (two-sided, per-name verdicts;
the direction is never pinned by these tests):

    "ADV-based capacity contracts during a dated liquidity-stress window."

Window: 2020-02-19 .. 2020-03-23 (COVID-19 stress). Fixtures:
assets/example_data/real_market_data/{MSFT,GOOGL}.csv
(2020-01-02 .. 2025-12-30, 1507 bars each).

Only arithmetic is pinned: every reported number recomputes
independently from raw fixture bars (``volume.rolling(20,
min_periods=1).mean() * close``, impact ``max_impact * adv /
impact_coefficient``, participation ``rate * adv``, zero cost drag,
``min()`` of the two), including session 261's explicit per-bar loop
form for the pre-window vs in-window median capacity comparison that
carries the conclusion. Observed direction at probe time (session 262,
re-derived from raw bars, not asserted): on both names the in-window
median recomputed capacity exceeded the pre-window median (MSFT ratio
~2.12, GOOGL ~1.20) and all 24 window bars are ``unknown`` so regime
caps cannot bind there -- the hypothesis is falsified on each name,
as on AAPL. That direction follows from the pinned medians; it is
recorded, never asserted as an inequality. A falsified hypothesis
reported honestly is a successful outcome of this slice.

Locked before measurement (addendum §12, identical to §11): impact
coefficient 0.5, max_impact 0.0005, adv_window 20, default
leverage/funding (zero drag), flat rate 0.10 (far above the 0.001
impact-equivalent rate: slack), regime caps bear_high 0.01 /
bear_low 0.02.

No profitability or capacity claim; capacity is an execution-side
control. Offline, committed fixtures only. No live network.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import estimate_capacity  # noqa: E402
from regime_detection import detect_combined_regime  # noqa: E402

ASSETS_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ["MSFT", "GOOGL"]

IMPACT_COEFFICIENT = 0.5
MAX_IMPACT = 0.0005
ADV_WINDOW = 20
FLAT_RATE = 0.10
REGIME_CAPS = {"bear_high": 0.01, "bear_low": 0.02}

STRESS_START = "2020-02-19"
STRESS_END = "2020-03-23"
PRE_START = "2020-01-01"
PRE_END = "2020-02-18"

EXPECTED_BARS = 1507
EXPECTED_FIRST = "2020-01-02"
EXPECTED_LAST = "2025-12-30"


def _load(symbol: str) -> pd.DataFrame:
    path = ASSETS_DIR / f"{symbol}.csv"
    assert path.exists(), f"missing committed fixture {path}"
    df = pd.read_csv(path)
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _recomputed_per_period_capacity(df: pd.DataFrame) -> pd.Series:
    """Independent per-period capacity from raw bars (no estimate_capacity).

    Mirrors estimate_capacity's single-asset series path: rolling ADV
    (min_periods=1), linear impact at max_impact/impact_coefficient,
    flat participation cap, min() of the two, zero cost drag.
    """
    adv_notional = (
        df["volume"].rolling(window=ADV_WINDOW, min_periods=1).mean() * df["close"]
    )
    impact = MAX_IMPACT * adv_notional / IMPACT_COEFFICIENT
    participation = FLAT_RATE * adv_notional
    capacity = np.minimum(impact, participation)
    return capacity.replace([np.inf, -np.inf], np.nan).dropna()


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_fixture_span_and_stress_window_labels(symbol):
    df = _load(symbol)
    assert len(df) == EXPECTED_BARS
    assert str(df.index[0].date()) == EXPECTED_FIRST
    assert str(df.index[-1].date()) == EXPECTED_LAST

    stress = df.loc[STRESS_START:STRESS_END]
    assert len(stress) == 24
    assert str(stress.index[0].date()) == STRESS_START
    assert str(stress.index[-1].date()) == STRESS_END

    labels = detect_combined_regime(df["close"])
    win_labels = labels.loc[STRESS_START:STRESS_END]
    assert sorted(win_labels.unique().tolist()) == ["unknown"]

    # Observed, not asserted as a directional claim: both medians are
    # computed for the record (the capacity comparison is pinned
    # directly in the loop test below).
    pre_median = float(df.loc[PRE_START:PRE_END]["volume"].median())
    stress_median = float(stress["volume"].median())
    assert pre_median > 0 and stress_median > 0


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_stress_window_trend_aggregates_recompute_from_raw_bars(symbol):
    df = _load(symbol)
    cap = estimate_capacity(
        df,
        IMPACT_COEFFICIENT,
        max_impact=MAX_IMPACT,
        adv_window=ADV_WINDOW,
        max_participation_rate=FLAT_RATE,
    )
    assert cap["estimable"] is True

    series = _recomputed_per_period_capacity(df)
    assert len(series) == EXPECTED_BARS  # min_periods=1 covers every bar

    trend = cap["capacity_trend"]
    assert trend["n_periods"] == EXPECTED_BARS
    assert trend["min_capacity"] == pytest.approx(series.min(), rel=1e-9)
    assert trend["median_capacity"] == pytest.approx(series.median(), rel=1e-9)
    assert trend["max_capacity"] == pytest.approx(series.max(), rel=1e-9)

    # Point-in-time: the trend's end reading equals the last-bar estimate,
    # which is the impact reading at the last bar (zero drag).
    assert trend["last_capacity"] == pytest.approx(
        cap["estimated_capacity"], rel=1e-12
    )
    assert trend["last_capacity"] == pytest.approx(series.iloc[-1], rel=1e-9)
    assert cap["estimated_capacity"] == pytest.approx(series.iloc[-1], rel=1e-9)


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_regime_caps_cannot_bind_readings_identical_to_flat(symbol):
    """Flat 0.10 vs bear_high 0.01 / bear_low 0.02: impact (0.001*adv) binds
    everywhere, so neither cap binds in any period and the two readings are
    identical. This is the arithmetic side of "regime caps cannot bind
    through the all-unknown stress window" -- a binding fact, not a direction
    claim about the hypothesis.
    """
    df = _load(symbol)
    flat = estimate_capacity(
        df,
        IMPACT_COEFFICIENT,
        max_impact=MAX_IMPACT,
        adv_window=ADV_WINDOW,
        max_participation_rate=FLAT_RATE,
    )
    regime = estimate_capacity(
        df,
        IMPACT_COEFFICIENT,
        max_impact=MAX_IMPACT,
        adv_window=ADV_WINDOW,
        regime_participation_rates=REGIME_CAPS,
    )

    assert regime["estimated_capacity"] == pytest.approx(flat["estimated_capacity"])
    assert regime["cost_adjusted_capacity"] == pytest.approx(flat["cost_adjusted_capacity"])
    assert regime["impact_capacity"] == pytest.approx(flat["impact_capacity"])
    for key in (
        "min_capacity",
        "median_capacity",
        "max_capacity",
        "last_capacity",
        "n_periods",
    ):
        assert regime["capacity_trend"][key] == pytest.approx(
            flat["capacity_trend"][key]
        ), key


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_per_period_stress_window_capacity_is_impact_limited(symbol):
    """Inside the stress window participation is slack at the flat rate
    (0.10 >> 0.001 impact-equivalent), so every in-window period's
    recomputed capacity equals the impact reading min(impact, rate*adv)
    == impact -- pinned per bar from raw fixture bars only.
    """
    df = _load(symbol)
    series = _recomputed_per_period_capacity(df)
    stress = series.loc[STRESS_START:STRESS_END]
    assert len(stress) == 24
    adv = df["volume"].rolling(window=ADV_WINDOW, min_periods=1).mean() * df["close"]
    expected = MAX_IMPACT * adv.loc[STRESS_START:STRESS_END] / IMPACT_COEFFICIENT
    pd.testing.assert_series_equal(
        stress.reset_index(drop=True),
        expected.reset_index(drop=True),
        check_exact=False,
        rtol=1e-9,
        atol=1e-6,
    )
    # Sanity: the in-window recomputed values sit inside the trend range.
    trend = estimate_capacity(
        df, IMPACT_COEFFICIENT, max_impact=MAX_IMPACT, adv_window=ADV_WINDOW
    )["capacity_trend"]
    assert trend["min_capacity"] <= stress.min() <= trend["max_capacity"]


@pytest.mark.parametrize("symbol", SYMBOLS)
def test_pre_vs_stress_window_median_capacity_loop_recomputation(symbol):
    """Median recomputed capacity in the pre-window and the stress window,
    pinned by an explicit per-bar loop over raw fixture bars (independent
    of the pandas-rolling helper used elsewhere in this file).

    The capacity medians are what the falsification conclusion actually
    rests on: at probe time the in-window median exceeded the pre-window
    median on both names (ADV notional medians in the same relation).
    That direction is recorded here and follows from the pinned medians;
    it is not asserted as an inequality, per addendum §12.
    """
    df = _load(symbol)
    volume = df["volume"].to_numpy(dtype=float)
    close = df["close"].to_numpy(dtype=float)
    loop_adv = {}
    loop_cap = {}
    for i in range(len(df)):
        lo = max(0, i - ADV_WINDOW + 1)
        adv_i = float(volume[lo : i + 1].mean()) * float(close[i])
        loop_adv[df.index[i]] = adv_i
        loop_cap[df.index[i]] = min(
            MAX_IMPACT * adv_i / IMPACT_COEFFICIENT, FLAT_RATE * adv_i
        )
    adv_loop = pd.Series(loop_adv)
    cap_loop = pd.Series(loop_cap)

    helper = _recomputed_per_period_capacity(df)
    pd.testing.assert_series_equal(
        helper.reset_index(drop=True),
        cap_loop.reset_index(drop=True),
        check_exact=False,
        rtol=1e-9,
        atol=1e-6,
    )

    adv_rolling = (
        df["volume"].rolling(window=ADV_WINDOW, min_periods=1).mean() * df["close"]
    )
    for start, end, expected_n in ((PRE_START, PRE_END, 32), (STRESS_START, STRESS_END, 24)):
        assert len(cap_loop.loc[start:end]) == expected_n
        assert float(helper.loc[start:end].median()) == pytest.approx(
            float(cap_loop.loc[start:end].median()), rel=1e-9
        )
        assert float(adv_rolling.loc[start:end].median()) == pytest.approx(
            float(adv_loop.loc[start:end].median()), rel=1e-9
        )
