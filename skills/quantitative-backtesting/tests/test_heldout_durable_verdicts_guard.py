#!/usr/bin/env python3
"""Regression guard for the durable held-out verdict artifacts.

The held-out evaluation (session 410) records one JSON per family under
``skills/quantitative-backtesting/results/`` with the family, parameters,
verdict, pre-registered criteria, and metrics. This guard pins the recorded
verdicts and the economic facts that make them honest, and proves the checker
rejects mutated records (SUPPORTED verdict, flipped criterion, sign-flipped
Sharpe/alpha, altered trial count, or a nondeterministic timestamp field).

It does not re-run the held-out evaluation and executes no backtests; it reads
the committed artifacts and the gate logic in the evaluation module.

Run with: python3 -m pytest tests/test_heldout_durable_verdicts_guard.py -q
"""

import copy
import importlib.util
import json
import math
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = SKILLS_DIR / "results"
HELDOUT_TEST_PATH = SKILLS_DIR / "tests" / "test_heldout_evaluation_top2_families.py"

ARTIFACTS = {
    "dual_momentum": RESULTS_DIR / "heldout_dual_momentum.json",
    "zscore_mean_reversion": RESULTS_DIR / "heldout_zscore_mean_reversion.json",
}

CRITERIA_KEYS = (
    "oos_sharpe_gt_zero",
    "oos_total_return_gt_benchmark",
    "deflated_sharpe_pvalue_lt_0.10",
    "benchmark_alpha_pvalue_lt_0.05",
)

TOP_LEVEL_KEYS = {"criteria", "family", "metrics", "params", "verdict"}

FORBIDDEN_KEY_FRAGMENTS = ("elapsed", "timestamp", "generated_at", "created_at", "wall_clock")

EXPECTED = {
    "dual_momentum": {
        "verdict": "NOT SUPPORTED",
        "criteria": {
            "oos_sharpe_gt_zero": True,
            "oos_total_return_gt_benchmark": False,
            "deflated_sharpe_pvalue_lt_0.10": False,
            "benchmark_alpha_pvalue_lt_0.05": True,
        },
        "facts": {
            "oos_sharpe": (0.353502991366815, 1e-9),
            "total_oos_return": (0.048673807383437184, 1e-9),
            "deflated_sharpe_pvalue": (0.5036397531957465, 1e-9),
            "alpha": (0.0410713259685019, 1e-9),
            "n_observations": (247, 0),
            "n_trials": (2, 0),
        },
    },
    "zscore_mean_reversion": {
        "verdict": "NOT SUPPORTED",
        "criteria": {
            "oos_sharpe_gt_zero": False,
            "oos_total_return_gt_benchmark": False,
            "deflated_sharpe_pvalue_lt_0.10": False,
            "benchmark_alpha_pvalue_lt_0.05": False,
        },
        "facts": {
            "oos_sharpe": (-0.6644322879756331, 1e-9),
            "total_oos_return": (-0.03211559463100777, 1e-9),
            "deflated_sharpe_pvalue": (0.861951407915972, 1e-9),
            "alpha": (-0.04218523048579547, 1e-9),
            "n_observations": (247, 0),
            "n_trials": (6, 0),
        },
    },
}


def _load_artifact(family):
    path = ARTIFACTS[family]
    assert path.exists(), f"held-out artifact missing: {path}"
    return json.loads(path.read_text())


