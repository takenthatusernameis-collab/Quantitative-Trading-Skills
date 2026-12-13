#!/usr/bin/env python3
"""Guards for regime-conditioned falsification (§8.4, measurement only).

``regime_conditioned_falsification`` compares strategy vs benchmark Sharpe
*within* each market regime on the same aligned record and issues a
verdict under the pre-registered criterion (>= 2 regimes won and >= 2
regimes evaluable; ``METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_
FALSIFICATION.md``). ``walk_forward_analysis`` records it in the summary
from the pooled OOS record, as does ``cpcv_analysis`` from the pooled
(non-contiguous) fold-union OOS record, and ``out_of_sample_validation``
from the held-out test record (``test_returns``). The Monte Carlo paths
(``run_monte_carlo`` and ``_monte_carlo_sweep_coefficient``) record it
from the base returns record, against first-asset buy-and-hold. Neither
changes any existing number.

Offline, synthetic constructions only; no live network, no held-out data.
"""

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from regime_detection import (  # noqa: E402
    RegimeConfig,
    compute_regime_performance,
    detect_trend_regime,
    regime_conditioned_falsification,
)
import walk_forward  # noqa: E402
from walk_forward import (  # noqa: E402
    _monte_carlo_sweep_coefficient,
    cpcv_analysis,
    out_of_sample_validation,
    run_monte_carlo,
    walk_forward_analysis,
)


def _blocks(blocks):
    """(specs) -> aligned (strategy, benchmark, regimes) Series triple.

    specs: list of (regime, n, strategy_shift). Benchmark bars alternate
    +0.01/-0.009 (fixed mean and vol in every regime); strategy bars are
    the same pattern shifted by ``strategy_shift`` every bar, so the
    per-regime Sharpe ordering vs benchmark is known a priori.
    """
    bench, strat, labels = [], [], []
    for regime, n, shift in blocks:
        pattern = np.tile([0.01, -0.009], n // 2 + 1)[:n]
        bench.extend(pattern)
        strat.extend(pattern + shift)
        labels.extend([regime] * n)
    idx = pd.date_range("2020-01-01", periods=len(labels), freq="B")
    return (
        pd.Series(strat, index=idx),
        pd.Series(bench, index=idx),
        pd.Series(labels, index=idx),
    )


def test_supported_when_two_regimes_won():
    strat, bench, regimes = _blocks([
        ("bull", 60, 0.004), ("bear", 60, 0.004), ("sideways", 60, -0.004),
    ])
    result = regime_conditioned_falsification(strat, bench, regimes)
    assert result["verdict"] == "SUPPORTED"
    assert result["n_regimes_won"] == 2
    assert result["n_regimes_evaluated"] == 3
    assert result["n_regimes_total"] == 3
    assert result["regimes"]["bull"]["strategy_beats_benchmark_sharpe"] is True
    assert result["regimes"]["bear"]["strategy_beats_benchmark_sharpe"] is True
    assert result["regimes"]["sideways"]["strategy_beats_benchmark_sharpe"] is False


def test_not_supported_when_only_one_regime_won():
    strat, bench, regimes = _blocks([
        ("bull", 60, 0.004), ("bear", 60, -0.004), ("sideways", 60, -0.004),
    ])
    result = regime_conditioned_falsification(strat, bench, regimes)
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["n_regimes_won"] == 1
    assert result["n_regimes_evaluated"] == 3


def test_not_supported_when_verdict_would_rest_on_one_evaluated_regime():
    strat, bench, regimes = _blocks([
        ("bull", 60, 0.004), ("bear", 10, 0.004), ("sideways", 10, 0.004),
    ])
    result = regime_conditioned_falsification(strat, bench, regimes)
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["n_regimes_won"] == 1
    assert result["n_regimes_evaluated"] == 1
    assert result["n_regimes_total"] == 3
    assert set(result["regimes"]) == {"bull"}


def test_unknown_regime_excluded():
    strat, bench, regimes = _blocks([
        ("bull", 60, 0.004), ("bear", 60, 0.004), ("unknown", 100, 0.05),
    ])
    result = regime_conditioned_falsification(strat, bench, regimes)
    assert result["verdict"] == "SUPPORTED"
    assert result["n_regimes_evaluated"] == 2
    assert "unknown" not in result["regimes"]


def test_misaligned_inputs_align_on_intersection():
    strat, bench, regimes = _blocks([
        ("bull", 60, 0.004), ("bear", 60, -0.004),
    ])
    # Drop the first 15 bull strategy bars: alignment keeps 45 bull bars.
    result = regime_conditioned_falsification(strat.iloc[15:], bench, regimes)
    assert result["regimes"]["bull"]["strategy"]["n_observations"] == 45
    assert result["regimes"]["bear"]["strategy"]["n_observations"] == 60
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["n_regimes_won"] == 1


def test_handles_none_and_empty_input():
    for args in [(None, None, None), (pd.Series(dtype=float),) * 3]:
        result = regime_conditioned_falsification(*args)
        assert result["verdict"] == "NOT SUPPORTED"
        assert result["n_regimes_evaluated"] == 0
        assert result["regimes"] == {}


class _ImmediateLong:
    def generate_signals(self, data):
        return pd.Series(1.0, index=data.index)


def _make_trendy(periods=900, seed=3):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-01", periods=periods, freq="B")
    rets = np.concatenate([
        np.full(300, 0.002), np.full(300, -0.002), np.full(300, 0.0),
    ]) + rng.normal(0, 0.005, periods)
    close = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(periods, 1_000_000),
        },
        index=dates,
    )


