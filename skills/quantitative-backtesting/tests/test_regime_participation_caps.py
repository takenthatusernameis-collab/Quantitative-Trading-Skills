#!/usr/bin/env python3
"""Guards for regime-dependent participation caps (§8.3, opt-in).

``regime_participation_rate_series`` (``scripts/utils.py``) maps causal
regime labels to per-period participation-cap rates, and
``estimate_capacity`` (``scripts/walk_forward.py``) applies them,
period-by-period, in place of the flat ``max_participation_rate`` cap
(pre-registered in
``METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md``).
Default ``None`` must leave every existing number unchanged.

Offline, synthetic constructions only; no live network, no held-out data.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from regime_detection import detect_combined_regime  # noqa: E402
from utils import regime_participation_rate_series  # noqa: E402
from walk_forward import estimate_capacity  # noqa: E402


def _mixed_regime_data(seed=7, n=400):
    """Synthetic single-asset frame with several combined regimes.

    Up-trend / crash / sideways blocks (see session-253 probe) so the
    causal detector yields a mix of labels with a known last regime.
    """
    rng = np.random.RandomState(seed)
    idx = pd.bdate_range("2023-01-02", periods=n)
    ret = np.concatenate(
        [
            rng.normal(0.002, 0.01, 200),
            rng.normal(-0.004, 0.02, 100),
            rng.normal(0.0, 0.005, 100),
        ]
    )[:n]
    close = 100 * np.cumprod(1 + ret)
    volume = rng.uniform(500_000, 1_500_000, n)
    return pd.DataFrame({"close": close, "volume": volume}, index=idx)


def _last_regime(data):
    return detect_combined_regime(data["close"]).iloc[-1]


def _other_regime(label):
    for cand in (
        "bull_high", "bear_high", "bull_low", "bear_low",
        "sideways_high", "sideways_low", "unknown",
    ):
        if cand != label:
            return cand
    raise AssertionError("no other regime candidate")


# ---------------------------------------------------------------------------
# Pure helper: regime_participation_rate_series
# ---------------------------------------------------------------------------

def test_helper_mapped_and_unmapped_without_default():
    regimes = pd.Series(["bull_high", "bear_high", "bull_high"])
    out = regime_participation_rate_series(regimes, {"bull_high": 0.10})
    assert out is not None
    assert out.iloc[0] == pytest.approx(0.10)
    assert np.isnan(out.iloc[1])  # unmapped, no default -> no cap
    assert out.iloc[2] == pytest.approx(0.10)


def test_helper_unmapped_falls_back_to_default():
    regimes = pd.Series(["bull_high", "bear_high"])
    out = regime_participation_rate_series(
        regimes, {"bull_high": 0.10}, default=0.02
    )
    assert out.iloc[0] == pytest.approx(0.10)
    assert out.iloc[1] == pytest.approx(0.02)


def test_helper_none_or_empty_mapping_returns_none():
    regimes = pd.Series(["bull_high"])
    assert regime_participation_rate_series(regimes, None) is None
    assert regime_participation_rate_series(regimes, {}) is None


def test_helper_no_regimes_returns_none():
    assert regime_participation_rate_series(None, {"bull_high": 0.1}) is None
    empty = pd.Series([], dtype=object)
    assert regime_participation_rate_series(empty, {"bull_high": 0.1}) is None


def test_helper_rejects_invalid_rates():
    regimes = pd.Series(["bull_high"])
    for bad in (0.0, -0.1, np.inf, np.nan):
        with pytest.raises(ValueError):
            regime_participation_rate_series(regimes, {"bull_high": bad})
    with pytest.raises(ValueError):
        regime_participation_rate_series(
            regimes, {"bull_high": 0.1}, default=0.0
        )


def test_helper_aligns_to_given_index():
    idx = pd.bdate_range("2024-01-01", periods=3)
    regimes = pd.Series(["bull_high", "bear_high", "bull_high"], index=idx)
    out = regime_participation_rate_series(
        regimes, {"bear_high": 0.02}, index=idx[1:]
    )
    assert list(out.index) == list(idx[1:])
    assert out.iloc[0] == pytest.approx(0.02)
    assert np.isnan(out.iloc[1])


# ---------------------------------------------------------------------------
# estimate_capacity wiring
# ---------------------------------------------------------------------------

def test_regime_rate_binds_single_asset():
    data = _mixed_regime_data()
    last = _last_regime(data)
    # Impact-equivalent participation is max_impact/coef = 0.005; 0.001 binds.
    cap = estimate_capacity(
        data,
        impact_coefficient=0.1,
        max_impact=0.0005,
        adv_window=20,
        regime_participation_rates={last: 0.001},
    )
    assert cap["estimable"] is True
    assert cap["regime_participation_rates"] == {last: 0.001}
    assert cap["effective_participation_rate"] == pytest.approx(0.001)
    expected = 0.001 * cap["adv_notional"]
    assert cap["participation_capacity"] == pytest.approx(expected)
    assert cap["estimated_capacity"] == pytest.approx(expected)
    assert cap["estimated_capacity"] < cap["impact_capacity"]


def test_unmapped_last_regime_falls_back_to_flat_rate():
    data = _mixed_regime_data()
    other = _other_regime(_last_regime(data))
    cap = estimate_capacity(
        data,
        impact_coefficient=0.1,
        max_impact=0.0005,
        adv_window=20,
        max_participation_rate=0.002,
        regime_participation_rates={other: 0.001},
    )
    assert cap["effective_participation_rate"] == pytest.approx(0.002)
    assert cap["estimated_capacity"] == pytest.approx(0.002 * cap["adv_notional"])


def test_unmapped_last_regime_without_flat_rate_is_uncapped():
    data = _mixed_regime_data()
    other = _other_regime(_last_regime(data))
    cap = estimate_capacity(
        data,
        impact_coefficient=0.1,
        max_impact=0.0005,
        adv_window=20,
        regime_participation_rates={other: 0.001},
    )
    assert cap["effective_participation_rate"] is None
    assert cap["participation_capacity"] is None
    assert cap["estimated_capacity"] == pytest.approx(cap["impact_capacity"])


def test_none_regime_rates_leave_flat_path_unchanged():
    data = _mixed_regime_data()
    plain = estimate_capacity(data, impact_coefficient=0.1, adv_window=20)
    explicit_none = estimate_capacity(
        data,
        impact_coefficient=0.1,
        adv_window=20,
        regime_participation_rates=None,
    )
    for key in ("estimated_capacity", "impact_capacity", "participation_capacity"):
        assert explicit_none[key] == plain[key]
    assert explicit_none["capacity_trend"] == plain["capacity_trend"]
    assert explicit_none["regime_participation_rates"] is None
    assert explicit_none["effective_participation_rate"] is None

    flat = estimate_capacity(
        data, impact_coefficient=0.1, adv_window=20, max_participation_rate=0.001
    )
    flat_with_none = estimate_capacity(
        data,
        impact_coefficient=0.1,
        adv_window=20,
        max_participation_rate=0.001,
        regime_participation_rates=None,
    )
    assert flat_with_none["estimated_capacity"] == flat["estimated_capacity"]
    assert flat_with_none["capacity_trend"] == flat["capacity_trend"]
    assert flat_with_none["effective_participation_rate"] == pytest.approx(0.001)


def test_uniform_regime_rates_reproduce_flat_trend():
    data = _mixed_regime_data()
    labels = detect_combined_regime(data["close"]).unique().tolist()
    uniform = {label: 0.001 for label in labels}
    cap_regime = estimate_capacity(
        data,
        impact_coefficient=0.1,
        adv_window=20,
        regime_participation_rates=uniform,
    )
    cap_flat = estimate_capacity(
        data, impact_coefficient=0.1, adv_window=20, max_participation_rate=0.001
    )
    assert cap_regime["estimated_capacity"] == pytest.approx(
        cap_flat["estimated_capacity"]
    )
    assert cap_regime["capacity_trend"] == cap_flat["capacity_trend"]


def test_stricter_stressed_rate_weakly_lowers_capacity():
    data = _mixed_regime_data()
    last = _last_regime(data)
    loose = estimate_capacity(
        data,
        impact_coefficient=0.1,
        adv_window=20,
        regime_participation_rates={last: 0.004},
    )
    strict = estimate_capacity(
        data,
        impact_coefficient=0.1,
        adv_window=20,
        regime_participation_rates={last: 0.001},
    )
    assert strict["estimated_capacity"] < loose["estimated_capacity"]


def test_invalid_regime_rate_raises():
    data = _mixed_regime_data()
    with pytest.raises(ValueError):
        estimate_capacity(
            data,
            impact_coefficient=0.1,
            regime_participation_rates={"bear_low": 0.0},
        )


def test_regime_rate_binds_panel_on_least_liquid_asset():
    single = _mixed_regime_data()
    idx = single.index
    cols = pd.MultiIndex.from_product([["close", "volume"], ["AAA", "BBB"]])
    data = pd.DataFrame(index=idx, columns=cols, dtype=float)
    data[("close", "AAA")] = single["close"].to_numpy()
    data[("volume", "AAA")] = 1_000_000.0
    data[("close", "BBB")] = 100.0
    data[("volume", "BBB")] = 100_000.0  # binding (least liquid)
    last = detect_combined_regime(single["close"]).iloc[-1]

    cap = estimate_capacity(
        data,
        impact_coefficient=0.1,
        max_impact=0.0005,
        adv_window=20,
        regime_participation_rates={last: 0.001},
    )
    assert cap["estimable"] is True
    assert cap["n_assets"] == 2
    assert cap["binding_asset"] == "BBB"
    # binding ADV notional = 100_000 * 100 = 10_000_000; scaled by n_assets
    expected = 2 * 0.001 * 10_000_000.0
    assert cap["participation_capacity"] == pytest.approx(expected)
    assert cap["estimated_capacity"] == pytest.approx(expected)
    assert cap["estimated_capacity"] < cap["impact_capacity"]
