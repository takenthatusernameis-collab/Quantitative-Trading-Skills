#!/usr/bin/env python3
"""Tests for the pure parity logic of
verify_etf_common_window_benchmark_parity.py.

These tests use synthetic returns and never execute the four expensive class
backtests; they cover the pass/fail contract of evaluate_parity(), including
the explicitly not-implemented Carry stub.
"""
import importlib.util
import math
from pathlib import Path

import pandas as pd
import pytest

VERIFY_PATH = Path(__file__).parent / "verify_etf_common_window_benchmark_parity.py"


def _load_verify_module():
    spec = importlib.util.spec_from_file_location(
        "parity_check_under_test", VERIFY_PATH
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def parity():
    return _load_verify_module()


def _result(returns, window=None, verdict="NOT SUPPORTED", not_implemented=False):
    if window is None:
        window = pd.date_range("2020-01-01", periods=len(returns), freq="D")
    return {
        "oos_window": window,
        "benchmark_returns": pd.Series(returns, index=window) if returns is not None else None,
        "benchmark_total_return": None if not_implemented else 0.05,
        "verdict": verdict,
        "not_implemented": not_implemented,
        "oos_sharpe": None if not_implemented else 0.1,
        "total_oos_return": None if not_implemented else 0.2,
        "deflated_sharpe_pvalue": None if not_implemented else 0.9,
        "alpha_pvalue": None if not_implemented else 0.9,
    }


def _not_implemented_result():
    return _result([], window=None, verdict="NOT IMPLEMENTED", not_implemented=True)


def test_identical_benchmarks_pass(parity):
    expected = ["alpha", "beta", "gamma", "delta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {k: _result(base) for k in expected},
        {},
        expected,
    )
    assert report["ok"] is True
    assert report["spread"] == 0.0
    assert report["common_window"] is not None


def test_divergence_beyond_tolerance_fails(parity):
    expected = ["alpha", "beta", "gamma", "delta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {
            "alpha": _result(base),
            "beta": _result(base[:-1] + [0.05 + 1e-9]),
            "gamma": _result(base),
            "delta": _result(base),
        },
        {},
        expected,
    )
    assert report["ok"] is False
    assert any("differ by" in issue for issue in report["issues"])


def test_divergence_within_tolerance_passes(parity):
    expected = ["alpha", "beta", "gamma", "delta"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    report = parity.evaluate_parity(
        {
            "alpha": _result(base),
            "beta": _result(base[:-1] + [0.05 + 1e-13]),
            "gamma": _result(base),
            "delta": _result(base),
        },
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


def test_empty_common_window_fails(parity):
    alpha_window = pd.date_range("2020-01-01", periods=5, freq="D")
    beta_window = pd.date_range("2021-01-01", periods=5, freq="D")
    report = parity.evaluate_parity(
        {
            "alpha": _result([0.01] * 5, window=alpha_window),
            "beta": _result([0.01] * 5, window=beta_window),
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
    assert any("not NOT SUPPORTED" in issue for issue in report["issues"])


def test_non_finite_benchmark_return_fails(parity):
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


def test_allowed_not_implemented_class_is_excluded(parity):
    expected = ["alpha", "beta", "gamma", "delta", "carry"]
    base = [0.01, 0.02, 0.03, 0.04, 0.05]
    results = {k: _result(base) for k in expected[:4]}
    results["carry"] = _not_implemented_result()
    report = parity.evaluate_parity(
        results,
        {},
        expected,
        not_implemented_classes=frozenset({"carry"}),
    )
    assert report["ok"] is True
    assert sorted(report["implemented_classes"]) == ["alpha", "beta", "delta", "gamma"]
    assert report["not_implemented_classes"] == ["carry"]
    assert report["spread"] == 0.0


def test_not_implemented_class_not_allowed_fails(parity):
    expected = ["alpha", "beta", "carry"]
    base = [0.01, 0.02, 0.03]
    report = parity.evaluate_parity(
        {"alpha": _result(base), "beta": _result(base), "carry": _not_implemented_result()},
        {},
        expected,
    )
    assert report["ok"] is False
    assert any("not an allowed not-implemented class" in issue for issue in report["issues"])


def test_not_implemented_with_fabricated_metrics_fails(parity):
    expected = ["alpha", "beta", "carry"]
    base = [0.01, 0.02, 0.03]
    stub = _not_implemented_result()
    stub["oos_sharpe"] = -1.0
    stub["total_oos_return"] = -0.1
    stub["benchmark_total_return"] = 0.0
    stub["alpha_pvalue"] = 1.0
    report = parity.evaluate_parity(
        {"alpha": _result(base), "beta": _result(base), "carry": stub},
        {},
        expected,
        not_implemented_classes=frozenset({"carry"}),
    )
    assert report["ok"] is False
    assert any("fabricated metrics" in issue for issue in report["issues"])


def test_all_not_implemented_fails(parity):
    report = parity.evaluate_parity(
        {"carry": _not_implemented_result()},
        {},
        ["carry"],
        not_implemented_classes=frozenset({"carry"}),
    )
    assert report["ok"] is False
    assert any("no implemented" in issue for issue in report["issues"])