def test_walk_forward_summary_records_regime_conditioned_falsification():
    data = _make_trendy()
    result = walk_forward_analysis(
        data=data,
        strategy_factory=lambda params: _ImmediateLong(),
        param_grid={"dummy": [0]},
        train_months=12,
        test_months=6,
        step_months=6,
    )
    summary = result["summary"]
    assert "regime_conditioned_falsification" in summary
    rcf = summary["regime_conditioned_falsification"]
    assert rcf is not None
    assert set(rcf["regimes"]) == {"bull", "bear", "sideways"}
    assert rcf["n_regimes_evaluated"] == 3

    # Independent recomputation from the pooled record.
    cfg = RegimeConfig()
    labels = detect_trend_regime(
        data["close"], cfg.trend_ma_short, cfg.trend_ma_long,
        cfg.trend_threshold,
    )
    oos = result["oos_returns"]
    aligned = pd.DataFrame({
        "strategy": oos,
        "benchmark": data["close"].pct_change(),
        "regime": labels,
    }).dropna()
    strat_perf = compute_regime_performance(aligned["strategy"], aligned["regime"])
    bench_perf = compute_regime_performance(aligned["benchmark"], aligned["regime"])
    for regime, detail in rcf["regimes"].items():
        assert detail["strategy"]["n_observations"] == (
            strat_perf[regime]["n_observations"]
        )
        assert detail["benchmark"]["n_observations"] == (
            bench_perf[regime]["n_observations"]
        )
        assert detail["strategy"]["sharpe_ratio"] == (
            strat_perf[regime]["sharpe_ratio"]
        )
        assert detail["benchmark"]["sharpe_ratio"] == (
            bench_perf[regime]["sharpe_ratio"]
        )
        # Frictionless always-long == buy-and-hold: strict > never wins.
        assert detail["strategy_beats_benchmark_sharpe"] is False
    assert rcf["n_regimes_won"] == 0
    assert rcf["verdict"] == "NOT SUPPORTED"


