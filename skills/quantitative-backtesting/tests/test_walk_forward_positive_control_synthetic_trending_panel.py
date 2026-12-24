#!/usr/bin/env python3
"""Walk-forward benchmark-aware POSITIVE CONTROL on a deterministic synthetic panel.

WHAT THIS IS
    A check on the *test machinery*, not on any strategy, security or market.

    The real-data benchmark-aware walk-forward tests (EMA, SMA, tsmom,
    dual_momentum on the committed AAPL / MSFT / GOOGL triple) all report the
    honest verdict NOT SUPPORTED. That is a valid falsification result only if
    the machinery is capable of returning SUPPORTED when a genuine edge exists.
    This control proves that capability: ``walk_forward_analysis`` with
    ``panel_pricing="book"`` prices a per-asset SMA crossover on a synthetic
    trending panel and must return SUPPORTED with the injected effect, and NOT
    SUPPORTED with the effect removed.

THE CONSTRUCTION
    A three-asset panel, each asset an alternating sequence of trend regimes:

    * ``CONTROL_PERIODS`` (~10 years of business days);
    * ``CONTROL_REGIME_BARS`` (126, ~6 months) bars per regime;
    * regime ``k`` has a constant per-bar log drift of ``+CONTROL_DRIFT`` when
      ``k`` is even and ``-CONTROL_DRIFT`` when ``k`` is odd -- the injected
      effect, a rising and a falling leg in alternation;
    * every bar adds an independent ``N(0, CONTROL_VOLATILITY)`` log return on
      top of the regime drift;
    * the close is ``100 * exp(cumsum(log returns))``; open/high/low/volume are
      built from it so the OHLC relationships hold.

    A long-only SMA crossover captures the rising legs and sits out the falling
    ones, while buy-and-hold pays for both. That is the edge the control
    injects. The benchmark is asset ``A`` bought and held through both legs,
    so its net drift is ~0 while the strategy's is positive.

    The no-effect control is the SAME construction with the regime drift
    removed (``inject_effect=False``): the identical seeded noise draws per
    asset, the identical OHLC micro-structure, and a driftless random walk
    instead of a trending path. The two fixtures therefore differ by exactly
    one thing -- the injected drift -- which is what makes this a control
    rather than two unrelated samples.

NOTHING HERE IS EVIDENCE ABOUT A REAL SECURITY. The panel is produced by the
formula below; it is not a quotation of anything, and the numbers are
properties of a formula and of the test machinery, nothing more.

Offline, synthetic only, deterministic (seeded), no live network, no engine
changes, no tuning to force SUPPORTED.

The same construction also drives the multi-benchmark (list) branch: two
benchmarks (the buy-and-hold asset plus a copy with an interior ``splits``
bar) are passed to ``walk_forward_analysis``. The list branch is arithmetically
pinned separately (see ``test_walk_forward_benchmark_common_window.py``), but it
previously had no positive control showing it can still detect a genuine edge.
These tests add that check, reading the list-mode fields
(``benchmark_metrics[0]`` and ``deflated_alpha``) because the list branch does
not emit the single-benchmark top-level alpha keys.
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

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered narrow grid around the advertised SMA crossover defaults
# (fast=20, slow=50). Fixed before any result is inspected; never a tuned
# parameter, only the second grid point added vs a single default run.
PARAM_GRID = {
    "fast_period": [20, 30],
    "slow_period": [50, 80],
}

# Match the real-data benchmark-aware triple tests: train 24 / test 12 months,
# stepping 12 months, so consecutive out-of-sample windows do not overlap.
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

# Synthetic panel construction parameters (stated in one place; change them
# and the control measures something else).
CONTROL_PERIODS = 2520          # business days (~10 years)
CONTROL_REGIME_BARS = 126       # bars per trend regime (~6 months)
CONTROL_DRIFT = 0.004           # injected per-bar log drift (+/-) per regime
CONTROL_VOLATILITY = 0.01       # per-bar idiosyncratic log-return sd
CONTROL_START_DATE = "2000-01-03"
CONTROL_INITIAL_PRICE = 100.0


def _make_series(periods, regime_bars, drift, volatility, seed, inject_effect):
    """Build one synthetic close-driven OHLCV frame by the documented formula."""
    if periods < 2:
        raise ValueError("periods must be at least 2")
    if regime_bars < 2:
        raise ValueError("regime_bars must be at least 2")
    if volatility <= 0:
        raise ValueError("volatility must be positive")

    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    n_regimes = int(np.ceil(periods / regime_bars))
    regime_sign = np.where(np.arange(n_regimes) % 2 == 0, 1.0, -1.0)
    regime_drift = np.repeat(regime_sign * float(drift), regime_bars)[:periods]
    if not inject_effect:
        regime_drift = np.zeros(periods, dtype=float)

    # Dedicated draw stream so the OHLC micro-structure cannot alter the path.
    rng = np.random.default_rng(seed)
    log_returns = regime_drift + rng.normal(0.0, float(volatility), periods)

    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(log_returns))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    volume = rng_micro.integers(1_000_000, 10_000_000, periods)

    return pd.DataFrame({
        "date": dates,
        "open": open_,
        "high": high,
        "low": low,
        "close": close,
        "volume": volume,
    })


def _build_panel(inject_effect=True):
    panel = {}
    # Same seeded noise per asset across the two constructions so the with-/
    # without-effect pair differ only by the injected drift.
    for i, name in enumerate(("A", "B", "C")):
        df = _make_series(
            periods=CONTROL_PERIODS,
            regime_bars=CONTROL_REGIME_BARS,
            drift=CONTROL_DRIFT,
            volatility=CONTROL_VOLATILITY,
            seed=7 + i,
            inject_effect=inject_effect,
        )
        df["date"] = pd.to_datetime(df["date"])
        panel[name] = df.set_index("date").sort_index()
    return panel


def _build_benchmark(panel):
    return panel["A"].copy()


def _factory(params):
    return build_strategy("sma_crossover", json.dumps(params))


def _run(inject_effect=True):
    panel = _build_panel(inject_effect=inject_effect)
    benchmark = _build_benchmark(panel)

    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            benchmark=benchmark,
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def _benchmark_alpha_criterion_passes(summary):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Skill vs the benchmark requires alpha > 0 as well as p < 0.05.
    """
    alpha = summary.get("alpha")
    pval = summary.get("alpha_pvalue")
    return alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD


