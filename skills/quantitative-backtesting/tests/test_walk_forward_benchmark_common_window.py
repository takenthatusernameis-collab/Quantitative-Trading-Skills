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

Since session 239 ``cpcv_analysis`` carries it too, and since session
240 ``out_of_sample_validation`` does: there the intended calendar is
the single held-out test window (``test_data.index``, fixed by the
chronological split), the single-benchmark keys land in
``test_performance`` next to the paired stats, and the list branch
carries the per-benchmark list in the summary next to
``benchmark_metrics``.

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
    _benchmark_stats_with_splits,
    _common_window_benchmark_diagnostic,
    _compute_benchmark_returns,
    _intended_oos_index,
    cpcv_analysis,
    out_of_sample_validation,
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


# --- Out-of-sample-validation path: same diagnostic on the final test ----
#
# out_of_sample_validation previously carried only the paired (realized
# test-window) benchmark_total_return in test_performance, so the
# cross-class comparability artifact applied there exactly as in
# walk_forward_analysis / cpcv_analysis. The intended calendar is the
# single held-out test window's index, fixed by the chronological split
# before the selected strategy runs. The test phase runs the selected
# strategy on test_data alone (no prepended warmup history), so the
# delayed stub's 30-bar NaN warmup shortens its realized test record
# directly while the validation phase (walk-forward periods with their
# own warmup history) still selects a parameter for it.


def _run_oos(factory, data, benchmark):
    return out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: factory(),
        param_grid={"dummy": [0]},
        benchmark=benchmark,
    )


@pytest.fixture(scope="module")
def oos_runs():
    data = _make_data()
    bench = _make_benchmark(data.index)
    immediate = _run_oos(_ImmediateLong, data, bench)
    delayed = _run_oos(lambda: _DelayedLong(30), data, bench)
    return data, bench, immediate, delayed


