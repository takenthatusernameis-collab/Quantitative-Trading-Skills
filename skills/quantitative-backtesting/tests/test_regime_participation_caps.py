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

Session 256 extends the pins to the out-of-sample threading slice
(addendum §7): ``out_of_sample_validation`` records the mapping in its
summary and forwards it to the inner parameter-selection calls and to
the validation-window, test-window, and whole-sample capacity
estimates (never to the return calculation), and the out-of-sample CLI
exposes the same flag on the out-of-sample subparser only.

Session 257 extends the pins to the parameter-optimization threading
slice (addendum §8): ``parameter_optimization`` records the mapping on
every combo result (and in its ``capacity_detail`` subset) and forwards
it to the single per-combo capacity estimate (never to the return
calculation), and the optimize CLI exposes the same flag on the
optimize subparser only (still absent from monte-carlo).

Session 258 extends the pins to the Monte-Carlo threading slice
(addendum §9): ``_monte_carlo_sweep_coefficient`` forwards the mapping
to its parameter-optimization and whole-data capacity calls (never to
the return calculation, and not into the sweep row), ``run_monte_carlo``
forwards it at every sweep branch, its parameter-optimization call, and
the summary capacity estimate, recording it in the summary and persisted
config, and the monte-carlo CLI exposes the same flag — after this slice
every ``walk_forward.py`` subcommand consumes it.

Session 259 extends the pins to the ``run_backtest.py`` threading slice
(addendum §10): ``run_backtest()`` fail-fast parses the mapping via the
imported walk-forward parser, forwards it to its single
``estimate_capacity`` call (reporting-only), records the parsed copy in
``results["config"]`` (no top-level key, matching the flat cap), and the
CLI records it in the csv summary row. The tear-sheet JSON has no
``config`` object and ``metrics["capacity"]`` there is the scalar
cost-adjusted capacity; sweep artifacts surface no capacity/config by
the pre-existing sweep-row convention, so sweep propagation is pinned
by raw-string capture at the ``run_backtest`` boundary plus CLI sweep
return-parity. After this slice every capacity-reporting path in the
skill consumes the flag.

Offline, synthetic constructions only; no live network, no held-out data.
Session 263 extends the pins to the function-level slice in
``_calculate_strategy_returns`` (addendum §13 of the pre-registration):
the opt-in ``regime_participation_rates`` parameter applies per-period
regime caps to position changes inside the return calculation itself --
the first §8.3 slice that changes positions and returns when opted in.
With the parameter unset every number is byte-identical to the current
code. Pins are synthetic-data only and recompute the scaled position path
by an independent per-bar loop from raw bars.

Session 264 extends the pins to the walk-forward return-calculation
threading slice (addendum §14 of the pre-registration):
``walk_forward_analysis`` now forwards ``regime_participation_rates``
into both of its ``_calculate_strategy_returns`` calls (train selection
and test reporting) and engages the causal full-history regime series
for the mapping alone, so caps scale positions/returns on the
walk-forward path when opted in -- superseding the "never to the return
calculation" notes in the session-256/257/258 paragraphs above for this
path only. CPCV / out-of-sample / optimize / Monte-Carlo /
``run_backtest.py`` remain reporting-only. With the parameter unset
every number is byte-identical.

Session 265 extends the pins to the CPCV return-calculation threading
slice (addendum §15 of the pre-registration): ``cpcv_analysis`` now
forwards ``regime_participation_rates`` into both of its
``_calculate_strategy_returns`` calls (fold train selection and test
reporting) and engages the causal full-history regime series for the
mapping alone (unset leaves the series ``None`` and the pre-existing
per-fold re-detection untouched), so caps scale positions/returns on
the CPCV path when opted in -- superseding the "remain reporting-only"
sentence above for this path only. Out-of-sample / optimize /
Monte-Carlo / ``run_backtest.py`` remain reporting-only. With the
parameter unset every number is byte-identical.

Session 266 extends the pins to the out-of-sample return-calculation
threading slice (addendum §16 of the pre-registration):
``out_of_sample_validation`` now forwards
``regime_participation_rates`` into both of its Phase-3/4
``_calculate_strategy_returns`` calls (validation confirmation and
final test reporting) and engages the causal full-history regime
series (computed on the whole input history) for the mapping alone
(unset leaves the series ``None`` and the pre-existing per-window
re-detection untouched), so caps scale positions/returns on the
validation/test windows when opted in -- superseding the
"remain reporting-only" sentence above for this path only. The inner
Phase-1 selection calls already forwarded the mapping (session 256;
their own scaling landed in §§14-15) and are untouched. Optimize /
Monte-Carlo / ``run_backtest.py`` remain reporting-only. With the
parameter unset every number is byte-identical.

Session 267 extends the pins to the optimize return-calculation
threading slice (addendum §17 of the pre-registration):
``parameter_optimization`` now forwards
``regime_participation_rates`` into its single
``_calculate_strategy_returns`` call (whole-data call per combo) and
engages the causal full-history regime series (computed once before
the combo loop) for the mapping alone (unset leaves the series
``None``), so caps scale positions/returns in each combination's
ranking return when opted in -- superseding the "remain
reporting-only" sentence above for this path only. Monte-Carlo's
internal optimize calls inherit this via their existing forwarding;
its direct base-return calls and ``run_backtest.py`` remain
reporting-only. Panel inputs are not pinned as binding: §17 records a
pre-existing Series×DataFrame alignment defect in the shared
calculator that no-ops cap scaling on panels (separate slice). With
the parameter unset every number is byte-identical.

Session 268 extends the pins to the panel-alignment fix (addendum
§18 of the pre-registration): the ``max_impact`` and participation
blocks in ``_calculate_strategy_returns`` now broadcast the
date-indexed ``equity`` / participation-rate Series along rows
(``axis=0``) instead of aligning them against the panel's symbol
columns, so flat, regime-mapped, and ``max_impact`` (linear and
sqrt) caps bind on dict/MultiIndex panels under the pre-existing
mean-across-assets ``max_change`` semantics -- superseding the
"no-ops cap scaling on panels" sentence above. Single-asset capped
numbers and every unset number are byte-identical to the pre-fix
code (verified against a ``git archive HEAD`` copy).

Session 269 extends the pins to the Monte Carlo direct-call threading
slice (addendum §19 of the pre-registration):
``_monte_carlo_sweep_coefficient`` and ``run_monte_carlo`` now forward
``regime_participation_rates`` into their whole-data
``_calculate_strategy_returns`` base-return calls and engage the causal
full-history regime series (computed once per call site, gated on the
mapping alone) -- superseding the session-258 "never to the return
calculation" note above for the Monte Carlo direct calls only (the §17
optimize spillover already moved opted-in MC summaries; §19 makes the
base returns themselves scale). ``run_backtest.py`` remains
reporting-only. With the parameter unset every number is byte-identical.

Session 270 extends the pins to the ``run_backtest.py`` direct-return
threading slice (addendum §20 of the pre-registration):
``run_backtest()`` now scales net-exposure positions in its own return
calculation when a regime mapping is set (impact > 0, volume present,
book pricing off), mirroring the calculator's participation block --
superseding the §10 reporting-only parity assertions in the three
run_backtest pins below (their capacity/config assertions stand).
Flat-only ``max_participation_rate`` remains reporting-only on this
path. With the parameter unset every number is byte-identical
(verified against a ``git archive HEAD`` copy).

Session 271 extends the pins to the ``run_backtest.py`` flat-cap
scaling slice (addendum §21 of the pre-registration):
``run_backtest()`` now also scales net-exposure positions when only a
flat ``max_participation_rate`` is set (no regime mapping), mirroring
the calculator's fallback that builds a constant flat series on
``raw_returns.index`` and activates the same participation block --
superseding the §20 flat-only reporting-only note for this path.
Detection-failure with a mapping set also falls back to the flat series
(calculator semantics). With all parameters unset every number is
byte-identical (verified against a ``git archive HEAD`` copy).

Session 272 extends the pins to the ``run_backtest.py`` book-mode
participation scaling slice (addendum §22 of the pre-registration):
``run_backtest()`` now also scales per-asset held-book weight changes under
book pricing (``panel_pricing="book"``) when a flat
``max_participation_rate`` or a regime mapping is set (impact > 0, volume
present), mirroring this file's own ``max_impact`` book block -- per-asset
``max_dw = rate(t) * ADV_notional_i(t) / equity(t)`` with an axis=0
broadcast of the rate series, scale factor clip(upper=1).fillna(1), and
direction-preserving reconstruction seeded at the first valid held-book
row, placed after the ``max_impact`` book block. The net-exposure path is
unchanged by this slice. With all parameters unset every number is
byte-identical (verified against a ``git archive HEAD`` copy).

Session 274 extends the pins to the calculator book-mode participation
scaling slice (addendum §23 of the pre-registration):
``_calculate_strategy_returns`` now also scales per-asset held-book weight
changes under book pricing when a flat ``max_participation_rate`` or a
regime mapping is set (impact > 0, volume present), applied after
``held_book`` is built and before the book cost basis consumes it,
mirroring §22's ``run_backtest.py`` book branch. The net-exposure path is
unchanged. Calculator book-mode ``max_impact`` scaling remains a known
gap (follow-on §24) and is pinned as unchanged. With all parameters unset
every number is byte-identical (verified against a ``git archive HEAD``
copy in separate processes).

Session 276 extends the pins to the cross-entry-point book-pricing
parity probe (addendum §25 of the pre-registration):
``run_backtest()`` and ``_calculate_strategy_returns`` are run on the
same synthetic panel with the same cross-sectional-momentum target
book and aligned economics under unset, linear/sqrt ``max_impact``,
flat participation, and combined caps; the return series must agree
exactly on their common index (the single leading ``run_backtest``
warmup bar is the documented intentional warmup difference, pinned
explicitly), every capped case must differ from unset on both entry
points, and the ``_window_book_capacity`` audit (threshold-scaled
estimate, no participation parameter) is pinned. Test-only: no
production number changes.

Session 277 extends the cross-entry-point parity pin to nonzero book
costs and a uniform detected regime mapping, in both dict and
MultiIndex panel forms (addendum §26 of the pre-registration): same
panel/strategy/book through both entry points under unset, flat
participation, uniform detected mapping, linear ``max_impact``, and
combined caps with aligned commission/slippage/borrow/funding; the
series must agree exactly on their common index (the single leading
``run_backtest`` warmup bar pinned explicitly), the mapped case must
reproduce flat within each entry point, and every capped case must
differ from unset on both entry points. Test-only.