def test_cpcv_summary_records_regime_conditioned_falsification():
    data = _make_trendy()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = cpcv_analysis(
            data=data,
            strategy_factory=lambda params: _ImmediateLong(),
            param_grid={"dummy": [0]},
            n_splits=5,
            test_size=0.5,
        )
    summary = result["summary"]
    assert "regime_conditioned_falsification" in summary
    rcf = summary["regime_conditioned_falsification"]
    assert rcf is not None
    assert set(rcf["regimes"]) == {"bull", "bear", "sideways"}
    assert rcf["n_regimes_evaluated"] == 3

    # The pooled CPCV record is the non-contiguous union of fold test
    # windows: shorter than the full panel, monotonic, no duplicate dates.
    oos = result["oos_returns"]
    assert 0 < len(oos) < len(data)
    assert oos.index.is_monotonic_increasing
    assert not oos.index.duplicated().any()

    # Independent recomputation from the pooled record, aligned on the
    # intersection the function uses (never full-length series).
    cfg = RegimeConfig()
    labels = detect_trend_regime(
        data["close"], cfg.trend_ma_short, cfg.trend_ma_long,
        cfg.trend_threshold,
    )
    aligned = pd.DataFrame({
        "strategy": oos,
        "benchmark": data["close"].pct_change(),
        "regime": labels,
    }).dropna()
    strat_perf = compute_regime_performance(aligned["strategy"], aligned["regime"])
    bench_perf = compute_regime_performance(aligned["benchmark"], aligned["regime"])
    for regime, detail in rcf["regimes"].items():
        assert detail["strategy"]["n_observations"] == (
            strat_perf[regime]["n_observations"]
        )
        assert detail["benchmark"]["n_observations"] == (
            bench_perf[regime]["n_observations"]
        )
        assert detail["strategy"]["sharpe_ratio"] == (
            strat_perf[regime]["sharpe_ratio"]
        )
        assert detail["benchmark"]["sharpe_ratio"] == (
            bench_perf[regime]["sharpe_ratio"]
        )
        # Frictionless always-long == buy-and-hold: strict > never wins.
        assert detail["strategy_beats_benchmark_sharpe"] is False
    assert rcf["n_regimes_won"] == 0
    assert rcf["verdict"] == "NOT SUPPORTED"


def test_out_of_sample_summary_records_regime_conditioned_falsification():
    data = _make_trendy()
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = out_of_sample_validation(
            data=data,
            strategy_factory=lambda params: _ImmediateLong(),
            param_grid={"dummy": [0]},
            commission=0.0,
            slippage=0.0,
        )
    summary = result["summary"]
    assert "regime_conditioned_falsification" in summary
    rcf = summary["regime_conditioned_falsification"]
    assert rcf is not None
    # The held-out test window need not contain every regime; the verdict
    # may still not rest on a single evaluable regime.
    assert rcf["n_regimes_evaluated"] >= 2
    assert rcf["n_regimes_evaluated"] == len(rcf["regimes"])

    # The recorded series is the held-out test record: a strict
    # sub-record of the panel (execution warmup drops leading bars),
    # monotonic, no duplicate dates.
    test_returns = result["test_performance"]["test_returns"]
    assert 0 < len(test_returns) < len(data)
    assert test_returns.index.is_monotonic_increasing
    assert not test_returns.index.duplicated().any()
    assert test_returns.index.isin(data.index).all()

    # Independent recomputation from the held-out test record, aligned
    # on the intersection the function uses (never full-length series).
    cfg = RegimeConfig()
    labels = detect_trend_regime(
        data["close"], cfg.trend_ma_short, cfg.trend_ma_long,
        cfg.trend_threshold,
    )
    aligned = pd.DataFrame({
        "strategy": test_returns,
        "benchmark": data["close"].pct_change(),
        "regime": labels,
    }).dropna()
    strat_perf = compute_regime_performance(aligned["strategy"], aligned["regime"])
    bench_perf = compute_regime_performance(aligned["benchmark"], aligned["regime"])
    assert set(rcf["regimes"]) == set(strat_perf)
    for regime, detail in rcf["regimes"].items():
        assert detail["strategy"]["n_observations"] == (
            strat_perf[regime]["n_observations"]
        )
        assert detail["benchmark"]["n_observations"] == (
            bench_perf[regime]["n_observations"]
        )
        assert detail["strategy"]["sharpe_ratio"] == (
            strat_perf[regime]["sharpe_ratio"]
        )
        assert detail["benchmark"]["sharpe_ratio"] == (
            bench_perf[regime]["sharpe_ratio"]
        )
        # Frictionless always-long == buy-and-hold: strict > never wins.
        assert detail["strategy"]["sharpe_ratio"] == (
            detail["benchmark"]["sharpe_ratio"]
        )
        assert detail["strategy_beats_benchmark_sharpe"] is False
    assert rcf["n_regimes_won"] == 0
    assert rcf["verdict"] == "NOT SUPPORTED"