def test_oos_common_window_identical_across_strategies(oos_runs):
    data, bench, immediate, delayed = oos_runs
    for results in (immediate, delayed):
        assert results["selected_params"] is not None
    tp_imm, tp_del = immediate["test_performance"], delayed["test_performance"]
    for key in COMMON_KEYS:
        assert key in tp_imm and key in tp_del, key
    # Same split -> identical common-window diagnostic in test_performance...
    assert tp_imm["benchmark_total_return_common_window"] == pytest.approx(
        tp_del["benchmark_total_return_common_window"], rel=1e-12
    )
    assert tp_imm["benchmark_common_window_start"] == tp_del["benchmark_common_window_start"]
    assert tp_imm["benchmark_common_window_end"] == tp_del["benchmark_common_window_end"]
    assert tp_imm["benchmark_common_window_n"] == tp_del["benchmark_common_window_n"]
    # ...and on the summary / test_benchmark surfaces that mirror the
    # paired stats.
    for results in (immediate, delayed):
        for surface in (results["summary"], results["test_benchmark"]):
            assert surface["benchmark_total_return_common_window"] == pytest.approx(
                tp_imm["benchmark_total_return_common_window"], rel=1e-12
            )
    # The intended calendar is the held-out test window itself: the
    # diagnostic recomputes exactly from the helper over that index,
    # and covers every bar of it.
    split = immediate["train_val_test_split"]
    intended = data.loc[split["test_start"]:split["test_end"]].index
    expected = _common_window_benchmark_diagnostic(bench, intended)
    assert tp_imm["benchmark_total_return_common_window"] == pytest.approx(
        expected["benchmark_total_return_common_window"], rel=1e-12
    )
    assert tp_imm["benchmark_common_window_n"] == len(intended) == split["test_size"]
    # ...even though the realized test records (and paired totals) differ:
    # the delayed stub's NaN warmup drops bars from the test window.
    assert len(tp_del["test_returns"]) < len(tp_imm["test_returns"])
    assert tp_del["benchmark_total_return"] != pytest.approx(
        tp_imm["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert abs(
        tp_del["benchmark_total_return_common_window"] - tp_del["benchmark_total_return"]
    ) > 0.01
    assert tp_del["benchmark_common_window_n"] > len(tp_del["test_returns"])
    assert tp_imm["benchmark_common_window_n"] > len(tp_imm["test_returns"])


def test_oos_paired_benchmark_total_return_unchanged(oos_runs):
    _, bench, immediate, delayed = oos_runs
    for results in (immediate, delayed):
        tp = results["test_performance"]
        test_returns = tp["test_returns"]
        paired = _compute_benchmark_returns(bench, test_returns)
        expected = _benchmark_stats(
            test_returns, paired, _annualization_factor(test_returns.index)
        )["benchmark_total_return"]
        assert tp["benchmark_total_return"] == pytest.approx(expected, rel=1e-12)
        assert results["summary"]["benchmark_total_return"] == pytest.approx(
            expected, rel=1e-12
        )


def test_oos_no_benchmark_no_common_window_keys(oos_runs):
    data, _, _, _ = oos_runs
    results = _run_oos(_ImmediateLong, data, None)
    for key in COMMON_KEYS:
        assert key not in results["test_performance"]
        assert key not in results["summary"]


def test_oos_multi_benchmark_common_window_per_benchmark(oos_runs):
    data, bench, immediate, _ = oos_runs
    bench2 = _make_benchmark(data.index, seed=11)
    results = _run_oos(_ImmediateLong, data, [bench, bench2])
    per_bench = results["summary"][
        "benchmark_total_return_common_window_per_benchmark"
    ]
    assert len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag
    # First benchmark's common-window diagnostic matches the single run.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        immediate["test_performance"]["benchmark_total_return_common_window"],
        rel=1e-12,
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Identical for the delayed stub on the same split, list branch too.
    delayed_list = _run_oos(lambda: _DelayedLong(30), data, [bench, bench2])
    assert delayed_list["summary"][
        "benchmark_total_return_common_window_per_benchmark"
    ] == per_bench


# --- splits-boundary convention audit (session 241) -------------------
#
# Reproduced probe (session 239's setup): a split-bearing benchmark
# (zero `splits` column) with `close = 100 * 1.01^k`, strategy returns
# on the intended window. On aligned inputs (realized index ==
# intended calendar) the paired number -- via `_benchmark_stats_with_splits`
# with the split-bearing benchmark data (the paired-splits path) and via
# `_benchmark_stats` without the `splits` column (the paired-non-splits
# path) -- equals the common-window diagnostic, for both window
# positions. The session-239 numbers (paired 0.47412 = 1.01^39 - 1
# with n=39 vs common 0.48886 = 1.01^40 - 1 with n=40) are reproduced
# only when the intended calendar passed to the common diagnostic is
# offset one bar from the realized record.


def _growth_bench(n=50, with_splits=True, split_at=None):
    dates = pd.date_range("2020-01-01", periods=n, freq="B")
    close = 100.0 * (1.01 ** np.arange(n))
    bench = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=dates,
    )
    if with_splits or split_at is not None:
        bench["splits"] = 0.0
    if split_at is not None:
        bench.iloc[split_at, bench.columns.get_loc("splits")] = 2.0
    return bench


def _growth_paired_total(bench, intended, with_splits):
    strategy_returns = pd.Series(0.01, index=intended)
    benchmark_returns = _compute_benchmark_returns(bench, strategy_returns)
    if with_splits:
        stats = _benchmark_stats_with_splits(
            strategy_returns,
            benchmark_returns,
            _annualization_factor(strategy_returns.index),
            benchmark_data=bench,
        )
    else:
        stats = _benchmark_stats(
            strategy_returns,
            benchmark_returns,
            _annualization_factor(strategy_returns.index),
        )
    return stats["benchmark_total_return"]


@pytest.mark.parametrize("lo,hi", [(0, 40), (10, 50)])
def test_split_benchmark_aligned_paired_equals_common(lo, hi):
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    intended = dates[lo:hi]
    bench_split = _growth_bench(with_splits=True)
    bench_plain = _growth_bench(with_splits=False)
    paired_split = _growth_paired_total(bench_split, intended, True)
    paired_plain = _growth_paired_total(bench_plain, intended, False)
    diag = _common_window_benchmark_diagnostic(bench_split, intended)
    n_expected = len(intended) - (1 if lo == 0 else 0)
    assert paired_split == pytest.approx(1.01**n_expected - 1)
    assert paired_plain == pytest.approx(paired_split, rel=1e-12)
    assert diag is not None
    assert diag["benchmark_total_return_common_window"] == pytest.approx(
        paired_split, rel=1e-12
    )
    assert diag["benchmark_common_window_n"] == n_expected
    if lo == 0:
        assert diag["benchmark_common_window_start"] == str(intended[1])
        assert diag["benchmark_common_window_end"] == str(intended[-1])
    else:
        assert diag["benchmark_common_window_start"] == str(intended[0])
        assert diag["benchmark_common_window_end"] == str(intended[-1])