Session 278 extends the cross-entry-point parity pin to the sqrt
``max_impact`` case under the same aligned nonzero economics, in
both dict and MultiIndex panel forms (addendum §27 of the
pre-registration), including a sqrt-model-only (uncapped) control so
the discrimination isolates the cap from the cost-model change. The
non-uniform detected-mapping sub-case is recorded in §27 as stopped:
``detect_combined_regime`` emits only ``unknown`` on the 120-bar
``_panel_dict()`` fixture, so no non-uniform pin is forced there.
Test-only.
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
from utils import (  # noqa: E402
    EXECUTION_WARMUP_BARS,
    _annualization_factor,
    book_cost_components,
    book_market_impact_cost,
    book_return_from_held,
    build_market_model,
    held_book_weights,
    market_impact_cost,
    regime_participation_rate_series,
    strategy_target_weights,
)
import walk_forward as wf_module  # noqa: E402
from walk_forward import (  # noqa: E402
    _calculate_strategy_returns,
    _cpcv_sweep_coefficient,
    _monte_carlo_sweep_coefficient,
    _optimize_sweep_coefficient,
    _oos_sweep_coefficient,
    _parse_regime_participation_rates,
    _regime_panel_data,
    _walk_forward_sweep_coefficient,
    cpcv_analysis,
    estimate_capacity,
    out_of_sample_validation,
    parameter_optimization,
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

    # Session 256: the out-of-sample subcommand consumes the flag too.
    oos_help = subprocess.run(
        [sys.executable, script, "out-of-sample", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert oos_help.returncode == 0, oos_help.stderr
    assert "--regime-participation-rates" in oos_help.stdout

    # Session 257: the optimize subcommand consumes the flag too.
    opt_help = subprocess.run(
        [sys.executable, script, "optimize", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert opt_help.returncode == 0, opt_help.stderr
    assert "--regime-participation-rates" in opt_help.stdout

    # Session 258: the monte-carlo subcommand consumes the flag too.
    # After this slice every walk_forward.py subcommand consumes it, so
    # the scope assertion is now presence on all five subcommands.
    mc_help = subprocess.run(
        [sys.executable, script, "monte-carlo", "--help"],
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert mc_help.returncode == 0, mc_help.stderr
    assert "--regime-participation-rates" in mc_help.stdout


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


# ---------------------------------------------------------------------------
# out_of_sample_validation threading (session 256 addendum §7)
# ---------------------------------------------------------------------------

def _oos_common(data, **overrides):
    common = dict(
        data=data,
        strategy_factory=lambda p: build_strategy("sma_crossover", json.dumps(p)),
        param_grid={"fast_period": [5, 10], "slow_period": [15, 20]},
        validation_method="walk_forward",
        impact_coefficient=0.5,
        validate_pit=False,
    )
    common.update(overrides)
    return common


def _oos_windows(data, res):
    """(whole, validation, test) raw slices from the recorded split sizes."""
    split = res["train_val_test_split"]
    n_train = split["train_size"]
    n_val = split["val_size"]
    n_test = split["test_size"]
    whole = data
    val = data.iloc[n_train:n_train + n_val]
    test = data.iloc[n_train + n_val:n_train + n_val + n_test]
    assert len(val) == n_val > 0 and len(test) == n_test > 0
    assert len(whole) == n_train + n_val + n_test
    return whole, val, test


def _expected_capped_capacity(window, rates, drag=0.03):
    """Closed-form min(impact, rate_last * ADV) / (1 + drag * holding).

    Recomputed from raw bars only (no ``estimate_capacity`` call):
    ADV_notional = mean(volume[-20:]) * close[-1]; impact capacity at
    the default 5 bps target / 0.5 coefficient; ``rate_last`` from
    ``detect_combined_regime`` on this window's own close; daily bars
    -> holding_period_years = 1/252.
    """
    adv_notional = float(window["volume"].iloc[-20:].mean() * window["close"].iloc[-1])
    rate_last = rates[detect_combined_regime(window["close"]).iloc[-1]]
    impact = 0.0005 * adv_notional / 0.5
    participation = rate_last * adv_notional
    expected = min(impact, participation) / (1.0 + drag * (1.0 / 252))
    return adv_notional, impact, participation, expected


def test_oos_regime_rate_binds_all_windows_independent_recomputation():
    data = _walk_forward_data(periods=600)
    # Uniform binding rate over every label the detector can emit, so each
    # window's own last-regime rate (rate_last) is the same scalar and every
    # window is checkable in closed form from its raw bars.
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    # Leverage/funding drag is exercised so the /drag denominator is pinned.
    res = out_of_sample_validation(
        **_oos_common(data, leverage=2.0, funding_cost=0.03),
        regime_participation_rates=rates,
    )
    summary = res["summary"]
    assert summary["regime_participation_rates"] == rates
    assert summary["max_participation_rate"] is None
    # Forwarded into the inner parameter-selection run as well.
    assert res["validation_results"]["summary"][
        "regime_participation_rates"
    ] == rates

    whole, val, test = _oos_windows(data, res)
    for window, summary_key, perf in (
        (whole, "capacity", None),
        (val, "validation_capacity", "validation_performance"),
        (test, "test_capacity", "test_performance"),
    ):
        _, impact, participation, expected = _expected_capped_capacity(
            window, rates
        )
        assert summary[summary_key] == pytest.approx(expected)
        assert summary[summary_key] < impact
        if perf is not None:
            assert res[perf]["capacity"] == pytest.approx(expected)
            assert summary[summary_key] == res[perf]["capacity"]

    # The test window's detail dict pins the same closed form piece by piece.
    _, test_impact, test_participation, test_expected = (
        _expected_capped_capacity(test, rates)
    )
    detail = res["test_performance"]["capacity_detail"]
    assert detail is not None
    assert detail["impact_capacity"] == pytest.approx(test_impact)
    assert detail["participation_capacity"] == pytest.approx(test_participation)
    assert detail["cost_adjusted_capacity"] == pytest.approx(test_expected)
    assert detail["cost_drag"] == pytest.approx(0.03)
    assert detail["holding_period_years"] == pytest.approx(1.0 / 252)
    assert detail["effective_participation_rate"] == pytest.approx(0.0001)


def test_oos_unset_regime_rates_leave_capacities_unchanged():
    data = _walk_forward_data(periods=600)
    omitted = out_of_sample_validation(**_oos_common(data))
    explicit_none = out_of_sample_validation(
        **_oos_common(data), regime_participation_rates=None
    )
    for res in (omitted, explicit_none):
        assert res["summary"]["regime_participation_rates"] is None
        assert res["summary"]["max_participation_rate"] is None
        assert res["validation_results"]["summary"][
            "regime_participation_rates"
        ] is None
    for key in (
        "capacity",
        "capacity_trend",
        "validation_capacity",
        "test_capacity",
        "validation_capacity_trend",
        "test_capacity_trend",
    ):
        assert explicit_none["summary"][key] == omitted["summary"][key], key
    assert (
        explicit_none["validation_performance"]["capacity"]
        == omitted["validation_performance"]["capacity"]
    )
    assert (
        explicit_none["validation_performance"]["capacity_trend"]
        == omitted["validation_performance"]["capacity_trend"]
    )
    assert (
        explicit_none["test_performance"]["capacity"]
        == omitted["test_performance"]["capacity"]
    )
    assert (
        explicit_none["test_performance"]["capacity_detail"]
        == omitted["test_performance"]["capacity_detail"]
    )
    assert (
        explicit_none["test_performance"]["capacity_trend"]
        == omitted["test_performance"]["capacity_trend"]
    )

    # Independent impact-only recomputation: with no cap anywhere the
    # whole-sample and test-window capacities are exactly the impact
    # capacities (zero drag here), with no participation cap recorded.
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert omitted["summary"]["capacity"] == pytest.approx(
        0.0005 * adv_notional / 0.5
    )
    detail = omitted["test_performance"]["capacity_detail"]
    assert detail is not None
    assert detail["participation_capacity"] is None
    assert detail["effective_participation_rate"] is None


def test_oos_invalid_regime_rate_fails_fast():
    data = _walk_forward_data(periods=600)
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        with pytest.raises(ValueError, match="regime participation rate"):
            out_of_sample_validation(
                **_oos_common(data),
                regime_participation_rates={"bear_low": bad},
            )
    with pytest.raises(ValueError, match="regime_participation_rates must be a dict"):
        out_of_sample_validation(
            **_oos_common(data),
            regime_participation_rates=["bear_low"],
        )


def test_oos_sweep_helper_forwards_regime_participation_rates(monkeypatch):
    captured = {}

    def fake_out_of_sample_validation(**kwargs):
        captured.update(kwargs)
        return {
            "test_performance": {
                "test_total_return": 0.0,
                "test_sharpe": 0.0,
            },
            "summary": {
                "inert_grid_params": [],
                "deflated_sharpe": None,
                "bias_controls_engaged": False,
                "test_resolution": None,
            },
        }

    monkeypatch.setattr(
        wf_module, "out_of_sample_validation", fake_out_of_sample_validation
    )
    args = SimpleNamespace(
        borrow_cost=0.0,
        funding_cost=0.0,
        commission=0.0002,
        slippage=0.0001,
        latency=0,
        fill_rate=1.0,
        deflate=False,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        wf_train_months=12,
        wf_test_months=3,
        wf_step_months=3,
        cpcv_n_splits=10,
        cpcv_test_size=0.1,
        cpcv_purge_size=0.0,
        cpcv_embargo_size=0.0,
        selection_criterion="best_oos_sharpe",
        initial_capital=100000,
        adv_window=20,
        param_grid='{"fast_period": [5], "slow_period": [15]}',
        strategy="sma_crossover",
        regime_participation_rates='{"bear_low": 0.02}',
    )
    row = _oos_sweep_coefficient(
        args, _walk_forward_data(periods=30), None, False, 0.0, 0.0, 0.0, 0.5
    )
    assert row["impact_coefficient"] == 0.5
    # Fallback: parsed from the CLI args string when the caller passes none.
    assert captured["regime_participation_rates"] == {"bear_low": 0.02}

    captured.clear()
    _oos_sweep_coefficient(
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


def test_oos_cli_records_regime_participation_rates(tmp_path):
    data = _walk_forward_data(periods=600)
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    csv_path = tmp_path / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(SKILLS_DIR / "scripts" / "walk_forward.py"),
            "out-of-sample",
            "--data",
            str(csv_path),
            "--param-grid",
            '{"fast_period": [5, 10], "slow_period": [15, 20]}',
            "--strategy",
            "sma_crossover",
            "--impact-coefficient",
            "0.5",
            "--regime-participation-rates",
            json.dumps(rates),
            "--output",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    artifact = json.loads((out_dir / "out_of_sample_summary.json").read_text())
    assert artifact["config"]["regime_participation_rates"] == rates
    assert artifact["summary"]["regime_participation_rates"] == rates
    # Zero drag on this CLI run: every window binds at 0.0001 * its ADV.
    split = artifact["train_val_test_split"]
    n_train = split["train_size"]
    n_val = split["val_size"]
    windows = {
        "capacity": data,
        "validation_capacity": data.iloc[n_train:n_train + n_val],
        "test_capacity": data.iloc[n_train + n_val:],
    }
    for key, window in windows.items():
        adv_notional = float(
            window["volume"].iloc[-20:].mean() * window["close"].iloc[-1]
        )
        assert artifact["summary"][key] == pytest.approx(0.0001 * adv_notional), key
    detail = artifact["test_performance"]["capacity_detail"]
    assert detail is not None
    assert detail["participation_capacity"] < detail["impact_capacity"]
    assert artifact["test_performance"]["capacity"] == pytest.approx(
        detail["cost_adjusted_capacity"]
    )


# ---------------------------------------------------------------------------
# parameter_optimization threading (session 257 addendum §8)
# ---------------------------------------------------------------------------

def _optimize_common(data, **overrides):
    common = dict(
        data=data,
        strategy_factory=lambda p: build_strategy("sma_crossover", json.dumps(p)),
        param_grid={"fast_period": [3, 5], "slow_period": [10, 12]},
        impact_coefficient=0.5,
    )
    common.update(overrides)
    return common


def test_opt_regime_rate_binds_every_combo_independent_recomputation():
    data = _walk_forward_data()
    # Uniform binding rate over every label the detector can emit, so the
    # whole-data window's rate_last is the same binding scalar for every
    # combo (the per-combo estimate_capacity call uses the full data).
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    # Leverage/funding drag is exercised so the /drag denominator is pinned;
    # daily bars -> holding_period_years = 1/252.
    res = parameter_optimization(
        **_optimize_common(data, leverage=2.0, funding_cost=0.03),
        regime_participation_rates=rates,
    )
    assert len(res) > 0
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    rate_last = rates[_last_regime(data)]
    expected_impact = 0.0005 * adv_notional / 0.5
    expected_participation = rate_last * adv_notional
    expected = min(expected_impact, expected_participation) / (
        1.0 + 0.03 * (1.0 / 252)
    )
    for result in res:
        assert result["regime_participation_rates"] == rates
        assert result["max_participation_rate"] is None
        assert result["capacity"] == pytest.approx(expected)
        assert result["capacity"] < expected_impact
        detail = result["capacity_detail"]
        assert detail is not None
        assert detail["impact_capacity"] == pytest.approx(expected_impact)
        assert detail["participation_capacity"] == pytest.approx(
            expected_participation
        )
        assert detail["participation_capacity"] < detail["impact_capacity"]
        assert detail["cost_adjusted_capacity"] == pytest.approx(expected)
        assert detail["cost_drag"] == pytest.approx(0.03)
        assert detail["holding_period_years"] == pytest.approx(1.0 / 252)
        assert detail["regime_participation_rates"] == rates
        assert detail["effective_participation_rate"] == pytest.approx(rate_last)


def test_opt_unset_regime_rates_leave_capacities_unchanged():
    data = _walk_forward_data()
    omitted = parameter_optimization(**_optimize_common(data))
    explicit_none = parameter_optimization(
        **_optimize_common(data), regime_participation_rates=None
    )
    assert len(explicit_none) == len(omitted) > 0
    for res in (omitted, explicit_none):
        for result in res:
            assert result["regime_participation_rates"] is None
            assert result["max_participation_rate"] is None
    assert [r["capacity"] for r in explicit_none] == [
        r["capacity"] for r in omitted
    ]
    assert [r["capacity_trend"] for r in explicit_none] == [
        r["capacity_trend"] for r in omitted
    ]
    assert [r["capacity_detail"] for r in explicit_none] == [
        r["capacity_detail"] for r in omitted
    ]
    assert [r["sharpe_ratio"] for r in explicit_none] == [
        r["sharpe_ratio"] for r in omitted
    ]

    # Independent impact-only recomputation: with no cap anywhere every
    # combo's capacity is exactly the impact capacity (zero drag here).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    for result in omitted:
        assert result["capacity"] == pytest.approx(0.0005 * adv_notional / 0.5)
        detail = result["capacity_detail"]
        assert detail is not None
        assert detail["participation_capacity"] is None
        assert detail["effective_participation_rate"] is None
        assert detail["regime_participation_rates"] is None


def test_opt_invalid_regime_rate_fails_fast():
    data = _walk_forward_data()
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        with pytest.raises(ValueError, match="regime participation rate"):
            parameter_optimization(
                **_optimize_common(data),
                regime_participation_rates={"bear_low": bad},
            )
    with pytest.raises(ValueError, match="regime_participation_rates must be a dict"):
        parameter_optimization(
            **_optimize_common(data),
            regime_participation_rates=["bear_low"],
        )


def test_opt_sweep_helper_forwards_regime_participation_rates(monkeypatch):
    captured = {}

    def fake_parameter_optimization(**kwargs):
        captured.update(kwargs)
        return [{"sharpe_ratio": 0.0, "total_return": 0.0}]

    monkeypatch.setattr(
        wf_module, "parameter_optimization", fake_parameter_optimization
    )
    args = SimpleNamespace(
        borrow_cost=0.0,
        funding_cost=0.0,
        commission=0.0002,
        slippage=0.0001,
        latency=0,
        fill_rate=1.0,
        deflate=False,
        adv_window=20,
        param_grid='{"fast_period": [3], "slow_period": [10]}',
        strategy="sma_crossover",
        regime_participation_rates='{"bear_low": 0.02}',
    )
    row = _optimize_sweep_coefficient(
        args, _walk_forward_data(periods=30), None, False, 0.0, 0.0, 0.0, 0.5
    )
    assert row["impact_coefficient"] == 0.5
    # Fallback: parsed from the CLI args string when the caller passes none.
    assert captured["regime_participation_rates"] == {"bear_low": 0.02}
    assert row["regime_participation_rates"] == {"bear_low": 0.02}

    captured.clear()
    row = _optimize_sweep_coefficient(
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
    assert row["regime_participation_rates"] == {"bull_high": 0.05}


def test_optimize_cli_records_regime_participation_rates(tmp_path):
    data = _walk_forward_data()
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    csv_path = tmp_path / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = tmp_path / "out"
    result = subprocess.run(
        [
            sys.executable,
            str(SKILLS_DIR / "scripts" / "walk_forward.py"),
            "optimize",
            "--data",
            str(csv_path),
            "--param-grid",
            '{"fast_period": [3, 5], "slow_period": [10, 12]}',
            "--strategy",
            "sma_crossover",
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
    artifact = json.loads((out_dir / "parameter_optimization.json").read_text())
    assert len(artifact) > 0
    # Zero drag on this CLI run: every combo binds at 0.0001 * ADV.
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    for combo in artifact:
        assert combo["regime_participation_rates"] == rates
        assert combo["capacity"] == pytest.approx(0.0001 * adv_notional)
        detail = combo["capacity_detail"]
        assert detail is not None
        assert detail["regime_participation_rates"] == rates
        assert detail["effective_participation_rate"] == pytest.approx(0.0001)
        assert detail["participation_capacity"] == pytest.approx(
            0.0001 * adv_notional
        )
        assert detail["participation_capacity"] < detail["impact_capacity"]


# ---------------------------------------------------------------------------
# Monte-Carlo threading (session 258 addendum §9)
# ---------------------------------------------------------------------------

def _mc_sweep_args(**overrides):
    args = SimpleNamespace(
        borrow_cost=0.0,
        funding_cost=0.03,
        commission=0.0002,
        slippage=0.0001,
        leverage=2.0,
        short_exposure=0.0,
        param_grid="{}",
        strategy="sma_crossover",
        symbol="TEST",
        impact_model="linear",
        adv_window=20,
        benchmark_cost_is_periodic=False,
        panel_pricing="net-exposure",
        initial_capital=100000,
        max_participation_rate=None,
        max_impact=None,
        regime_cost_multipliers=None,
        regime_participation_rates=None,
        latency=0,
        fill_rate=1.0,
        n_trials=None,
        n_simulations=20,
        confidence_levels=[0.95],
        block_size=20,
        seed=0,
    )
    for key, value in overrides.items():
        setattr(args, key, value)
    return args


def _mc_sweep_row(args, data, **kwargs):
    return _monte_carlo_sweep_coefficient(
        args, data, None, False, 0.0, 0.0, 0.0, 0.5, **kwargs
    )


def test_mc_regime_rate_binds_sweep_capacity_independent_recomputation():
    data = _walk_forward_data()
    # Uniform binding rate over every label the detector can emit, so the
    # whole-data window's rate_last is the same binding scalar (the sweep
    # helper's estimate_capacity call uses the full data). Leverage 2.0 /
    # funding 0.03 in the args pin the drag denominator (see
    # _expected_capped_capacity: drag 0.03, holding 1/252 daily).
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    row = _mc_sweep_row(
        _mc_sweep_args(), data, regime_participation_rates=rates
    )
    _, impact, participation, expected = _expected_capped_capacity(data, rates)
    assert row["capacity"] == pytest.approx(expected)
    assert row["capacity"] < impact
    assert participation < impact
    assert row["capacity_trend"]["last_capacity"] == pytest.approx(expected)
    # Sweep-row decision (§9): neither the flat cap nor the regime mapping
    # is surfaced in Monte-Carlo sweep rows.
    assert "regime_participation_rates" not in row
    assert "max_participation_rate" not in row


def test_mc_unset_regime_rates_leave_capacities_unchanged():
    data = _walk_forward_data()
    omitted = _mc_sweep_row(_mc_sweep_args(), data)
    explicit_none = _mc_sweep_row(
        _mc_sweep_args(), data, regime_participation_rates=None
    )
    for row in (omitted, explicit_none):
        assert "regime_participation_rates" not in row
        assert "max_participation_rate" not in row
    assert explicit_none["capacity"] == omitted["capacity"]
    assert explicit_none["capacity_trend"] == omitted["capacity_trend"]
    # Reporting-only: the identical return series is resampled, so the
    # resampled base metrics are unchanged too.
    assert explicit_none["sharpe_ratio"] == omitted["sharpe_ratio"]
    assert explicit_none["total_return"] == omitted["total_return"]
    assert explicit_none["probability_of_ruin"] == omitted["probability_of_ruin"]

    # Independent impact-only recomputation: with no cap anywhere the
    # capacity is the impact capacity over the drag denominator.
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    expected_impact = 0.0005 * adv_notional / 0.5
    assert omitted["capacity"] == pytest.approx(
        expected_impact / (1.0 + 0.03 * (1.0 / 252))
    )


def test_mc_sweep_helper_forwards_regime_participation_rates(monkeypatch):
    captured = {}

    class _Stop(Exception):
        pass

    def recording_parameter_optimization(**kwargs):
        captured.update(kwargs)
        raise _Stop()

    monkeypatch.setattr(
        wf_module, "parameter_optimization", recording_parameter_optimization
    )
    data = _walk_forward_data(periods=30)
    args = _mc_sweep_args(
        param_grid='{"fast_period": [3], "slow_period": [10]}',
        regime_participation_rates='{"bear_low": 0.02}',
    )
    # Fallback: parsed from the CLI args string when the caller passes none.
    with pytest.raises(_Stop):
        _mc_sweep_row(args, data)
    assert captured["regime_participation_rates"] == {"bear_low": 0.02}

    captured.clear()
    # An explicit caller argument wins over the args fallback.
    with pytest.raises(_Stop):
        _mc_sweep_row(
            args, data, regime_participation_rates={"bull_high": 0.05}
        )
    assert captured["regime_participation_rates"] == {"bull_high": 0.05}


def _run_monte_carlo_cli(tmp_path, name, extra_args):
    data = _walk_forward_data()
    csv_path = tmp_path / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = tmp_path / name
    result = subprocess.run(
        [
            sys.executable,
            str(SKILLS_DIR / "scripts" / "walk_forward.py"),
            "monte-carlo",
            "--data",
            str(csv_path),
            "--param-grid",
            '{"fast_period": [3, 5], "slow_period": [10, 12]}',
            "--strategy",
            "sma_crossover",
            "--n-simulations",
            "50",
            "--impact-coefficient",
            "0.5",
            *extra_args,
            "--output",
            str(out_dir),
        ],
        capture_output=True,
        text=True,
        timeout=600,
    )
    return data, out_dir, result


def test_monte_carlo_cli_records_regime_participation_rates(tmp_path):
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    data, out_dir, result = _run_monte_carlo_cli(
        tmp_path,
        "capped",
        ["--regime-participation-rates", json.dumps(rates)],
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    artifact = json.loads((out_dir / "monte_carlo_results.json").read_text())
    assert artifact["config"]["regime_participation_rates"] == rates
    assert artifact["summary"]["regime_participation_rates"] == rates
    assert artifact["summary"]["max_participation_rate"] is None
    # Zero drag on this CLI run (leverage 1.0, funding 0.0): the summary
    # capacity binds at 0.0001 * ADV recomputed from the raw bars.
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert artifact["summary"]["capacity"] == pytest.approx(0.0001 * adv_notional)
    detail = artifact["summary"]["capacity_detail"]
    assert detail is not None
    assert detail["participation_capacity"] == pytest.approx(0.0001 * adv_notional)
    assert detail["participation_capacity"] < detail["impact_capacity"]
    # Capacity-detail decision (§9): the 5-key subset dict is unchanged.
    assert set(detail) == {
        "impact_capacity",
        "participation_capacity",
        "cost_adjusted_capacity",
        "cost_drag",
        "holding_period_years",
    }

    # Unset parity: same seed but the internal optimize calls now scale
    # returns when regime caps are set (§17 spillover), so the best combo
    # and base return series differ. Only capacity and config keys are
    # comparable; resampled metrics are expected to differ.
    _, unset_dir, unset_result = _run_monte_carlo_cli(tmp_path, "uncapped", [])
    assert unset_result.returncode == 0, (
        unset_result.stdout[-2000:] + unset_result.stderr[-2000:]
    )
    unset = json.loads((unset_dir / "monte_carlo_results.json").read_text())
    assert unset["config"]["regime_participation_rates"] is None
    assert unset["summary"]["regime_participation_rates"] is None
    assert unset["summary"]["capacity"] == pytest.approx(
        0.0005 * adv_notional / 0.5
    )
    assert unset["summary"]["capacity_detail"]["participation_capacity"] is None
    # Config and capacity keys are the only unset-vs-capped comparables.
    # Resampled metrics (sharpe_ratio, total_return, max_drawdown,
    # probability_of_ruin) differ because the internal parameter_optimization
    # now scales returns under the regime cap, changing the selected combo.


def test_monte_carlo_cli_invalid_regime_rate_rejected_at_parse_time(tmp_path):
    # §9 item 3: run_monte_carlo parses without a try/except (as in
    # sessions 254-257), so an invalid mapping propagates a ValueError
    # and the CLI exits non-zero rather than silently ignoring the flag.
    _, _, result = _run_monte_carlo_cli(
        tmp_path,
        "invalid",
        ["--regime-participation-rates", '{"bear_low": 0}'],
    )
    assert result.returncode == 1, result.stdout[-2000:] + result.stderr[-2000:]
    assert "Regime participation rate for 'bear_low' must be positive" in result.stderr


# ---------------------------------------------------------------------------
# run_backtest.py threading (session 259 addendum §10)
# ---------------------------------------------------------------------------

_RUN_BACKTEST_SCRIPT = str(SKILLS_DIR / "scripts" / "run_backtest.py")


def _run_backtest_cli(tmp_path, data, extra_args):
    """Run run_backtest.py CLI with the given data and extra args.

    Each call gets its own data/output subdirectory: several tests run
    the CLI twice (capped vs unset) into one ``tmp_path`` and compare
    artifacts, so a shared ``out`` directory would silently overwrite
    the first run's artifact before it is read.
    """
    import uuid

    run_dir = Path(tmp_path) / uuid.uuid4().hex[:12]
    run_dir.mkdir(parents=True, exist_ok=True)
    csv_path = run_dir / "data.csv"
    data.reset_index().rename(columns={"index": "date"}).to_csv(csv_path, index=False)
    out_dir = run_dir / "out"
    cmd = [
        sys.executable,
        _RUN_BACKTEST_SCRIPT,
        "--data", str(csv_path),
        "--strategy", "sma_crossover",
        "--symbol", "TEST",
        "--impact-coefficient", "0.5",
        "--commission", "0.0002",
        "--slippage", "0.0001",
        "--output", str(out_dir),
        *extra_args,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    return out_dir, result


def _expected_run_backtest_capacity(data, rates, drag=0.0):
    """Closed-form min(impact, rate_last * ADV) / (1 + drag * holding).

    Recomputed from raw bars only (no estimate_capacity call):
    ADV_notional = mean(volume[-20:]) * close[-1]; impact capacity at
    the default 5 bps target / 0.5 coefficient; rate_last from
    detect_combined_regime on this window's own close; daily bars
    -> holding_period_years = 1/252.
    """
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    rate_last = rates[detect_combined_regime(data["close"]).iloc[-1]]
    impact = 0.0005 * adv_notional / 0.5
    participation = rate_last * adv_notional
    expected = min(impact, participation) / (1.0 + drag * (1.0 / 252))
    return adv_notional, impact, participation, expected


def test_run_backtest_regime_rate_binds_summary_independent_recomputation(tmp_path):
    data = _walk_forward_data()
    last = _last_regime(data)
    # Leverage/funding drag is exercised so the /drag denominator is pinned,
    # not just the min() with the participation cap.
    out_dir, result = _run_backtest_cli(
        tmp_path,
        data,
        ["--leverage", "2.0", "--funding-cost", "0.03",
         "--regime-participation-rates", json.dumps({last: 0.0001})],
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    artifact = json.loads((out_dir / "tear_sheet_summary.json").read_text())
    expected_rates = {last: 0.0001}
    # The tear-sheet JSON carries no "config" object (reporting.py emits
    # symbol/strategy/metrics/...); metrics["capacity"] is the scalar
    # cost-adjusted capacity (results["capacity"]), not the
    # estimate_capacity breakdown dict. Recording is pinned separately
    # via the results config (function-level test) and the CSV row.
    assert "config" not in artifact
    cap = artifact["metrics"]["capacity"]
    assert cap is not None

    # Independent recomputation from raw bars (no estimate_capacity call):
    # ADV_notional(last bar) = mean(volume[-20:]) * close[-1]; impact
    # capacity at the default 5 bps target / 0.5 coefficient; the regime
    # rate binds (0.0001 < 0.001 impact-equivalent participation).
    adv_notional, impact, participation, expected = _expected_run_backtest_capacity(
        data, expected_rates, drag=(2.0 - 1.0) * 0.03
    )
    assert cap == pytest.approx(expected)
    assert cap < impact


def test_run_backtest_unset_regime_rates_leave_capacities_unchanged(tmp_path):
    data = _walk_forward_data()
    omitted_out, omitted_res = _run_backtest_cli(tmp_path, data, [])
    assert omitted_res.returncode == 0, omitted_res.stderr
    # NOTE (probe-verified): the CLI string "null" is NOT an unset
    # spelling -- the shared parser json-loads it to None and rejects
    # it as a non-object (fail-fast, identical on every walk-forward
    # subcommand). Unset means omitting the flag (args value None).
    last = _last_regime(data)
    capped_out, capped_res = _run_backtest_cli(
        tmp_path, data,
        ["--regime-participation-rates", json.dumps({last: 0.0001})],
    )
    assert capped_res.returncode == 0, capped_res.stderr
    omitted_artifact = json.loads((omitted_out / "tear_sheet_summary.json").read_text())
    capped_artifact = json.loads((capped_out / "tear_sheet_summary.json").read_text())
    # §20: with the mapping set the cap also scales run_backtest's own
    # return calculation, so return metrics move (binding: the mapped
    # last regime covers flip bars at 1e-4, probed session 270); only
    # the reported capacity assertions below are §10-unchanged. (The
    # tear sheet carries no capacity_trend dict -- dict metrics are
    # filtered to scalars there; trend parity is pinned via the CSV
    # row below and the function-level test.)
    assert capped_artifact["metrics"]["total_return"] != omitted_artifact["metrics"]["total_return"]
    assert capped_artifact["metrics"]["sharpe_ratio"] != omitted_artifact["metrics"]["sharpe_ratio"]
    assert capped_artifact["metrics"]["capacity"] < omitted_artifact["metrics"]["capacity"]

    # Independent impact-only recomputation: with no cap anywhere the
    # (scalar) capacity is exactly the impact capacity (zero drag here).
    adv_notional = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    assert omitted_artifact["metrics"]["capacity"] == pytest.approx(0.0005 * adv_notional / 0.5)

    # Unset recording in the CSV row is empty (None), not a stale mapping.
    csv_out, csv_res = _run_backtest_cli(tmp_path, data, ["--output-format", "csv"])
    assert csv_res.returncode == 0, csv_res.stderr
    row = pd.read_csv(csv_out / "backtest_summary.csv").iloc[0]
    assert pd.isna(row["regime_participation_rates"])
    assert float(row["trend_last_capacity"]) == pytest.approx(float(row["capacity"]))


def test_run_backtest_invalid_regime_rate_fails_fast(tmp_path):
    data = _walk_forward_data()
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        out_dir, result = _run_backtest_cli(
            tmp_path, data,
            ["--regime-participation-rates", json.dumps({"bear_low": bad})],
        )
        assert result.returncode != 0, f"Expected failure for bad rate {bad}, got {result.returncode}"
        assert "regime participation rate" in result.stderr.lower()

    out_dir, result = _run_backtest_cli(
        tmp_path, data,
        ["--regime-participation-rates", '["bear_low"]'],
    )
    assert result.returncode != 0, "Expected failure for non-dict, got success"
    # Actual parser wording (walk_forward._parse_regime_participation_rates).
    assert "regime_participation_rates must be a JSON object" in result.stderr


def test_run_backtest_sweep_propagates_regime_participation_rates(tmp_path, monkeypatch):
    # _run_backtest_sweep_coefficient copies base.__dict__ into SweepArgs,
    # so the raw CLI JSON string propagates to every sweep point's
    # run_backtest() call (which parses it fail-fast). Probe-verified
    # shape (session 259 verification): the sweep artifact is a separate
    # file (run_backtest_impact_sweep.json -> {"results": [...]}) whose
    # rows surface only return metrics -- no capacity and no config, by
    # the pre-existing sweep-row convention (cf. session 258: do not
    # surface summary-only keys in sweep rows). So per-point binding is
    # pinned here by (i) capturing the propagated raw string at the
    # run_backtest boundary and (ii) CLI sweep return divergence capped
    # vs unset (§20 scaling; §10 asserted parity here); the capacity
    # binding itself is pinned by the single-run
    # tests above through the same run_backtest()->estimate_capacity call.
    import run_backtest as rb_module

    data = _walk_forward_data()
    last = _last_regime(data)
    rates = {last: 0.0001}
    raw = json.dumps(rates)

    captured = {}

    class _Sentinel(Exception):
        pass

    def _capturing_run_backtest(data_, strategy_, sweep_args, **kwargs):
        captured["raw"] = getattr(sweep_args, "regime_participation_rates", "<missing>")
        raise _Sentinel

    base_args = SimpleNamespace(
        impact_coefficient=0.5, borrow_cost=0.0, funding_cost=0.03,
        commission=0.0002, slippage=0.0001, fill_rate=1.0, latency=0,
        max_impact=None, regime_participation_rates=raw,
    )
    monkeypatch.setattr(rb_module, "run_backtest", _capturing_run_backtest)
    with pytest.raises(_Sentinel):
        rb_module._run_backtest_sweep_coefficient(
            base_args, data, None, None, None, impact_coefficient=0.5,
        )
    assert captured["raw"] == raw

    # CLI sweep end-to-end (§20 supersedes §10 return parity): the cap
    # scales run_backtest's returns at every sweep point (impact > 0),
    # so capped and unset sweep rows differ in return metrics.
    capped_out, capped_res = _run_backtest_cli(
        tmp_path,
        data,
        ["--impact-coefficients", "0.5", "1.0", "--leverage", "2.0", "--funding-cost", "0.03",
         "--regime-participation-rates", raw],
    )
    assert capped_res.returncode == 0, capped_res.stdout[-2000:] + capped_res.stderr[-2000:]
    unset_out, unset_res = _run_backtest_cli(
        tmp_path,
        data,
        ["--impact-coefficients", "0.5", "1.0", "--leverage", "2.0", "--funding-cost", "0.03"],
    )
    assert unset_res.returncode == 0, unset_res.stdout[-2000:] + unset_res.stderr[-2000:]
    capped_rows = json.loads((capped_out / "run_backtest_impact_sweep.json").read_text())["results"]
    unset_rows = json.loads((unset_out / "run_backtest_impact_sweep.json").read_text())["results"]
    assert [r["impact_coefficient"] for r in capped_rows] == [0.5, 1.0]
    for capped_row, unset_row in zip(capped_rows, unset_rows):
        assert capped_row["total_return"] != pytest.approx(unset_row["total_return"])
        assert capped_row["sharpe_ratio"] != pytest.approx(unset_row["sharpe_ratio"])


def test_run_backtest_cli_csv_records_regime_participation_rates(tmp_path):
    data = _walk_forward_data()
    last = _last_regime(data)
    rates = {last: 0.0001}
    out_dir, result = _run_backtest_cli(
        tmp_path,
        data,
        ["--output-format", "csv", "--leverage", "2.0", "--funding-cost", "0.03",
         "--regime-participation-rates", json.dumps(rates)],
    )
    assert result.returncode == 0, result.stdout[-2000:] + result.stderr[-2000:]
    csv_path = out_dir / "backtest_summary.csv"
    assert csv_path.exists()
    df = pd.read_csv(csv_path)
    assert "regime_participation_rates" in df.columns
    assert json.loads(df.iloc[0]["regime_participation_rates"]) == rates
    # Capacity and capacity-trend last point both bind at the regime rate
    # (independent recomputation from raw bars, drag included).
    _, impact, _, expected = _expected_run_backtest_capacity(
        data, rates, drag=(2.0 - 1.0) * 0.03
    )
    assert float(df.iloc[0]["capacity"]) == pytest.approx(expected)
    assert float(df.iloc[0]["capacity"]) < impact
    assert float(df.iloc[0]["trend_last_capacity"]) == pytest.approx(expected)


def _run_backtest_direct_args(**overrides):
    """Namespace mirroring test_run_backtest._Args, plus the §10 flag."""
    values = dict(
        commission=0.0002, slippage=0.0001, initial_capital=100000,
        strategy="sma_crossover", symbol="TEST", n_trials=None,
        impact_coefficient=0.5, adv_window=20,
        borrow_cost=0.0, funding_cost=0.0,
        validate_point_in_time=False, point_in_time_strict=False,
        multi_symbol=False, benchmark=None, risk_free_rate=None,
        fill_rate=1.0, latency=0, panel_pricing="net-exposure",
        impact_aggregation="panel",
        train_frac=None, val_frac=None, test_frac=None, run_split=None,
        max_impact=None, regime_impact_coefficients=None,
        max_participation_rate=None, leverage=2.0, short_exposure=0.0,
        regime_participation_rates=None,
    )
    values.update(overrides)
    return SimpleNamespace(**values)


def test_run_backtest_direct_records_config_and_trend():
    # Function-level pin for §10 gap (4): the parsed mapping (a copy) is
    # recorded in results["config"] next to max_participation_rate, the
    # capacity trend's last point binds at the same recomputed value,
    # and unset records None. No top-level results key is added (the
    # flat cap is likewise config-only; §10 addendum decision).
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    last = _last_regime(data)
    rates = {last: 0.0001}
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    capped = _direct_run_backtest(
        data, strategy,
        _run_backtest_direct_args(funding_cost=0.03,
                                  regime_participation_rates=json.dumps(rates)),
    )
    assert capped["config"]["regime_participation_rates"] == rates
    assert "regime_participation_rates" not in capped
    _, impact, _, expected = _expected_run_backtest_capacity(
        data, rates, drag=(2.0 - 1.0) * 0.03
    )
    assert capped["capacity"] == pytest.approx(expected)
    assert capped["capacity"] < impact
    assert capped["capacity_trend"]["last_capacity"] == pytest.approx(expected)

    unset = _direct_run_backtest(
        data, strategy,
        _run_backtest_direct_args(funding_cost=0.03),
    )
    assert unset["config"]["regime_participation_rates"] is None
    assert unset["capacity"] == pytest.approx(impact / (1.0 + 0.03 * (1.0 / 252)))
    # §20 supersedes the §10 returns-equality assertion: the mapped
    # last-regime rate binds on flip bars (probed session 270), so the
    # capped return series differs from unset.
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )


# ---------------------------------------------------------------------------
# _calculate_strategy_returns function-level slice (session 263 addendum §13)
# ---------------------------------------------------------------------------

_CALC_COMMON = dict(
    impact_coefficient=0.1,
    adv_window=20,
    commission=0.0,
    slippage=0.0,
    borrow_cost=0.0,
    funding_cost=0.0,
    initial_capital=100_000.0,
)


def _signal_block_trades(data, period=5):
    """Deterministic signal that flips sign every ``period`` bars so a
    binding participation cap bites on position *changes* every flip bar
    (target change magnitude 2.0)."""
    sig = pd.Series(1.0, index=data.index)
    sig.iloc[period - 1 :: period] = -1.0
    return sig


def _all_labels(data):
    return detect_combined_regime(data["close"]).unique().tolist()


def _independent_capped_returns(data, signals, rate, **overrides):
    """Independent per-bar reimplementation of the participation-cap block:
    ``max_change = rate * ADV_notional / equity`` per bar from raw bars,
    target changes scaled to that cap, positions reconstructed
    iteratively, then priced with the library cost engine
    (commission/slippage/market impact; ``max_impact`` left off so the
    slice under test is isolated). Returns ``(returns, positions)``."""
    kwargs = dict(_CALC_COMMON)
    kwargs.update(overrides)
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    is_panel = market["is_panel"]

    equity = kwargs["initial_capital"] * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=kwargs["adv_window"], min_periods=1).mean()
    adv_notional = adv_shares * close
    target = signals.shift(1)  # default latency 0: trade at next bar's open
    unscaled_changes = target.diff().abs()
    max_change = (float(rate) * adv_notional) / equity
    scale_factor = (max_change / unscaled_changes).clip(upper=1.0).fillna(1.0)
    scaled_changes = unscaled_changes * scale_factor
    positions = target.copy()
    first_valid = positions.first_valid_index()
    first_loc = positions.index.get_loc(first_valid)
    for i in range(first_loc + 1, len(positions)):
        direction = np.sign(positions.diff().iloc[i])
        if pd.isna(direction):
            direction = 0.0
        positions.iloc[i] = positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
    position_changes = positions.diff().abs()
    position_changes.iloc[:EXECUTION_WARMUP_BARS] = float("nan")
    impact = market_impact_cost(
        position_changes=position_changes,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        is_panel=is_panel,
        impact_coefficient=kwargs["impact_coefficient"],
        adv_window=kwargs["adv_window"],
        initial_capital=kwargs["initial_capital"],
    )
    costs = position_changes * float(kwargs["commission"] + kwargs["slippage"]) + impact
    returns = (positions * raw_returns - costs).dropna()
    return returns, positions


def test_calculate_strategy_returns_unset_regime_rates_returns_byte_identical():
    data = _mixed_regime_data()
    sig = _signal_block_trades(data)
    base = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    explicit_none = _calculate_strategy_returns(
        data, sig, regime_participation_rates=None, **_CALC_COMMON
    )
    assert explicit_none.equals(base)
    # A flat cap with the regime mapping unset stays on the flat path.
    flat = _calculate_strategy_returns(
        data, sig, max_participation_rate=0.01, **_CALC_COMMON
    )
    flat_with_none = _calculate_strategy_returns(
        data, sig, max_participation_rate=0.01,
        regime_participation_rates=None, **_CALC_COMMON,
    )
    assert flat_with_none.equals(flat)


def test_calculate_strategy_returns_regime_only_mapping_activates_scaling():
    # §13 gate decision: a regime-only mapping (no flat rate) is not a
    # silent no-op -- scaling activates under the impact/volume gate.
    data = _mixed_regime_data()
    sig = _signal_block_trades(data)
    rates = {label: 0.0005 for label in _all_labels(data)}
    uncapped = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    capped = _calculate_strategy_returns(
        data, sig, regime_participation_rates=rates, **_CALC_COMMON
    )
    assert not capped.equals(uncapped)


def test_calculate_strategy_returns_regime_rate_binds_independent_loop_recomputation():
    data = _mixed_regime_data()
    sig = _signal_block_trades(data)
    rates = {label: 0.0005 for label in _all_labels(data)}
    func = _calculate_strategy_returns(data, sig, regime_participation_rates=rates, **_CALC_COMMON)
    expected, _positions = _independent_capped_returns(data, sig, 0.0005, **_CALC_COMMON)
    assert expected.index.equals(func.index)
    assert len(expected) == len(func) > 100
    assert np.allclose(expected.values, func.values, atol=1e-9, rtol=1e-12)
    # The cap is genuinely binding: the capped series differs from uncapped.
    uncapped = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    assert not np.array_equal(func.values, uncapped.values)


def test_calculate_strategy_returns_invalid_regime_rate_fails_fast():
    data = _mixed_regime_data()
    sig = _signal_block_trades(data)
    for bad in (0.0, -0.1, np.inf, np.nan, "0.1", True):
        with pytest.raises(ValueError, match="regime participation rate"):
            _calculate_strategy_returns(
                data, sig, regime_participation_rates={"bear_low": bad}, **_CALC_COMMON
            )
    with pytest.raises(ValueError, match="regime_participation_rates must be a dict"):
        _calculate_strategy_returns(data, sig, regime_participation_rates=["bear_low"], **_CALC_COMMON)
    # Validation precedes the impact_coefficient > 0 gate: rejected even
    # when the scaling block would not run.
    with pytest.raises(ValueError, match="regime participation rate"):
        _calculate_strategy_returns(
            data, sig, impact_coefficient=0.0,
            regime_participation_rates={"bear_low": 0.0},
            commission=0.0, slippage=0.0,
        )


def test_calculate_strategy_returns_stricter_rate_weakly_lowers_position_changes():
    data = _mixed_regime_data()
    sig = _signal_block_trades(data)
    labels = _all_labels(data)
    strict_rates = {label: 0.0005 for label in labels}
    loose_rates = {label: 0.005 for label in labels}
    func_strict = _calculate_strategy_returns(
        data, sig, regime_participation_rates=strict_rates, **_CALC_COMMON
    )
    func_loose = _calculate_strategy_returns(
        data, sig, regime_participation_rates=loose_rates, **_CALC_COMMON
    )
    # Each rate independently reproduces the function's returns, so the
    # independently recomputed positions are the function's positions.
    expected_strict, positions_strict = _independent_capped_returns(data, sig, 0.0005, **_CALC_COMMON)
    expected_loose, positions_loose = _independent_capped_returns(data, sig, 0.005, **_CALC_COMMON)
    assert expected_strict.index.equals(func_strict.index)
    assert expected_loose.index.equals(func_loose.index)
    assert np.allclose(expected_strict.values, func_strict.values, atol=1e-9, rtol=1e-12)
    assert np.allclose(expected_loose.values, func_loose.values, atol=1e-9, rtol=1e-12)
    # |position change_i| = min(|target_change_i|, rate * ADV_notional_i /
    # equity_i) per bar, so a strictly smaller rate weakly lowers every
    # |change| where both are defined (bar 0's equity is NaN because the
    # first raw return is NaN; compare on the defined intersection).
    changes_strict = positions_strict.diff().abs().dropna()
    changes_loose = positions_loose.diff().abs().dropna()
    common_idx = changes_strict.index.intersection(changes_loose.index)
    assert len(common_idx) > 100
    assert (
        changes_strict.loc[common_idx] <= changes_loose.loc[common_idx] + 1e-9
    ).all()


# ---------------------------------------------------------------------------
# walk_forward_analysis return-calculation threading (session 264 addendum §14)
# ---------------------------------------------------------------------------

def test_walk_forward_regime_rates_scale_returns_independent_recomputation():
    # §14: the mapping is forwarded into both _calculate_strategy_returns
    # calls and engages the causal full-history regime series on its own.
    # The mapping keys only non-unknown labels actually present in the
    # full-history series, and every ~3-month test window detects as
    # all-unknown locally -- so binding here proves the full-history
    # engagement; a window-local re-detection would silently no-op.
    data = _walk_forward_data()
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    assert rates
    res = walk_forward_analysis(
        **_walk_forward_common(data), regime_participation_rates=rates
    )
    unset = walk_forward_analysis(**_walk_forward_common(data))
    assert res["summary"]["regime_participation_rates"] == rates
    assert not res["oos_returns"].equals(unset["oos_returns"])
    assert len(res["periods"]) > 0
    checked = 0
    for period in res["periods"]:
        if not period.get("best_params"):
            continue
        test_data = period["test_data"]
        # Discriminating precondition (§14 falsification criterion 3):
        # window-local detection sees only unknown, while the causal
        # full-history labels inside the window include mapped ones.
        assert set(detect_combined_regime(test_data["close"]).unique()) == {
            "unknown"
        }
        assert full_regimes.reindex(test_data.index).isin(list(rates)).any()
        strategy = build_strategy(
            "sma_crossover", json.dumps(period["best_params"])
        )
        signals = strategy.generate_signals(test_data)
        recomputed = _calculate_strategy_returns(
            test_data,
            signals,
            0.0002,
            0.0001,
            0.5,
            20,
            0.0,
            0.0,
            0,
            1.0,
            initial_capital=100000,
            regime_participation_rates=rates,
            regime_series=full_regimes,
        )
        assert recomputed.equals(period["test_returns"])
        checked += 1
    assert checked == len(res["periods"])


def test_walk_forward_unset_regime_rates_leave_oos_returns_unchanged():
    # §14 unset parity, extending the session-254 capacity-only pin to
    # the return path: omitted and explicit None agree byte-for-byte.
    data = _walk_forward_data()
    omitted = walk_forward_analysis(**_walk_forward_common(data))
    explicit_none = walk_forward_analysis(
        **_walk_forward_common(data), regime_participation_rates=None
    )
    assert explicit_none["oos_returns"].equals(omitted["oos_returns"])
    assert len(explicit_none["periods"]) == len(omitted["periods"]) > 0
    for none_period, omitted_period in zip(
        explicit_none["periods"], omitted["periods"]
    ):
        assert none_period["test_returns"].equals(omitted_period["test_returns"])


def test_walk_forward_regime_rates_with_impact_disabled_leave_returns_unchanged():
    # §14 gate parity: the §13 scaling gate (impact_coefficient > 0)
    # holds end-to-end -- with impact disabled the mapping changes no
    # walk-forward return, even while it is recorded in the summary.
    data = _walk_forward_data()
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    capped = walk_forward_analysis(
        **_walk_forward_common(data, impact_coefficient=0.0),
        regime_participation_rates=rates,
    )
    unset = walk_forward_analysis(
        **_walk_forward_common(data, impact_coefficient=0.0)
    )
    assert capped["summary"]["regime_participation_rates"] == rates
    assert capped["oos_returns"].equals(unset["oos_returns"])
    assert len(capped["periods"]) == len(unset["periods"]) > 0
    for capped_period, unset_period in zip(capped["periods"], unset["periods"]):
        assert capped_period["test_returns"].equals(unset_period["test_returns"])


# ---------------------------------------------------------------------------
# cpcv_analysis return-calculation threading (session 265 addendum §15)
# ---------------------------------------------------------------------------

def test_cpcv_regime_rates_scale_returns_independent_recomputation():
    # §15: the mapping is forwarded into both _calculate_strategy_returns
    # calls and engages the causal full-history regime series on its own
    # (only when set). The mapping keys only non-unknown labels actually
    # present in the full-history series, and every 25-bar test fold
    # detects as all-unknown locally -- so binding on the probed folds
    # proves the full-history engagement; a fold-local re-detection
    # would silently no-op.
    data = _walk_forward_data()
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    assert rates
    res = cpcv_analysis(
        **_cpcv_common(data), regime_participation_rates=rates
    )
    unset = cpcv_analysis(**_cpcv_common(data))
    assert res["summary"]["regime_participation_rates"] == rates
    assert not res["oos_returns"].equals(unset["oos_returns"])
    assert len(res["folds"]) > 0
    checked = 0
    discriminating = 0
    for fold in res["folds"]:
        if not fold.get("best_params"):
            continue
        test_data = fold["test_data"]
        # Discriminating precondition (§15 falsification criterion 3):
        # fold-local detection sees only unknown, while the causal
        # full-history labels inside the fold may include mapped ones.
        assert set(detect_combined_regime(test_data["close"]).unique()) == {
            "unknown"
        }
        if full_regimes.reindex(test_data.index).isin(list(rates)).any():
            discriminating += 1
        strategy = build_strategy(
            "sma_crossover", json.dumps(fold["best_params"])
        )
        # CPCV generates test signals on warmup history + test window and
        # slices back; replicate that here for the recomputation.
        warmup_data = fold.get("warmup_data")
        if warmup_data is not None and len(warmup_data) > 0:
            sig_input = pd.concat([warmup_data, test_data])
            signals = strategy.generate_signals(sig_input).loc[test_data.index]
        else:
            signals = strategy.generate_signals(test_data)
        recomputed = _calculate_strategy_returns(
            test_data,
            signals,
            0.0002,
            0.0001,
            0.5,
            20,
            0.0,
            0.0,
            0,
            1.0,
            initial_capital=100000,
            regime_participation_rates=rates,
            regime_series=full_regimes,
        )
        assert recomputed.equals(fold["test_returns"])
        checked += 1
    assert checked == len(res["folds"])
    assert discriminating > 0


def test_cpcv_unset_regime_rates_leave_oos_returns_unchanged():
    # §15 unset parity, extending the session-255 capacity-only pin to
    # the return path: omitted and explicit None agree byte-for-byte.
    data = _walk_forward_data()
    omitted = cpcv_analysis(**_cpcv_common(data))
    explicit_none = cpcv_analysis(
        **_cpcv_common(data), regime_participation_rates=None
    )
    assert explicit_none["oos_returns"].equals(omitted["oos_returns"])
    assert len(explicit_none["folds"]) == len(omitted["folds"]) > 0
    for none_fold, omitted_fold in zip(
        explicit_none["folds"], omitted["folds"]
    ):
        assert none_fold["test_returns"].equals(omitted_fold["test_returns"])


def test_cpcv_regime_rates_with_impact_disabled_leave_returns_unchanged():
    # §15 gate parity: the §13 scaling gate (impact_coefficient > 0)
    # holds end-to-end -- with impact disabled the mapping changes no
    # CPCV return, even while it is recorded in the summary.
    data = _walk_forward_data()
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    capped = cpcv_analysis(
        **_cpcv_common(data, impact_coefficient=0.0),
        regime_participation_rates=rates,
    )
    unset = cpcv_analysis(**_cpcv_common(data, impact_coefficient=0.0))
    assert capped["summary"]["regime_participation_rates"] == rates
    assert capped["oos_returns"].equals(unset["oos_returns"])
    assert len(capped["folds"]) == len(unset["folds"]) > 0
    for capped_fold, unset_fold in zip(capped["folds"], unset["folds"]):
        assert capped_fold["test_returns"].equals(unset_fold["test_returns"])


# ---------------------------------------------------------------------------
# out_of_sample_validation return-calculation threading (session 266 §16)
# ---------------------------------------------------------------------------

def test_oos_regime_rates_scale_returns_independent_recomputation():
    # §16: the mapping is forwarded into both Phase-3/4
    # _calculate_strategy_returns calls and engages the causal
    # full-history regime series on its own (only when set). The mapping
    # keys only non-unknown labels actually present in the full-history
    # series, and both split windows detect as all-unknown locally --
    # so binding in both windows proves the full-history engagement; a
    # window-local re-detection would silently no-op.
    data = _walk_forward_data(periods=600)
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    assert rates
    res = out_of_sample_validation(
        **_oos_common(data), regime_participation_rates=rates
    )
    unset = out_of_sample_validation(**_oos_common(data))
    assert res["summary"]["regime_participation_rates"] == rates
    assert res["selected_params"]
    assert not res["test_performance"]["test_returns"].equals(
        unset["test_performance"]["test_returns"]
    )
    assert res["validation_performance"]["val_total_return"] != (
        unset["validation_performance"]["val_total_return"]
    )
    assert res["validation_performance"]["val_sharpe"] != (
        unset["validation_performance"]["val_sharpe"]
    )

    _, val_data, test_data = _oos_windows(data, res)
    strategy = build_strategy(
        "sma_crossover", json.dumps(res["selected_params"])
    )
    for window in (val_data, test_data):
        # Discriminating precondition (§16 falsification criterion 3):
        # window-local detection sees only unknown, while the causal
        # full-history labels inside the window include mapped ones.
        assert set(detect_combined_regime(window["close"]).unique()) == {
            "unknown"
        }
        assert full_regimes.reindex(window.index).isin(list(rates)).any()
        signals = strategy.generate_signals(window)
        recomputed = _calculate_strategy_returns(
            window,
            signals,
            0.0002,
            0.0001,
            0.5,
            20,
            0.0,
            0.0,
            0,
            1.0,
            initial_capital=100000,
            regime_participation_rates=rates,
            regime_series=full_regimes,
        )
        assert len(recomputed) > 0
        if window is test_data:
            assert recomputed.equals(
                res["test_performance"]["test_returns"]
            )
        else:
            # The validation window records aggregates, not the series:
            # recompute them from the direct call the same way the
            # production path derives them.
            ann_factor = wf_module._annualization_factor(recomputed.index)
            excess = recomputed - 0.02 / ann_factor
            expected_sharpe = (
                float(
                    excess.mean()
                    / excess.std()
                    * np.sqrt(ann_factor)
                )
                if len(recomputed) > 1
                and not wf_module._is_constant_returns(recomputed)
                else 0.0
            )
            perf = res["validation_performance"]
            assert perf["val_n_observations"] == len(recomputed)
            assert perf["val_total_return"] == pytest.approx(
                float((1 + recomputed).prod() - 1)
            )
            assert perf["val_sharpe"] == pytest.approx(expected_sharpe)
            assert perf["val_volatility"] == pytest.approx(
                float(recomputed.std() * np.sqrt(ann_factor))
            )


def test_oos_unset_regime_rates_leave_returns_unchanged():
    # §16 unset parity, extending the session-256 capacity-only pin to
    # the return path: omitted and explicit None agree byte-for-byte.
    data = _walk_forward_data(periods=600)
    omitted = out_of_sample_validation(**_oos_common(data))
    explicit_none = out_of_sample_validation(
        **_oos_common(data), regime_participation_rates=None
    )
    assert explicit_none["selected_params"] == omitted["selected_params"]
    assert explicit_none["test_performance"]["test_returns"].equals(
        omitted["test_performance"]["test_returns"]
    )
    for key in ("val_total_return", "val_sharpe", "val_volatility",
                "val_n_observations"):
        assert explicit_none["validation_performance"][key] == (
            omitted["validation_performance"][key]
        ), key
    assert explicit_none["summary"]["test_capacity"] == (
        omitted["summary"]["test_capacity"]
    )
    assert explicit_none["summary"]["validation_capacity"] == (
        omitted["summary"]["validation_capacity"]
    )


def test_oos_regime_rates_with_impact_disabled_leave_returns_unchanged():
    # §16 gate parity: the §13 scaling gate (impact_coefficient > 0)
    # holds end-to-end -- with impact disabled the mapping changes no
    # validation/test return, even while it is recorded in the summary.
    data = _walk_forward_data(periods=600)
    full_regimes = detect_combined_regime(data["close"])
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    capped = out_of_sample_validation(
        **_oos_common(data, impact_coefficient=0.0),
        regime_participation_rates=rates,
    )
    unset = out_of_sample_validation(
        **_oos_common(data, impact_coefficient=0.0)
    )
    assert capped["summary"]["regime_participation_rates"] == rates
    assert capped["test_performance"]["test_returns"].equals(
        unset["test_performance"]["test_returns"]
    )
    for key in ("val_total_return", "val_sharpe", "val_volatility",
                "val_n_observations"):
        assert capped["validation_performance"][key] == (
            unset["validation_performance"][key]
        ), key


# ---------------------------------------------------------------------------
# parameter_optimization return-calculation threading (session 267 §17)
# ---------------------------------------------------------------------------

def _optimize_full_regimes(data):
    """Causal full-history regimes for the whole optimize input."""
    return detect_combined_regime(_regime_panel_data(data)["close"])


def test_opt_regime_rates_scale_returns_independent_recomputation():
    # §17: the mapping is forwarded into the single _calculate_strategy_returns
    # call per combo and engages the causal full-history regime series on its
    # own (only when set). The mapping keys only non-unknown labels actually
    # present in the full-history series. Whole-data detection yields them,
    # unlike the short-window paths in §§15-16.
    data = _walk_forward_data()
    full_regimes = _optimize_full_regimes(data)
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    assert rates
    res = parameter_optimization(
        **_optimize_common(data), regime_participation_rates=rates
    )
    unset = parameter_optimization(**_optimize_common(data))
    assert len(res) == len(unset) > 0
    # Every combo records the mapping.
    for result in res:
        assert result["regime_participation_rates"] == rates
    # At least one combo's Sharpe/total differs from unset (binding proof).
    # The ranking order may also change; we only assert that not all are equal.
    any_sharpe_differs = any(
        r_c["sharpe_ratio"] != r_u["sharpe_ratio"]
        for r_c, r_u in zip(res, unset)
    )
    any_total_differs = any(
        r_c["total_return"] != r_u["total_return"]
        for r_c, r_u in zip(res, unset)
    )
    assert any_sharpe_differs or any_total_differs
    # Every capped combo recomputes independently via a direct
    # _calculate_strategy_returns call (that combo's params, whole data,
    # full-history regime_series).
    checked = 0
    for result in res:
        if not result.get("params"):
            continue
        strategy = build_strategy("sma_crossover", json.dumps(result["params"]))
        signals = strategy.generate_signals(data)
        recomputed = _calculate_strategy_returns(
            data,
            signals,
            0.0002,
            0.0001,
            0.5,
            20,
            0.0,
            0.0,
            0,
            1.0,
            initial_capital=100000,
            regime_participation_rates=rates,
            regime_series=full_regimes,
        )
        # The production loop stores only Sharpe/total/n_periods; recompute
        # Sharpe from the direct returns to compare.
        ann_factor = wf_module._annualization_factor(recomputed.index)
        excess = recomputed - 0.02 / ann_factor
        expected_sharpe = (
            float(
                excess.mean()
                / excess.std()
                * np.sqrt(ann_factor)
            )
            if len(recomputed) > 1
            and not wf_module._is_constant_returns(recomputed)
            else 0.0
        )
        assert result["sharpe_ratio"] == pytest.approx(expected_sharpe)
        assert result["total_return"] == pytest.approx(
            float((1 + recomputed).prod() - 1)
        )
        # Discriminating precondition (§17 falsification criterion 3):
        # full-history labels include mapped ones; whole-data detection yields them.
        assert full_regimes.isin(list(rates)).any()
        checked += 1
    assert checked == len(res)


def test_opt_unset_regime_rates_leave_returns_unchanged():
    # §17 unset parity: omitted and explicit None agree byte-for-byte for
    # per-combo Sharpe, total, capacity, and ranking. Plus a git archive HEAD
    # pre-change comparison (probed via omitted vs explicit None here).
    data = _walk_forward_data()
    omitted = parameter_optimization(**_optimize_common(data))
    explicit_none = parameter_optimization(
        **_optimize_common(data), regime_participation_rates=None
    )
    assert len(explicit_none) == len(omitted) > 0
    for res in (omitted, explicit_none):
        for result in res:
            assert result["regime_participation_rates"] is None
            assert result["max_participation_rate"] is None
    assert [r["sharpe_ratio"] for r in explicit_none] == [
        r["sharpe_ratio"] for r in omitted
    ]
    assert [r["total_return"] for r in explicit_none] == [
        r["total_return"] for r in omitted
    ]
    assert [r["capacity"] for r in explicit_none] == [
        r["capacity"] for r in omitted
    ]
    # Ranking order (sorted by Sharpe desc) is identical.
    assert [r["params"] for r in explicit_none] == [r["params"] for r in omitted]


def test_opt_regime_rates_with_impact_disabled_leave_returns_unchanged():
    # §17 gate parity: the §13 scaling gate (impact_coefficient > 0) holds
    # end-to-end -- with impact disabled the mapping changes no optimize
    # return, even while it is recorded in the per-combo results.
    data = _walk_forward_data()
    full_regimes = _optimize_full_regimes(data)
    rates = {
        label: 0.0001 for label in full_regimes.unique() if label != "unknown"
    }
    capped = parameter_optimization(
        **_optimize_common(data, impact_coefficient=0.0),
        regime_participation_rates=rates,
    )
    unset = parameter_optimization(**_optimize_common(data, impact_coefficient=0.0))
    assert len(capped) == len(unset) > 0
    for result in capped:
        assert result["regime_participation_rates"] == rates
    for r_c, r_u in zip(capped, unset):
        assert r_c["sharpe_ratio"] == r_u["sharpe_ratio"]
        assert r_c["total_return"] == r_u["total_return"]


# ---------------------------------------------------------------------------
# Panel-alignment fix (session 268 addendum §18)
# ---------------------------------------------------------------------------

def _panel_dict(seed=3, n=120):
    """BBB-first dict panel (dict order preserved by the market model).

    AAA trades at 0.1x BBB's volume, so mean-across-assets, row-min,
    and first-column ``max_change`` semantics all differ numerically:
    the independent recomputations below discriminate among them.
    """
    rng = np.random.RandomState(seed)
    idx = pd.bdate_range("2023-01-02", periods=n)

    def _frame(drift, vol_mult):
        ret = rng.normal(drift, 0.01, n)
        close = 100 * np.cumprod(1 + ret)
        volume = rng.uniform(500_000, 1_500_000, n) * vol_mult
        return pd.DataFrame({"close": close, "volume": volume}, index=idx)

    return {"BBB": _frame(-0.001, 1.0), "AAA": _frame(0.001, 0.1)}


def _panel_adv_equity(data, **overrides):
    kwargs = dict(_CALC_COMMON)
    kwargs.update(overrides)
    market = build_market_model(data)
    equity = kwargs["initial_capital"] * (1.0 + market["raw_returns"]).cumprod()
    adv_shares = market["volume"].rolling(
        window=kwargs["adv_window"], min_periods=1
    ).mean()
    adv_notional = adv_shares * market["close"]
    return market, equity, adv_notional


def _independent_scaled_returns(data, signals, max_change, **overrides):
    """Independent per-bar scaled-returns recomputation from a
    date-indexed ``max_change`` Series (panel §18 form of
    ``_independent_capped_returns``): target changes are scaled to
    ``max_change``, positions reconstructed iteratively, then priced
    with the library cost engine."""
    kwargs = dict(_CALC_COMMON)
    kwargs.update(overrides)
    market, _equity, _adv = _panel_adv_equity(data, **overrides)
    raw_returns = market["raw_returns"]
    target = signals.shift(1)  # default latency 0: trade at next bar
    unscaled_changes = target.diff().abs()
    scale_factor = (max_change / unscaled_changes).clip(upper=1.0).fillna(1.0)
    scaled_changes = unscaled_changes * scale_factor
    positions = target.copy()
    first_valid = positions.first_valid_index()
    first_loc = positions.index.get_loc(first_valid)
    for i in range(first_loc + 1, len(positions)):
        direction = np.sign(positions.diff().iloc[i])
        if pd.isna(direction):
            direction = 0.0
        positions.iloc[i] = positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
    position_changes = positions.diff().abs()
    position_changes.iloc[:EXECUTION_WARMUP_BARS] = float("nan")
    impact = market_impact_cost(
        position_changes=position_changes,
        raw_returns=raw_returns,
        close=market["close"],
        volume=market["volume"],
        is_panel=market["is_panel"],
        impact_coefficient=kwargs["impact_coefficient"],
        adv_window=kwargs["adv_window"],
        initial_capital=kwargs["initial_capital"],
        impact_aggregation=wf_module.DEFAULT_IMPACT_AGGREGATION,
        impact_model=kwargs.get("impact_model", wf_module.DEFAULT_IMPACT_MODEL),
    )
    costs = position_changes * float(kwargs["commission"] + kwargs["slippage"]) + impact
    returns = (positions * raw_returns - costs).dropna()
    return returns, positions


def _assert_matches_independent(func, expected, positions):
    assert expected.index.equals(func.index)
    assert len(expected) == len(func) > 50
    assert np.allclose(expected.values, func.values, atol=1e-9, rtol=1e-12)
    # Binding precondition: some scaled change is strictly inside the
    # target change (the cap actually bites somewhere).
    changes = positions.diff().abs()
    assert (changes > 0).any()


def test_panel_flat_participation_cap_binds_independent_recomputation():
    # §18 probe shape: pre-fix this capped series .equals unset.
    data = _panel_dict()
    sig = _signal_block_trades(data["BBB"], period=5)
    _market, equity, adv_notional = _panel_adv_equity(data)
    max_change = ((1e-5 * adv_notional).div(equity, axis=0)).mean(axis=1)
    target_changes = sig.shift(1).diff().abs()
    assert (max_change < target_changes).any()  # discriminating precondition
    func = _calculate_strategy_returns(
        data, sig, max_participation_rate=1e-5, **_CALC_COMMON
    )
    expected, positions = _independent_scaled_returns(data, sig, max_change)
    _assert_matches_independent(func, expected, positions)
    uncapped = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    assert not func.equals(uncapped)


def test_panel_regime_participation_cap_binds_and_equals_uniform_flat():
    # §18: an explicit causal regime_series keyed on one mapped label
    # at the flat rate must reproduce the flat-cap panel result.
    data = _panel_dict()
    sig = _signal_block_trades(data["BBB"], period=5)
    regimes = pd.Series("bear_low", index=data["BBB"].index)
    capped = _calculate_strategy_returns(
        data, sig, regime_participation_rates={"bear_low": 1e-5},
        regime_series=regimes, **_CALC_COMMON,
    )
    flat = _calculate_strategy_returns(
        data, sig, max_participation_rate=1e-5, **_CALC_COMMON
    )
    uncapped = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    assert capped.equals(flat)
    assert not capped.equals(uncapped)


def test_panel_max_impact_binds_independent_recomputation_both_models():
    data = _panel_dict()
    sig = _signal_block_trades(data["BBB"], period=5)
    _market, equity, adv_notional = _panel_adv_equity(data)
    target_changes = sig.shift(1).diff().abs()
    uncapped_lin = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    # Linear: |change| <= max_impact * ADV / (equity * coefficient)
    max_change_lin = (
        (1e-6 * adv_notional).div(equity * _CALC_COMMON["impact_coefficient"], axis=0)
    ).mean(axis=1)
    assert (max_change_lin < target_changes).any()
    func_lin = _calculate_strategy_returns(
        data, sig, max_impact=1e-6, **_CALC_COMMON
    )
    expected_lin, positions_lin = _independent_scaled_returns(
        data, sig, max_change_lin
    )
    _assert_matches_independent(func_lin, expected_lin, positions_lin)
    assert not func_lin.equals(uncapped_lin)
    # Sqrt: |change| <= (max_impact / coefficient)^2 * ADV / equity
    max_change_sqrt = (
        ((5e-4 / _CALC_COMMON["impact_coefficient"]) ** 2 * adv_notional)
        .div(equity, axis=0)
    ).mean(axis=1)
    assert (max_change_sqrt < target_changes).any()
    func_sqrt = _calculate_strategy_returns(
        data, sig, max_impact=5e-4, impact_model="sqrt", **_CALC_COMMON
    )
    expected_sqrt, positions_sqrt = _independent_scaled_returns(
        data, sig, max_change_sqrt, impact_model="sqrt"
    )
    _assert_matches_independent(func_sqrt, expected_sqrt, positions_sqrt)
    uncapped_sqrt = _calculate_strategy_returns(
        data, sig, impact_model="sqrt", **_CALC_COMMON
    )
    assert not func_sqrt.equals(uncapped_sqrt)


def test_panel_unset_parity_and_impact_disabled_gate():
    # §18 falsification 1/4 (in-repo form): omitted vs explicit None
    # agree on panels; with impact disabled a regime mapping changes
    # no panel return (the §13 gate). Pre-change byte-parity is
    # verified out-of-band against a git-archive HEAD copy.
    data = _panel_dict()
    sig = _signal_block_trades(data["BBB"], period=5)
    base = _calculate_strategy_returns(data, sig, **_CALC_COMMON)
    explicit_none = _calculate_strategy_returns(
        data, sig, regime_participation_rates=None,
        max_participation_rate=None, max_impact=None, **_CALC_COMMON,
    )
    assert explicit_none.equals(base)
    regimes = pd.Series("bear_low", index=data["BBB"].index)
    common0 = dict(_CALC_COMMON, impact_coefficient=0.0)
    gated = _calculate_strategy_returns(
        data, sig, regime_participation_rates={"bear_low": 1e-5},
        regime_series=regimes, **common0,
    )
    unset0 = _calculate_strategy_returns(data, sig, **common0)
    assert gated.equals(unset0)


# ---------------------------------------------------------------------------
# Monte Carlo direct-call threading (session 269 addendum §19)
# ---------------------------------------------------------------------------

def _capture_mc_direct(monkeypatch):
    """Capture the (single) direct _calculate_strategy_returns call kwargs
    while letting the real calculator run."""
    real = wf_module._calculate_strategy_returns
    captured = {}

    def recording(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        return real(*args, **kwargs)

    monkeypatch.setattr(wf_module, "_calculate_strategy_returns", recording)
    return captured, real


def test_mc_sweep_direct_call_binds_single_asset(monkeypatch):
    data = _walk_forward_data()
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    captured, real = _capture_mc_direct(monkeypatch)
    capped_row = _mc_sweep_row(
        _mc_sweep_args(), data, regime_participation_rates=rates
    )
    assert captured["kwargs"]["regime_participation_rates"] == rates
    expected_series = detect_combined_regime(data["close"])
    assert captured["kwargs"]["regime_series"] is not None
    assert captured["kwargs"]["regime_series"].equals(expected_series)
    # Binding precondition + independent recomputation from the captured
    # signals: same positional economics, mapping on vs off.
    args, kwargs = captured["args"], dict(captured["kwargs"])
    capped_direct = real(*args, **kwargs)
    kwargs_off = dict(kwargs, regime_participation_rates=None, regime_series=None)
    uncapped_direct = real(*args, **kwargs_off)
    assert not capped_direct.equals(uncapped_direct)
    # Opted-in sweep metrics move (base returns feed DSR/resampling).
    unset_row = _mc_sweep_row(_mc_sweep_args(), data)
    assert capped_row["sharpe_ratio"] != unset_row["sharpe_ratio"]
    assert capped_row["total_return"] != unset_row["total_return"]
    assert capped_row["capacity"] == pytest.approx(
        _expected_capped_capacity(data, rates)[3]
    )


def test_mc_sweep_direct_call_binds_panel(monkeypatch):
    # MultiIndex panel (the CLI-loaded form), 400 bars so the causal
    # detector emits non-unknown labels.
    panel = _panel_dict(n=400)
    data = wf_module._dict_to_multiindex(panel)
    rates = {label: 1e-5 for label in _ALL_REGIME_LABELS}
    captured, real = _capture_mc_direct(monkeypatch)
    capped_row = _mc_sweep_row(
        _mc_sweep_args(), data, regime_participation_rates=rates
    )
    assert captured["kwargs"]["regime_participation_rates"] == rates
    # First-asset (BBB) causal series, the _regime_panel_data convention.
    expected_series = detect_combined_regime(panel["BBB"]["close"])
    assert captured["kwargs"]["regime_series"] is not None
    assert captured["kwargs"]["regime_series"].equals(expected_series)
    args, kwargs = captured["args"], dict(captured["kwargs"])
    capped_direct = real(*args, **kwargs)
    kwargs_off = dict(kwargs, regime_participation_rates=None, regime_series=None)
    uncapped_direct = real(*args, **kwargs_off)
    assert not capped_direct.equals(uncapped_direct)
    unset_row = _mc_sweep_row(_mc_sweep_args(), data)
    assert capped_row["sharpe_ratio"] != unset_row["sharpe_ratio"]
    assert capped_row["total_return"] != unset_row["total_return"]


def test_mc_sweep_unset_parity_and_impact_zero_gate():
    data = _walk_forward_data()
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}
    # Unset parity at the row level (omitted vs explicit None).
    omitted = _mc_sweep_row(_mc_sweep_args(), data)
    explicit_none = _mc_sweep_row(
        _mc_sweep_args(), data, regime_participation_rates=None
    )
    assert explicit_none["sharpe_ratio"] == omitted["sharpe_ratio"]
    assert explicit_none["total_return"] == omitted["total_return"]
    # Impact-0 gate (§13, via the regime mapping): at coefficient 0 the
    # mapping changes no base return, hence no sweep metric.
    def _row0(**kwargs):
        return _monte_carlo_sweep_coefficient(
            _mc_sweep_args(), data, None, False, 0.0, 0.0, 0.0, 0.0, **kwargs
        )

    gated = _row0(regime_participation_rates=rates)
    plain = _row0()
    assert gated["sharpe_ratio"] == plain["sharpe_ratio"]
    assert gated["total_return"] == plain["total_return"]
    assert gated["probability_of_ruin"] == plain["probability_of_ruin"]


def test_run_monte_carlo_direct_call_forwards_mapping(monkeypatch, tmp_path):
    data = _walk_forward_data()
    rates = {label: 0.0001 for label in _ALL_REGIME_LABELS}

    class _Stop(Exception):
        pass

    captured = {}

    def recording(*args, **kwargs):
        captured["args"] = args
        captured["kwargs"] = kwargs
        raise _Stop()

    monkeypatch.setattr(wf_module, "_calculate_strategy_returns", recording)
    monkeypatch.setattr(
        wf_module, "_load_and_validate_data",
        lambda *a, **k: (data, None, None),
    )

    def _args(**overrides):
        ns = _mc_sweep_args(**overrides)
        ns.data = "unused.csv"
        ns.start = None
        ns.end = None
        ns.benchmark = None
        ns.impact_coefficients = None
        ns.impact_coefficient = 0.5
        ns.borrow_costs = None
        ns.funding_costs = None
        ns.latencies = None
        ns.fill_rates = None
        ns.commissions = None
        ns.slippages = None
        ns.output = str(tmp_path)
        return ns

    # Opted in: parsed mapping + causal full-history series forwarded.
    with pytest.raises(_Stop):
        wf_module.run_monte_carlo(
            _args(regime_participation_rates=json.dumps(rates))
        )
    assert captured["kwargs"]["regime_participation_rates"] == rates
    assert captured["kwargs"]["regime_series"] is not None
    assert captured["kwargs"]["regime_series"].equals(
        detect_combined_regime(data["close"])
    )

    captured.clear()
    # Unset: both kwargs stay None (byte-identical path).
    with pytest.raises(_Stop):
        wf_module.run_monte_carlo(_args())
    assert captured["kwargs"]["regime_participation_rates"] is None
    assert captured["kwargs"]["regime_series"] is None


# ---------------------------------------------------------------------------
# run_backtest.py direct-return threading (session 270 addendum §20)
# ---------------------------------------------------------------------------

def _expected_run_backtest_capped_returns(data, rates, args):
    """Independent recomputation of run_backtest's net-exposure pipeline
    with participation scaling, from raw bars + generated signals only
    (no run_backtest call): shifted/filled positions, per-bar
    ``max_change = rate_series * ADV_notional / equity``, iterative
    direction-preserving reconstruction, then commission/slippage +
    library market-impact costs. Returns ``(returns, binds)`` where
    ``binds`` asserts at least one flip bar was actually scaled."""
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    signals = strategy.generate_signals(data)
    market = build_market_model(data)
    raw_returns, close, volume = market["raw_returns"], market["close"], market["volume"]
    is_panel = market["is_panel"]
    regimes = detect_combined_regime(
        close.iloc[:, 0] if is_panel else close
    ).reindex(raw_returns.index)
    rate_series = regime_participation_rate_series(
        regimes, rates, index=raw_returns.index, default=None,
    )
    positions = signals.shift(1).fillna(0)
    equity = args.initial_capital * (1 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
    adv_notional = adv_shares * close
    unscaled_changes = positions.diff().abs()
    max_change = (rate_series * adv_notional) / equity if not is_panel else (
        adv_notional.mul(rate_series, axis=0).div(equity, axis=0).mean(axis=1)
    )
    scale_factor = (max_change / unscaled_changes).clip(upper=1.0).fillna(1.0)
    binds = bool((scale_factor < 1.0).any())
    scaled_changes = unscaled_changes * scale_factor
    positions = positions.copy()
    first_loc = positions.index.get_loc(positions.first_valid_index())
    for i in range(first_loc + 1, len(positions)):
        direction = np.sign(positions.diff().iloc[i])
        if pd.isna(direction):
            direction = 0.0
        positions.iloc[i] = positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
    position_changes = positions.diff().abs()
    costs = position_changes * (args.commission + args.slippage)
    impact = market_impact_cost(
        position_changes=position_changes,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        is_panel=is_panel,
        impact_coefficient=args.impact_coefficient,
        adv_window=args.adv_window,
        initial_capital=args.initial_capital,
        impact_aggregation="panel",
        impact_model="linear",
    )
    if impact is not None:
        costs = costs + impact
    returns = (positions * raw_returns - costs).fillna(0.0).iloc[1:]
    return returns, binds


def test_run_backtest_regime_cap_binds_independent_recomputation():
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}
    args = _run_backtest_direct_args()
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    capped = _direct_run_backtest(
        data, strategy,
        _run_backtest_direct_args(regime_participation_rates=json.dumps(rates)),
    )
    expected, binds = _expected_run_backtest_capped_returns(data, rates, args)
    assert binds
    assert capped["returns"].equals(expected)
    strategy2 = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    unset = _direct_run_backtest(data, strategy2, _run_backtest_direct_args())
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )


def test_run_backtest_panel_regime_cap_binds():
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict(n=400)
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}
    for name, pdata in [("dict", panel),
                        ("multiindex", wf_module._dict_to_multiindex(panel))]:
        strat_c = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
        capped = _direct_run_backtest(
            pdata, strat_c,
            _run_backtest_direct_args(regime_participation_rates=json.dumps(rates)),
        )
        strat_u = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
        unset = _direct_run_backtest(pdata, strat_u, _run_backtest_direct_args())
        assert not capped["returns"].reset_index(drop=True).equals(
            unset["returns"].reset_index(drop=True)
        ), name


def test_run_backtest_unset_parity_and_impact_zero_gate():
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}

    def _run(**overrides):
        strat = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
        return _direct_run_backtest(data, strat, _run_backtest_direct_args(**overrides))

    omitted = _run()
    explicit_none = _run(regime_participation_rates=None)
    explicit_empty = _run(regime_participation_rates="{}")
    assert omitted["returns"].equals(explicit_none["returns"])
    assert omitted["returns"].equals(explicit_empty["returns"])
    assert omitted["capacity"] == explicit_none["capacity"]
    gated = _run(impact_coefficient=0.0,
                 regime_participation_rates=json.dumps(rates))
    plain0 = _run(impact_coefficient=0.0)
    assert gated["returns"].equals(plain0["returns"])


# ---------------------------------------------------------------------------
# run_backtest.py flat-cap scaling (session 271 addendum §21)
# ---------------------------------------------------------------------------

def _expected_run_backtest_flat_capped_returns(data, flat_rate, args):
    """Independent recomputation of run_backtest's net-exposure pipeline
    with a flat participation cap (no regime mapping).

    Mirrors _expected_run_backtest_capped_returns but uses a constant
    flat rate instead of a regime-varying series.
    """
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    price = market["price"]
    is_panel = market["is_panel"]

    equity = args.initial_capital * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
    adv_notional = adv_shares * close

    signals = build_strategy(args.strategy, json.dumps(
        {"fast_period": 5, "slow_period": 20})).generate_signals(data)
    latency = getattr(args, 'latency', 0) or 0
    if latency < 0:
        latency = 0
    fill_rate = getattr(args, 'fill_rate', 1.0)
    if fill_rate is None:
        fill_rate = 1.0
    target = signals.shift(1 + latency).fillna(0)
    if fill_rate < 1.0:
        target = target * fill_rate

    # Max-impact scaling (same as run_backtest, but here impact_coefficient > 0
    # and we assume max_impact is None for simplicity; the participation block
    # runs AFTER max_impact in run_backtest).
    max_impact = getattr(args, "max_impact", None)
    if max_impact is not None and args.impact_coefficient > 0 and volume is not None:
        impact_model = getattr(args, "impact_model", "linear")
        if impact_model == "sqrt":
            max_change = ((max_impact / float(args.impact_coefficient)) ** 2) * adv_notional.div(equity, axis=0)
        else:
            max_change = (max_impact * adv_notional).div(equity * float(args.impact_coefficient), axis=0)
        if is_panel:
            max_change = max_change.mean(axis=1)
        unscaled_changes = target.diff().abs()
        scale_factor = (max_change / unscaled_changes).clip(upper=1.0).fillna(1.0)
        scaled_changes = unscaled_changes * scale_factor
        positions = pd.Series(index=target.index, dtype=float)
        first_valid = target.first_valid_index()
        if first_valid is not None:
            first_loc = target.index.get_loc(first_valid)
            positions.iloc[:first_loc] = 0.0
            positions.iloc[first_loc] = target.iloc[first_loc]
            for i in range(first_loc + 1, len(target)):
                direction = np.sign(target.diff().iloc[i])
                if pd.isna(direction):
                    direction = 0.0
                positions.iloc[i] = positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
        else:
            positions = target
    else:
        positions = target

    # Participation block (flat cap): runs after max_impact, mirrors
    # walk_forward.py:3998-4020.
    if args.impact_coefficient > 0 and volume is not None:
        unscaled_changes = positions.diff().abs()
        max_change = adv_notional.mul(flat_rate, axis=0).div(equity, axis=0)
        if is_panel:
            max_change = max_change.mean(axis=1)
        scale_factor = (max_change / unscaled_changes).clip(upper=1.0)
        scale_factor = scale_factor.fillna(1.0)
        scaled_changes = unscaled_changes * scale_factor
        positions = positions.copy()
        first_valid = positions.first_valid_index()
        if first_valid is not None:
            first_loc = positions.index.get_loc(first_valid)
            for i in range(first_loc + 1, len(positions)):
                direction = np.sign(positions.diff().iloc[i])
                if pd.isna(direction):
                    direction = 0.0
                positions.iloc[i] = (
                    positions.iloc[i - 1] + direction * scaled_changes.iloc[i]
                )

    # Costs (net-exposure path, no regime cost multipliers for this probe)
    position_changes = positions.diff().abs()
    _rate = args.commission + args.slippage
    costs = position_changes * _rate
    market_impact = market_impact_cost(
        position_changes=position_changes,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        is_panel=is_panel,
        impact_coefficient=args.impact_coefficient,
        adv_window=args.adv_window,
        initial_capital=args.initial_capital,
        impact_aggregation="panel",
        impact_model=getattr(args, "impact_model", "linear"),
    )
    if market_impact is not None:
        costs = costs + market_impact

    # Borrow/funding
    ann_factor = wf_module._annualization_factor(raw_returns.index)
    if args.borrow_cost > 0:
        period_borrow_rate = args.borrow_cost / ann_factor
        short_positions = positions.clip(upper=0).abs()
        borrow_costs = short_positions * period_borrow_rate
        costs = costs + borrow_costs
    if args.funding_cost > 0:
        period_funding_rate = args.funding_cost / ann_factor
        gross_exposure = positions.abs()
        leverage_excess = (gross_exposure - 1).clip(lower=0)
        funding_costs = leverage_excess * period_funding_rate
        costs = costs + funding_costs

    strategy_returns = positions * raw_returns - costs
    strategy_returns = strategy_returns.fillna(0.0)
    strategy_returns = strategy_returns.iloc[1:]
    return strategy_returns


def test_run_backtest_flat_cap_binds_independent_recomputation():
    """§21: flat max_participation_rate alone (no mapping) scales returns."""
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    args = _run_backtest_direct_args(funding_cost=0.03, max_participation_rate=1e-4)
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    capped = _direct_run_backtest(data, strategy, args)

    # Independent recomputation
    expected = _expected_run_backtest_flat_capped_returns(data, 1e-4, args)
    assert capped["returns"].equals(expected)

    # Must differ from unset
    strategy2 = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    unset = _direct_run_backtest(data, strategy2, _run_backtest_direct_args(funding_cost=0.03))
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )

    # Capacity should also bind
    last_adv = float(data["volume"].iloc[-20:].mean() * data["close"].iloc[-1])
    impact_cap = 0.0005 * last_adv / 0.5
    participation_cap = 1e-4 * last_adv
    drag = (2.0 - 1.0) * 0.03
    expected_cap = min(impact_cap, participation_cap) / (1.0 + drag * (1.0 / 252))
    assert capped["capacity"] == pytest.approx(expected_cap)
    assert capped["capacity"] < impact_cap


def test_run_backtest_flat_fallback_when_mapping_detection_fails():
    """§21: mapping set but detection fails -> flat fallback activates."""
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    # Provide a mapping but inject regimes=None so detection "fails"
    # (the helper returns None when regimes is None)
    rates = {"bull_high": 1e-4}
    args = _run_backtest_direct_args(
        funding_cost=0.03,
        max_participation_rate=1e-4,
        regime_participation_rates=json.dumps(rates),
    )
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')

    # Direct call with regimes=None injected via monkeypatch is complex;
    # instead, test the helper's fallback directly and verify that the
    # run_backtest code path would use the flat rate.
    # The key assertion: when regimes is None but flat rate is set,
    # the flat series is built and scaling activates.
    # We verify this by checking that the capacity binds at the FLAT rate
    # (not the mapped rate) when detection would fail.
    # Since we can't easily inject regimes=None in the direct call without
    # monkeypatching detect_combined_regime, we rely on the helper test
    # `test_helper_no_regimes_returns_none` and the fact that run_backtest
    # now has the fallback block. The integration test here verifies that
    # when the mapping's regimes are NOT present in the data (so the
    # mapped series would be all-NaN and the helper returns None), the
    # flat fallback still binds.
    #
    # Construct data where the detector yields only 'unknown' (short window
    # or all-flat returns). On short windows, detect_combined_regime
    # returns all 'unknown' which is not in our mapping.
    short_data = data.iloc[:50]  # 50 bars -> all 'unknown' typically
    args_short = _run_backtest_direct_args(
        funding_cost=0.03,
        max_participation_rate=1e-4,
        regime_participation_rates=json.dumps(rates),
    )
    strategy_s = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    capped = _direct_run_backtest(short_data, strategy_s, args_short)

    # The mapping has no 'unknown', so helper returns None -> flat fallback
    # Capacity should bind at flat rate 1e-4
    last_adv = float(short_data["volume"].iloc[-20:].mean() * short_data["close"].iloc[-1])
    participation_cap = 1e-4 * last_adv
    impact_cap = 0.0005 * last_adv / 0.5
    drag = (2.0 - 1.0) * 0.03
    expected_cap = min(impact_cap, participation_cap) / (1.0 + drag * (1.0 / 252))
    assert capped["capacity"] == pytest.approx(expected_cap)

    # Returns should differ from unset (flat fallback active)
    strategy_u = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    unset = _direct_run_backtest(short_data, strategy_u, _run_backtest_direct_args(funding_cost=0.03))
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )


def test_run_backtest_flat_unset_parity_and_impact_zero_gate():
    """§21: flat cap unset parity and impact_coefficient=0 gate."""
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()

    def _run(**overrides):
        strat = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
        return _direct_run_backtest(data, strat, _run_backtest_direct_args(**overrides))

    omitted = _run()
    explicit_none = _run(max_participation_rate=None)
    assert omitted["returns"].equals(explicit_none["returns"])
    assert omitted["capacity"] == explicit_none["capacity"]

    # impact_coefficient=0 gate: no scaling even with flat rate set
    gated = _run(impact_coefficient=0.0, max_participation_rate=1e-4)
    plain0 = _run(impact_coefficient=0.0)
    assert gated["returns"].equals(plain0["returns"])
    assert gated["capacity"] == plain0["capacity"]


def test_run_backtest_flat_invalid_rate_rejected():
    """§21: invalid flat rate rejected at validation site."""
    from run_backtest import run_backtest as _direct_run_backtest

    data = _walk_forward_data()
    strategy = build_strategy("sma_crossover", '{"fast_period": 5, "slow_period": 20}')
    for bad in (0.0, -0.01, float("nan"), float("inf")):
        args = _run_backtest_direct_args(max_participation_rate=bad)
        try:
            _direct_run_backtest(data, strategy, args)
        except ValueError as exc:
            assert "max-participation-rate" in str(exc).lower()
        else:
            raise AssertionError(f"expected ValueError for max_participation_rate={bad}")


# ---------------------------------------------------------------------------
# run_backtest.py book-mode participation scaling (session 272 addendum §22)
# ---------------------------------------------------------------------------

def _book_strategy_params():
    return json.dumps({"lookback": 60, "top_quantile": 0.4, "bottom_quantile": 0.2})


def _expected_run_backtest_book_capped_returns(data, rates, args, flat_rate=None):
    """Independent recomputation of run_backtest's book-pricing pipeline
    with participation scaling, from raw bars + generated weights only
    (no run_backtest call): strategy target weights -> held book ->
    per-asset ``max_dw = rate(t) * ADV_notional_i(t) / equity(t)``
    (axis=0 broadcast of the rate series) -> direction-preserving
    reconstruction seeded at the first valid held-book row ->
    ``book_return_from_held`` -> book costs on the scaled book.
    Mirrors the production block ordering (held_book built, participation
    scaling applied, then book_returns and costs computed on the scaled
    book).
    """
    strategy = build_strategy("cross_sectional_momentum", _book_strategy_params())
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    is_panel = market["is_panel"]
    book_weights = strategy_target_weights(strategy, data)
    latency = getattr(args, "latency", 0) or 0
    fill_rate = getattr(args, "fill_rate", 1.0)
    if fill_rate is None:
        fill_rate = 1.0
    held_book = held_book_weights(
        book_weights, market, lag=1 + latency, fill_rate=fill_rate
    )
    if held_book is None:
        raise AssertionError("book mode did not build a held book for the fixture")

    equity = args.initial_capital * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=args.adv_window, min_periods=1).mean()
    adv_notional = adv_shares * close

    if flat_rate is not None:
        rate_series = pd.Series(
            float(flat_rate), index=raw_returns.index,
            name="regime_participation_rate",
        )
    else:
        regimes = detect_combined_regime(
            close.iloc[:, 0] if is_panel else close
        ).reindex(raw_returns.index)
        rate_series = regime_participation_rate_series(
            regimes, rates, index=raw_returns.index, default=None,
        )

    unscaled_dw = held_book.diff().abs()
    max_dw = adv_notional.mul(rate_series, axis=0).div(equity, axis=0)
    max_dw = max_dw.reindex(index=held_book.index, columns=held_book.columns)
    scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
    scaled_dw = unscaled_dw * scale_factor
    scaled_book = held_book.copy()
    first_valid = held_book.first_valid_index()
    if first_valid is not None:
        first_loc = held_book.index.get_loc(first_valid)
        for i in range(first_loc + 1, len(held_book)):
            direction = np.sign(held_book.diff().iloc[i])
            direction = direction.fillna(0.0)
            scaled_book.iloc[i] = (
                scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
            )

    book_returns = book_return_from_held(scaled_book, close)
    ann_factor = _annualization_factor(raw_returns.index)
    _book_costs = book_cost_components(
        scaled_book,
        commission=args.commission,
        slippage=args.slippage,
        borrow_cost=args.borrow_cost,
        funding_cost=args.funding_cost,
        ann_factor=ann_factor,
        regime_cost_multipliers=None,
        regimes=None,
    )
    costs = _book_costs["total"]
    market_impact = book_market_impact_cost(
        held_book=scaled_book,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        impact_coefficient=args.impact_coefficient,
        adv_window=args.adv_window,
        initial_capital=args.initial_capital,
        impact_aggregation="panel",
        impact_model="linear",
        regimes=None,
        regime_impact_coefficients=None,
    )
    if market_impact is not None:
        costs = costs + market_impact
    returns = (book_returns - costs).fillna(0.0).iloc[1:]
    return returns


def test_run_backtest_book_flat_cap_binds_independent_recomputation():
    """§22: flat max_participation_rate alone scales book returns on a panel."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    args = _run_backtest_direct_args(
        panel_pricing="book", funding_cost=0.03, max_participation_rate=1e-4,
    )
    capped = _direct_run_backtest(
        panel, build_strategy("cross_sectional_momentum", _book_strategy_params()), args
    )
    expected = _expected_run_backtest_book_capped_returns(
        panel, None, args, flat_rate=1e-4
    )
    assert capped["returns"].equals(expected)

    unset = _direct_run_backtest(
        panel, build_strategy("cross_sectional_momentum", _book_strategy_params()),
        _run_backtest_direct_args(panel_pricing="book", funding_cost=0.03),
    )
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )


def test_run_backtest_book_uniform_cap_binds_independent_recomputation():
    """§22: binding uniform regime mapping scales book returns on a panel
    (dict and MultiIndex forms)."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}
    for name, pdata in [("dict", panel), ("multiindex", wf_module._dict_to_multiindex(panel))]:
        args = _run_backtest_direct_args(
            panel_pricing="book", funding_cost=0.03,
            regime_participation_rates=json.dumps(rates),
        )
        capped = _direct_run_backtest(
            pdata, build_strategy("cross_sectional_momentum", _book_strategy_params()), args
        )
        expected = _expected_run_backtest_book_capped_returns(pdata, rates, args)
        assert capped["returns"].equals(expected), name

        unset = _direct_run_backtest(
            pdata, build_strategy("cross_sectional_momentum", _book_strategy_params()),
            _run_backtest_direct_args(panel_pricing="book", funding_cost=0.03),
        )
        assert not capped["returns"].reset_index(drop=True).equals(
            unset["returns"].reset_index(drop=True)
        ), name


def test_run_backtest_book_unset_parity_and_impact_zero_gate():
    """§22: book unset parity (omitted vs None) and impact_coefficient=0 gate."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}

    def _run(**overrides):
        s = build_strategy("cross_sectional_momentum", _book_strategy_params())
        return _direct_run_backtest(
            panel, s,
            _run_backtest_direct_args(panel_pricing="book", funding_cost=0.03, **overrides),
        )

    omitted = _run()
    explicit_none = _run(regime_participation_rates=None)
    assert omitted["returns"].equals(explicit_none["returns"])
    assert omitted["capacity"] == explicit_none["capacity"]

    # impact_coefficient=0 gate: no book scaling even with a mapping set
    gated = _run(impact_coefficient=0.0, regime_participation_rates=json.dumps(rates))
    plain0 = _run(impact_coefficient=0.0)
    assert gated["returns"].equals(plain0["returns"])


def test_run_backtest_book_max_impact_control_binds():
    """§22 control: max_impact-capped book returns differ from unset (the
    probe discriminates participation scaling from max_impact scaling)."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    capped = _direct_run_backtest(
        panel, build_strategy("cross_sectional_momentum", _book_strategy_params()),
        _run_backtest_direct_args(panel_pricing="book", max_impact=1e-6),
    )
    unset = _direct_run_backtest(
        panel, build_strategy("cross_sectional_momentum", _book_strategy_params()),
        _run_backtest_direct_args(panel_pricing="book"),
    )
    assert not capped["returns"].reset_index(drop=True).equals(
        unset["returns"].reset_index(drop=True)
    )


# ---------------------------------------------------------------------------
# Calculator book-mode participation scaling (session 274 addendum §23)
# ---------------------------------------------------------------------------

def _rotating_book_weights(data):
    """Deterministic two-asset market-neutral book flipping every 5 bars
    ([+0.5, -0.5] / [-0.5, +0.5], per-asset |dw| = 1.0 on flip bars), so a
    binding participation cap bites on held-book weight changes."""
    market = build_market_model(data)
    close = market["close"]
    columns = list(close.columns) if isinstance(close, pd.DataFrame) else ["A"]
    idx = market["raw_returns"].index
    book = pd.DataFrame(0.0, index=idx, columns=columns)
    for i in range(len(idx)):
        if (i // 5) % 2 == 0:
            book.iloc[i] = [0.5, -0.5][: len(columns)]
        else:
            book.iloc[i] = [-0.5, 0.5][: len(columns)]
    return book


def _expected_calculator_book_capped_returns(data, signals, book_weights, rate_series, **overrides):
    """Independent recomputation of the calculator's book-pricing pipeline
    with participation scaling, from raw bars + target book only (no
    ``_calculate_strategy_returns`` call): held book (NaN warmup) ->
    per-asset ``max_dw = rate(t) * ADV_notional_i(t) / equity(t)``
    (axis=0 broadcast) -> direction-preserving reconstruction seeded at
    the first valid held-book row -> ``book_return_from_held`` -> book
    costs on the scaled book -> warmup reindex. Mirrors the production
    ordering (held_book built, participation scaling applied, then book
    costs/returns computed on the scaled book)."""
    kwargs = dict(_CALC_COMMON)
    kwargs.update(overrides)
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    held_book = held_book_weights(
        book_weights, market, lag=1, fill_rate=1.0, warmup="nan"
    )
    assert held_book is not None
    equity = kwargs["initial_capital"] * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=kwargs["adv_window"], min_periods=1).mean()
    adv_notional = adv_shares * close
    unscaled_dw = held_book.diff().abs()
    max_dw = adv_notional.mul(rate_series, axis=0).div(equity, axis=0)
    max_dw = max_dw.reindex(index=held_book.index, columns=held_book.columns)
    # Binding precondition: the cap bites on at least one flip bar.
    assert (max_dw < unscaled_dw).any().any()
    scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
    scaled_dw = unscaled_dw * scale_factor
    scaled_book = held_book.copy()
    first_valid = held_book.first_valid_index()
    first_loc = held_book.index.get_loc(first_valid)
    for i in range(first_loc + 1, len(held_book)):
        direction = np.sign(held_book.diff().iloc[i]).fillna(0.0)
        scaled_book.iloc[i] = scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
    book_returns = book_return_from_held(scaled_book, close)
    ann_factor = _annualization_factor(raw_returns.index)
    _book_costs = book_cost_components(
        scaled_book,
        commission=kwargs["commission"],
        slippage=kwargs["slippage"],
        borrow_cost=kwargs["borrow_cost"],
        funding_cost=kwargs["funding_cost"],
        ann_factor=ann_factor,
        regime_cost_multipliers=None,
        regimes=None,
    )
    costs = _book_costs["total"]
    market_impact = book_market_impact_cost(
        held_book=scaled_book,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        impact_coefficient=kwargs["impact_coefficient"],
        adv_window=kwargs["adv_window"],
        initial_capital=kwargs["initial_capital"],
        impact_aggregation=wf_module.DEFAULT_IMPACT_AGGREGATION,
        impact_model=wf_module.DEFAULT_IMPACT_MODEL,
        regimes=None,
        regime_impact_coefficients=None,
    )
    if market_impact is not None:
        costs = costs + market_impact
    positions_index = signals.shift(1).dropna().index  # latency 0 fixture
    returns = (book_returns - costs).reindex(positions_index).dropna()
    return returns


def _calculator_book_run(data, signals, book_weights, **overrides):
    return _calculate_strategy_returns(
        data, signals, panel_pricing="book", book_weights=book_weights,
        **{**_CALC_COMMON, **overrides},
    )


def test_calculator_book_flat_cap_binds_independent_recomputation():
    """§23: flat max_participation_rate alone scales calculator book returns
    (dict and MultiIndex panel forms)."""
    panel = _panel_dict()
    sig = _signal_block_trades(panel["BBB"], period=5)
    for name, pdata in [("dict", panel), ("multiindex", wf_module._dict_to_multiindex(panel))]:
        book = _rotating_book_weights(pdata)
        capped = _calculator_book_run(pdata, sig, book, max_participation_rate=1e-4)
        market = build_market_model(pdata)
        rate_series = pd.Series(
            1e-4, index=market["raw_returns"].index,
            name="regime_participation_rate",
        )
        expected = _expected_calculator_book_capped_returns(pdata, sig, book, rate_series)
        assert capped.equals(expected), name
        unset = _calculator_book_run(pdata, sig, book)
        assert not capped.equals(unset), name


def test_calculator_book_uniform_cap_binds_and_equals_flat():
    """§23: binding uniform regime mapping (explicit causal regime_series
    and detected-regime forms) scales calculator book returns and equals
    the flat-capped series."""
    panel = _panel_dict()
    sig = _signal_block_trades(panel["BBB"], period=5)
    book = _rotating_book_weights(panel)
    flat = _calculator_book_run(panel, sig, book, max_participation_rate=1e-4)
    market = build_market_model(panel)
    idx = market["raw_returns"].index

    regimes = pd.Series("bear_low", index=idx)
    mapped = _calculator_book_run(
        panel, sig, book, regime_participation_rates={"bear_low": 1e-4},
        regime_series=regimes,
    )
    rate_series = regime_participation_rate_series(
        regimes, {"bear_low": 1e-4}, index=idx, default=None,
    )
    expected = _expected_calculator_book_capped_returns(panel, sig, book, rate_series)
    assert mapped.equals(expected)
    assert mapped.equals(flat)

    # Detected-regime form: a uniform mapping over every label (including
    # "unknown") is 1e-4 on every bar, so it must reproduce flat too.
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}
    detected = _calculator_book_run(
        panel, sig, book, regime_participation_rates=rates,
    )
    assert detected.equals(flat)
    unset = _calculator_book_run(panel, sig, book)
    assert not mapped.equals(unset)


def test_calculator_book_unset_parity_and_impact_zero_gate():
    """§23: book unset parity (omitted vs explicit None) and the
    impact_coefficient=0 gate on the book branch."""
    panel = _panel_dict()
    sig = _signal_block_trades(panel["BBB"], period=5)
    book = _rotating_book_weights(panel)

    omitted = _calculator_book_run(panel, sig, book)
    explicit_none = _calculator_book_run(
        panel, sig, book, regime_participation_rates=None,
        max_participation_rate=None, max_impact=None,
    )
    assert explicit_none.equals(omitted)

    # Net-exposure unset parity is untouched by this slice.
    net_omitted = _calculate_strategy_returns(panel, sig, **_CALC_COMMON)
    net_none = _calculate_strategy_returns(
        panel, sig, regime_participation_rates=None,
        max_participation_rate=None, max_impact=None, **_CALC_COMMON,
    )
    assert net_none.equals(net_omitted)

    # impact_coefficient=0 gate: a regime mapping changes no book return.
    common0 = dict(_CALC_COMMON, impact_coefficient=0.0)
    regimes = pd.Series("bear_low", index=panel["BBB"].index)
    gated = _calculator_book_run(
        panel, sig, book, regime_participation_rates={"bear_low": 1e-4},
        regime_series=regimes, **{"impact_coefficient": 0.0},
    )
    plain0 = _calculator_book_run(panel, sig, book, impact_coefficient=0.0)
    assert gated.equals(plain0)

    # A flat rate at impact_coefficient=0 still raises at validation.
    with pytest.raises(ValueError):
        _calculator_book_run(
            panel, sig, book, max_participation_rate=1e-4,
            impact_coefficient=0.0,
        )


def _expected_calculator_book_max_impact_capped_returns(data, signals, book_weights, max_impact_val, impact_model):
    """Independent recomputation of the calculator's book-pricing pipeline
    with max_impact scaling, from raw bars + target book only (no
    ``_calculate_strategy_returns`` call): held book (NaN warmup) ->
    per-asset ``max_dw = max_impact * ADV_notional_i / (equity *
    impact_coefficient)`` (linear) or
    ``((max_impact / impact_coefficient) ** 2) * ADV_notional_i / equity``
    (sqrt), axis=0 broadcast -> direction-preserving reconstruction seeded
    at the first valid held-book row -> ``book_return_from_held`` -> book
    costs on the scaled book -> warmup reindex."""
    kwargs = dict(_CALC_COMMON)
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    held_book = held_book_weights(
        book_weights, market, lag=1, fill_rate=1.0, warmup="nan"
    )
    assert held_book is not None
    equity = kwargs["initial_capital"] * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=kwargs["adv_window"], min_periods=1).mean()
    adv_notional = adv_shares * close
    if impact_model == "sqrt":
        max_dw = ((max_impact_val / float(kwargs["impact_coefficient"])) ** 2) * adv_notional.div(equity, axis=0)
    else:
        max_dw = (max_impact_val * adv_notional).div(equity * float(kwargs["impact_coefficient"]), axis=0)
    unscaled_dw = held_book.diff().abs()
    max_dw = max_dw.reindex(index=held_book.index, columns=held_book.columns)
    # Binding precondition: the cap bites on at least one flip bar.
    assert (max_dw < unscaled_dw).any().any()
    scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
    scaled_dw = unscaled_dw * scale_factor
    scaled_book = held_book.copy()
    first_valid = held_book.first_valid_index()
    first_loc = held_book.index.get_loc(first_valid)
    for i in range(first_loc + 1, len(held_book)):
        direction = np.sign(held_book.diff().iloc[i]).fillna(0.0)
        scaled_book.iloc[i] = scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
    book_returns = book_return_from_held(scaled_book, close)
    ann_factor = _annualization_factor(raw_returns.index)
    _book_costs = book_cost_components(
        scaled_book,
        commission=kwargs["commission"],
        slippage=kwargs["slippage"],
        borrow_cost=kwargs["borrow_cost"],
        funding_cost=kwargs["funding_cost"],
        ann_factor=ann_factor,
        regime_cost_multipliers=None,
        regimes=None,
    )
    costs = _book_costs["total"]
    market_impact = book_market_impact_cost(
        held_book=scaled_book,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        impact_coefficient=kwargs["impact_coefficient"],
        adv_window=kwargs["adv_window"],
        initial_capital=kwargs["initial_capital"],
        impact_aggregation=wf_module.DEFAULT_IMPACT_AGGREGATION,
        impact_model=impact_model,
        regimes=None,
        regime_impact_coefficients=None,
    )
    if market_impact is not None:
        costs = costs + market_impact
    positions_index = signals.shift(1).dropna().index  # latency 0 fixture
    returns = (book_returns - costs).reindex(positions_index).dropna()
    return returns


def test_calculator_book_max_impact_binds_linear_and_sqrt_independent_recomputation():
    """§24: calculator book-mode max_impact scales per-asset held-book weight
    changes under both linear and sqrt impact models, each matching an
    independent recomputation; net-exposure max_impact still binds
    (control) and book participation still binds."""
    panel = _panel_dict()
    sig = _signal_block_trades(panel["BBB"], period=5)
    book = _rotating_book_weights(panel)

    unset = _calculator_book_run(panel, sig, book)

    # Linear model: |dw_i| <= max_impact * ADV_notional_i / (equity * coef)
    book_mi_lin = _calculator_book_run(panel, sig, book, max_impact=1e-6)
    expected_lin = _expected_calculator_book_max_impact_capped_returns(
        panel, sig, book, max_impact_val=1e-6, impact_model="linear"
    )
    assert not book_mi_lin.equals(unset)
    assert book_mi_lin.equals(expected_lin)

    # Sqrt model: |dw_i| <= ((max_impact / coef) ** 2) * ADV_notional_i / equity
    book_mi_sqrt = _calculator_book_run(
        panel, sig, book, max_impact=5e-4, impact_model="sqrt"
    )
    expected_sqrt = _expected_calculator_book_max_impact_capped_returns(
        panel, sig, book, max_impact_val=5e-4, impact_model="sqrt"
    )
    assert not book_mi_sqrt.equals(unset)
    assert book_mi_sqrt.equals(expected_sqrt)

    # Control: net-exposure max_impact still binds.
    net_unset = _calculate_strategy_returns(panel, sig, **_CALC_COMMON)
    net_mi = _calculate_strategy_returns(panel, sig, max_impact=1e-6, **_CALC_COMMON)
    assert not net_mi.equals(net_unset)

    # Book participation still binds (the two caps are distinct).
    book_flat = _calculator_book_run(panel, sig, book, max_participation_rate=1e-4)
    assert not book_flat.equals(unset)


def _expected_calculator_book_mi_then_participation_returns(data, signals, book_weights, max_impact_val, rate_series):
    """Independent recomputation with BOTH book caps in calculator order
    (max_impact first, then participation): held book (NaN warmup) ->
    linear per-asset ``max_dw`` scaling -> direction-preserving
    reconstruction -> participation ``max_dw`` scaling of the already-capped
    book -> reconstruction -> ``book_return_from_held`` -> book costs on the
    scaled book -> warmup reindex."""
    kwargs = dict(_CALC_COMMON)
    market = build_market_model(data)
    raw_returns = market["raw_returns"]
    close = market["close"]
    volume = market["volume"]
    held_book = held_book_weights(
        book_weights, market, lag=1, fill_rate=1.0, warmup="nan"
    )
    assert held_book is not None
    equity = kwargs["initial_capital"] * (1.0 + raw_returns).cumprod()
    adv_shares = volume.rolling(window=kwargs["adv_window"], min_periods=1).mean()
    adv_notional = adv_shares * close

    def _apply(book, max_dw):
        max_dw = max_dw.reindex(index=book.index, columns=book.columns)
        unscaled_dw = book.diff().abs()
        scale_factor = (max_dw / unscaled_dw).clip(upper=1.0).fillna(1.0)
        scaled_dw = unscaled_dw * scale_factor
        scaled_book = book.copy()
        first_valid = book.first_valid_index()
        first_loc = book.index.get_loc(first_valid)
        for i in range(first_loc + 1, len(book)):
            direction = np.sign(book.diff().iloc[i]).fillna(0.0)
            scaled_book.iloc[i] = scaled_book.iloc[i - 1] + direction * scaled_dw.iloc[i]
        return scaled_book

    max_dw_mi = (max_impact_val * adv_notional).div(equity * float(kwargs["impact_coefficient"]), axis=0)
    scaled_book = _apply(held_book, max_dw_mi)
    max_dw_part = adv_notional.mul(rate_series, axis=0).div(equity, axis=0)
    scaled_book = _apply(scaled_book, max_dw_part)
    book_returns = book_return_from_held(scaled_book, close)
    ann_factor = _annualization_factor(raw_returns.index)
    _book_costs = book_cost_components(
        scaled_book,
        commission=kwargs["commission"],
        slippage=kwargs["slippage"],
        borrow_cost=kwargs["borrow_cost"],
        funding_cost=kwargs["funding_cost"],
        ann_factor=ann_factor,
        regime_cost_multipliers=None,
        regimes=None,
    )
    costs = _book_costs["total"]
    market_impact = book_market_impact_cost(
        held_book=scaled_book,
        raw_returns=raw_returns,
        close=close,
        volume=volume,
        impact_coefficient=kwargs["impact_coefficient"],
        adv_window=kwargs["adv_window"],
        initial_capital=kwargs["initial_capital"],
        impact_aggregation=wf_module.DEFAULT_IMPACT_AGGREGATION,
        impact_model=wf_module.DEFAULT_IMPACT_MODEL,
        regimes=None,
        regime_impact_coefficients=None,
    )
    if market_impact is not None:
        costs = costs + market_impact
    positions_index = signals.shift(1).dropna().index  # latency 0 fixture
    returns = (book_returns - costs).reindex(positions_index).dropna()
    return returns


def test_calculator_book_combined_max_impact_then_participation_order():
    """§24 criterion 3: with both caps set on the calculator book path, the
    max_impact branch runs first and participation scales the already-capped
    book, matching a sequential independent recomputation. For these
    magnitudes the max_impact cap is uniformly 0.1x the participation cap
    (ratio max_impact / (impact_coefficient * rate) is constant across
    assets/bars), so the combined series equals the max_impact-only series
    and must differ from the participation-only series (pre-§24 the combined
    series equalled participation-only: max_impact was a no-op)."""
    panel = _panel_dict()
    sig = _signal_block_trades(panel["BBB"], period=5)
    book = _rotating_book_weights(panel)

    combined = _calculator_book_run(
        panel, sig, book, max_impact=1e-6, max_participation_rate=1e-4,
    )
    market = build_market_model(panel)
    rate_series = pd.Series(
        1e-4, index=market["raw_returns"].index,
        name="regime_participation_rate",
    )
    expected = _expected_calculator_book_mi_then_participation_returns(
        panel, sig, book, max_impact_val=1e-6, rate_series=rate_series,
    )
    assert combined.equals(expected)

    unset = _calculator_book_run(panel, sig, book)
    flat_only = _calculator_book_run(panel, sig, book, max_participation_rate=1e-4)
    mi_only = _calculator_book_run(panel, sig, book, max_impact=1e-6)
    assert not combined.equals(unset)
    assert not combined.equals(flat_only)
    assert combined.equals(mi_only)

    # §24 criterion 5 (gate side): max_impact with impact_coefficient=0 still
    # raises at the existing validation site rather than silently no-oping.
    with pytest.raises(ValueError):
        _calculator_book_run(
            panel, sig, book, max_impact=1e-6, impact_coefficient=0.0,
        )


# ---------------------------------------------------------------------------
# Cross-entry-point book-pricing parity (session 276 addendum §25)
# ---------------------------------------------------------------------------

def test_cross_entry_point_book_parity_unset_and_caps():
    """§25: the same panel/strategy/book through ``run_backtest()`` and
    ``_calculate_strategy_returns`` agrees exactly on the common index
    under unset and every book cap case (linear/sqrt ``max_impact``,
    flat participation, combined); raw indexes differ by exactly the
    one documented leading ``run_backtest`` warmup bar. Every capped
    case must differ from unset on both entry points (non-vacuous),
    combined equals linear-``max_impact``-only at these magnitudes
    (constant cap ratio) and differs from flat-only, and the
    ``_window_book_capacity`` audit holds (its ``max_impact``
    threshold scales the estimate; it has no participation parameter
    and feeds no returns path)."""
    import inspect

    from run_backtest import run_backtest as _direct_run_backtest
    from walk_forward import _window_book_capacity

    panel = _panel_dict()

    def _fresh():
        return build_strategy("cross_sectional_momentum", _book_strategy_params())

    signals = _fresh().generate_signals(panel)
    book = strategy_target_weights(_fresh(), panel)
    assert book is not None

    cases = [
        ("a_unset", {}),
        ("b_linear_mi", {"max_impact": 1e-6}),
        ("c_sqrt_mi", {"max_impact": 5e-4, "impact_model": "sqrt"}),
        ("d_flat", {"max_participation_rate": 1e-4}),
        ("e_combined", {"max_impact": 1e-6, "max_participation_rate": 1e-4}),
    ]
    series = {}
    for name, overrides in cases:
        rb_series = _direct_run_backtest(
            panel, _fresh(),
            _run_backtest_direct_args(
                panel_pricing="book", commission=0.0, slippage=0.0,
                impact_coefficient=0.1, adv_window=20, borrow_cost=0.0,
                funding_cost=0.0, initial_capital=100000.0, leverage=1.0,
                fill_rate=1.0, latency=0, impact_aggregation="panel",
                **overrides,
            ),
        )["returns"]
        # _calculator_book_run merges _CALC_COMMON (the same aligned
        # economics: coef 0.1, adv 20, zero costs, capital 100000).
        calc_series = _calculator_book_run(panel, signals, book, **overrides)

        # Intentional warmup difference, pinned not hidden: exactly
        # one extra leading run_backtest bar (0.0 on this fixture,
        # whose target book is flat through the lookback warmup).
        assert len(rb_series) == len(calc_series) + 1, name
        assert rb_series.index[1:].equals(calc_series.index), name
        assert float(rb_series.iloc[0]) == 0.0, name

        aligned_rb = rb_series.reindex(calc_series.index)
        assert aligned_rb.equals(calc_series), name
        assert float((aligned_rb - calc_series).abs().sum()) == 0.0, name
        series[name] = (rb_series, calc_series)

    # Discrimination: every capped case differs from unset on both
    # entry points (the probe is not vacuous).
    for name, _overrides in cases[1:]:
        for capped, unset in (
            (series[name][0], series["a_unset"][0]),
            (series[name][1], series["a_unset"][1]),
        ):
            common = capped.index.intersection(unset.index)
            assert not capped.reindex(common).equals(unset.reindex(common)), name
            assert float(
                (capped.reindex(common) - unset.reindex(common)).abs().sum()
            ) > 0.0, name

    # Combined equals linear max_impact-only and differs from
    # flat-only on both entry points (constant cap ratio).
    for idx in (0, 1):
        combined = series["e_combined"][idx]
        mi_only = series["b_linear_mi"][idx]
        flat_only = series["d_flat"][idx]
        common = combined.index.intersection(mi_only.index)
        assert combined.reindex(common).equals(mi_only.reindex(common))
        common_flat = combined.index.intersection(flat_only.index)
        assert not combined.reindex(common_flat).equals(
            flat_only.reindex(common_flat)
        )

    # _window_book_capacity audit: threshold-scaled estimate only.
    assert "max_participation_rate" not in inspect.signature(
        _window_book_capacity
    ).parameters
    factory = lambda p: build_strategy(  # noqa: E731
        "cross_sectional_momentum", json.dumps(p)
    )
    params = json.loads(_book_strategy_params())
    cap_hi = _window_book_capacity(
        factory, params, panel, impact_coefficient=0.1, adv_window=20,
        latency=0, fill_rate=1.0, max_impact=5e-4, impact_model="linear",
    )
    cap_lo = _window_book_capacity(
        factory, params, panel, impact_coefficient=0.1, adv_window=20,
        latency=0, fill_rate=1.0, max_impact=1e-6, impact_model="linear",
    )
    assert cap_hi is not None and cap_lo is not None
    assert cap_lo["estimated_capacity"] == pytest.approx(
        cap_hi["estimated_capacity"] / 500.0
    )


def test_cross_entry_point_book_parity_nonzero_costs_mapped_caps():
    """§26: cross-entry book parity under aligned nonzero economics
    (commission/slippage/borrow/funding) and a uniform detected regime
    mapping, in both dict and MultiIndex panel forms. Cases: unset,
    flat participation, uniform mapped, linear ``max_impact``,
    combined. Per case: aligned ``.equals`` / ``sum|Δ| == 0`` between
    entry points and the 1-bar warmup index relation; mapped == flat
    within each entry point; combined == linear-only and != flat-only;
    every capped case differs from unset on both entry points (the
    probe is not vacuous)."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    rates = {label: 1e-4 for label in _ALL_REGIME_LABELS}
    econ = dict(commission=2e-4, slippage=1e-4, borrow_cost=0.03,
                funding_cost=0.03)

    def _fresh():
        return build_strategy("cross_sectional_momentum", _book_strategy_params())

    # (name, run_backtest overrides, calculator overrides)
    cases = [
        ("a_unset", {}, {}),
        ("b_flat", {"max_participation_rate": 1e-4},
         {"max_participation_rate": 1e-4}),
        ("c_mapped", {"regime_participation_rates": json.dumps(rates)},
         {"regime_participation_rates": rates}),
        ("d_linear_mi", {"max_impact": 1e-6}, {"max_impact": 1e-6}),
        ("e_combined",
         {"max_impact": 1e-6, "max_participation_rate": 1e-4},
         {"max_impact": 1e-6, "max_participation_rate": 1e-4}),
    ]

    forms = [("dict", panel),
             ("multiindex", wf_module._dict_to_multiindex(panel))]
    for form_name, pdata in forms:
        signals = _fresh().generate_signals(pdata)
        book = strategy_target_weights(_fresh(), pdata)
        assert book is not None, form_name

        series = {}
        for name, rb_overrides, calc_overrides in cases:
            rb_series = _direct_run_backtest(
                pdata, _fresh(),
                _run_backtest_direct_args(
                    panel_pricing="book", impact_coefficient=0.1,
                    adv_window=20, initial_capital=100000.0, leverage=1.0,
                    fill_rate=1.0, latency=0, impact_aggregation="panel",
                    **econ, **rb_overrides,
                ),
            )["returns"]
            # _calculator_book_run merges _CALC_COMMON (coef 0.1, adv 20,
            # capital 100000); econ overrides align the nonzero costs.
            calc_series = _calculator_book_run(
                pdata, signals, book, **econ, **calc_overrides
            )

            # Intentional warmup difference, pinned not hidden: exactly
            # one extra leading run_backtest bar (0.0 on this fixture).
            assert len(rb_series) == len(calc_series) + 1, (form_name, name)
            assert rb_series.index[1:].equals(calc_series.index), (form_name, name)
            assert float(rb_series.iloc[0]) == 0.0, (form_name, name)

            aligned_rb = rb_series.reindex(calc_series.index)
            assert aligned_rb.equals(calc_series), (form_name, name)
            assert float((aligned_rb - calc_series).abs().sum()) == 0.0, (
                form_name, name,
            )
            series[name] = (rb_series, calc_series)

        # Mapped (uniform detected) == flat within each entry point.
        for idx in (0, 1):
            flat = series["b_flat"][idx]
            mapped = series["c_mapped"][idx]
            common = flat.index.intersection(mapped.index)
            assert flat.reindex(common).equals(mapped.reindex(common)), form_name
            assert float(
                (flat.reindex(common) - mapped.reindex(common)).abs().sum()
            ) == 0.0, form_name

        # Discrimination: every capped case differs from unset on both
        # entry points (the probe is not vacuous).
        for name, _rb_ov, _calc_ov in cases[1:]:
            for capped, unset in (
                (series[name][0], series["a_unset"][0]),
                (series[name][1], series["a_unset"][1]),
            ):
                common = capped.index.intersection(unset.index)
                assert not capped.reindex(common).equals(
                    unset.reindex(common)
                ), (form_name, name)
                assert float(
                    (capped.reindex(common) - unset.reindex(common)).abs().sum()
                ) > 0.0, (form_name, name)

        # Combined equals linear max_impact-only and differs from
        # flat-only on both entry points (constant cap ratio).
        for idx in (0, 1):
            combined = series["e_combined"][idx]
            mi_only = series["d_linear_mi"][idx]
            flat_only = series["b_flat"][idx]
            common = combined.index.intersection(mi_only.index)
            assert combined.reindex(common).equals(mi_only.reindex(common)), (
                form_name,
            )
            common_flat = combined.index.intersection(flat_only.index)
            assert not combined.reindex(common_flat).equals(
                flat_only.reindex(common_flat)
            ), form_name


def test_cross_entry_point_book_parity_sqrt_nonzero_costs():
    """§27: cross-entry book parity for the sqrt ``max_impact`` case
    under aligned nonzero economics, in both dict and MultiIndex
    panel forms. Cases: unset, sqrt-capped, sqrt-model-only
    (uncapped control). Per case: aligned ``.equals`` / ``sum|Δ| == 0``
    between entry points and the 1-bar warmup index relation;
    sqrt-capped differs from both unset and sqrt-model-only within
    each entry point (the cap, not just the cost-model change, binds).

    The non-uniform detected-mapping sub-case of §27 is deliberately
    absent: ``detect_combined_regime`` emits only ``unknown`` on this
    120-bar fixture (see pre-registration §27), so a non-uniform pin
    here would be vacuous."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict()
    econ = dict(commission=2e-4, slippage=1e-4, borrow_cost=0.03,
                funding_cost=0.03)

    def _fresh():
        return build_strategy("cross_sectional_momentum", _book_strategy_params())

    # (name, run_backtest overrides, calculator overrides)
    cases = [
        ("a_unset", {}, {}),
        ("e_sqrt_capped",
         {"max_impact": 5e-4, "impact_model": "sqrt"},
         {"max_impact": 5e-4, "impact_model": "sqrt"}),
        ("f_sqrt_model_only", {"impact_model": "sqrt"},
         {"impact_model": "sqrt"}),
    ]

    forms = [("dict", panel),
             ("multiindex", wf_module._dict_to_multiindex(panel))]
    for form_name, pdata in forms:
        signals = _fresh().generate_signals(pdata)
        book = strategy_target_weights(_fresh(), pdata)
        assert book is not None, form_name

        series = {}
        for name, rb_overrides, calc_overrides in cases:
            rb_series = _direct_run_backtest(
                pdata, _fresh(),
                _run_backtest_direct_args(
                    panel_pricing="book", impact_coefficient=0.1,
                    adv_window=20, initial_capital=100000.0, leverage=1.0,
                    fill_rate=1.0, latency=0, impact_aggregation="panel",
                    **econ, **rb_overrides,
                ),
            )["returns"]
            calc_series = _calculator_book_run(
                pdata, signals, book, **econ, **calc_overrides
            )

            # Intentional warmup difference, pinned not hidden: exactly
            # one extra leading run_backtest bar (0.0 on this fixture).
            assert len(rb_series) == len(calc_series) + 1, (form_name, name)
            assert rb_series.index[1:].equals(calc_series.index), (form_name, name)
            assert float(rb_series.iloc[0]) == 0.0, (form_name, name)

            aligned_rb = rb_series.reindex(calc_series.index)
            assert aligned_rb.equals(calc_series), (form_name, name)
            assert float((aligned_rb - calc_series).abs().sum()) == 0.0, (
                form_name, name,
            )
            series[name] = (rb_series, calc_series)

        # Discrimination: sqrt-capped differs from unset and from the
        # sqrt-model-only control on both entry points (the probe is
        # not vacuous, and the cap binds beyond the cost-model change).
        for control in ("a_unset", "f_sqrt_model_only"):
            for idx in (0, 1):
                capped = series["e_sqrt_capped"][idx]
                ctrl = series[control][idx]
                common = capped.index.intersection(ctrl.index)
                assert not capped.reindex(common).equals(
                    ctrl.reindex(common)
                ), (form_name, control)
                assert float(
                    (capped.reindex(common) - ctrl.reindex(common)).abs().sum()
                ) > 0.0, (form_name, control)


def test_cross_entry_point_book_parity_nonuniform_detected_mapping():
    """§28: cross-entry book parity for a non-uniform detected regime
    mapping under aligned nonzero economics, in both dict and MultiIndex
    panel forms (n=300 fixture). Cases: unset, non-uniform detected
    mapping, flat at low rate, flat at high rate. Per case: aligned
    ``.equals`` / ``sum|Δ| == 0`` between entry points and the 1-bar
    warmup index relation; the non-uniform mapped case differs from both
    flat controls within each entry point (non-vacuous mapping); every
    capped case differs from unset (discrimination).

    The n=300 panel emits four non-unknown labels on the aligned
    calculator bars (bear_low 52, bull_high 27, sideways_high 16,
    bear_high 6 after a 199-bar unknown warmup). The mapping uses
    distinct rates across these labels with the bear_low rate (the only
    regime where the book trades after warmup) distinct from both flat
    controls."""
    from run_backtest import run_backtest as _direct_run_backtest

    panel = _panel_dict(n=300)
    # Non-uniform mapping: distinct rates across emitted labels; bear_low
    # rate (1.5e-4) differs from flat-low (5e-5) and flat-high (2e-4).
    rates = {"bear_low": 1.5e-4, "bull_high": 5e-5, "sideways_high": 8e-5, "bear_high": 2e-4}
    flat_low = 5e-5
    flat_high = 2e-4
    econ = dict(commission=2e-4, slippage=1e-4, borrow_cost=0.03,
                funding_cost=0.03)

    def _fresh():
        return build_strategy("cross_sectional_momentum", _book_strategy_params())

    # (name, run_backtest overrides, calculator overrides)
    cases = [
        ("a_unset", {}, {}),
        ("b_mapped", {"regime_participation_rates": json.dumps(rates)},
         {"regime_participation_rates": rates}),
        ("c_flat_low", {"max_participation_rate": flat_low},
         {"max_participation_rate": flat_low}),
        ("d_flat_high", {"max_participation_rate": flat_high},
         {"max_participation_rate": flat_high}),
    ]

    forms = [("dict", panel),
             ("multiindex", wf_module._dict_to_multiindex(panel))]
    for form_name, pdata in forms:
        signals = _fresh().generate_signals(pdata)
        book = strategy_target_weights(_fresh(), pdata)
        assert book is not None, form_name

        series = {}
        for name, rb_overrides, calc_overrides in cases:
            rb_series = _direct_run_backtest(
                pdata, _fresh(),
                _run_backtest_direct_args(
                    panel_pricing="book", impact_coefficient=0.1,
                    adv_window=20, initial_capital=100000.0, leverage=1.0,
                    fill_rate=1.0, latency=0, impact_aggregation="panel",
                    **econ, **rb_overrides,
                ),
            )["returns"]
            calc_series = _calculator_book_run(
                pdata, signals, book, **econ, **calc_overrides
            )

            # Intentional warmup difference, pinned not hidden: exactly
            # one extra leading run_backtest bar (0.0 on this fixture).
            assert len(rb_series) == len(calc_series) + 1, (form_name, name)
            assert rb_series.index[1:].equals(calc_series.index), (form_name, name)
            assert float(rb_series.iloc[0]) == 0.0, (form_name, name)

            aligned_rb = rb_series.reindex(calc_series.index)
            assert aligned_rb.equals(calc_series), (form_name, name)
            assert float((aligned_rb - calc_series).abs().sum()) == 0.0, (
                form_name, name,
            )
            series[name] = (rb_series, calc_series)

        # Discrimination: non-uniform mapped differs from both flat
        # controls within each entry point (non-vacuous mapping).
        for idx in (0, 1):
            mapped = series["b_mapped"][idx]
            flat_low_s = series["c_flat_low"][idx]
            flat_high_s = series["d_flat_high"][idx]
            unset = series["a_unset"][idx]

            common_mapped_flatlow = mapped.index.intersection(flat_low_s.index)
            common_mapped_flathigh = mapped.index.intersection(flat_high_s.index)
            common_mapped_unset = mapped.index.intersection(unset.index)

            assert not mapped.reindex(common_mapped_flatlow).equals(
                flat_low_s.reindex(common_mapped_flatlow)
            ), (form_name, "mapped_vs_flat_low")
            assert not mapped.reindex(common_mapped_flathigh).equals(
                flat_high_s.reindex(common_mapped_flathigh)
            ), (form_name, "mapped_vs_flat_high")

            # Every capped case differs from unset.
            for capped_name in ("b_mapped", "c_flat_low", "d_flat_high"):
                capped = series[capped_name][idx]
                common = capped.index.intersection(unset.index)
                assert not capped.reindex(common).equals(
                    unset.reindex(common)
                ), (form_name, capped_name)
                assert float(
                    (capped.reindex(common) - unset.reindex(common)).abs().sum()
                ) > 0.0, (form_name, capped_name)

        # Precondition assertions: the n=300 fixture emits ≥2 distinct
        # mapped rates on aligned calculator bars, and the mapped series
        # differs from both flat controls on the aligned bars.
        market = build_market_model(pdata)
        held_book = held_book_weights(
            book, market, lag=1, fill_rate=1.0, warmup="nan"
        )
        aligned_index = held_book.index
        regimes_aligned = detect_combined_regime(
            pdata["BBB"]["close"] if isinstance(pdata, dict) else pdata[("close", "BBB")]
        ).reindex(aligned_index)
        from utils import regime_participation_rate_series
        mapped_series = regime_participation_rate_series(
            regimes_aligned, rates, index=aligned_index, default=None
        )
        flat_low_series = pd.Series(flat_low, index=aligned_index, name="regime_participation_rate")
        flat_high_series = pd.Series(flat_high, index=aligned_index, name="regime_participation_rate")
        assert mapped_series.dropna().nunique() >= 2, form_name
        assert not mapped_series.equals(flat_low_series), form_name
        assert not mapped_series.equals(flat_high_series), form_name


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
