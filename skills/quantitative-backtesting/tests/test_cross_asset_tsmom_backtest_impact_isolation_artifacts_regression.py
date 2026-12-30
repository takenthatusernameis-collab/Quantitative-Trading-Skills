#!/usr/bin/env python3
"""Regression guard: the pre-registered cross-asset TSMOM backtest-impact isolation.

``results/cross_asset_tsmom_backtest_impact_isolation/record.json`` and
``summary.md`` recompute the walk-forward at each of the nine impact arms'
own ``(impact_coefficient, max_impact)`` on the three committed real panels and
compare every frozen path with the completed fixed-backtest sensitivity record.
Arm A5 (0.10 / 5 bps) must reproduce the committed base JSON.

This guard pins:

- the overall/per-class ISOLATION ROBUST or ISOLATION SENSITIVE verdicts, their
  checks, and the absence/presence of a first failure;
- the locked design (9 arms x 3 classes = 27 pairs), TSMOM grid, walk-forward
  windows, costs, capacity parameters, fixed-sensitivity record path, and the
  frozen comparison tolerance/fields;
- all 27 arm comparisons recomputed from the recorded isolation arms against
  the fixed sensitivity record, including the first mismatch path and the full
  mismatch list;
- arm A5's reproduction of ``results/cross_asset_tsmom_capacity_hypothesis.json``
  per class;
- that every criterion flag is recomputed from the recorded isolation metrics and
  thresholds, that impact binds in every arm, that no arm would support the
  hypothesis, that monotonicity holds within each class, and that the per-class
  and overall decision logic follows the frozen rule;
- that the example CLI reproduces both committed outputs byte-for-byte in a clean
  temporary working directory (full 27-arm re-run; this test is intentionally
  slow because every arm recomputes a walk-forward).

Read-only with respect to committed artifacts: the CLI subprocess writes only
under pytest's temporary directory.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_backtest_impact_isolation.py"
)
FIXED_SENSITIVITY = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_impact_sensitivity"
    / "record.json"
)
BASE_RESULT = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
RECORD = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_backtest_impact_isolation"
    / "record.json"
)
SUMMARY = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_backtest_impact_isolation"
    / "summary.md"
)

IMPACT_GRID = {
    "A1": (0.05, 0.0003),
    "A2": (0.05, 0.0005),
    "A3": (0.05, 0.0010),
    "A4": (0.10, 0.0003),
    "A5": (0.10, 0.0005),
    "A6": (0.10, 0.0010),
    "A7": (0.20, 0.0003),
    "A8": (0.20, 0.0005),
    "A9": (0.20, 0.0010),
}
BASELINE_ARM = "A5"
PARTICIPATION_LEVELS = (0.05, 0.10, 0.15, 0.20)

CLASS_THRESHOLDS = {
    "sector_etf": {
        "final_capacity": 50_000_000,
        "oos_min_capacity": 25_000_000,
        "trend_min_to_median": 0.5,
        "book_final_capacity": 50_000_000,
        "book_oos_min_capacity": 25_000_000,
    },
    "index_etf": {
        "final_capacity": 100_000_000,
        "oos_min_capacity": 50_000_000,
        "trend_min_to_median": 0.5,
        "book_final_capacity": 100_000_000,
        "book_oos_min_capacity": 50_000_000,
    },
    "largecap": {
        "final_capacity": 100_000_000,
        "oos_min_capacity": 50_000_000,
        "trend_min_to_median": 0.5,
        "book_final_capacity": 100_000_000,
        "book_oos_min_capacity": 50_000_000,
    },
}

CLASS_BASE = {
    "sector_etf": {
        "binding_asset": "XLB",
        "n_assets": 9,
        "oos_sharpe": 0.10113978862546957,
        "final_capacity": 18_944_128.66339919,
        "oos_min_capacity": 11_040_227.833068822,
        "trend_ratio": 0.7904602608446366,
        "final_capacity_book": 17_743_166.508083723,
        "oos_min_capacity_book": 4_498_262.74579525,
        "book_n_periods": 350,
        "impact_capacity": 18_945_256.290105343,
        "participation_capacity": 378_905_125.80210686,
    },
    "index_etf": {
        "binding_asset": "VNQ",
        "n_assets": 6,
        "oos_sharpe": 0.19844286992984236,
        "final_capacity": 9_848_204.526100246,
        "oos_min_capacity": 9_333_752.540032282,
        "trend_ratio": 0.6916010905697475,
        "final_capacity_book": 30_270_154.404035572,
        "oos_min_capacity_book": 5_727_831.299454117,
        "book_n_periods": 258,
        "impact_capacity": 9_848_790.728750609,
        "participation_capacity": 196_975_814.57501224,
    },
    "largecap": {
        "binding_asset": "PG",
        "n_assets": 10,
        "oos_sharpe": 0.7985598835991359,
        "final_capacity": 79_523_076.40587622,
        "oos_min_capacity": 28_619_168.707373656,
        "trend_ratio": 0.6026379112281315,
        "final_capacity_book": 56_258_625.74301147,
        "oos_min_capacity_book": 14_629_562.288227078,
        "book_n_periods": 376,
        "impact_capacity": 79_527_809.92232895,
        "participation_capacity": 1_590_556_198.446579,
    },
}


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_runner():
    spec = importlib.util.spec_from_file_location("isolation_runner_under_test", RUNNER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def runner():
    return _load_runner()


@pytest.fixture(scope="module")
def record() -> dict:
    return _load_json(RECORD)


@pytest.fixture(scope="module")
def fixed() -> dict:
    return _load_json(FIXED_SENSITIVITY)


@pytest.fixture(scope="module")
def baseline() -> dict:
    return _load_json(BASE_RESULT)


def _finite(value) -> bool:
    if value is None:
        return False
    try:
        return float(value) == float(value) and abs(float(value)) != float("inf")
    except (TypeError, ValueError):
        return False


def _recompute_arm_checks(arm: dict, thresholds: dict) -> dict:
    ca = arm["capacity_analysis"]
    detail = ca["full_panel_capacity_detail"]
    final = ca["final_capacity"]
    oos_min = ca["oos_min_capacity"]
    trend = ca["capacity_trend"]["min_to_median_ratio"]
    final_book = ca["final_capacity_book"]
    oos_min_book = ca["oos_min_capacity_book"]

    impact_cap = detail.get("impact_capacity")
    participation_cap = detail.get("participation_capacity")
    c2 = (
        impact_cap is not None
        and participation_cap is not None
        and _finite(impact_cap)
        and _finite(participation_cap)
        and float(impact_cap) < float(participation_cap)
    )
    c3 = _finite(final) and float(final) <= thresholds["final_capacity"]
    c4 = _finite(oos_min) and float(oos_min) <= thresholds["oos_min_capacity"]
    c5 = _finite(trend) and float(trend) > thresholds["trend_min_to_median"]
    c6 = _finite(final_book) and float(final_book) <= thresholds["book_final_capacity"]
    c7 = _finite(oos_min_book) and float(oos_min_book) <= thresholds["book_oos_min_capacity"]
    c8 = (not c3) and (not c4) and bool(c5) and (not c6) and (not c7)

    return {
        "c2_impact_binds": bool(c2),
        "c3_final_at_or_below_threshold": bool(c3),
        "c4_oos_min_at_or_below_threshold": bool(c4),
        "c5_trend_above_min": bool(c5),
        "c6_book_final_at_or_below_threshold": bool(c6),
        "c7_book_oos_min_at_or_below_threshold": bool(c7),
        "c8_would_support_all_five": bool(c8),
    }


def _expected_baselines(base: dict) -> dict:
    baselines = {}
    for asset_class, entry in base["asset_classes"].items():
        ca = entry["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        baselines[asset_class] = {
            "final_capacity": ca["final_capacity"],
            "oos_min_capacity": ca["oos_min_capacity"],
            "trend_ratio": ca["capacity_trend"]["min_to_median_ratio"],
            "final_capacity_book": ca["final_capacity_book"],
            "oos_min_capacity_book": ca["oos_min_capacity_book"],
            "book_trend_n_periods": ca["capacity_book_trend"]["n_periods"],
            "oos_sharpe": entry["walk_forward"]["oos_sharpe"],
            "n_periods": entry["walk_forward"]["n_periods"],
            "binding_asset": detail["binding_asset"],
            "impact_capacity": detail["impact_capacity"],
            "participation_capacity": detail["participation_capacity"],
        }
    return baselines


def _fixed_arm_map(fixed: dict) -> dict:
    return {
        (asset_class, arm_id): arm
        for asset_class, res in fixed["asset_classes"].items()
        for arm_id, arm in res["arms"].items()
    }


def test_record_structure_and_locked_design(record: dict, fixed: dict, baseline: dict, runner) -> None:
    assert record["stopped_before_grid"] is False
    assert record["pre_registration"] == (
        "PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md"
    )
    assert record["base_experiment"] == "results/cross_asset_tsmom_capacity_hypothesis.json"
    assert record["fixed_sensitivity_record"] == (
        "results/cross_asset_tsmom_impact_sensitivity/record.json"
    )
    assert record["fixed_sensitivity_verdict"] == fixed["overall_verdict"] == "ROBUST"
    assert record["committed_base_verdict"] == baseline["overall_verdict"] == "NOT SUPPORTED"

    comparison = record["comparison"]
    assert comparison["fixed_record"] == (
        "results/cross_asset_tsmom_impact_sensitivity/record.json"
    )
    assert comparison["tolerance"] == {"rtol": 1e-12, "atol": 1e-9}
    assert comparison["null_policy"].startswith("None equals None")
    assert [
        (item["group"], item["fields"])
        for item in comparison["compared_fields"]
    ] == runner.COMPARED_FIELDS
    assert comparison["n_arm_pairs"] == 27
    assert comparison["all_arms_match"] == all(
        arm["isolation_comparison"]["match"] for arm in record["arms"]
    )

    assert record["grid"] == fixed["grid"]
    assert record["fixed_parameters"] == fixed["fixed_parameters"]
    assert record["data"] == fixed["data"]
    assert record["isolation_design"] == {
        "walk_forward_recomputed_per_arm": True,
        "fixed_walk_forward_parameters": {
            "impact_coefficient": 0.10,
            "max_impact": 0.0005,
        },
        "non_book_capacity_recomputed_at_arm_params": True,
        "book_capacity_from_per_arm_walk_forward": True,
    }

    assert set(record["asset_classes"]) == set(CLASS_THRESHOLDS)
    assert len(record["arms"]) == 27
    assert len({(arm["asset_class"], arm["arm_id"]) for arm in record["arms"]}) == 27

    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        assert res["thresholds"] == thresholds
        assert list(res["arms"]) == list(IMPACT_GRID)
        assert set(res["checks"]) == {
            "c1_a5_reproduces_base_json",
            "c2_impact_binds_every_arm",
            "c3_no_arm_would_support",
            "c4_monotonicity",
            "c5_all_arms_match_fixed_record",
        }
        assert res["verdict"] in ("ISOLATION ROBUST", "ISOLATION SENSITIVE")
        assert res["first_failure"] == next(
            (name for name, ok in res["checks"].items() if not ok), None
        )
        assert (res["verdict"] == "ISOLATION ROBUST") == (res["first_failure"] is None)
        assert res["monotonicity"]["c5_monotonicity"] is True
        for arm_id, (coef, max_impact) in IMPACT_GRID.items():
            arm = res["arms"][arm_id]
            assert arm["is_baseline"] is (arm_id == BASELINE_ARM)
            assert arm["impact_coefficient"] == coef
            assert arm["max_impact"] == max_impact
            assert arm["max_impact_bps"] == max_impact * 1e4
            assert arm["capacity_analysis"]["capacity_parameters"][
                "impact_coefficient"
            ] == coef
            assert arm["capacity_analysis"]["capacity_parameters"]["max_impact"] == max_impact
            assert arm["capacity_analysis"]["capacity_parameters"][
                "max_participation_rate"
            ] == 0.10
            assert [row["max_participation_rate"] for row in arm["participation_sensitivity_sweep"]] == list(PARTICIPATION_LEVELS)

    assert set(record["overall_checks"]) == {
        "c1_all_classes_a5_reproduce_base_json",
        "c2_all_classes_impact_bind",
        "c3_no_class_arm_would_support",
        "c4_all_classes_monotonic",
        "c5_all_arms_match_fixed_record",
    }
    assert record["overall_first_failure"] == next(
        (name for name, ok in record["overall_checks"].items() if not ok), None
    )
    assert (record["overall_isolation_verdict"] == "ISOLATION ROBUST") == (
        record["overall_first_failure"] is None
    )


def test_a5_reproduces_committed_base_json(record: dict, baseline: dict, runner) -> None:
    expected_baselines = _expected_baselines(baseline)
    for asset_class, spec in CLASS_BASE.items():
        committed = baseline["asset_classes"][asset_class]
        ca = committed["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        arm = record["asset_classes"][asset_class]["arms"][BASELINE_ARM]
        arm_ca = arm["capacity_analysis"]
        arm_detail = arm_ca["full_panel_capacity_detail"]

        assert arm["is_baseline"] is True
        assert arm["checks"]["c1_baseline_reproduces_base_json"] is True
        assert arm["baseline_reproduction"]["reproduced"] is True
        assert arm["baseline_reproduction"]["mismatches"] == []

        recomputed = runner.sens._baseline_reproduction(
            arm, expected_baselines[asset_class]
        )
        assert recomputed["reproduced"] is True
        assert recomputed["mismatches"] == []

        assert arm_ca["final_capacity"] == spec["final_capacity"]
        assert arm_ca["oos_min_capacity"] == spec["oos_min_capacity"]
        assert arm_ca["capacity_trend"]["min_to_median_ratio"] == spec["trend_ratio"]
        assert arm_ca["final_capacity_book"] == spec["final_capacity_book"]
        assert arm_ca["oos_min_capacity_book"] == spec["oos_min_capacity_book"]
        assert arm_ca["capacity_book_trend"]["n_periods"] == spec["book_n_periods"]
        assert arm["walk_forward"]["oos_sharpe"] == spec["oos_sharpe"]
        assert arm["walk_forward"]["n_periods"] == committed["walk_forward"]["n_periods"] == 9
        assert arm_detail["binding_asset"] == spec["binding_asset"]
        assert arm_detail["n_assets"] == spec["n_assets"]
        assert arm_detail["impact_capacity"] == spec["impact_capacity"]
        assert arm_detail["participation_capacity"] == spec["participation_capacity"]
        assert arm_detail["estimated_capacity"] == ca["final_capacity"]
        assert ca["final_capacity"] == arm_ca["final_capacity"]
        assert ca["oos_min_capacity"] == arm_ca["oos_min_capacity"]
        assert ca["capacity_trend"]["min_to_median_ratio"] == arm_ca["capacity_trend"][
            "min_to_median_ratio"
        ]
        assert ca["final_capacity_book"] == arm_ca["final_capacity_book"]
        assert ca["oos_min_capacity_book"] == arm_ca["oos_min_capacity_book"]


def test_all_arm_comparisons_recomputed(record: dict, fixed: dict, runner) -> None:
    fixed_map = _fixed_arm_map(fixed)
    for arm in record["arms"]:
        fixed_arm = fixed_map[(arm["asset_class"], arm["arm_id"])]
        mismatches = runner._compare_arms(arm, fixed_arm)
        comparison = arm["isolation_comparison"]
        assert comparison["match"] == (not mismatches), (
            arm["asset_class"],
            arm["arm_id"],
            comparison["first_mismatch"],
        )
        assert comparison["first_mismatch"] == (
            mismatches[0]["path"] if mismatches else None
        )
        assert comparison["mismatches"] == mismatches

    assert record["comparison"]["all_arms_match"] == all(
        arm["isolation_comparison"]["match"] for arm in record["arms"]
    )


def test_criteria_recomputed_from_isolation_arms(record: dict) -> None:
    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        for arm_id, arm in res["arms"].items():
            recomputed = _recompute_arm_checks(arm, thresholds)
            for key, value in recomputed.items():
                assert arm["checks"][key] is value, (asset_class, arm_id, key)
            if arm_id == BASELINE_ARM:
                assert arm["checks"]["c1_baseline_reproduces_base_json"] is True
                assert arm["baseline_reproduction"]["reproduced"] is True
            else:
                assert arm["checks"]["c1_baseline_reproduces_base_json"] is None

        assert res["checks"]["c2_impact_binds_every_arm"] == all(
            arm["checks"]["c2_impact_binds"] for arm in res["arms"].values()
        )
        assert res["checks"]["c3_no_arm_would_support"] == all(
            not arm["checks"]["c8_would_support_all_five"]
            for arm in res["arms"].values()
        )
        assert res["checks"]["c4_monotonicity"] is res["monotonicity"]["c5_monotonicity"]
        assert res["checks"]["c5_all_arms_match_fixed_record"] == all(
            arm["isolation_comparison"]["match"] for arm in res["arms"].values()
        )
        assert res["checks"]["c1_a5_reproduces_base_json"] is (
            res["arms"][BASELINE_ARM]["checks"]["c1_baseline_reproduces_base_json"]
        )


def test_decision_rule_recomputed(record: dict) -> None:
    for asset_class, res in record["asset_classes"].items():
        recomputed = {
            "c1_a5_reproduces_base_json": res["arms"][BASELINE_ARM]["checks"][
                "c1_baseline_reproduces_base_json"
            ],
            "c2_impact_binds_every_arm": all(
                arm["checks"]["c2_impact_binds"] for arm in res["arms"].values()
            ),
            "c3_no_arm_would_support": all(
                not arm["checks"]["c8_would_support_all_five"]
                for arm in res["arms"].values()
            ),
            "c4_monotonicity": res["monotonicity"]["c5_monotonicity"],
            "c5_all_arms_match_fixed_record": all(
                arm["isolation_comparison"]["match"]
                for arm in res["arms"].values()
            ),
        }
        assert res["checks"] == recomputed, asset_class
        assert res["first_failure"] == next(
            (name for name, ok in recomputed.items() if not ok), None
        ), asset_class
        assert res["verdict"] == (
            "ISOLATION ROBUST" if res["first_failure"] is None else "ISOLATION SENSITIVE"
        )

    recomputed_overall = {
        "c1_all_classes_a5_reproduce_base_json": all(
            res["checks"]["c1_a5_reproduces_base_json"]
            for res in record["asset_classes"].values()
        ),
        "c2_all_classes_impact_bind": all(
            res["checks"]["c2_impact_binds_every_arm"]
            for res in record["asset_classes"].values()
        ),
        "c3_no_class_arm_would_support": all(
            res["checks"]["c3_no_arm_would_support"]
            for res in record["asset_classes"].values()
        ),
        "c4_all_classes_monotonic": all(
            res["checks"]["c4_monotonicity"]
            for res in record["asset_classes"].values()
        ),
        "c5_all_arms_match_fixed_record": all(
            res["checks"]["c5_all_arms_match_fixed_record"]
            for res in record["asset_classes"].values()
        ),
    }
    assert record["overall_checks"] == recomputed_overall
    assert record["overall_first_failure"] == next(
        (name for name, ok in recomputed_overall.items() if not ok), None
    )
    assert record["overall_isolation_verdict"] == (
        "ISOLATION ROBUST"
        if record["overall_first_failure"] is None
        else "ISOLATION SENSITIVE"
    )


def test_cli_reproduces_committed_outputs_byte_for_byte(tmp_path: Path) -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(RUNNER),
            "--output-dir",
            str(tmp_path / "out"),
            "--quiet",
        ],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "out" / "record.json").read_bytes() == RECORD.read_bytes()
    assert (tmp_path / "out" / "summary.md").read_bytes() == SUMMARY.read_bytes()