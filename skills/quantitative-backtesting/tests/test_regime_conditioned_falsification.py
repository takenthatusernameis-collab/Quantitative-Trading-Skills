#!/usr/bin/env python3
"""Guards for regime-conditioned falsification (§8.4, measurement only).

``regime_conditioned_falsification`` compares strategy vs benchmark Sharpe
*within* each market regime on the same aligned record and issues a
verdict under the pre-registered criterion (>= 2 regimes won and >= 2
regimes evaluable; ``METHODOLOGICAL_PREREGISTRATION_REGIME_CONDITIONED_
FALSIFICATION.md``). ``walk_forward_analysis`` records it in the summary
from the pooled OOS record, as does ``cpcv_analysis`` from the pooled
(non-contiguous) fold-union OOS record, and ``out_of_sample_validation``
from the held-out test record (``test_returns``). Neither changes any
existing number.

Offline, synthetic constructions only; no live network, no held-out data.
"""

import contextlib
import io
import sys
from pathlib import Path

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
from walk_forward import cpcv_analysis, out_of_sample_validation, walk_forward_analysis  # noqa: E402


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
    ]
    for _fn in _fns:
        _fn()
    print("ALL TESTS PASSED")
