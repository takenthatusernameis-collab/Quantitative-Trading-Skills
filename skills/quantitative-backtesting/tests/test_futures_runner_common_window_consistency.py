#!/usr/bin/env python3
"""Regression guard for the futures runner's common-OOS-window gate.

A recent change added a common-window benchmark comparison to
scripts/run_benchmark_aware_futures_suite.py but initially did not make the
runner's exit status depend on it. This test drives main() with synthetic
class results (no backtests) and verifies that a divergent or missing shared
window produces a nonzero exit and an explicit FAIL, while an identical shared
window still exits 0 with ALL NOT SUPPORTED.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER = REPO_ROOT / "scripts" / "run_benchmark_aware_futures_suite.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("futures_runner_under_test", RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def runner():
    return _load_runner()


def _make_results(runner, *, divergent=False, missing_window=False):
    dates = pd.date_range("2017-03-31", periods=20, freq="D")
    base = pd.Series(0.001, index=dates)
    results = {}
    for _, _, key, _ in runner.HYPOTHESIS_CLASSES:
        results[key] = {
            "oos_window": dates,
            "benchmark_returns": base.copy(),
            "oos_sharpe": -0.50,
            "total_oos_return": 0.0100,
            "benchmark_total_return": 0.2000,
            "deflated_sharpe_pvalue": 0.9900,
            "alpha_pvalue": 0.8000,
            "verdict": "NOT SUPPORTED",
            "criteria": {},
            "n_trials": 1,
            "n_periods": 1,
            "periods_with_position": 1,
            "error": None,
        }
    if divergent:
        results["carry"]["benchmark_returns"] = base * 1.5 + 0.0001
    if missing_window:
        results["carry"]["oos_window"] = None
    return results


def _run_main(runner, monkeypatch, results):
    module_by_name = {
        module_name: key for _, module_name, key, _ in runner.HYPOTHESIS_CLASSES
    }

    def fake_run_hypothesis_test(module, _param_grid_key):
        return results[module_by_name[module.__name__]]

    monkeypatch.setattr(runner, "run_hypothesis_test", fake_run_hypothesis_test)
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = runner.main()
    return code, stdout.getvalue()


def test_identical_common_window_exits_zero(runner, monkeypatch):
    code, output = _run_main(runner, monkeypatch, _make_results(runner))
    assert code == 0
    assert "ALL NOT SUPPORTED" in output
    assert "Common OOS window: 2017-03-31 to 2017-04-19 (20 bars)" in output


def test_divergent_common_window_fails(runner, monkeypatch):
    code, output = _run_main(
        runner, monkeypatch, _make_results(runner, divergent=True)
    )
    assert code == 1
    assert "FAIL: Common-window benchmark return is not identical across all 5 classes" in output
    assert "ALL NOT SUPPORTED" not in output


def test_missing_common_window_fails(runner, monkeypatch):
    code, output = _run_main(
        runner, monkeypatch, _make_results(runner, missing_window=True)
    )
    assert code == 1
    assert "Common OOS window: unavailable" in output
    assert "FAIL: Common-window benchmark return is not identical" in output