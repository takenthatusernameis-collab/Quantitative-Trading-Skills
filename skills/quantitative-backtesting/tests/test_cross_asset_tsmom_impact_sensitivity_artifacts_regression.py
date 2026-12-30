#!/usr/bin/env python3
"""Regression guard: the pre-registered cross-asset TSMOM impact-model sensitivity.

``results/cross_asset_tsmom_impact_sensitivity/record.json`` and ``summary.md``
record a 9-arm impact-coefficient x max-impact grid run on three committed real
panels (sector ETFs, index ETFs, large-cap single names), with arm A5
(0.10 / 5 bps) required to reproduce the committed base result exactly.

This guard pins:

- the overall and per-class ROBUST verdicts, their checks, and the absence of
  any first failure;
- the locked grid (9 arms x 3 classes = 27 arm-runs, complete), the TSMOM
  parameter grid, walk-forward windows, costs, and capacity parameters;
- all 27 arm records (final/oos-min capacity, trend, binding asset, impact and
  participation capacity) against the measured grid;
- arm A5's reproduction of ``results/cross_asset_tsmom_capacity_hypothesis.json``
  per class;
- that every criterion flag is recomputed from the recorded metrics and
  thresholds, that impact binds in every arm, that no arm would support the
  hypothesis, and that monotonicity holds within each class;
- that the participation sweep is locked to 5/10/15/20% and its base row
  matches the full-panel capacity detail;
- that the example CLI reproduces both committed outputs byte-for-byte in a
  clean temporary working directory.

Read-only with respect to committed artifacts: the CLI subprocess writes only
under pytest's temporary directory.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_impact_sensitivity.py"
)
BASELINE_RESULT = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"
SUMMARY = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "summary.md"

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

# (final_capacity, oos_min_capacity, binding_asset, impact_capacity, participation_capacity)
ARM_VALUES = {
    "sector_etf": {
        "A1": (22732954.396079026, 13248273.399682585, "XLB", 22734307.54812641, 378905125.80210686),
        "A2": (37888257.32679838, 22080455.666137643, "XLB", 37890512.580210686, 378905125.80210686),
        "A3": (75776514.65359676, 44160911.33227529, "XLB", 75781025.16042137, 378905125.80210686),
        "A4": (11366477.198039513, 6624136.699841293, "XLB", 11367153.774063205, 378905125.80210686),
        "A5": (18944128.66339919, 11040227.833068822, "XLB", 18945256.290105343, 378905125.80210686),
        "A6": (37888257.32679838, 22080455.666137643, "XLB", 37890512.580210686, 378905125.80210686),
        "A7": (5683238.599019757, 3312068.3499206463, "XLB", 5683576.887031603, 378905125.80210686),
        "A8": (9472064.331699595, 5520113.916534411, "XLB", 9472628.145052671, 378905125.80210686),
        "A9": (18944128.66339919, 11040227.833068822, "XLB", 18945256.290105343, 378905125.80210686),
    },
    "index_etf": {
        "A1": (11817845.431320295, 11200503.04803874, "VNQ", 11818548.874500731, 196975814.57501224),
        "A2": (19696409.052200492, 18667505.080064565, "VNQ", 19697581.457501218, 196975814.57501224),
        "A3": (39392818.104400985, 37335010.16012913, "VNQ", 39395162.915002435, 196975814.57501224),
        "A4": (5908922.715660147, 5600251.52401937, "VNQ", 5909274.4372503655, 196975814.57501224),
        "A5": (9848204.526100246, 9333752.540032282, "VNQ", 9848790.728750609, 196975814.57501224),
        "A6": (19696409.052200492, 18667505.080064565, "VNQ", 19697581.457501218, 196975814.57501224),
        "A7": (2954461.3578300737, 2800125.762009685, "VNQ", 2954637.2186251828, 196975814.57501224),
        "A8": (4924102.263050123, 4666876.270016141, "VNQ", 4924395.364375304, 196975814.57501224),
        "A9": (9848204.526100246, 9333752.540032282, "VNQ", 9848790.728750609, 196975814.57501224),
    },
    "largecap": {
        "A1": (95427691.68705146, 34343002.44884839, "PG", 95433371.90679474, 1590556198.446579),
        "A2": (159046152.81175244, 57238337.41474731, "PG", 159055619.8446579, 1590556198.446579),
        "A3": (318092305.6235049, 114476674.82949463, "PG", 318111239.6893158, 1590556198.446579),
        "A4": (47713845.84352573, 17171501.224424195, "PG", 47716685.95339737, 1590556198.446579),
        "A5": (79523076.40587622, 28619168.707373656, "PG", 79527809.92232895, 1590556198.446579),
        "A6": (159046152.81175244, 57238337.41474731, "PG", 159055619.8446579, 1590556198.446579),
        "A7": (23856922.921762865, 8585750.612212097, "PG", 23858342.976698685, 1590556198.446579),
        "A8": (39761538.20293811, 14309584.353686828, "PG", 39763904.961164474, 1590556198.446579),
        "A9": (79523076.40587622, 28619168.707373656, "PG", 79527809.92232895, 1590556198.446579),
    },
}


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def record() -> dict:
    return _load_json(RECORD)


@pytest.fixture(scope="module")
def baseline() -> dict:
    return _load_json(BASELINE_RESULT)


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


def _finite(value) -> bool:
    if value is None:
        return False
    try:
        return float(value) == float(value) and abs(float(value)) != float("inf")
    except (TypeError, ValueError):
        return False


def test_record_structure_and_locked_grid(record: dict) -> None:
    assert record["pre_registration"] == "PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md"
    assert record["base_experiment"] == "results/cross_asset_tsmom_capacity_hypothesis.json"
    assert record["overall_verdict"] == "ROBUST"
    assert record["overall_first_failure"] is None
    assert record["grid"]["impact_coefficients"] == [0.05, 0.10, 0.20]
    assert record["grid"]["max_impacts_bps"] == [3, 5, 10]
    assert record["grid"]["impact_arms"] == list(IMPACT_GRID)
    assert record["grid"]["asset_classes"] == ["sector_etf", "index_etf", "largecap"]
    assert record["grid"]["n_impact_arms"] == 9
    assert record["grid"]["n_asset_classes"] == 3
    assert record["grid"]["n_arm_runs"] == 27
    assert record["grid"]["complete_grid"] is True
    assert record["grid"]["n_tsmom_combinations"] == 6
    assert record["grid"]["tsmom_param_grid"] == {
        "lookback": [63, 126, 252],
        "allow_short": [True, False],
    }
    assert record["grid"]["walk_forward"] == {
        "train_months": 12,
        "test_months": 12,
        "step_months": 12,
    }
    fixed = record["fixed_parameters"]
    assert fixed["strategy"] == "time_series_momentum"
    assert fixed["commission"] == 0.0002
    assert fixed["slippage"] == 0.0001
    assert fixed["borrow_cost"] == 0.03
    assert fixed["funding_cost"] == 0.03
    assert fixed["panel_pricing"] == "book"
    assert fixed["max_participation_rate"] == 0.10
    assert fixed["adv_window"] == 20
    assert fixed["impact_model"] == "linear"
    assert fixed["leverage"] == 1.0
    assert fixed["short_exposure"] == 0.5
    assert fixed["max_borrow_cost"] == 0.05
    assert fixed["max_funding_cost"] == 0.03
    assert fixed["participation_sweep_levels"] == list(PARTICIPATION_LEVELS)

    assert set(record["asset_classes"]) == set(CLASS_THRESHOLDS)
    assert len(record["arms"]) == 27
    assert len({(arm["asset_class"], arm["arm_id"]) for arm in record["arms"]}) == 27

    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        assert res["thresholds"] == thresholds
        assert res["verdict"] == "ROBUST"
        assert res["first_failure"] is None
        assert res["checks"] == {
            "c1_baseline_reproduces_base_json": True,
            "c2_impact_binds_every_arm": True,
            "c3_no_arm_would_support": True,
            "c4_monotonicity": True,
        }
        assert res["monotonicity"]["c5_monotonicity"] is True
        assert list(res["arms"]) == list(IMPACT_GRID)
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
            assert arm["capacity_analysis"]["capacity_parameters"]["max_participation_rate"] == 0.10


def test_base_arm_reproduces_committed_json(record: dict, baseline: dict) -> None:
    for asset_class, spec in CLASS_BASE.items():
        committed = baseline["asset_classes"][asset_class]
        ca = committed["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        wf = committed["walk_forward"]
        arm = record["asset_classes"][asset_class]["arms"][BASELINE_ARM]
        arm_ca = arm["capacity_analysis"]
        arm_detail = arm_ca["full_panel_capacity_detail"]

        assert arm["checks"]["c1_baseline_reproduces_base_json"] is True
        assert arm["baseline_reproduction"]["reproduced"] is True
        assert arm_ca["final_capacity"] == spec["final_capacity"]
        assert arm_ca["oos_min_capacity"] == spec["oos_min_capacity"]
        assert arm_ca["capacity_trend"]["min_to_median_ratio"] == spec["trend_ratio"]
        assert arm_ca["final_capacity_book"] == spec["final_capacity_book"]
        assert arm_ca["oos_min_capacity_book"] == spec["oos_min_capacity_book"]
        assert arm_ca["capacity_book_trend"]["n_periods"] == spec["book_n_periods"]
        assert arm["walk_forward"]["oos_sharpe"] == spec["oos_sharpe"]
        assert arm["walk_forward"]["n_periods"] == wf["n_periods"] == 9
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


def test_all_pinned_arm_metrics(record: dict) -> None:
    for asset_class, arms in ARM_VALUES.items():
        res = record["asset_classes"][asset_class]
        for arm_id, (
            final_capacity,
            oos_min_capacity,
            binding_asset,
            impact_capacity,
            participation_capacity,
        ) in arms.items():
            arm = res["arms"][arm_id]
            ca = arm["capacity_analysis"]
            detail = ca["full_panel_capacity_detail"]
            assert ca["final_capacity"] == final_capacity
            assert ca["oos_min_capacity"] == oos_min_capacity
            assert detail["binding_asset"] == binding_asset
            assert detail["impact_capacity"] == impact_capacity
            assert detail["participation_capacity"] == participation_capacity
            assert detail["estimated_capacity"] == final_capacity
            assert detail["estimated_capacity"] == detail["cost_adjusted_capacity"]
            assert detail["impact_capacity"] < detail["participation_capacity"]


def test_criteria_recomputed_from_record_and_monotonicity(record: dict) -> None:
    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        arms = res["arms"]

        for arm_id, arm in arms.items():
            recomputed = _recompute_arm_checks(arm, thresholds)
            for key, value in recomputed.items():
                assert arm["checks"][key] is value, (asset_class, arm_id, key)
            if arm_id == BASELINE_ARM:
                assert arm["checks"]["c1_baseline_reproduces_base_json"] is True
            else:
                assert arm["checks"]["c1_baseline_reproduces_base_json"] is None

        assert all(not arm["checks"]["c8_would_support_all_five"] for arm in arms.values())
        assert res["checks"]["c3_no_arm_would_support"] is True

        by_coef: dict[float, list[tuple[float, float]]] = {}
        by_cap: dict[float, list[tuple[float, float]]] = {}
        for arm_id, arm in arms.items():
            final = arm["capacity_analysis"]["final_capacity"]
            coef, max_impact = IMPACT_GRID[arm_id]
            by_coef.setdefault(max_impact, []).append((coef, final))
            by_cap.setdefault(coef, []).append((max_impact, final))

        for max_impact, pairs in by_coef.items():
            pairs.sort()
            for (c1, v1), (c2, v2) in zip(pairs, pairs[1:]):
                assert v1 >= v2, (asset_class, max_impact, c1, c2)
        for coef, pairs in by_cap.items():
            pairs.sort()
            for (m1, v1), (m2, v2) in zip(pairs, pairs[1:]):
                assert v1 <= v2, (asset_class, coef, m1, m2)

        monotone_details = res["monotonicity"]["details"]
        assert len(monotone_details) == 12
        assert all(
            detail["non_increasing"] if detail["dimension"] == "impact_coefficient"
            else detail["non_decreasing"]
            for detail in monotone_details
        )


def test_participation_sweep_locked_and_base_row_matches_detail(record: dict) -> None:
    for asset_class, spec in CLASS_BASE.items():
        res = record["asset_classes"][asset_class]
        for arm_id, arm in res["arms"].items():
            ca = arm["capacity_analysis"]
            detail = ca["full_panel_capacity_detail"]
            sweep = arm["participation_sensitivity_sweep"]
            assert [row["max_participation_rate"] for row in sweep] == list(
                PARTICIPATION_LEVELS
            )
            assert all(
                row["binding_asset"] == spec["binding_asset"] for row in sweep
            )
            assert all(
                row["impact_capacity"] == detail["impact_capacity"] for row in sweep
            )
            assert all(
                row["estimated_capacity"] == ca["final_capacity"]
                for row in sweep
            )
            assert all(
                row["cost_adjusted_capacity"] == ca["final_capacity"]
                for row in sweep
            )
            participation_caps = [row["participation_capacity"] for row in sweep]
            assert all(
                participation_caps[index] < participation_caps[index + 1]
                for index in range(len(participation_caps) - 1)
            )
            base = sweep[1]
            assert base["max_participation_rate"] == 0.10
            assert base["estimated_capacity"] == ca["final_capacity"]
            assert base["impact_capacity"] == detail["impact_capacity"]
            assert base["participation_capacity"] == detail["participation_capacity"]
            assert base["binding_asset"] == detail["binding_asset"]


def test_cli_reproduces_committed_outputs_byte_for_byte(tmp_path: Path) -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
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