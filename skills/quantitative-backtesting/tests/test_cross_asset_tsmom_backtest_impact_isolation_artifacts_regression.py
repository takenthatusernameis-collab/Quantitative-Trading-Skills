#!/usr/bin/env python3
"""Regression guard: the pre-registered cross-asset TSMOM backtest-impact isolation.

``results/cross_asset_tsmom_backtest_impact_isolation/record.json`` and
``summary.md`` record a 9-arm impact-coefficient x max-impact grid on three
committed real panels (sector ETFs, index ETFs, large-cap single names), with
the walk-forward backtest RECOMPUTED per arm at that arm's impact parameters
(panel_pricing="book", max_impact cap active), unlike the completed
fixed-backtest sensitivity which held the backtest at the committed base
(0.10 / 5 bps) for all arms.

Measured outcome (pre-registered decision rule applied, frozen):

- overall_verdict: ISOLATION_SENSITIVE, overall_first_failure:
  c3_no_class_arm_would_support
- sector_etf: ISOLATION_ROBUST; index_etf: ISOLATION_ROBUST;
  largecap: ISOLATION_SENSITIVE (c3_no_arm_would_support: largecap arm A3,
  coef=0.05 / max_impact=10 bps, recomputes to book capacity $225M above the
  $100M threshold, so it would support the hypothesis).
- Arm A5 (0.10 / 5 bps) reproduces the committed base JSON per class and
  matches the fixed-backtest record's A5 arm (recompute == hold-fixed at base).

This guard pins:

- the overall and per-class ISOLATION_ROBUST / ISOLATION_SENSITIVE verdicts,
  their checks, and the named first failure;
- the locked grid (9 arms x 3 classes = 27 arm-runs, complete), the TSMOM
  parameter grid, walk-forward windows, costs, and capacity parameters;
- arm A5's reproduction of results/cross_asset_tsmom_capacity_hypothesis.json
  per class and its match to the fixed-backtest record (c1 + c1b);
- that every criterion flag is recomputed from the recorded metrics and
  thresholds, impact binds in every arm, monotonicity holds per class, and the
  only would-support arm is largecap A3;
- that the participation sweep is locked to 5/10/15/20% and its base row
  matches the full-panel capacity detail;
- the isolation comparison: A5 matches the fixed record; largecap A3's
  recomputed book-capacity delta vs the fixed record is positive and its
  criteria_match is False;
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

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_backtest_impact_isolation.py"
)
BASELINE_RESULT = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
FIXED_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"
RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation" / "record.json"
SUMMARY = REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation" / "summary.md"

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
CLOSE_RTOL = 1e-12
CLOSE_ATOL = 1e-6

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

# A5 must reproduce the committed base JSON per class (also equals the
# fixed-backtest record's A5 arm because recompute == hold-fixed at base).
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

# Measured isolation outcome: largecap A3 (coef=0.05 / max_impact=10 bps) is
# the only arm that would support when the backtest is recomputed.
LARGECAP_A3 = {
    "final_capacity": 318_092_305.6235049,
    "oos_min_capacity": 114_476_674.82949463,
    "trend_ratio": 0.6026379112281315,
    "final_capacity_book": 225_034_502.97204587,
    "oos_min_capacity_book": 58_518_249.15290831,
    "book_n_periods": 376,
    "impact_capacity": 318_111_239.6893158,
    "participation_capacity": 1_590_556_198.446579,
    "oos_sharpe": 0.7985890947157029,
}

PER_CLASS_VERDICT = {
    "sector_etf": "ISOLATION_ROBUST",
    "index_etf": "ISOLATION_ROBUST",
    "largecap": "ISOLATION_SENSITIVE",
}
PER_CLASS_FIRST_FAILURE = {
    "sector_etf": None,
    "index_etf": None,
    "largecap": "c3_no_arm_would_support",
}


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def record() -> dict:
    return _load_json(RECORD)


@pytest.fixture(scope="module")
def baseline() -> dict:
    return _load_json(BASELINE_RESULT)


@pytest.fixture(scope="module")
def fixed_record() -> dict:
    return _load_json(FIXED_RECORD)


def _finite(value) -> bool:
    if value is None:
        return False
    try:
        return float(value) == float(value) and abs(float(value)) != float("inf")
    except (TypeError, ValueError):
        return False


def _close(actual, expected, rtol=CLOSE_RTOL, atol=CLOSE_ATOL) -> bool:
    if actual is None or expected is None:
        return actual is expected
    try:
        return bool(np.isclose(float(actual), float(expected), rtol=rtol, atol=atol))
    except Exception:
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


def test_record_structure_and_locked_grid(record: dict) -> None:
    assert record["pre_registration"] == "PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md"
    assert record["base_experiment"] == "results/cross_asset_tsmom_capacity_hypothesis.json"
    assert record["fixed_backtest_record"] == "results/cross_asset_tsmom_impact_sensitivity/record.json"
    assert record["overall_verdict"] == "ISOLATION_SENSITIVE"
    assert record["overall_first_failure"] == "c3_no_class_arm_would_support"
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
    assert fixed["close_rtol"] == CLOSE_RTOL
    assert fixed["close_atol"] == CLOSE_ATOL

    assert set(record["asset_classes"]) == set(CLASS_THRESHOLDS)
    assert len(record["arms"]) == 27
    assert len({(arm["asset_class"], arm["arm_id"]) for arm in record["arms"]}) == 27

    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        assert res["thresholds"] == thresholds
        assert res["verdict"] == PER_CLASS_VERDICT[asset_class]
        assert res["first_failure"] == PER_CLASS_FIRST_FAILURE[asset_class]
        assert set(res["checks"]) == {
            "c1_baseline_reproduces_base_json",
            "c1b_a5_matches_fixed_record",
            "c2_impact_binds_every_arm",
            "c3_no_arm_would_support",
            "c4_monotonicity",
        }
        assert res["monotonicity"]["c5_monotonicity"] is True
        assert list(res["arms"]) == list(IMPACT_GRID)
        for arm_id, (coef, max_impact) in IMPACT_GRID.items():
            arm = res["arms"][arm_id]
            assert arm["is_baseline"] is (arm_id == BASELINE_ARM)
            assert arm["impact_coefficient"] == coef
            assert arm["max_impact"] == max_impact
            assert arm["max_impact_bps"] == max_impact * 1e4
            assert arm["capacity_analysis"]["capacity_parameters"]["impact_coefficient"] == coef
            assert arm["capacity_analysis"]["capacity_parameters"]["max_impact"] == max_impact
            assert arm["capacity_analysis"]["capacity_parameters"]["max_participation_rate"] == 0.10


def test_base_arm_reproduces_committed_json_and_matches_fixed_record(
    record: dict, baseline: dict, fixed_record: dict
) -> None:
    fixed_lookup = {
        (cls, aid): arm
        for cls, res in fixed_record["asset_classes"].items()
        for aid, arm in res["arms"].items()
    }
    for asset_class, spec in CLASS_BASE.items():
        committed = baseline["asset_classes"][asset_class]
        ca = committed["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        wf = committed["walk_forward"]
        arm = record["asset_classes"][asset_class]["arms"][BASELINE_ARM]
        arm_ca = arm["capacity_analysis"]
        arm_detail = arm_ca["full_panel_capacity_detail"]
        fixed_arm = fixed_lookup[(asset_class, BASELINE_ARM)]
        iso = arm.get("isolation", {})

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

        # c1b: recompute at base equals hold-fixed at base vs the fixed record.
        assert record["asset_classes"][asset_class]["checks"]["c1b_a5_matches_fixed_record"] is True
        assert iso.get("oos_sharpe_match") is True
        assert iso.get("n_periods_match") is True
        assert iso.get("final_capacity_book_match") is True
        assert iso.get("oos_min_capacity_book_match") is True
        assert iso.get("book_trend_n_periods_match") is True
        assert _close(arm["walk_forward"]["oos_sharpe"], fixed_arm["walk_forward"]["oos_sharpe"])
        assert _close(
            arm_ca["final_capacity_book"], fixed_arm["capacity_analysis"]["final_capacity_book"]
        )
        assert _close(
            arm_ca["oos_min_capacity_book"], fixed_arm["capacity_analysis"]["oos_min_capacity_book"]
        )


def test_all_pinned_arm_metrics(record: dict) -> None:
    # A5 matches CLASS_BASE exactly for every class.
    for asset_class, spec in CLASS_BASE.items():
        arm = record["asset_classes"][asset_class]["arms"][BASELINE_ARM]
        ca = arm["capacity_analysis"]
        detail = ca["full_panel_capacity_detail"]
        assert ca["final_capacity"] == spec["final_capacity"]
        assert ca["oos_min_capacity"] == spec["oos_min_capacity"]
        assert detail["binding_asset"] == spec["binding_asset"]
        assert detail["impact_capacity"] == spec["impact_capacity"]
        assert detail["participation_capacity"] == spec["participation_capacity"]
        assert detail["estimated_capacity"] == ca["final_capacity"]
        assert detail["impact_capacity"] < detail["participation_capacity"]

    # largecap A3 is the only would-support arm when the backtest is recomputed.
    a3 = record["asset_classes"]["largecap"]["arms"]["A3"]
    a3_ca = a3["capacity_analysis"]
    a3_detail = a3_ca["full_panel_capacity_detail"]
    assert a3_ca["final_capacity"] == LARGECAP_A3["final_capacity"]
    assert a3_ca["oos_min_capacity"] == LARGECAP_A3["oos_min_capacity"]
    assert a3_ca["capacity_trend"]["min_to_median_ratio"] == LARGECAP_A3["trend_ratio"]
    assert a3_ca["final_capacity_book"] == LARGECAP_A3["final_capacity_book"]
    assert a3_ca["oos_min_capacity_book"] == LARGECAP_A3["oos_min_capacity_book"]
    assert a3_detail["impact_capacity"] == LARGECAP_A3["impact_capacity"]
    assert a3_detail["participation_capacity"] == LARGECAP_A3["participation_capacity"]
    assert a3["checks"]["c8_would_support_all_five"] is True
    assert a3["checks"]["c2_impact_binds"] is True
    assert a3["checks"]["c5_trend_above_min"] is True

    # Every other arm does not would-support; impact binds in every arm.
    for asset_class in CLASS_THRESHOLDS:
        for arm_id, arm in record["asset_classes"][asset_class]["arms"].items():
            assert arm["checks"]["c2_impact_binds"] is True
            if arm_id == BASELINE_ARM:
                continue
            if asset_class == "largecap" and arm_id == "A3":
                continue
            assert arm["checks"]["c8_would_support_all_five"] is False


def test_criteria_recomputed_and_isolation_decision_rule(record: dict) -> None:
    for asset_class, thresholds in CLASS_THRESHOLDS.items():
        res = record["asset_classes"][asset_class]
        arms = res["arms"]

        for arm_id, arm in arms.items():
            recomputed = _recompute_arm_checks(arm, thresholds)
            for key, value in recomputed.items():
                assert arm["checks"][key] is value, (asset_class, arm_id, key)

        # Per-class decision rule.
        assert res["checks"]["c2_impact_binds_every_arm"] is True
        assert res["checks"]["c4_monotonicity"] is True
        assert res["checks"]["c3_no_arm_would_support"] is (
            PER_CLASS_FIRST_FAILURE[asset_class] is None
        )

        # Monotonicity details: 12 adjacent pairs per class.
        monotone_details = res["monotonicity"]["details"]
        assert len(monotone_details) == 12
        assert all(
            detail["non_increasing"] if detail["dimension"] == "impact_coefficient"
            else detail["non_decreasing"]
            for detail in monotone_details
        )

    # Overall decision rule.
    assert record["overall_checks"]["c1_all_classes_baseline_reproduce"] is True
    assert record["overall_checks"]["c1b_all_classes_a5_match_fixed_record"] is True
    assert record["overall_checks"]["c2_all_classes_impact_bind"] is True
    assert record["overall_checks"]["c4_all_classes_monotonic"] is True
    assert record["overall_checks"]["c3_no_class_arm_would_support"] is False
    assert record["overall_first_failure"] == "c3_no_class_arm_would_support"


def test_participation_sweep_locked_and_base_row_matches_detail(record: dict) -> None:
    for asset_class, spec in CLASS_BASE.items():
        res = record["asset_classes"][asset_class]
        for arm_id, arm in res["arms"].items():
            ca = arm["capacity_analysis"]
            detail = ca["full_panel_capacity_detail"]
            sweep = arm["participation_sensitivity_sweep"]
            assert [row["max_participation_rate"] for row in sweep] == list(PARTICIPATION_LEVELS)
            assert all(row["binding_asset"] == spec["binding_asset"] for row in sweep)
            assert all(row["impact_capacity"] == detail["impact_capacity"] for row in sweep)
            assert all(row["estimated_capacity"] == ca["final_capacity"] for row in sweep)
            assert all(row["cost_adjusted_capacity"] == ca["final_capacity"] for row in sweep)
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


def test_isolation_comparison_pinned(record: dict, fixed_record: dict) -> None:
    fixed_lookup = {
        (cls, aid): arm
        for cls, res in fixed_record["asset_classes"].items()
        for aid, arm in res["arms"].items()
    }
    # A5 matches the fixed record exactly for all classes (recompute == hold-fixed at base).
    for asset_class in CLASS_THRESHOLDS:
        arm = record["asset_classes"][asset_class]["arms"][BASELINE_ARM]
        iso = arm.get("isolation", {})
        assert iso.get("oos_sharpe_match") is True
        assert iso.get("n_periods_match") is True
        assert iso.get("final_capacity_book_match") is True
        assert iso.get("oos_min_capacity_book_match") is True
        assert iso.get("book_trend_n_periods_match") is True
        assert iso.get("final_capacity_match") is True
        assert iso.get("oos_min_capacity_match") is True

    # largecap A3: recomputed book capacity diverges from the fixed record and
    # the arm would support (criteria_match False, positive book-capacity delta).
    a3 = record["asset_classes"]["largecap"]["arms"]["A3"]
    iso = a3.get("isolation", {})
    assert iso.get("criteria_match") is False
    assert iso.get("final_capacity_book_match") is False
    delta = iso.get("final_capacity_book_delta")
    assert delta is not None and delta > 0
    assert a3["checks"]["c8_would_support_all_five"] is True

    # Non-A5 isolation deltas are recorded (the measured sensitivity).
    for asset_class in CLASS_THRESHOLDS:
        for arm_id, arm in record["asset_classes"][asset_class]["arms"].items():
            iso = arm.get("isolation", {})
            assert set(iso) >= {
                "oos_sharpe_delta",
                "final_capacity_book_delta",
                "criteria_match",
            }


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
