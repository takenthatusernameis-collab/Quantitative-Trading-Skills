#!/usr/bin/env python3
"""Regression guard for the SMA-crossover warmup decomposition identities.

The measurement must emit per-period ``zero_composition`` (forced slow-SMA
warmup bars vs genuine leading flatness) and a protocol-level
``decomposition`` (early/tail/full/cold_full/cold_tail plus alignment
diagnostics). This guard pins the series-level decomposition, the metric
identities, the cold/warm tail tolerance, and the committed JSON against a
fresh run. It is a measurement guard, not a profitability claim.

Tolerances: per-bar cold/warm alignment must be <= 3e-4 plus floating-point
epsilon (the committed maximum is 3.0000000000000003e-4). The pooled
cold_tail and warm_tail are the same post-W bars and agree per bar, but their
metrics can drift by the accumulated per-bar difference; the committed maximum
is <= 0.0015 total return and <= 0.0027 Sharpe, so the guard uses 0.0025 and
0.004 absolute tolerances.
"""
import importlib.util
import json
import math
from pathlib import Path

import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
SCRIPT = SKILLS_DIR / "scripts" / "measure_sma_crossover_warmup_periods.py"
COMMITTED_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"

TAIL_RETURN_TOL = 0.0025
TAIL_SHARPE_TOL = 0.004
ALIGNMENT_MAX_TOL = 3e-4 + 1e-12


def _load_measurement():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_decomposition", SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def measurement():
    return _load_measurement()


@pytest.fixture(scope="module")
def detailed(measurement):
    return measurement.build_output(include_series=True)


def _assert_series_equal(actual, expected, label):
    try:
        pd.testing.assert_series_equal(
            actual.sort_index(),
            expected.sort_index(),
            check_names=False,
            check_exact=True,
        )
    except AssertionError as exc:
        pytest.fail(f"{label}: {exc}")


def test_committed_json_matches_fresh_measurement(detailed):
    committed = json.loads(COMMITTED_JSON.read_text())
    metric_keys = (
        "early",
        "tail",
        "full",
        "cold_full",
        "cold_tail",
        "warm_tail",
        "early_bars",
        "tail_bars",
        "leading_zero_bars_per_period",
        "alignment_max_abs_diff",
        "alignment_later_diff_sum",
        "alignment_later_abs_diff_sum",
        "drop_only_matches_cold_tail",
        "drop_only_vs_warm_sharpe",
        "full_minus_tail_sharpe",
    )
    assert set(committed["protocols"]) == set(detailed["protocols"])
    for name, fresh in detailed["protocols"].items():
        saved = committed["protocols"][name]
        assert saved["cold_start"]["summary"] == fresh["cold_start"]["summary"]
        assert saved["panel_warmup"]["summary"] == fresh["panel_warmup"]["summary"]
        assert saved["delta"] == fresh["delta"]
        assert saved["cold_start"]["per_period"] == fresh["cold_start"]["per_period"]
        assert saved["panel_warmup"]["per_period"] == fresh["panel_warmup"]["per_period"]
        for key in metric_keys:
            assert saved["decomposition"][key] == fresh["decomposition"][key], (name, key)
        assert saved["decomposition"]["drop_only"] == fresh["decomposition"]["cold_tail"]


def test_decomposition_series_and_metric_identities(detailed):
    for name, protocol in detailed["protocols"].items():
        d = protocol["decomposition"]
        _assert_series_equal(
            pd.concat([d["early_returns"], d["tail_returns"]]),
            d["full_returns"],
            f"{name}: full != early + tail",
        )
        _assert_series_equal(
            d["cold_tail_returns"],
            d["drop_only_returns"],
            f"{name}: drop_only != cold_tail",
        )
        _assert_series_equal(
            d["warm_tail_returns"],
            d["tail_returns"],
            f"{name}: warm_tail != tail",
        )
        assert d["full"]["n_bars"] == d["early"]["n_bars"] + d["tail"]["n_bars"]
        assert d["cold_full"]["n_bars"] == d["early_bars"] + d["cold_tail"]["n_bars"]
        assert d["early_bars"] == sum(d["leading_zero_bars_per_period"])
        assert d["tail_bars"] == d["tail"]["n_bars"]
        assert d["drop_only"] == d["cold_tail"]
        assert d["drop_only_matches_cold_tail"] is True
        assert d["drop_only_vs_warm_sharpe"] == (
            d["full"]["sharpe"] - d["cold_tail"]["sharpe"]
        )
        assert d["full_minus_tail_sharpe"] == (
            d["full"]["sharpe"] - d["tail"]["sharpe"]
        )
        assert protocol["delta"]["drop_only_vs_warm_sharpe"] == (
            d["drop_only_vs_warm_sharpe"]
        )


def test_tail_alignment_and_cold_warm_tail_tolerance(detailed):
    for name, protocol in detailed["protocols"].items():
        d = protocol["decomposition"]
        assert d["alignment_max_abs_diff"] <= ALIGNMENT_MAX_TOL
        assert abs(d["alignment_later_diff_sum"]) <= (
            d["alignment_later_abs_diff_sum"] + 1e-12
        )
        assert d["cold_tail"]["n_bars"] == d["warm_tail"]["n_bars"]
        assert math.isclose(
            d["cold_tail"]["total_return"],
            d["warm_tail"]["total_return"],
            rel_tol=0,
            abs_tol=TAIL_RETURN_TOL,
        ), name
        assert math.isclose(
            d["cold_tail"]["sharpe"],
            d["warm_tail"]["sharpe"],
            rel_tol=0,
            abs_tol=TAIL_SHARPE_TOL,
        ), name


def test_zero_composition_forced_vs_genuine(detailed):
    for name, protocol in detailed["protocols"].items():
        for row in protocol["cold_start"]["per_period"]:
            z = row["zero_composition"]
            assert z["forced_sma_warmup_bars"] == 49
            assert z["genuine_flat_bars"] == z["signal_leading_zeros"] - 49
            assert z["slow_sma_defined_at_test_start"] is False
            assert z["fast_sma_defined_at_test_start"] is False
            assert z["train_history_bars"] == 0
            assert row["leading_cold_start_zeros"] == z["signal_leading_zeros"] - 1
        for row in protocol["panel_warmup"]["per_period"]:
            z = row["zero_composition"]
            assert z["forced_sma_warmup_bars"] == 0
            assert z["genuine_flat_bars"] == z["signal_leading_zeros"]
            assert z["slow_sma_defined_at_test_start"] is True
            assert z["fast_sma_defined_at_test_start"] is True
            assert z["train_history_bars"] >= 49
            if z["signal_leading_zeros"] > 0:
                assert row["leading_cold_start_zeros"] == z["signal_leading_zeros"] - 1