def _mc_run_args():
    class _RunArgs:
        data = "unused.csv"
        symbol = "TEST"
        start = None
        end = None
        validate_point_in_time = False
        point_in_time_strict = False
        lookahead_warning_threshold = None
        multi_symbol = False
        benchmark = None
        benchmark_commission = None
        benchmark_slippage = None
        benchmark_expense_ratio = None
        total_return_benchmark = False
        commission = 0.0
        slippage = 0.0
        latency = 0
        fill_rate = 1.0
        impact_coefficients = None
        impact_coefficient = 0.1
        adv_window = 20
        borrow_costs = None
        borrow_cost = 0.0
        funding_costs = None
        funding_cost = 0.0
        max_participation_rate = None
        max_impact = None
        param_grid = "{}"
        strategy = "sma_crossover"
        regime_impact_coefficients = None
        regime_cost_multipliers = None
        n_trials = None
        panel_pricing = "net-exposure"
        initial_capital = 100_000.0
        n_simulations = 50
        confidence_levels = [0.95]
        block_size = 50
        seed = 0
        latencies = None
        fill_rates = None
        commissions = None
        slippages = None
    return _RunArgs


def _mc_sweep_args():
    class _SweepArgs:
        borrow_cost = 0.0
        funding_cost = 0.0
        commission = 0.0
        slippage = 0.0
        param_grid = "{}"
        strategy = "sma_crossover"
        impact_model = "linear"
        adv_window = 20
        benchmark_cost_is_periodic = False
        panel_pricing = "net-exposure"
        initial_capital = 100_000.0
        max_participation_rate = None
        max_impact = None
        regime_cost_multipliers = None
        latency = 0
        fill_rate = 1.0
        n_trials = None
        n_simulations = 50
        confidence_levels = [0.95]
        block_size = 50
        seed = 0
    return _SweepArgs


def _capture_rcf(cap):
    orig_rcf = walk_forward.regime_conditioned_falsification

    def _rec(strategy_returns, benchmark_returns, regimes, *a, **k):
        cap["strategy"] = strategy_returns
        cap["benchmark"] = benchmark_returns
        cap["regimes"] = regimes
        return orig_rcf(strategy_returns, benchmark_returns, regimes, *a, **k)

    return _rec, orig_rcf


def _assert_mc_rcf_series(data, cap):
    """Assert the captured MC wiring series match the locked definitions.

    Strategy: the base returns record (subset of the first-asset buy-and-
    hold), benchmark: first-asset buy-and-hold (``close.pct_change()``),
    regimes: causal trend labels on the first panel asset's close.
    """
    strat = cap["strategy"]
    bench = cap["benchmark"]
    regs = cap["regimes"]
    pct = data["close"].pct_change()
    # Benchmark is the first-asset buy-and-hold on the full panel.
    assert bench.index.equals(pct.index)
    nonan = pct.dropna()
    assert (bench.reindex(nonan.index).values == nonan.values).all()
    # Regimes are the causal trend labels on the first panel asset's close.
    cfg = RegimeConfig()
    labels = detect_trend_regime(
        data["close"], cfg.trend_ma_short, cfg.trend_ma_long,
        cfg.trend_threshold,
    )
    assert regs.index.equals(labels.index)
    assert (regs.values == labels.values).all()
    # The strategy record is a sub-record of the buy-and-hold: every
    # strategy bar exists in the benchmark.
    assert strat.index.isin(bench.index).all()
    common = strat.index.intersection(pct.dropna().index)
    assert list(strat.index) == list(common)
    # Offline synthetic construction, frictionless always-long: the
    # strategy equals the buy-and-hold on the aligned intersection.
    assert (strat.reindex(common).values == bench.reindex(common).values).all()
    return strat, bench, regs


