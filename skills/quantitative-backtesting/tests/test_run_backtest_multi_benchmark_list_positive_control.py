#!/usr/bin/env python3
"""run_backtest multi-benchmark (list) branch POSITIVE CONTROL on a deterministic synthetic panel.

WHAT THIS IS
    A check on the *test machinery*, not on any strategy, security or market.

    The real-data run_backtest benchmark tests all report the honest verdict
    NOT SUPPORTED. That is a valid falsification result only if the machinery is
    capable of returning SUPPORTED when a genuine edge exists. This control
    proves that capability for the multi-benchmark (list) branch of run_backtest:
    two benchmarks are passed to ``run_backtest`` (which attaches them as
    ``results["benchmark_list"]``) and ``calculate_metrics`` applies the
    cross-benchmark Deflated Alpha Ratio correction; the control must return
    SUPPORTED with the injected effect and NOT SUPPORTED with it removed.

THE CONSTRUCTION
    A single-asset synthetic panel, ~4 years of business days:

    * first half: constant per-bar log drift of +CONTROL_DRIFT (rising leg);
    * second half: constant per-bar log drift of -CONTROL_DRIFT (falling leg);
    * every bar adds an independent ``N(0, CONTROL_VOLATILITY)`` log return;
    * the close is ``100 * exp(cumsum(log returns))``; OHLC/volume are built so
      the OHLC relationships hold.

    A long-only SMA crossover (fast=10, slow=30) rides the rising leg and sits
    out the falling leg (cash), while buy-and-hold pays for both legs and nets
    ~0. That is the injected edge. Benchmark 1 is the buy-and-hold asset itself;
    benchmark 2 is an independent driftless series. With two benchmarks the
    list branch engages and ``calculate_metrics`` applies the cross-benchmark
    Deflated Alpha Ratio correction (per-benchmark corrected alpha p-values plus
    an aggregate ``deflated_alpha``).

    The no-effect control is the SAME construction with the regime drift
    removed (``inject_effect=False``): the identical seeded noise draws, the
    identical OHLC micro-structure, and a driftless random walk instead of a
    trending path. The two fixtures differ by exactly one thing -- the injected
    drift -- which is what makes this a control rather than two unrelated samples.

NOTHING HERE IS EVIDENCE ABOUT A REAL SECURITY. The panel is produced by the
formula below; it is not a quotation of anything, and the numbers are properties
of a formula and of the test machinery, nothing more.

INTERFACE NOTE
    run_backtest's list branch surfaces the multi-benchmark result through
    ``results["benchmark_list"]`` and the per-benchmark / aggregate metrics
    emitted by ``calculate_metrics`` (``benchmark_0_alpha_pvalue``,
    ``benchmark_0_deflated_alpha``, aggregate ``deflated_alpha``). It does NOT
    emit the top-level ``multiple_benchmarks``/``benchmark_count`` keys that the
    walk-forward/OOS/CPCV validation pipelines set; that is a documented
    interface difference between the run_backtest path and the validation paths,
    not a defect. The criteria below therefore read the per-benchmark prefixed
    keys and the aggregate ``deflated_alpha`` dict.

Offline, synthetic only, deterministic (seeded), no live network, no engine
changes, no tuning to force SUPPORTED.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from run_backtest import run_backtest  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from performance import calculate_metrics  # noqa: E402

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# One parameter configuration evaluated during development; honest, small, fixed
# before any result is inspected -- never a tuned parameter.
N_TRIALS = 4

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
DEFLATED_ALPHA_PVALUE_THRESHOLD = 0.10

# Synthetic panel construction parameters (stated in one place; change them and
# the control measures something else).
CONTROL_PERIODS = 1000            # business days (~4 years)
CONTROL_DRIFT = 0.005             # injected per-bar log drift (+/-) per leg
CONTROL_VOLATILITY = 0.01         # per-bar idiosyncratic log-return sd
CONTROL_START_DATE = "2000-01-03"
CONTROL_INITIAL_PRICE = 100.0


def _make_series(periods, drift, volatility, seed, inject_effect):
    """Build one synthetic close-driven OHLCV frame by the documented formula."""
    if periods < 2:
        raise ValueError("periods must be at least 2")
    if volatility <= 0:
        raise ValueError("volatility must be positive")

    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    half = periods // 2
    regime_drift = np.concatenate([
        np.full(half, drift if inject_effect else 0.0),
        np.full(periods - half, -drift if inject_effect else 0.0),
    ])
    rng = np.random.default_rng(seed)
    log_returns = regime_drift + rng.normal(0.0, float(volatility), periods)

    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(log_returns))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    volume = rng_micro.integers(1_000_000, 10_000_000, periods)

    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close, "volume": volume,
    }, index=dates)


def _independent_benchmark(periods, seed):
    """A second, driftless benchmark series (independent noise seed)."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    rets = rng.normal(0.0, CONTROL_VOLATILITY, periods)
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(rets))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    volume = rng_micro.integers(1_000_000, 10_000_000, periods)
    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close, "volume": volume,
    }, index=dates)