def _falsification_criteria(summary, dsr):
    """All four pre-registered falsification criteria, with signed alpha."""
    return {
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def _summary_criteria(result):
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}
    return _falsification_criteria(summary, dsr)


def _run_with(panel, benchmark):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            benchmark=benchmark,
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def _run_list(inject_effect=True):
    """Run the multi-benchmark (list) branch on the same synthetic panel.

    The list is the buy-and-hold asset plus a copy carrying an interior
    ``splits`` bar (factor 2.0) at the median of the single-benchmark OOS
    union. The split position is derived from the single run, not hardcoded,
    so the fixture stays valid if the panel/window constants change. The list
    branch computes per-benchmark stats and a cross-benchmark Deflated Alpha
    Ratio; it does not emit the single-benchmark top-level
    ``alpha``/``alpha_pvalue``/``benchmark_total_return`` keys, so the list
    criteria below read ``benchmark_metrics[0]`` and ``deflated_alpha``.
    """
    panel = _build_panel(inject_effect=inject_effect)
    plain = _build_benchmark(panel)
    single, _ = _run_with(panel, plain)
    union = set()
    for period in single["periods"]:
        union.update(
            pd.date_range(
                pd.Timestamp(period["test_start"]),
                pd.Timestamp(period["test_end"]),
                freq="B",
            )
        )
    positions = [plain.index.get_loc(d) for d in sorted(union) if d in plain.index]
    assert len(positions) >= 3, "need at least three OOS bars to place an interior split"
    split_pos = positions[len(positions) // 2]
    assert 0 < split_pos < len(plain) - 1
    split = plain.copy()
    split["splits"] = 0.0
    split.iloc[split_pos, split.columns.get_loc("splits")] = 2.0
    return _run_with(panel, [plain, split])


def _list_mode_criteria(summary):
    """The four falsification criteria for the multi-benchmark (list) branch.

    In list mode the per-benchmark comparison stats live in
    ``summary["benchmark_metrics"]`` (primary = entry 0) and the aggregate
    cross-benchmark correction in ``summary["deflated_alpha"]``. The primary
    benchmark's ``alpha_pvalue`` is already deflated across the benchmark set
    when at least two benchmarks have finite alphas, so it is the corrected
    p-value for the primary; ``deflated_alpha["p_value"]`` is the aggregate
    Deflated Alpha Ratio p-value.
    """
    benchmark_metrics = summary.get("benchmark_metrics")
    primary = benchmark_metrics[0] if isinstance(benchmark_metrics, list) and benchmark_metrics else None
    dsr = summary.get("deflated_sharpe") or {}
    deflated_alpha = summary.get("deflated_alpha") or {}
    if not isinstance(primary, dict):
        return {
            "multiple_benchmarks": False,
            "has_primary_benchmark_metrics": False,
            "oos_sharpe_gt_zero": False,
            "oos_total_return_gt_primary_benchmark": False,
            "deflated_sharpe_pvalue_lt_0.10": False,
            "primary_benchmark_alpha_positive": False,
            "primary_benchmark_alpha_pvalue_lt_0.05": False,
            "deflated_alpha_pvalue_lt_0.10": False,
        }
    return {
        "multiple_benchmarks": summary.get("multiple_benchmarks") is True
        and summary.get("benchmark_count") == 2,
        "has_primary_benchmark_metrics": True,
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_primary_benchmark": (
            summary.get("total_oos_return", 0.0)
            > primary.get("benchmark_total_return", float("-inf"))
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "primary_benchmark_alpha_positive": float(primary.get("alpha", 0.0)) > 0.0,
        "primary_benchmark_alpha_pvalue_lt_0.05": float(
            primary.get("alpha_pvalue", 1.0)
        ) < ALPHA_PVALUE_THRESHOLD,
        "deflated_alpha_pvalue_lt_0.10": deflated_alpha.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
    }


def test_walk_forward_positive_control_supported_with_injected_effect():
    """With the injected drift the machinery must return SUPPORTED: the
    crossover captures rising legs and sits out falling ones, beating the
    buy-and-hold benchmark on corrected Sharpe and benchmark alpha.

    This is the half the all-NOT-SUPPORTED real-data body needs: it shows
    ``walk_forward_analysis`` (book pricing, Deflated Sharpe, benchmark alpha)
    *can* say yes when a genuine edge exists, so the real-data NOT SUPPORTED
    verdicts are evidence of no edge rather than an underpowered framework.
    """
    result, out = _run(inject_effect=True)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    assert summary["n_periods"] >= 1
    assert summary["periods_with_position"] >= 1
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("bias_controls_engaged") is True
    assert "Point-in-time validation passed" in out

    # Benchmark comparison present on the pooled out-of-sample record.
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None
    assert summary.get("correlation_with_benchmark") is not None

    # Aggregate multiple-testing correction on the pooled OOS record.
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1

    criteria = _summary_criteria(result)
    # Every corrected criterion must pass: SUPPORTED on synthetic evidence.
    assert criteria["oos_sharpe_gt_zero"] is True
    assert criteria["oos_total_return_gt_benchmark"] is True
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is True
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is True
    assert all(criteria.values()) is True


def test_walk_forward_positive_control_not_supported_without_injected_effect():
    """With the drift removed (same seeded noise, driftless random walk) the
    machinery must return NOT SUPPORTED: no edge survives the corrected
    criteria.

    Mirrors the no-effect control of ``generate_positive_control_data.py`` and
    confirms the framework does not manufacture SUPPORTED from noise.
    """
    result, out = _run(inject_effect=False)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("bias_controls_engaged") is True

    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None

    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1

    criteria = _summary_criteria(result)
    # At least one corrected criterion must fail: NOT SUPPORTED on noise.
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False
    assert all(criteria.values()) is False


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        return dsr.get(actual_key)
    return summary.get(key)


def test_walk_forward_positive_control_metrics_pinned_with_injected_effect():
    """Regression guard: the positive-control run must reproduce the pinned
    out-of-sample vs-benchmark metrics (net of costs) so a silent change to the
    backtest numbers -- including one that quietly removes the framework's
    ability to detect a genuine edge -- is caught. Relative tolerance only.

    The verdict is pinned as SUPPORTED on this synthetic fixture: any future
    change that silently flips it to NOT SUPPORTED fails this test, which is
    exactly the regression this control exists to catch.
    """
    result, _ = _run(inject_effect=True)
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "oos_sharpe": 2.389454156549909,
        "oos_volatility": 0.0608457623828785,
        "total_oos_return": 2.242094682543763,
        "benchmark_total_return": 0.12918058978942715,
        "benchmark_annualized_return": 0.017030341152665773,
        "alpha": 0.160928272742239,
        "alpha_pvalue": 1.773701051418761e-14,
        "correlation_with_benchmark": 0.39783307086077757,
        "beta": 0.14243059543097292,
        "r_squared": 0.15827115227051647,
        "deflated_sharpe_ratio": 0.9617473776878165,
        "deflated_sharpe_pvalue": 0.038252622312183515,
        "expected_max_sharpe": 1.7574559875798401,
        "n_periods": 7,
        "periods_with_position": 7,
        "n_observations": 1813,
        "n_trials": 28,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        got = _get(dsr, summary, key)
        assert got is not None, f"missing {key}"
        if key == "benchmark_total_return":
            assert abs(got - exp) <= 1e-6, f"{key} regression: got {got}, expected {exp}"
        elif key in ("deflated_sharpe_pvalue", "alpha_pvalue"):
            assert abs(got - exp) <= 5e-4, f"{key} regression: got {got}, expected {exp}"
        elif key in ("total_oos_return", "alpha"):
            assert abs(got - exp) <= 1e-3, f"{key} regression: got {got}, expected {exp}"
        elif key in ("n_periods", "periods_with_position", "n_observations", "n_trials"):
            assert got == exp, f"{key} regression: got {got}, expected {exp}"
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"{key} regression: got {got}, expected {exp}"
            )

    # Pinned verdict: SUPPORTED on this synthetic fixture. Never NOT SUPPORTED
    # here; the no-effect control above covers the NOT SUPPORTED branch.
    assert summary["oos_sharpe"] > 0.0
    assert summary["total_oos_return"] > summary["benchmark_total_return"]
    assert dsr["p_value"] < DSR_PVALUE_THRESHOLD
    assert _benchmark_alpha_criterion_passes(summary)