def _assert_rcf_recomputation(rcf, strat, bench, regs):
    """Independent per-regime recomputation on the aligned intersection."""
    aligned = pd.DataFrame({
        "strategy": strat,
        "benchmark": bench,
        "regime": regs,
    }).dropna()
    strat_perf = compute_regime_performance(aligned["strategy"], aligned["regime"])
    bench_perf = compute_regime_performance(aligned["benchmark"], aligned["regime"])
    assert set(rcf["regimes"]) == set(strat_perf)
    for regime, detail in rcf["regimes"].items():
        assert detail["strategy"]["n_observations"] == (
            strat_perf[regime]["n_observations"]
        )
        assert detail["benchmark"]["n_observations"] == (
            bench_perf[regime]["n_observations"]
        )
        assert detail["strategy"]["sharpe_ratio"] == (
            strat_perf[regime]["sharpe_ratio"]
        )
        assert detail["benchmark"]["sharpe_ratio"] == (
            bench_perf[regime]["sharpe_ratio"]
        )
        assert detail["strategy_beats_benchmark_sharpe"] is False
    assert rcf["n_regimes_won"] == 0
    assert rcf["verdict"] == "NOT SUPPORTED"


def test_run_monte_carlo_summary_records_regime_conditioned_falsification():
    data = _make_trendy()
    cap = {}
    rec, _ = _capture_rcf(cap)
    with mock.patch.object(walk_forward, "regime_conditioned_falsification", rec):
        with mock.patch.object(
            walk_forward, "_make_strategy_factory",
            lambda strategy_type: (lambda params: _ImmediateLong()),
        ):
            with mock.patch.object(
                walk_forward, "_load_and_validate_data",
                return_value=(data, None, None),
            ):
                with tempfile.TemporaryDirectory() as tmpdir:
                    args = _mc_run_args()
                    args.output = tmpdir
                    with contextlib.redirect_stdout(io.StringIO()):
                        rc = run_monte_carlo(args)
                    assert rc == 0
                    mc_path = Path(tmpdir) / "monte_carlo_results.json"
                    assert mc_path.exists()
                    payload = json.loads(mc_path.read_text())
    summary = payload["summary"]
    assert "regime_conditioned_falsification" in summary
    rcf = summary["regime_conditioned_falsification"]
    assert rcf is not None
    assert rcf["n_regimes_evaluated"] >= 2
    strat, bench, regs = _assert_mc_rcf_series(data, cap)
    _assert_rcf_recomputation(rcf, strat, bench, regs)
    # The recorded verdict is the function applied to the captured series.
    assert rcf == regime_conditioned_falsification(strat, bench, regs)


def test_monte_carlo_sweep_helper_records_regime_conditioned_falsification():
    data = _make_trendy()
    cap = {}
    rec, _ = _capture_rcf(cap)
    with mock.patch.object(walk_forward, "regime_conditioned_falsification", rec):
        with mock.patch.object(
            walk_forward, "_make_strategy_factory",
            lambda strategy_type: (lambda params: _ImmediateLong()),
        ):
            row = _monte_carlo_sweep_coefficient(
                _mc_sweep_args(), data, None, False, None, None, 0.0, 0.0,
            )
    assert row is not None
    strat, bench, regs = _assert_mc_rcf_series(data, cap)
    result = regime_conditioned_falsification(strat, bench, regs)
    assert result["n_regimes_evaluated"] >= 2
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["n_regimes_won"] == 0


if __name__ == "__main__":
    _fns = [
        test_supported_when_two_regimes_won,
        test_not_supported_when_only_one_regime_won,
        test_not_supported_when_verdict_would_rest_on_one_evaluated_regime,
        test_unknown_regime_excluded,
        test_misaligned_inputs_align_on_intersection,
        test_handles_none_and_empty_input,
        test_walk_forward_summary_records_regime_conditioned_falsification,
        test_cpcv_summary_records_regime_conditioned_falsification,
        test_out_of_sample_summary_records_regime_conditioned_falsification,
        test_run_monte_carlo_summary_records_regime_conditioned_falsification,
        test_monte_carlo_sweep_helper_records_regime_conditioned_falsification,
    ]
    for _fn in _fns:
        _fn()
    print("ALL TESTS PASSED")