@pytest.mark.parametrize(
    "lo,hi,expected_split,expected_plain,expected_n",
    [
        # Window wholly after the bar-20 split: adjustment rescales only
        # pre-split bars, so every return inside the window is 1.01%
        # on both paths and split-adjusted == plain == common.
        (25, 45, 1.01**20 - 1, 1.01**20 - 1, 20),
        # Window spanning the split: adjustment divides pre-split closes
        # by 2 (split-date close taken as already post-split), so the
        # split-date gross return is 2.02 against 1.01 elsewhere and the
        # split-adjusted product is 2 * 1.01^39; the plain (no-splits)
        # path ignores the column and compounds the continuous geometric
        # close to 1.01^39 - 1. Series-head bar (k=0) is NaN-dropped.
        (0, 40, 2 * 1.01**39 - 1, 1.01**39 - 1, 39),
    ],
)
def test_real_split_benchmark_aligned_paired_equals_common(
    lo, hi, expected_split, expected_plain, expected_n
):
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    intended = dates[lo:hi]
    bench_split = _growth_bench(with_splits=True, split_at=20)
    bench_plain = _growth_bench(with_splits=False)
    assert bench_split["splits"].iloc[20] == 2.0
    assert int((bench_split["splits"] != 0).sum()) == 1
    paired_split = _growth_paired_total(bench_split, intended, True)
    paired_plain = _growth_paired_total(bench_plain, intended, False)
    diag_split = _common_window_benchmark_diagnostic(bench_split, intended)
    diag_plain = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert paired_split == pytest.approx(expected_split, rel=1e-12)
    assert paired_plain == pytest.approx(expected_plain, rel=1e-12)
    assert diag_split is not None and diag_plain is not None
    assert diag_split["benchmark_total_return_common_window"] == pytest.approx(
        paired_split, rel=1e-12
    )
    assert diag_plain["benchmark_total_return_common_window"] == pytest.approx(
        paired_plain, rel=1e-12
    )
    assert diag_split["benchmark_common_window_n"] == expected_n
    assert diag_plain["benchmark_common_window_n"] == expected_n
    expected_start = intended[1] if lo == 0 else intended[0]
    for diag in (diag_split, diag_plain):
        assert diag["benchmark_common_window_start"] == str(expected_start)
        assert diag["benchmark_common_window_end"] == str(intended[-1])
    if lo == 0:
        # Spanning window: split adjustment materially changes the total.
        assert paired_split != pytest.approx(paired_plain, rel=1e-9, abs=1e-9)
        assert diag_split["benchmark_total_return_common_window"] != pytest.approx(
            diag_plain["benchmark_total_return_common_window"],
            rel=1e-9,
            abs=1e-9,
        )
        assert paired_split == pytest.approx(1.9482450170, rel=1e-9)
        assert paired_plain == pytest.approx(0.4741225085, rel=1e-9)
    else:
        assert paired_split == pytest.approx(0.2201900399, rel=1e-9)


def test_session_239_numbers_reproduced_by_intended_offset():
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    bench_split = _growth_bench(with_splits=True)
    realized = dates[0:40]
    strategy_returns = pd.Series(0.01, index=realized)
    benchmark_returns = _compute_benchmark_returns(bench_split, strategy_returns)
    stats = _benchmark_stats_with_splits(
        strategy_returns,
        benchmark_returns,
        _annualization_factor(strategy_returns.index),
        benchmark_data=bench_split,
    )
    assert stats["benchmark_total_return"] == pytest.approx(1.01**39 - 1)
    for intended in (dates[0:41], dates[1:41]):
        diag = _common_window_benchmark_diagnostic(bench_split, intended)
        assert diag is not None
        assert diag["benchmark_total_return_common_window"] == pytest.approx(
            1.01**40 - 1
        )
        assert diag["benchmark_common_window_n"] == 40


