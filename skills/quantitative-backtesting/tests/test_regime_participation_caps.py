#!/usr/bin/env python3
"""Guards for regime-dependent participation caps (§8.3, opt-in).

``regime_participation_rate_series`` (``scripts/utils.py``) maps causal
regime labels to per-period participation-cap rates, and
``estimate_capacity`` (``scripts/walk_forward.py``) applies them,
period-by-period, in place of the flat ``max_participation_rate`` cap
(pre-registered in
``METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md``).
Default ``None`` must leave every existing number unchanged.

Session 254 extends the pins to the walk-forward threading slice
(addendum §5 of the pre-registration): ``walk_forward_analysis``
records the mapping in its summary and forwards it to every capacity
estimate, and the walk-forward CLI exposes it as
``--regime-participation-rates``.

Session 255 extends the pins to the CPCV threading slice (addendum
§6): ``cpcv_analysis`` records the mapping in its summary and forwards
it to the per-fold and whole-sample capacity estimates, and the CPCV
CLI exposes the same flag on the cpcv subparser only.

Offline, synthetic constructions only; no live network, no held-out data.
"""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from regime_detection import detect_combined_regime  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from utils import regime_participation_rate_series  # noqa: E402
import walk_forward as wf_module  # noqa: E402
from walk_forward import (  # noqa: E402
    _cpcv_sweep_coefficient,
    _parse_regime_participation_rates,
    _walk_forward_sweep_coefficient,
    cpcv_analysis,
    estimate_capacity,
    walk_forward_analysis,
)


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


# ---------------------------------------------------------------------------
# walk_forward_analysis threading (session 254 addendum §5)
# ---------------------------------------------------------------------------

