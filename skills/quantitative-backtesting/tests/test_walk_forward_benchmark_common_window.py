#!/usr/bin/env python3
"""Guard: common-window benchmark diagnostic (§8.5, measurement only).

The paired ``benchmark_total_return`` is inner-joined to each strategy's
realized OOS index, so strategies with different lookbacks/warmups
report benchmark returns over different windows and the headline
numbers are not comparable across classes. ``walk_forward_analysis``
(and, since session 239, ``cpcv_analysis``) now also reports
``benchmark_total_return_common_window`` (plus its
window start/end/``n``) compounded over the *intended* OOS calendar --
the union of the test windows, fixed before any strategy runs -- next
to the paired number. The paired number, and every alpha/beta/DSR
value derived from it, must be unchanged.

These tests use deterministic synthetic stubs (an immediate always-long
strategy and a delayed strategy whose NaN warmup shortens its realized
window) on the same intended windows: the common-window diagnostic
must be identical for both, must differ from the delayed strategy's
paired total, and the paired total must still recompute exactly from
the realized OOS record.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import (  # noqa: E402
    _annualization_factor,
    _benchmark_stats,
    _common_window_benchmark_diagnostic,
    _compute_benchmark_returns,
    _intended_oos_index,
    cpcv_analysis,
    walk_forward_analysis,
)

COMMON_KEYS = [
    "benchmark_total_return_common_window",
    "benchmark_common_window_start",
    "benchmark_common_window_end",
    "benchmark_common_window_n",
]


class _ImmediateLong:
    def generate_signals(self, data):
        return pd.Series(1.0, index=data.index)


class _DelayedLong:
    """Long after a NaN warmup of `warmup` bars (realized window shorter)."""

    def __init__(self, warmup=30):
        self.warmup = warmup

    def generate_signals(self, data):
        signal = pd.Series(np.nan, index=data.index, dtype=float)
        if len(data) > self.warmup:
            signal.iloc[self.warmup:] = 1.0
        return signal


def _make_data(periods=520, seed=42):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2019-01-01", periods=periods, freq="B")
    rets = 0.0005 + rng.normal(0, 0.01, periods)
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


def _make_benchmark(index, seed=7):
    # Steady positive drift: every bar the delayed strategy skips still
    # carries a materially nonzero benchmark return.
    rng = np.random.default_rng(seed)
    rets = 0.002 + rng.normal(0, 0.002, len(index))
    close = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(len(index), 1_000_000),
        },
        index=index,
    )


def _run(factory, data, benchmark):
    return walk_forward_analysis(
        data=data,
        strategy_factory=lambda params: factory(),
        param_grid={"dummy": [0]},
        train_months=12,
        test_months=3,
        step_months=3,
        benchmark=benchmark,
    )


@pytest.fixture(scope="module")
def runs():
    data = _make_data()
    bench = _make_benchmark(data.index)
    immediate = _run(_ImmediateLong, data, bench)
    delayed = _run(lambda: _DelayedLong(30), data, bench)
    return data, bench, immediate, delayed


def test_common_window_identical_across_strategies(runs):
    _, _, immediate, delayed = runs
    s_imm, s_del = immediate["summary"], delayed["summary"]
    for key in COMMON_KEYS:
        assert key in s_imm and key in s_del, key
    # Same intended windows -> identical common-window diagnostic...
    assert s_imm["benchmark_total_return_common_window"] == pytest.approx(
        s_del["benchmark_total_return_common_window"], rel=1e-12
    )
    assert s_imm["benchmark_common_window_start"] == s_del["benchmark_common_window_start"]
    assert s_imm["benchmark_common_window_end"] == s_del["benchmark_common_window_end"]
    assert s_imm["benchmark_common_window_n"] == s_del["benchmark_common_window_n"]
    # ...even though the realized windows (and paired totals) differ:
    # the delayed strategy's NaN warmup drops bars from every window.
    assert len(delayed["oos_returns"]) < len(immediate["oos_returns"])
    assert s_del["benchmark_total_return"] != pytest.approx(
        s_imm["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    # The common window covers the intended calendar, which is longer
    # than any realized record (execution warmup drops bars too).
    assert s_del["benchmark_common_window_n"] > len(delayed["oos_returns"])
    assert s_imm["benchmark_common_window_n"] > len(immediate["oos_returns"])


def test_common_window_differs_from_paired_for_delayed(runs):
    _, _, _, delayed = runs
    s = delayed["summary"]
    assert abs(
        s["benchmark_total_return_common_window"] - s["benchmark_total_return"]
    ) > 0.01


def test_paired_benchmark_total_return_unchanged(runs):
    _, bench, immediate, delayed = runs
    for results in (immediate, delayed):
        summary = results["summary"]
        oos = results["oos_returns"]
        paired = _compute_benchmark_returns(bench, oos)
        expected = _benchmark_stats(oos, paired, _annualization_factor(oos.index))[
            "benchmark_total_return"
        ]
        assert summary["benchmark_total_return"] == pytest.approx(expected, rel=1e-12)


def test_no_benchmark_no_common_window_keys(runs):
    data, _, _, _ = runs
    results = _run(_ImmediateLong, data, None)
    for key in COMMON_KEYS:
        assert key not in results["summary"]


def test_multi_benchmark_common_window_per_benchmark(runs):
    data, bench, immediate, _ = runs
    bench2 = _make_benchmark(data.index, seed=11)
    results = _run(_ImmediateLong, data, [bench, bench2])
    per_bench = results["summary"]["benchmark_total_return_common_window_per_benchmark"]
    assert len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag
    # First benchmark's common-window diagnostic matches the single run.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        immediate["summary"]["benchmark_total_return_common_window"], rel=1e-12
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )


def test_helper_compounds_over_intended_index_only():
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    close = 100 * (1.01 ** np.arange(30))
    bench = pd.DataFrame({"close": close}, index=dates)
    intended = dates[10:20]
    diag = _common_window_benchmark_diagnostic(bench, intended)
    assert diag["benchmark_total_return_common_window"] == pytest.approx(1.01**10 - 1)
    assert diag["benchmark_common_window_start"] == str(dates[10])
    assert diag["benchmark_common_window_end"] == str(dates[19])
    assert diag["benchmark_common_window_n"] == 10


def test_helper_cost_treatment_matches_paired_benchmark_stats():
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    rng = np.random.default_rng(3)
    close = 100 * np.exp(np.cumsum(rng.normal(0.001, 0.01, 60)))
    bench = pd.DataFrame({"close": close}, index=dates)
    intended = dates[15:55]
    bench_returns = bench["close"].pct_change().reindex(intended).dropna()
    ann = _annualization_factor(bench_returns.index)
    for kwargs in (
        {"benchmark_commission": 0.001, "benchmark_slippage": 0.0005},
        {"benchmark_expense_ratio": 0.01},
        {
            "benchmark_commission": 0.001,
            "benchmark_cost_is_periodic": True,
            "benchmark_expense_ratio": 0.005,
        },
    ):
        diag = _common_window_benchmark_diagnostic(bench, intended, **kwargs)
        stats = _benchmark_stats(bench_returns, bench_returns, ann, **kwargs)
        assert diag["benchmark_total_return_common_window"] == pytest.approx(
            stats["benchmark_total_return"], rel=1e-12
        )


def test_helper_none_for_disjoint_or_empty():
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    bench = pd.DataFrame({"close": np.full(10, 100.0)}, index=dates)
    disjoint = pd.date_range("2030-01-01", periods=5, freq="B")
    assert _common_window_benchmark_diagnostic(bench, disjoint) is None
    assert _common_window_benchmark_diagnostic(bench, pd.Index([])) is None


def test_intended_oos_index_is_union_of_test_windows():
    idx_a = pd.date_range("2020-01-01", periods=5, freq="B")
    idx_b = pd.date_range("2020-01-08", periods=5, freq="B")
    periods = [
        {"test_data": pd.DataFrame(index=idx_b)},
        {"test_data": pd.DataFrame(index=idx_a)},
        {"test_data": pd.DataFrame(index=pd.Index([]))},
        {"no_test_data": True},
    ]
    assert list(_intended_oos_index(periods)) == list(idx_a.union(idx_b).sort_values())


# --- CPCV path: same diagnostic on the cpcv_analysis summary -------------
#
# cpcv_analysis previously carried only the paired (realized-window)
# benchmark_total_return, so the cross-class comparability artifact applied
# there exactly as in walk_forward_analysis. The intended calendar is the
# union of the folds' test windows. Note CPCV prepends a short warmup
# history (execution warmup, 2 bars with this stub grid) before slicing
# signals back to the test window, so the delayed stub's 30-bar NaN warmup
# still consumes most of every fold's test window.


def _run_cpcv(factory, data, benchmark):
    return cpcv_analysis(
        data=data,
        strategy_factory=lambda params: factory(),
        param_grid={"dummy": [0]},
        n_splits=5,
        test_size=0.5,
        benchmark=benchmark,
    )


@pytest.fixture(scope="module")
def cpcv_runs():
    data = _make_data()
    bench = _make_benchmark(data.index)
    immediate = _run_cpcv(_ImmediateLong, data, bench)
    delayed = _run_cpcv(lambda: _DelayedLong(30), data, bench)
    return data, bench, immediate, delayed


def test_cpcv_common_window_identical_across_strategies(cpcv_runs):
    _, _, immediate, delayed = cpcv_runs
    s_imm, s_del = immediate["summary"], delayed["summary"]
    for key in COMMON_KEYS:
        assert key in s_imm and key in s_del, key
    # Same folds -> identical common-window diagnostic...
    assert s_imm["benchmark_total_return_common_window"] == pytest.approx(
        s_del["benchmark_total_return_common_window"], rel=1e-12
    )
    assert s_imm["benchmark_common_window_start"] == s_del["benchmark_common_window_start"]
    assert s_imm["benchmark_common_window_end"] == s_del["benchmark_common_window_end"]
    assert s_imm["benchmark_common_window_n"] == s_del["benchmark_common_window_n"]
    # ...even though the realized windows (and paired totals) differ.
    assert len(delayed["oos_returns"]) < len(immediate["oos_returns"])
    assert s_del["benchmark_total_return"] != pytest.approx(
        s_imm["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert abs(
        s_del["benchmark_total_return_common_window"] - s_del["benchmark_total_return"]
    ) > 0.01
    # The common window covers the intended calendar (union of fold test
    # windows), longer than any realized record.
    assert s_del["benchmark_common_window_n"] > len(delayed["oos_returns"])
    assert s_imm["benchmark_common_window_n"] > len(immediate["oos_returns"])


def test_cpcv_paired_benchmark_total_return_unchanged(cpcv_runs):
    _, bench, immediate, delayed = cpcv_runs
    for results in (immediate, delayed):
        summary = results["summary"]
        oos = results["oos_returns"]
        paired = _compute_benchmark_returns(bench, oos)
        expected = _benchmark_stats(oos, paired, _annualization_factor(oos.index))[
            "benchmark_total_return"
        ]
        assert summary["benchmark_total_return"] == pytest.approx(expected, rel=1e-12)


def test_cpcv_no_benchmark_no_common_window_keys(cpcv_runs):
    data, _, _, _ = cpcv_runs
    results = _run_cpcv(_ImmediateLong, data, None)
    for key in COMMON_KEYS:
        assert key not in results["summary"]


def test_cpcv_multi_benchmark_common_window_per_benchmark(cpcv_runs):
    data, bench, immediate, _ = cpcv_runs
    bench2 = _make_benchmark(data.index, seed=11)
    results = _run_cpcv(_ImmediateLong, data, [bench, bench2])
    per_bench = results["summary"]["benchmark_total_return_common_window_per_benchmark"]
    assert len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag
    # First benchmark's common-window diagnostic matches the single run.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        immediate["summary"]["benchmark_total_return_common_window"], rel=1e-12
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