def test_oos_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    bench = _growth_bench(len(data), with_splits=True)
    results = _run_oos(_ImmediateLong, data, bench)
    tp = results["test_performance"]
    for key in COMMON_KEYS:
        assert key in tp, key
    split = results["train_val_test_split"]
    intended = data.loc[split["test_start"]:split["test_end"]].index
    expected = _common_window_benchmark_diagnostic(bench, intended)
    assert expected is not None
    for key in COMMON_KEYS:
        if key in ("benchmark_total_return_common_window",):
            assert tp[key] == pytest.approx(expected[key], rel=1e-12)
        else:
            assert tp[key] == expected[key]


# Aggregate-path real-split pin (session 243): same construction as the
# helper-level pin above, but through out_of_sample_validation, with the
# benchmark built on data.index explicitly. (Building it via
# _growth_bench(len(data), split_at=...) would misalign the dates --
# _growth_bench starts 2020-01-01, _make_data 2019-01-01 -- and mask the
# split effect; see session 242's discarded probe.)


def test_oos_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench["splits"] = 0.0
    bench.iloc[421, bench.columns.get_loc("splits")] = 2.0
    results = _run_oos(_ImmediateLong, data, bench)
    tp = results["test_performance"]
    for key in COMMON_KEYS:
        assert key in tp, key
    split = results["train_val_test_split"]
    intended = data.loc[split["test_start"]:split["test_end"]].index
    expected = _common_window_benchmark_diagnostic(bench, intended)
    assert expected is not None
    assert tp["benchmark_total_return_common_window"] == pytest.approx(
        expected["benchmark_total_return_common_window"], rel=1e-12
    )
    assert tp["benchmark_common_window_n"] == 104
    assert tp["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**104 - 1, rel=1e-9
    )
    # plain helper over same intended index differs
    bench_plain = bench.drop(columns=["splits"]).copy()
    # reconstruct without splits column but same close
    plain_helper = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert plain_helper is not None
    assert tp["benchmark_total_return_common_window"] != pytest.approx(
        plain_helper["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    assert plain_helper["benchmark_total_return_common_window"] == pytest.approx(
        1.01**104 - 1, rel=1e-9
    )
    assert tp["benchmark_common_window_start"] == str(intended[0])
    assert tp["benchmark_common_window_end"] == str(intended[-1])
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert tp[key] == pytest.approx(expected[key], rel=1e-12)
        else:
            assert tp[key] == expected[key]
    # (c) Paired total over the realized test record recomputes via the
    # splits path. The realized record is shorter than the intended
    # window (102 bars vs 104: execution warmup drops the first test
    # bars), but it still spans the bar-421 split, so the paired total
    # is 2 * 1.01^102 - 1 -- split-adjusted, yet != common (different n).
    test_returns = tp["test_returns"]
    assert len(test_returns) == 102
    paired = _compute_benchmark_returns(bench, test_returns)
    expected_paired = _benchmark_stats_with_splits(
        test_returns,
        paired,
        _annualization_factor(test_returns.index),
        benchmark_data=bench,
    )["benchmark_total_return"]
    assert tp["benchmark_total_return"] == pytest.approx(expected_paired, rel=1e-12)
    assert tp["benchmark_total_return"] == pytest.approx(2 * 1.01**102 - 1, rel=1e-9)
    paired_plain = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired = _benchmark_stats(
        test_returns, paired_plain, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert plain_paired == pytest.approx(1.01**102 - 1, rel=1e-9)
    assert tp["benchmark_total_return"] != pytest.approx(
        plain_paired, rel=1e-9, abs=1e-9
    )
    assert tp["benchmark_total_return"] != pytest.approx(
        tp["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )


# Aggregate-path real-split pin for the walk_forward_analysis path
# (counterpart of the session-243 OOS real-split pin): the aggregate
# common-window diagnostic must recompute from
# `_common_window_benchmark_diagnostic(bench, intended)` with the
# benchmark built on data.index explicitly and one split bar strictly
# interior to the walk-forward intended OOS union.
def test_wf_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench["splits"] = 0.0
    bench_plain = bench.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the walk-forward test windows).
    results = _run(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results["periods"])
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended union.
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench.iloc[split_pos, bench.columns.get_loc("splits")] = 2.0
    results = _run(_ImmediateLong, data, bench)
    for key in COMMON_KEYS:
        assert key in results["summary"], key
    s = results["summary"]
    expected = _common_window_benchmark_diagnostic(bench, intended)
    assert expected is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert s[key] == pytest.approx(expected[key], rel=1e-12)
        else:
            assert s[key] == expected[key]
    n_expected = expected["benchmark_common_window_n"]
    assert expected["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n_expected - 1, rel=1e-9
    )
    plain_helper = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert plain_helper is not None
    assert plain_helper["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n_expected - 1, rel=1e-9
    )
    assert expected["benchmark_total_return_common_window"] != pytest.approx(
        plain_helper["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # (c) Paired total over the realized OOS record recomputes via the
    # splits path. The realized record is shorter than the intended
    # union (execution warmup drops the leading bars) but still spans
    # the split bar, so the paired total is split-adjusted with n =
    # len(realized) while the common total uses n = n_expected.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n_expected
    paired = _compute_benchmark_returns(bench, test_returns)
    expected_paired = _benchmark_stats_with_splits(
        test_returns,
        paired,
        _annualization_factor(test_returns.index),
        benchmark_data=bench,
    )["benchmark_total_return"]
    assert s["benchmark_total_return"] == pytest.approx(expected_paired, rel=1e-12)
    assert s["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired_plain = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired = _benchmark_stats(
        test_returns, paired_plain, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert plain_paired == pytest.approx(1.01**len(test_returns) - 1, rel=1e-9)
    assert s["benchmark_total_return"] != pytest.approx(
        plain_paired, rel=1e-9, abs=1e-9
    )
    assert s["benchmark_total_return"] != pytest.approx(
        s["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )


# Aggregate-path real-split pin for the cpcv_analysis path (session
# 245; last of the three aggregate paths, after the session-243 OOS
# and session-244 walk-forward pins): the aggregate common-window
# diagnostic must recompute from
# `_common_window_benchmark_diagnostic(bench, intended)` with the
# benchmark built on data.index explicitly and one split bar strictly
# interior to the CPCV intended OOS union. Note CPCV's result key is
# `folds`, not `periods`.
def test_cpcv_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench["splits"] = 0.0
    bench_plain = bench.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the CPCV fold test windows: 260 dates at
    # positions 0-467, non-contiguous across the fold groups).
    results = _run_cpcv(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results["folds"])
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended union (median
    # intended position, bar 234 in the probed construction).
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench.iloc[split_pos, bench.columns.get_loc("splits")] = 2.0
    results = _run_cpcv(_ImmediateLong, data, bench)
    for key in COMMON_KEYS:
        assert key in results["summary"], key
    s = results["summary"]
    expected = _common_window_benchmark_diagnostic(bench, intended)
    assert expected is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert s[key] == pytest.approx(expected[key], rel=1e-12)
        else:
            assert s[key] == expected[key]
    n_expected = expected["benchmark_common_window_n"]
    assert expected["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n_expected - 1, rel=1e-9
    )
    plain_helper = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert plain_helper is not None
    assert plain_helper["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n_expected - 1, rel=1e-9
    )
    assert expected["benchmark_total_return_common_window"] != pytest.approx(
        plain_helper["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # (c) Paired total over the realized OOS record recomputes via the
    # splits path. The probed construction: helper n=259 (the
    # series-head intended bar at position 0 is NaN-dropped by
    # pct_change, so the helper start is the second intended bar --
    # assert start/end/n against the helper's own fields above, not
    # against intended[0] blindly) and realized n=250 (execution
    # warmup), still spanning the split bar, so the paired total is
    # split-adjusted with n = len(realized) while the common total
    # uses n = n_expected. Paired != common by window length, not by
    # any boundary asymmetry.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n_expected
    paired = _compute_benchmark_returns(bench, test_returns)
    expected_paired = _benchmark_stats_with_splits(
        test_returns,
        paired,
        _annualization_factor(test_returns.index),
        benchmark_data=bench,
    )["benchmark_total_return"]
    assert s["benchmark_total_return"] == pytest.approx(expected_paired, rel=1e-12)
    assert s["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired_plain = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired = _benchmark_stats(
        test_returns, paired_plain, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert plain_paired == pytest.approx(1.01**len(test_returns) - 1, rel=1e-9)
    assert s["benchmark_total_return"] != pytest.approx(
        plain_paired, rel=1e-9, abs=1e-9
    )
    assert s["benchmark_total_return"] != pytest.approx(
        s["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )


# Aggregate-path real-split pin for the walk_forward_analysis
# multi-benchmark (list) branch (session 246): no list-branch test carried a
# real `splits` bar before this; the list branch was common-window-pinned
# only with split-free `_make_benchmark` benchmarks.
def test_wf_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the walk-forward test windows).
    results_plain = _run(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results_plain["periods"])
    pos = [data.index.get_loc(d) for d in intended]
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark WF run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    assert s["multiple_benchmarks"] is True
    assert s["benchmark_count"] == 2

    # (c) Paired (list-branch benchmark_metrics) recomputes via splits/plain.
    # Probed construction: helper n=196 (= len(intended); intended starts
    # at bar 261, so no series-head pct_change drop) and realized n=190
    # (execution warmup), still spanning the split bar (median intended
    # position, bar 359 in the probed construction -- derived above,
    # not hardcoded), so paired != common by window length, not by any
    # boundary-bar asymmetry.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )


# Aggregate-path real-split pin for the cpcv_analysis multi-benchmark
# (list) branch (session 247): counterpart of the session-246 WF list
# pin and the session-245 CPCV single-benchmark pin. No CPCV list-branch
# test carried a real `splits` bar before this; the list branch was
# common-window-pinned only with split-free `_make_benchmark` benchmarks.
def test_cpcv_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the CPCV fold test windows; CPCV's result key is
    # `folds`, not `periods`). Do not hardcode the split bar.
    results_plain = _run_cpcv(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results_plain["folds"])
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended union (median
    # intended position, bar 234 in the probed construction).
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run_cpcv(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    # Assert start/end/n against the helper's own fields, NOT against
    # intended[0]: the helper NaN-drops the series-head intended bar
    # (position 0), so helper start is the second intended bar.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark CPCV run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    assert s["multiple_benchmarks"] is True
    assert s["benchmark_count"] == 2

    # (c) Paired (list-branch benchmark_metrics) recomputes via splits/plain.
    # Probed construction: helper n=259 (intended 260 dates at positions
    # 0-467, non-contiguous; series-head bar NaN-dropped) and realized
    # n=250 (execution warmup), still spanning the split bar, so paired
    # != common by window length (250 vs 259), not by any boundary-bar
    # asymmetry -- both carry the split factor 2.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )


# Aggregate-path real-split pin for the out_of_sample_validation
# multi-benchmark (list) branch (session 248): counterpart of the
# session-246 WF list and session-247 CPCV list pins, and the last
# unpinned aggregate list cell in §8.5. No OOS list-branch test carried
# a real `splits` bar before this; the list branch was common-window-pinned
# only with split-free `_make_benchmark` benchmarks. The OOS list surface
# lives only on `summary` (`benchmark_count`, `benchmark_metrics`,
# `benchmark_total_return_common_window_per_benchmark`,
# `multiple_benchmarks`); `test_performance` carries neither, and
# `test_benchmark` is a list in the list branch (probed session 248).
# The split bar is derived in-test (median intended position of the
# held-out test window) rather than hardcoded.
def test_oos_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First plain run to locate the intended held-out test window
    # (data.loc[test_start:test_end].index, as the existing OOS pins do).
    results_plain = _run_oos(_ImmediateLong, data, bench_plain)
    split = results_plain["train_val_test_split"]
    intended = data.loc[split["test_start"]:split["test_end"]].index
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended test window (median
    # intended position, bar 468 in the probed construction -- derived,
    # not hardcoded; differs from the single OOS pin's hardcoded bar 421).
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run_oos(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run_oos(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    # Assert start/end/n against the helper's own fields.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark OOS run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )

    # (c) Paired (list-branch benchmark_metrics) recomputes via
    # splits/plain over the realized test record
    # (results["test_performance"]["test_returns"]; OOS has no top-level
    # `oos_returns` key). Probed construction: helper n=104 (== len(intended);
    # intended starts at bar 416, so no series-head pct_change drop) and
    # realized n=102 (execution warmup), still spanning the split bar,
    # so paired != common by window length, not by any boundary-bar
    # asymmetry -- both carry the split factor 2.
    test_returns = results["test_performance"]["test_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )


def test_cpcv_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the walk-forward test windows).
    results_plain = _run_cpcv(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results_plain["folds"])
    pos = [data.index.get_loc(d) for d in intended]
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run_cpcv(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark WF run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    assert s["multiple_benchmarks"] is True
    assert s["benchmark_count"] == 2

    # (c) Paired (list-branch benchmark_metrics) recomputes via splits/plain.
    # Probed construction: helper n=196 (= len(intended); intended starts
    # at bar 261, so no series-head pct_change drop) and realized n=190
    # (execution warmup), still spanning the split bar (median intended
    # position, bar 359 in the probed construction -- derived above,
    # not hardcoded), so paired != common by window length, not by any
    # boundary-bar asymmetry.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )


# Aggregate-path real-split pin for the cpcv_analysis multi-benchmark
# (list) branch (session 247): counterpart of the session-246 WF list
# pin and the session-245 CPCV single-benchmark pin. No CPCV list-branch
# test carried a real `splits` bar before this; the list branch was
# common-window-pinned only with split-free `_make_benchmark` benchmarks.
def test_cpcv_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First probe run without the split to locate the intended OOS
    # union (union of the CPCV fold test windows; CPCV's result key is
    # `folds`, not `periods`). Do not hardcode the split bar.
    results_plain = _run_cpcv(_ImmediateLong, data, bench_plain)
    intended = _intended_oos_index(results_plain["folds"])
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended union (median
    # intended position, bar 234 in the probed construction).
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run_cpcv(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run_cpcv(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    # Assert start/end/n against the helper's own fields, NOT against
    # intended[0]: the helper NaN-drops the series-head intended bar
    # (position 0), so helper start is the second intended bar.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark CPCV run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    assert s["multiple_benchmarks"] is True
    assert s["benchmark_count"] == 2

    # (c) Paired (list-branch benchmark_metrics) recomputes via splits/plain.
    # Probed construction: helper n=259 (intended 260 dates at positions
    # 0-467, non-contiguous; series-head bar NaN-dropped) and realized
    # n=250 (execution warmup), still spanning the split bar, so paired
    # != common by window length (250 vs 259), not by any boundary-bar
    # asymmetry -- both carry the split factor 2.
    test_returns = results["oos_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )


# Aggregate-path real-split pin for the out_of_sample_validation
# multi-benchmark (list) branch (session 248): counterpart of the
# session-246 WF list and session-247 CPCV list pins, and the last
# unpinned aggregate list cell in §8.5. No OOS list-branch test carried
# a real `splits` bar before this; the list branch was common-window-pinned
# only with split-free `_make_benchmark` benchmarks. The OOS list surface
# lives only on `summary` (`benchmark_count`, `benchmark_metrics`,
# `benchmark_total_return_common_window_per_benchmark`,
# `multiple_benchmarks`); `test_performance` carries neither, and
# `test_benchmark` is a list in the list branch (probed session 248).
# The split bar is derived in-test (median intended position of the
# held-out test window) rather than hardcoded.
def test_oos_list_real_split_benchmark_common_recomputes_from_helper():
    data = _make_data()
    n = len(data)
    close = 100.0 * (1.01 ** np.arange(n))
    bench_split = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.001,
            "low": close * 0.999,
            "close": close,
            "volume": np.full(n, 1000),
        },
        index=data.index,
    )
    bench_split["splits"] = 0.0
    bench_plain = bench_split.drop(columns=["splits"]).copy()
    # First plain run to locate the intended held-out test window
    # (data.loc[test_start:test_end].index, as the existing OOS pins do).
    results_plain = _run_oos(_ImmediateLong, data, bench_plain)
    split = results_plain["train_val_test_split"]
    intended = data.loc[split["test_start"]:split["test_end"]].index
    pos = [data.index.get_loc(d) for d in intended]
    # Split bar strictly interior to the intended test window (median
    # intended position, bar 468 in the probed construction -- derived,
    # not hardcoded; differs from the single OOS pin's hardcoded bar 421).
    split_pos = pos[len(pos) // 2]
    assert pos[0] < split_pos < pos[-1]
    bench_split.iloc[split_pos, bench_split.columns.get_loc("splits")] = 2.0

    # Single-benchmark reference run for entry-0 parity.
    single = _run_oos(_ImmediateLong, data, bench_split)
    si = single["summary"]

    # List-branch run.
    results = _run_oos(_ImmediateLong, data, [bench_split, bench_plain])
    s = results["summary"]
    per_bench = s["benchmark_total_return_common_window_per_benchmark"]
    assert isinstance(per_bench, list) and len(per_bench) == 2
    for diag in per_bench:
        assert diag is not None
        for key in COMMON_KEYS:
            assert key in diag, key

    # (b) entry 0 recomputes from the split helper; entry 1 from plain.
    # Assert start/end/n against the helper's own fields.
    expected0 = _common_window_benchmark_diagnostic(bench_split, intended)
    expected1 = _common_window_benchmark_diagnostic(bench_plain, intended)
    assert expected0 is not None and expected1 is not None
    for key in COMMON_KEYS:
        if key == "benchmark_total_return_common_window":
            assert per_bench[0][key] == pytest.approx(expected0[key], rel=1e-12)
            assert per_bench[1][key] == pytest.approx(expected1[key], rel=1e-12)
        else:
            assert per_bench[0][key] == expected0[key]
            assert per_bench[1][key] == expected1[key]
    # Parity with the single-benchmark OOS run's common total.
    assert per_bench[0]["benchmark_total_return_common_window"] == pytest.approx(
        si["benchmark_total_return_common_window"], rel=1e-12
    )
    n0 = expected0["benchmark_common_window_n"]
    assert expected1["benchmark_common_window_n"] == n0
    assert expected0["benchmark_total_return_common_window"] == pytest.approx(
        2 * 1.01**n0 - 1, rel=1e-9
    )
    assert expected1["benchmark_total_return_common_window"] == pytest.approx(
        1.01**n0 - 1, rel=1e-9
    )
    assert per_bench[0]["benchmark_total_return_common_window"] != pytest.approx(
        per_bench[1]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )

    # (c) Paired (list-branch benchmark_metrics) recomputes via
    # splits/plain over the realized test record
    # (results["test_performance"]["test_returns"]; OOS has no top-level
    # `oos_returns` key). Probed construction: helper n=104 (== len(intended);
    # intended starts at bar 416, so no series-head pct_change drop) and
    # realized n=102 (execution warmup), still spanning the split bar,
    # so paired != common by window length, not by any boundary-bar
    # asymmetry -- both carry the split factor 2.
    test_returns = results["test_performance"]["test_returns"]
    assert len(test_returns) < n0
    bm = s["benchmark_metrics"]
    assert isinstance(bm, list) and len(bm) == 2
    paired0 = _compute_benchmark_returns(bench_split, test_returns)
    exp_paired0 = _benchmark_stats_with_splits(
        test_returns,
        paired0,
        _annualization_factor(test_returns.index),
        benchmark_data=bench_split,
    )["benchmark_total_return"]
    assert bm[0]["benchmark_total_return"] == pytest.approx(exp_paired0, rel=1e-12)
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        2 * 1.01**len(test_returns) - 1, rel=1e-9
    )
    paired1 = _compute_benchmark_returns(bench_plain, test_returns)
    plain_paired1 = _benchmark_stats(
        test_returns, paired1, _annualization_factor(test_returns.index)
    )["benchmark_total_return"]
    assert bm[1]["benchmark_total_return"] == pytest.approx(plain_paired1, rel=1e-12)
    assert bm[1]["benchmark_total_return"] == pytest.approx(
        1.01**len(test_returns) - 1, rel=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        plain_paired1, rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        bm[1]["benchmark_total_return"], rel=1e-9, abs=1e-9
    )
    assert bm[0]["benchmark_total_return"] != pytest.approx(
        per_bench[0]["benchmark_total_return_common_window"], rel=1e-9, abs=1e-9
    )
    # Parity with single-benchmark paired total for split bench.
    assert bm[0]["benchmark_total_return"] == pytest.approx(
        si["benchmark_total_return"], rel=1e-12
    )