def _walk_forward_data(periods=500, seed=42):
    """Same deterministic construction as test_walk_forward._make_ohlcv_data."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    trend = np.linspace(0, 0.5, periods)
    noise = rng.normal(0, 0.01, periods)
    returns = trend / periods + noise
    prices = 100 * np.exp(np.cumsum(returns))
    return pd.DataFrame(
        {
            "open": prices * rng.uniform(0.995, 1.005, periods),
            "high": prices * rng.uniform(1.005, 1.02, periods),
            "low": prices * rng.uniform(0.98, 0.995, periods),
            "close": prices,
            "volume": rng.integers(1_000_000, 10_000_000, periods),
        },
        index=dates,
    )


def _walk_forward_common(data, **overrides):
    common = dict(
        data=data,
        strategy_factory=lambda p: build_strategy("sma_crossover", json.dumps(p)),
        param_grid={"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]},
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )
    common.update(overrides)
    return common


def test_walk_forward_regime_rate_binds_summary_independent_recomputation():
    data = _walk_forward_data()
    last = _last_regime(data)
    # Leverage/funding drag is exercised so the /drag denominator is pinned,
    # not just the min() with the participation cap.
    res = walk_forward_analysis(
        **_walk_forward_common(data, leverage=2.0, funding_cost=0.03),
        regime_participation_rates={last: 0.0001},
    )
    summary = res["summary"]
    assert summary["regime_participation_rates"] == {last: 0.0001}
    cap = summary["capacity"]
    assert cap is not None

    # Independent recomputation from raw bars (no estimate_capacity call):
    # ADV_notional(last bar) = mean(volume[-20:]) * close[-1]; impact
    # capacity at the default 5 bps target / 0.5 coefficient; the regime
    # rate binds (0.0001 < 0.001 impact-equivalent participation).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    expected_impact = 0.0005 * adv_notional / 0.5
    expected_participation = 0.0001 * adv_notional
    expected_drag = (2.0 - 1.0) * 0.03
    expected_cost_adjusted = (
        min(expected_impact, expected_participation)
        / (1.0 + expected_drag * cap["holding_period_years"])
    )
    assert cap["impact_capacity"] == pytest.approx(expected_impact)
    assert cap["participation_capacity"] == pytest.approx(expected_participation)
    assert cap["cost_drag"] == pytest.approx(expected_drag)
    assert cap["cost_adjusted_capacity"] == pytest.approx(expected_cost_adjusted)
    assert cap["cost_adjusted_capacity"] < cap["impact_capacity"]
    # The point-in-time summary number is the trend's last reading.
    assert summary["capacity_trend"]["last_capacity"] == cap["cost_adjusted_capacity"]
    assert len(res["periods"]) > 0


def test_walk_forward_unset_regime_rates_leave_capacities_unchanged():
    data = _walk_forward_data()
    omitted = walk_forward_analysis(**_walk_forward_common(data))
    explicit_none = walk_forward_analysis(
        **_walk_forward_common(data), regime_participation_rates=None
    )
    for res in (omitted, explicit_none):
        assert res["summary"]["regime_participation_rates"] is None
        assert res["summary"]["max_participation_rate"] is None
    assert explicit_none["summary"]["capacity"] == omitted["summary"]["capacity"]
    assert (
        explicit_none["summary"]["capacity_trend"]
        == omitted["summary"]["capacity_trend"]
    )
    assert explicit_none["summary"]["oos_min_capacity"] == omitted["summary"][
        "oos_min_capacity"
    ]
    assert len(explicit_none["periods"]) == len(omitted["periods"]) > 0
    for none_period, omitted_period in zip(
        explicit_none["periods"], omitted["periods"]
    ):
        assert none_period["capacity"] == omitted_period["capacity"]
        assert none_period["capacity_trend"] == omitted_period["capacity_trend"]

    # Independent impact-only recomputation: with no cap anywhere the
    # summary capacity is exactly the impact capacity (zero drag here).
    cap = omitted["summary"]["capacity"]
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert cap["participation_capacity"] is None
    assert cap["impact_capacity"] == pytest.approx(0.0005 * adv_notional / 0.5)
    assert cap["cost_adjusted_capacity"] == pytest.approx(cap["impact_capacity"])


def test_walk_forward_invalid_regime_rate_fails_fast():
    data = _walk_forward_data()
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        with pytest.raises(ValueError, match="regime participation rate"):
            walk_forward_analysis(
                **_walk_forward_common(data),
                regime_participation_rates={"bear_low": bad},
            )
    with pytest.raises(ValueError, match="regime_participation_rates must be a dict"):
        walk_forward_analysis(
            **_walk_forward_common(data),
            regime_participation_rates=["bear_low"],
        )


def test_parse_regime_participation_rates():
    assert _parse_regime_participation_rates(None) is None
    assert _parse_regime_participation_rates('{"bear_low": 0.02}') == {
        "bear_low": 0.02
    }
    assert _parse_regime_participation_rates('{"bull_high": 1}') == {"bull_high": 1.0}
    for bad in (
        "not json",
        "[0.02]",
        '{"bear_low": 0}',
        '{"bear_low": -0.02}',
        '{"bear_low": Infinity}',
        '{"bear_low": true}',
        '{"bear_low": "0.02"}',
    ):
        with pytest.raises(ValueError):
            _parse_regime_participation_rates(bad)


def test_walk_forward_cli_flag_scoped_to_walk_forward_subcommand():
    script = str(SKILLS_DIR / "scripts" / "walk_forward.py")
    wf_help = subprocess.run(
        [sys.executable, script, "walk-forward", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert wf_help.returncode == 0, wf_help.stderr
    assert "--regime-participation-rates" in wf_help.stdout

    # Session 255: the CPCV subcommand now consumes the flag too.
    cpcv_help = subprocess.run(
        [sys.executable, script, "cpcv", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert cpcv_help.returncode == 0, cpcv_help.stderr
    assert "--regime-participation-rates" in cpcv_help.stdout

    # Out-of-sample does not consume it yet, so it must not silently
    # accept it via the common parser.
    oos_help = subprocess.run(
        [sys.executable, script, "out-of-sample", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert oos_help.returncode == 0, oos_help.stderr
    assert "--regime-participation-rates" not in oos_help.stdout


def test_walk_forward_sweep_helper_forwards_regime_participation_rates(monkeypatch):
    captured = {}

    def fake_walk_forward_analysis(**kwargs):
        captured.update(kwargs)
        return {
            "summary": {
                "deflated_sharpe": None,
                "total_oos_return": 0.0,
                "oos_sharpe": 0.0,
                "n_periods": 1,
                "inert_grid_params": [],
                "bias_controls_engaged": False,
                "test_resolution": None,
            }
        }

    monkeypatch.setattr(wf_module, "walk_forward_analysis", fake_walk_forward_analysis)
    args = SimpleNamespace(
        borrow_cost=0.0,
        funding_cost=0.0,
        commission=0.0002,
        slippage=0.0001,
        latency=0,
        fill_rate=1.0,
        deflate=False,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        adv_window=20,
        param_grid='{"fast_period": [3], "slow_period": [10]}',
        strategy="sma_crossover",
        regime_participation_rates='{"bear_low": 0.02}',
    )
    row = _walk_forward_sweep_coefficient(
        args, _walk_forward_data(periods=30), None, False, 0.0, 0.0, 0.0, 0.5
    )
    assert row["impact_coefficient"] == 0.5
    # Fallback: parsed from the CLI args string when the caller passes none.
    assert captured["regime_participation_rates"] == {"bear_low": 0.02}

    captured.clear()
    _walk_forward_sweep_coefficient(
        args,
        _walk_forward_data(periods=30),
        None,
        False,
        0.0,
        0.0,
        0.0,
        0.5,
        regime_participation_rates={"bull_high": 0.05},
    )
    # An explicit caller argument wins over the args fallback.
    assert captured["regime_participation_rates"] == {"bull_high": 0.05}


def test_walk_forward_cli_records_regime_participation_rates(tmp_path):
    data = _walk_forward_data()
    last = _last_regime(data)
    csv_path = tmp_path / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(SKILLS_DIR / "scripts" / "walk_forward.py"),
            "walk-forward",
            "--data",
            str(csv_path),
            "--param-grid",
            '{"fast_period": [3, 5], "slow_period": [10, 12]}',
            "--strategy",
            "sma_crossover",
            "--impact-coefficient",
            "0.5",
            "--regime-participation-rates",
            json.dumps({last: 0.0001}),
            "--output",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    artifact = json.loads((out_dir / "walk_forward_summary.json").read_text())
    expected_rates = {last: 0.0001}
    assert artifact["config"]["regime_participation_rates"] == expected_rates
    assert artifact["summary"]["regime_participation_rates"] == expected_rates
    # The summary capacity binds at the regime rate (zero drag on this run).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert artifact["summary"]["capacity"]["participation_capacity"] == pytest.approx(
        0.0001 * adv_notional
    )
    assert artifact["summary"]["capacity"]["cost_adjusted_capacity"] == pytest.approx(
        0.0001 * adv_notional
    )


# ---------------------------------------------------------------------------
# cpcv_analysis threading (session 255 addendum §6)
# ---------------------------------------------------------------------------

_ALL_REGIME_LABELS = (
    "bull_high", "bear_high", "bull_low", "bear_low",
    "sideways_high", "sideways_low", "unknown",
)


def _cpcv_common(data, **overrides):
    common = dict(
        data=data,
        strategy_factory=lambda p: build_strategy("sma_crossover", json.dumps(p)),
        param_grid={"fast_period": [3, 5], "slow_period": [10, 12]},
        n_splits=4,
        test_size=0.2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )
    common.update(overrides)
    return common


def test_cpcv_regime_rate_binds_summary_and_folds_independent_recomputation():
    data = _walk_forward_data()
    # Uniform binding rate over every label the detector can emit, so each
    # window's own last-regime rate (rate_last) is the same scalar and every
    # window is checkable in closed form from its raw bars.
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    # Leverage/funding drag is exercised so the /drag denominator is pinned.
    res = cpcv_analysis(
        **_cpcv_common(data, leverage=2.0, funding_cost=0.03),
        regime_participation_rates=rates,
    )
    summary = res["summary"]
    assert summary["regime_participation_rates"] == rates

    # Whole-sample recomputation from raw bars (no estimate_capacity call):
    # daily bars -> holding_period_years = 1/252; drag = (2-1)*0.03.
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    rate_last = rates[_last_regime(data)]
    expected_impact = 0.0005 * adv_notional / 0.5
    expected_participation = rate_last * adv_notional
    expected = min(expected_impact, expected_participation) / (
        1.0 + 0.03 * (1.0 / 252)
    )
    assert summary["capacity"] == pytest.approx(expected)
    assert summary["capacity"] == pytest.approx(expected_participation / (
        1.0 + 0.03 * (1.0 / 252)
    ))
    assert summary["capacity"] < expected_impact

    assert len(res["folds"]) > 0
    for fold in res["folds"]:
        test_data = fold["test_data"]
        assert len(test_data) >= 20
        fold_last = detect_combined_regime(test_data["close"]).iloc[-1]
        fold_adv = float(
            test_data["volume"].iloc[-20:].mean() * test_data["close"].iloc[-1]
        )
        fold_impact = 0.0005 * fold_adv / 0.5
        fold_participation = rates[fold_last] * fold_adv
        fold_expected = min(fold_impact, fold_participation) / (
            1.0 + 0.03 * (1.0 / 252)
        )
        assert fold["capacity"] == pytest.approx(fold_expected)
        detail = fold["capacity_detail"]
        assert detail is not None
        assert detail["impact_capacity"] == pytest.approx(fold_impact)
        assert detail["participation_capacity"] == pytest.approx(fold_participation)
        assert detail["cost_adjusted_capacity"] == pytest.approx(fold_expected)
        assert detail["cost_drag"] == pytest.approx(0.03)
        assert detail["holding_period_years"] == pytest.approx(1.0 / 252)
        assert fold["capacity_trend"]["last_capacity"] == pytest.approx(
            fold["capacity"]
        )


def test_cpcv_unset_regime_rates_leave_capacities_unchanged():
    data = _walk_forward_data()
    omitted = cpcv_analysis(**_cpcv_common(data))
    explicit_none = cpcv_analysis(
        **_cpcv_common(data), regime_participation_rates=None
    )
    for res in (omitted, explicit_none):
        assert res["summary"]["regime_participation_rates"] is None
        assert res["summary"]["max_participation_rate"] is None
    assert explicit_none["summary"]["capacity"] == omitted["summary"]["capacity"]
    assert (
        explicit_none["summary"]["capacity_trend"]
        == omitted["summary"]["capacity_trend"]
    )
    assert explicit_none["summary"]["oos_min_capacity"] == omitted["summary"][
        "oos_min_capacity"
    ]
    assert len(explicit_none["folds"]) == len(omitted["folds"]) > 0
    for none_fold, omitted_fold in zip(
        explicit_none["folds"], omitted["folds"]
    ):
        assert none_fold["capacity"] == omitted_fold["capacity"]
        assert none_fold["capacity_detail"] == omitted_fold["capacity_detail"]
        assert none_fold["capacity_trend"] == omitted_fold["capacity_trend"]

    # Independent impact-only recomputation: with no cap anywhere the
    # summary capacity is exactly the impact capacity (zero drag here).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert omitted["summary"]["capacity"] == pytest.approx(
        0.0005 * adv_notional / 0.5
    )
    for fold in omitted["folds"]:
        assert fold["capacity_detail"] is not None
        assert fold["capacity_detail"]["participation_capacity"] is None


def test_cpcv_invalid_regime_rate_fails_fast():
    data = _walk_forward_data()
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        with pytest.raises(ValueError, match="regime participation rate"):
            cpcv_analysis(
                **_cpcv_common(data),
                regime_participation_rates={"bear_low": bad},
            )
    with pytest.raises(ValueError, match="regime_participation_rates must be a dict"):
        cpcv_analysis(
            **_cpcv_common(data),
            regime_participation_rates=["bear_low"],
        )


def test_cpcv_sweep_helper_forwards_regime_participation_rates(monkeypatch):
    captured = {}

    def fake_cpcv_analysis(**kwargs):
        captured.update(kwargs)
        return {
            "summary": {
                "total_oos_return": 0.0,
                "oos_sharpe": 0.0,
                "avg_param_stability": 0.0,
                "overfitting_risk": None,
                "inert_grid_params": [],
                "deflated_sharpe": None,
                "n_folds": 1,
                "bias_controls_engaged": False,
                "test_resolution": None,
            }
        }

    monkeypatch.setattr(wf_module, "cpcv_analysis", fake_cpcv_analysis)
    args = SimpleNamespace(
        borrow_cost=0.0,
        funding_cost=0.0,
        commission=0.0002,
        slippage=0.0001,
        latency=0,
        fill_rate=1.0,
        deflate=False,
        n_splits=4,
        test_size=0.2,
        purge_size=0.0,
        embargo_size=0.0,
        adv_window=20,
        param_grid='{"fast_period": [3], "slow_period": [10]}',
        strategy="sma_crossover",
        regime_participation_rates='{"bear_low": 0.02}',
    )
    row = _cpcv_sweep_coefficient(
        args, _walk_forward_data(periods=30), None, False, 0.0, 0.0, 0.0, 0.5
    )
    assert row["impact_coefficient"] == 0.5
    # Fallback: parsed from the CLI args string when the caller passes none.
    assert captured["regime_participation_rates"] == {"bear_low": 0.02}

    captured.clear()
    _cpcv_sweep_coefficient(
        args,
        _walk_forward_data(periods=30),
        None,
        False,
        0.0,
        0.0,
        0.0,
        0.5,
        regime_participation_rates={"bull_high": 0.05},
    )
    # An explicit caller argument wins over the args fallback.
    assert captured["regime_participation_rates"] == {"bull_high": 0.05}


def test_cpcv_cli_records_regime_participation_rates(tmp_path):
    data = _walk_forward_data()
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    csv_path = tmp_path / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(SKILLS_DIR / "scripts" / "walk_forward.py"),
            "cpcv",
            "--data",
            str(csv_path),
            "--param-grid",
            '{"fast_period": [3, 5], "slow_period": [10, 12]}',
            "--strategy",
            "sma_crossover",
            "--n-splits",
            "4",
            "--test-size",
            "0.2",
            "--impact-coefficient",
            "0.5",
            "--regime-participation-rates",
            json.dumps(rates),
            "--output",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    artifact = json.loads((out_dir / "cpcv_summary.json").read_text())
    assert artifact["config"]["regime_participation_rates"] == rates
    assert artifact["summary"]["regime_participation_rates"] == rates
    # The summary capacity binds at the regime rate (zero drag on this run).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert artifact["summary"]["capacity"] == pytest.approx(0.0001 * adv_notional)
    assert len(artifact["capacity_per_fold"]) > 0
    for fold in artifact["capacity_per_fold"]:
        detail = fold["capacity_detail"]
        assert detail is not None
        assert detail["participation_capacity"] < detail["impact_capacity"]
        assert fold["capacity"] == pytest.approx(
            detail["cost_adjusted_capacity"]
        )