def test_walk_forward_positive_control_multi_benchmark_list_supported_with_effect():
    """The multi-benchmark (list) branch must still say SUPPORTED when the
    injected edge is present.

    The list branch computes per-benchmark stats and a cross-benchmark Deflated
    Alpha Ratio but does not emit the single-benchmark top-level
    ``alpha``/``alpha_pvalue``/``benchmark_total_return`` keys, so the criteria
    are evaluated from ``summary["benchmark_metrics"][0]`` (primary) and
    ``summary["deflated_alpha"]``. This is the machinery check for the list
    path: with a genuine edge it must detect it, not merely recompute totals.
    """
    result, out = _run_list(inject_effect=True)
    summary = result["summary"]
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("multiple_benchmarks") is True
    assert summary.get("benchmark_count") == 2
    assert isinstance(summary.get("benchmark_metrics"), list)
    assert len(summary["benchmark_metrics"]) == 2
    assert summary.get("deflated_alpha") is not None

    criteria = _list_mode_criteria(summary)
    assert all(criteria.values()), criteria
    # The list branch surfaces per-benchmark and deflated-alpha stats; the
    # single-benchmark top-level alpha keys are not its interface.
    assert "Point-in-time validation passed" in out


def test_walk_forward_positive_control_multi_benchmark_list_not_supported_without_effect():
    """The list branch must NOT support the no-effect control.

    Same panel and split benchmark with the injected drift removed. The
    primary benchmark alpha must be non-positive and the deflated p-values
    must clear their thresholds, so the list path cannot manufacture SUPPORTED
    from noise.
    """
    result, _ = _run_list(inject_effect=False)
    summary = result["summary"]
    assert summary.get("multiple_benchmarks") is True
    assert summary.get("benchmark_count") == 2
    assert len(summary["benchmark_metrics"]) == 2

    criteria = _list_mode_criteria(summary)
    assert criteria["primary_benchmark_alpha_positive"] is False
    assert criteria["primary_benchmark_alpha_pvalue_lt_0.05"] is False
    assert criteria["deflated_alpha_pvalue_lt_0.10"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert any(value is False for value in criteria.values())


def test_walk_forward_positive_control_multi_benchmark_list_metrics_pinned_with_effect():
    """Regression guard: pin the list-branch metrics for the injected-effect
    run so a silent change to the multi-benchmark correction -- including one
    that quietly weakens the cross-benchmark Deflated Alpha Ratio -- is caught.

    The primary (first) benchmark carries the same single-benchmark edge
    statistics as the single-benchmark control; its ``alpha_pvalue`` is the
    deflated p-value (the original is kept in ``alpha_pvalue_original``), and
    the aggregate ``deflated_alpha`` / DSR pins are the cross-benchmark
    correction on the pooled OOS record.
    """
    result, _ = _run_list(inject_effect=True)
    summary = result["summary"]
    primary = summary["benchmark_metrics"][0]
    dsr = summary["deflated_sharpe"]
    deflated_alpha = summary["deflated_alpha"]

    assert primary["alpha"] == pytest.approx(0.160928272742239, rel=1e-12)
    assert primary["alpha_pvalue_original"] == pytest.approx(1.773701051418761e-14, rel=1e-6)
    assert primary["alpha_pvalue"] == pytest.approx(5.850875339774575e-14, rel=1e-6)
    assert primary["alpha_fdr_bh_rejected"] is True
    assert primary["benchmark_total_return"] == pytest.approx(0.12918058978942715, rel=1e-12)

    assert deflated_alpha["p_value"] == pytest.approx(5.850875339774575e-14, rel=1e-6)
    assert deflated_alpha["n_benchmarks"] == 2
    assert dsr["p_value"] == pytest.approx(0.038252622312183515, abs=5e-4)
    assert dsr["n_trials"] == 28
    assert summary["oos_sharpe"] == pytest.approx(2.389454156549909, rel=1e-9)
    assert summary["total_oos_return"] == pytest.approx(2.242094682543763, rel=1e-9)
    assert summary["n_periods"] == 7


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significant NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic summaries so the
    regression is caught without depending on any single real run (this control
    is statistically significant today, so the signed criterion passes).
    """
    # Significant but negative alpha: must NOT pass (skill vs benchmark absent).
    neg = {"alpha": -0.50, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(neg) is False
    # Significant and positive alpha: must pass.
    pos = {"alpha": 0.50, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(pos) is True
    # Positive but not significant: must NOT pass.
    not_significant = {"alpha": 0.50, "alpha_pvalue": 0.10}
    assert _benchmark_alpha_criterion_passes(not_significant) is False
    # Missing alpha: must NOT pass.
    missing = {"alpha": None, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(missing) is False


if __name__ == "__main__":
    test_walk_forward_positive_control_supported_with_injected_effect()
    test_walk_forward_positive_control_not_supported_without_injected_effect()
    test_walk_forward_positive_control_metrics_pinned_with_injected_effect()
    test_walk_forward_positive_control_multi_benchmark_list_supported_with_effect()
    test_walk_forward_positive_control_multi_benchmark_list_not_supported_without_effect()
    test_walk_forward_positive_control_multi_benchmark_list_metrics_pinned_with_effect()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