def _Args():
    class A:
        commission = COMMISSION
        slippage = SLIPPAGE
        initial_capital = 100000
        strategy = "sma_crossover"
        symbol = "TEST"
        n_trials = N_TRIALS
        impact_coefficient = 0.0
        adv_window = 20
        borrow_cost = 0.0
        funding_cost = 0.0
        validate_point_in_time = False
        point_in_time_strict = False
        multi_symbol = False
        benchmark = None
        risk_free_rate = None
        fill_rate = 1.0
        latency = 0
        panel_pricing = "net-exposure"
        impact_aggregation = "panel"
        train_frac = None
        val_frac = None
        test_frac = None
        run_split = None
        max_impact = None
        regime_impact_coefficients = None
        max_participation_rate = None
        leverage = 1.0
        short_exposure = 0.0

    return A()


def _factory():
    return build_strategy("sma_crossover", '{"fast_period": 10, "slow_period": 30}')


def _run(inject_effect=True):
    data = _make_series(CONTROL_PERIODS, CONTROL_DRIFT, CONTROL_VOLATILITY,
                        seed=42, inject_effect=inject_effect)
    strategy = _factory()
    args = _Args()
    bench1 = data.copy()                      # buy-and-hold the asset itself
    bench2 = _independent_benchmark(CONTROL_PERIODS, seed=99)
    results = run_backtest(data, strategy, args, benchmark=[bench1, bench2])
    metrics = calculate_metrics(results)
    return results, metrics


def _list_surface_ok(results, metrics):
    """The multi-benchmark list branch must surface benchmark_list plus the
    per-benchmark and aggregate deflated-alpha metrics."""
    return (
        isinstance(results.get("benchmark_list"), list)
        and len(results["benchmark_list"]) == 2
        and "benchmark_0_alpha" in metrics
        and "benchmark_0_alpha_pvalue" in metrics
        and "benchmark_0_alpha_pvalue_original" in metrics
        and "benchmark_0_deflated_alpha" in metrics
        and "benchmark_0_expected_max_alpha" in metrics
        and "benchmark_1_alpha" in metrics
        and "benchmark_1_alpha_pvalue" in metrics
        and isinstance(metrics.get("deflated_alpha"), dict)
        and metrics["deflated_alpha"].get("n_benchmarks") == 2
    )


def _criteria(results, metrics):
    primary_alpha = metrics.get("benchmark_0_alpha")
    primary_p = metrics.get("benchmark_0_alpha_pvalue")
    da = metrics.get("deflated_alpha") or {}
    dsr = metrics.get("deflated_sharpe") or {}
    return {
        "list_surface": _list_surface_ok(results, metrics),
        "primary_benchmark_alpha_positive": (
            primary_alpha is not None and float(primary_alpha) > 0.0
        ),
        "primary_benchmark_alpha_pvalue_lt_0.05": (
            primary_p is not None and float(primary_p) < ALPHA_PVALUE_THRESHOLD
        ),
        "deflated_alpha_pvalue_lt_0.10": (
            da.get("p_value") is not None
            and float(da["p_value"]) < DEFLATED_ALPHA_PVALUE_THRESHOLD
        ),
        "deflated_sharpe_pvalue_lt_0.10": (
            dsr.get("p_value") is not None
            and float(dsr["p_value"]) < DSR_PVALUE_THRESHOLD
        ),
        "deflated_alpha_n_benchmarks_two": da.get("n_benchmarks") == 2,
    }


_NUMERIC_KEYS = (
    "primary_benchmark_alpha_positive",
    "primary_benchmark_alpha_pvalue_lt_0.05",
    "deflated_alpha_pvalue_lt_0.10",
    "deflated_sharpe_pvalue_lt_0.10",
)


