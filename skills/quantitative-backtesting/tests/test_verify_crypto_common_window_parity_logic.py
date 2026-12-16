#!/usr/bin/env python3
"""Tests for the pure parity logic of
verify_crypto_common_window_benchmark_parity.py.

These tests use synthetic returns and never execute the five expensive class
backtests; they cover the pass/fail contract of evaluate_parity().
"""
import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

VERIFY_PATH = Path(__file__).parent / "verify_crypto_common_window_benchmark_parity.py"


def _load_verify_module():
    spec = importlib.util.spec_from_file_location(
        "crypto_parity_check_under_test", VERIFY_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def parity():
    return _load_verify_module()


def _result(returns, window=None, verdict="NOT SUPPORTED"):
    if window is None:
        window = pd.date_range("2020-01-01", periods=len(returns), freq="D")
    return {
        "oos_window": window,
        "benchmark_returns": pd.Series(returns, index=window),
        "benchmark_total_return": 0.05,
        "verdict": verdict,
    }


def test_identical_benchmarks_pass(parity):
    expected = ["alpha", "beta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {"alpha": _result(base), "beta": _result(base)},
        {},
        expected,
    )
    assert report["ok"] is True
    assert report["spread"] == 0.0


def test_divergence_beyond_tolerance_fails(parity):
    expected = ["alpha", "beta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {"alpha": _result(base), "beta": _result(base[:-1] + [0.05 + 1e-9])},
        {},
        expected,
    )
    assert report["ok"] is False
    assert any("differ by" in issue for issue in report["issues"])


def test_divergence_within_tolerance_passes(parity):
    expected = ["alpha", "beta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {"alpha": _result(base), "beta": _result(base[:-1] + [0.05 + 1e-13])},
        {},
        expected,
    )
    assert report["ok"] is True


def test_missing_class_fails(parity):
    report = parity.evaluate_parity(
        {"alpha": _result([0.01, 0.02])},
        {},
        ["alpha", "beta"],
    )
    assert report["ok"] is False
    assert any("missing class results" in issue for issue in report["issues"])


def test_empty_oos_window_fails(parity):
    empty_index = pd.Index([])
    report = parity.evaluate_parity(
        {
            "alpha": _result([0.01, 0.02]),
            "beta": _result([], window=empty_index),
        },
        {},
        ["alpha", "beta"],
    )
    assert report["ok"] is False
    assert any("common OOS window is empty" in issue for issue in report["issues"])


def test_execution_error_fails(parity):
    report = parity.evaluate_parity(
        {"alpha": _result([0.01, 0.02]), "beta": _result([0.01, 0.02])},
        {"gamma": RuntimeError("boom")},
        ["alpha", "beta", "gamma"],
    )
    assert report["ok"] is False
    assert any("execution failed" in issue for issue in report["issues"])


def test_supported_verdict_fails(parity):
    report = parity.evaluate_parity(
        {
            "alpha": _result([0.01, 0.02]),
            "beta": _result([0.01, 0.02], verdict="SUPPORTED"),
        },
        {},
        ["alpha", "beta"],
    )
    assert report["ok"] is False
    assert any("non-NOT-SUPPORTED verdict" in issue for issue in report["issues"])


def test_non_finite_benchmark_return_fails(parity):
    # An infinite benchmark return compounds to inf and must fail the parity check.
    report = parity.evaluate_parity(
        {
            "alpha": _result([0.01, 0.02, 0.03, 0.04, 0.05]),
            "beta": _result([math.inf] * 5),
        },
        {},
        ["alpha", "beta"],
    )
    assert report["ok"] is False
    assert any("non-finite" in issue for issue in report["issues"])


def test_empty_class_registry_fails(parity):
    report = parity.evaluate_parity({}, {}, [])
    assert report["ok"] is False
    assert report["issues"] == ["no expected classes configured"]