def _assert_record(record, family):
    expected = EXPECTED[family]

    assert set(record) == TOP_LEVEL_KEYS, (
        f"{family}: top-level keys {sorted(record)} != {sorted(TOP_LEVEL_KEYS)}"
    )
    assert record["family"] == family, f"{family}: family mismatch"
    assert record["verdict"] == expected["verdict"], (
        f"{family}: verdict {record['verdict']!r} != {expected['verdict']!r}"
    )
    assert set(record["criteria"]) == set(CRITERIA_KEYS), (
        f"{family}: criteria keys {sorted(record['criteria'])} != {sorted(CRITERIA_KEYS)}"
    )
    assert record["criteria"] == expected["criteria"], (
        f"{family}: criteria {record['criteria']} != {expected['criteria']}"
    )

    for key, (value, tol) in expected["facts"].items():
        assert key in record["metrics"], f"{family}: missing metric {key}"
        actual = record["metrics"][key]
        if tol == 0:
            assert actual == value, f"{family}: {key} {actual!r} != {value!r}"
        else:
            assert math.isclose(actual, value, rel_tol=tol, abs_tol=0.0), (
                f"{family}: {key} {actual!r} != {value!r} (rel_tol={tol})"
            )

    for key in record["metrics"]:
        lowered = key.lower()
        assert not any(fragment in lowered for fragment in FORBIDDEN_KEY_FRAGMENTS), (
            f"{family}: nondeterministic metric key {key!r}"
        )

    if family == "dual_momentum":
        assert record["metrics"]["alpha"] > 0.0
        assert record["metrics"]["alpha_pvalue"] < 0.05
        assert record["metrics"]["deflated_sharpe_pvalue"] >= 0.10
        assert record["metrics"]["total_oos_return"] < record["metrics"]["benchmark_total_return"]
    else:
        assert record["metrics"]["oos_sharpe"] < 0.0
        assert record["metrics"]["alpha"] < 0.0
        assert record["metrics"]["deflated_sharpe_pvalue"] >= 0.10
        assert record["metrics"]["total_oos_return"] < record["metrics"]["benchmark_total_return"]


def _load_heldout_module():
    spec = importlib.util.spec_from_file_location("heldout_guard_subject", HELDOUT_TEST_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_artifacts_exist_with_expected_families_and_verdicts():
    for family in ARTIFACTS:
        record = _load_artifact(family)
        assert record["family"] == family
        assert record["verdict"] == "NOT SUPPORTED"


def test_dual_momentum_record_is_honestly_not_supported():
    _assert_record(_load_artifact("dual_momentum"), "dual_momentum")


def test_zscore_record_is_honestly_not_supported():
    _assert_record(_load_artifact("zscore_mean_reversion"), "zscore_mean_reversion")


@pytest.mark.parametrize(
    "mutate",
    [
        lambda record: record.update(verdict="SUPPORTED"),
        lambda record: record["criteria"].__setitem__("oos_sharpe_gt_zero", False),
        lambda record: record["metrics"].__setitem__("oos_sharpe", -1.0),
        lambda record: record["metrics"].__setitem__("n_trials", 999),
        lambda record: record["metrics"].__setitem__("elapsed_s", 0.0),
    ],
)
def test_guard_rejects_mutated_dual_momentum_record(mutate):
    record = copy.deepcopy(_load_artifact("dual_momentum"))
    mutate(record)
    with pytest.raises(AssertionError):
        _assert_record(record, "dual_momentum")


@pytest.mark.parametrize(
    "mutate",
    [
        lambda record: record.update(verdict="SUPPORTED"),
        lambda record: record["criteria"].__setitem__("benchmark_alpha_pvalue_lt_0.05", True),
        lambda record: record["metrics"].__setitem__("oos_sharpe", 1.0),
        lambda record: record["metrics"].__setitem__("alpha", 0.5),
        lambda record: record["metrics"].__setitem__("n_observations", 246),
    ],
)
def test_guard_rejects_mutated_zscore_record(mutate):
    record = copy.deepcopy(_load_artifact("zscore_mean_reversion"))
    mutate(record)
    with pytest.raises(AssertionError):
        _assert_record(record, "zscore_mean_reversion")


def test_heldout_gate_requires_explicit_opt_in(monkeypatch):
    module = _load_heldout_module()
    monkeypatch.delenv("QUANT_ALLOW_HELDOUT", raising=False)
    assert module._check_heldout_gate() is not None
    monkeypatch.setenv("QUANT_ALLOW_HELDOUT", "0")
    assert module._check_heldout_gate() is not None
    monkeypatch.setenv("QUANT_ALLOW_HELDOUT", "1")
    assert module._check_heldout_gate() is None