def test_run_backtest_multi_benchmark_list_supported_with_injected_effect():
    """With the injected drift the machinery must return SUPPORTED: the SMA
    crossover rides the rising leg and sits out the falling leg, beating the
    buy-and-hold benchmark on corrected benchmark alpha and Deflated Alpha.

    This is the half the all-NOT-SUPPORTED real-data body needs: it shows
    run_backtest's multi-benchmark list branch *can* say yes when a genuine
    edge exists, so the real-data NOT SUPPORTED verdicts are evidence of no
    edge rather than an underpowered framework.
    """
    results, metrics = _run(inject_effect=True)
    assert _list_surface_ok(results, metrics), metrics
    criteria = _criteria(results, metrics)
    assert all(criteria.values()), criteria


def test_run_backtest_multi_benchmark_list_not_supported_without_injected_effect():
    """With the drift removed (same seeded noise, driftless random walk) the
    machinery must return NOT SUPPORTED: no edge survives the corrected
    criteria.

    Confirms the framework does not manufacture SUPPORTED from noise on the
    run_backtest list branch.
    """
    results, metrics = _run(inject_effect=False)
    assert _list_surface_ok(results, metrics), metrics
    criteria = _criteria(results, metrics)
    assert criteria["primary_benchmark_alpha_positive"] is False
    assert criteria["primary_benchmark_alpha_pvalue_lt_0.05"] is False
    assert criteria["deflated_alpha_pvalue_lt_0.10"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert all(criteria[k] is False for k in _NUMERIC_KEYS)


def test_run_backtest_multi_benchmark_list_metrics_pinned_with_injected_effect():
    """Regression guard: pin the list-branch metrics for the injected-effect
    run so a silent change to the multi-benchmark correction -- including one
    that quietly weakens the cross-benchmark Deflated Alpha Ratio -- is caught.

    The verdict is pinned as SUPPORTED on this synthetic fixture: any future
    change that silently flips it to NOT SUPPORTED fails this test, which is
    exactly the regression this control exists to catch.
    """
    _, metrics = _run(inject_effect=True)

    EXPECTED = {
        "benchmark_0_alpha": 0.59519833439177,
        "benchmark_0_alpha_pvalue_original": 5.735334193839345e-45,
        "benchmark_0_deflated_alpha": 1.0,
        "benchmark_0_expected_max_alpha": 0.02318549766647984,
        "benchmark_1_alpha": 0.5673497135856951,
    }
    REL_TOL = 1e-9
    for key, exp in EXPECTED.items():
        got = metrics.get(key)
        assert got is not None, f"missing {key}"
        assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
            f"{key} regression: got {got}, expected {exp}"
        )

    da = metrics["deflated_alpha"]
    assert da["p_value"] == 0.0, f"deflated_alpha p_value regression: got {da['p_value']}"
    assert da["deflated_alpha_ratio"] == 1.0, (
        f"deflated_alpha_ratio regression: got {da['deflated_alpha_ratio']}"
    )
    assert da["n_benchmarks"] == 2, f"n_benchmarks regression: got {da['n_benchmarks']}"
    dsr = metrics["deflated_sharpe"]
    assert dsr["p_value"] == 0.0, f"deflated_sharpe p_value regression: got {dsr['p_value']}"

    # Pinned verdict: SUPPORTED on this synthetic fixture.
    assert metrics["benchmark_0_alpha"] > 0.0
    assert metrics["benchmark_0_alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD
    assert da["p_value"] < DEFLATED_ALPHA_PVALUE_THRESHOLD
    assert dsr["p_value"] < DSR_PVALUE_THRESHOLD


def test_run_backtest_multi_benchmark_list_consistency_per_benchmark_and_aggregate():
    """The per-benchmark primary deflated alpha must match the aggregate
    deflated_alpha ratio, and the two benchmarks must each carry a corrected
    p-value, so a silent drop of a benchmark from the correction is caught."""
    _, metrics = _run(inject_effect=True)
    da = metrics["deflated_alpha"]
    assert metrics["benchmark_0_deflated_alpha"] == da["deflated_alpha_ratio"], (
        "per-benchmark and aggregate deflated alpha disagree"
    )
    assert "benchmark_0_alpha_pvalue" in metrics
    assert "benchmark_1_alpha_pvalue" in metrics
    assert metrics["benchmark_0_alpha_pvalue"] == da["p_value"]


if __name__ == "__main__":
    test_run_backtest_multi_benchmark_list_supported_with_injected_effect()
    test_run_backtest_multi_benchmark_list_not_supported_without_injected_effect()
    test_run_backtest_multi_benchmark_list_metrics_pinned_with_injected_effect()
    test_run_backtest_multi_benchmark_list_consistency_per_benchmark_and_aggregate()
    print("OK")
