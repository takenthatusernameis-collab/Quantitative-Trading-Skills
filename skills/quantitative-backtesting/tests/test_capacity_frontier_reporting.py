#!/usr/bin/env python3
"""Focused regression test for the capacity frontier reporting convention.

Encodes the reporting-convention derivation rule (compute_capacity_frontier)
and the structural validator (validate_capacity_reporting_convention):

  - the continuous frontier equals min(final, book_final) / min(oos_min, book_oos_min);
  - the book-based aggregate binds for the sector_etf A5 measurement;
  - the fixed trend criterion is independent of thresholds;
  - per-criterion flip thresholds equal the measured aggregates;
  - a well-formed result reports no missing convention elements;
  - a result missing point estimates / frontier / impact-grid range is flagged.

This test reads only committed artifacts; it does not re-run any backtest.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
REPORTING = REPO_ROOT / "skills" / "quantitative-backtesting" / "scripts" / "reporting.py"
EXAMPLE = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "sector_etf_csmom_capacity_threshold_sensitivity.py"
)
SOURCE = REPO_ROOT / "results" / "sector_etf_csmom_capacity_impact_sensitivity.json"
RESULT = (
    REPO_ROOT
    / "results"
    / "sector_etf_csmom_capacity_threshold_sensitivity.json"
)


def _load_reporting_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("reporting_module", REPORTING)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def reporting():
    return _load_reporting_module()


@pytest.fixture
def result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_continuous_frontier_equals_binding_aggregates(reporting, result):
    measured = result["measured_a5"]
    frontier = reporting.compute_capacity_frontier(measured)["continuous_frontier"]

    expected_final = min(
        measured["final_capacity"], measured["final_capacity_book"]
    )
    expected_oos = min(measured["oos_min_capacity"], measured["oos_min_capacity_book"])

    assert frontier["t_final_max_exclusive"] == pytest.approx(expected_final)
    assert frontier["t_oos_min_max_exclusive"] == pytest.approx(expected_oos)
    assert frontier["strict"] is True
    # Book-based aggregate binds for A5.
    assert frontier["t_final_max_exclusive"] == pytest.approx(
        measured["final_capacity_book"]
    )
    assert frontier["t_oos_min_max_exclusive"] == pytest.approx(
        measured["oos_min_capacity_book"]
    )


def test_trend_criterion_independent_of_thresholds(reporting, result):
    measured = result["measured_a5"]
    trend = reporting.compute_capacity_frontier(measured)["trend_criterion"]

    assert trend["threshold"] == 0.5
    assert trend["min_to_median_ratio"] == pytest.approx(
        measured["trend_min_to_median_ratio"]
    )
    assert trend["passes"] is True  # 0.790 > 0.5


def test_per_criterion_flip_thresholds_equal_measured(reporting, result):
    measured = result["measured_a5"]
    flips = reporting.compute_capacity_frontier(measured)[
        "per_criterion_flip_thresholds"
    ]

    assert flips["final_capacity_gt_threshold"]["flips_at"] == pytest.approx(
        measured["final_capacity"]
    )
    assert flips["final_capacity_book_gt_threshold"]["flips_at"] == pytest.approx(
        measured["final_capacity_book"]
    )
    assert flips["oos_min_capacity_gt_threshold"]["flips_at"] == pytest.approx(
        measured["oos_min_capacity"]
    )
    assert flips["oos_min_capacity_book_gt_threshold"]["flips_at"] == pytest.approx(
        measured["oos_min_capacity_book"]
    )
    # Trend criterion has no threshold flip (fixed).
    assert flips["capacity_trend_min_to_median_gt_threshold"]["flips_at"] is None


def test_validator_accepts_well_formed_result(reporting, result):
    # The threshold-sensitivity result carries point estimates + frontier and a
    # labeled prior-context impact-grid range; we add the embedded-measurement
    # flag here to build a fully convention-compliant artifact for the
    # structural check.
    complete = dict(result)
    complete["impact_grid_range"] = {
        "used_in_measurement": True,
        "min_capacity": 4_736_032,
        "max_capacity": 75_776_515,
        "min_arm": "A7",
        "max_arm": "A3",
    }
    assert reporting.validate_capacity_reporting_convention(complete) == []


def test_committed_threshold_sensitivity_artifact_passes_convention(reporting, result):
    # The committed threshold-sensitivity artifact must itself satisfy the
    # convention, including the labeled prior-context impact-grid block. This
    # is the regression that previously failed on the missing range.
    assert reporting.validate_capacity_reporting_convention(result) == []


def test_committed_impact_grid_range_is_labeled_prior_context(reporting, result):
    block = result["summary"]["impact_grid_range"]
    assert block["used_in_measurement"] is False
    assert block["min_capacity"] == pytest.approx(4_736_032.165849797)
    assert block["max_capacity"] == pytest.approx(75_776_514.65359676)
    assert block["min_arm"] == "A7"
    assert block["max_arm"] == "A3"
    assert block["a5_capacity"] == pytest.approx(
        result["measured_a5"]["final_capacity"]
    )
    prior = block["prior_context"]
    assert prior["source_path"].endswith(
        "results/sector_etf_csmom_capacity_impact_sensitivity.json"
    )
    assert prior["source_sha256"] == result["source"]["sha256"]
    assert prior["label"] == "prior measurement, not a re-measurement"


def test_validator_flags_unlabeled_impact_grid_range(reporting):
    incomplete = {
        "measured_a5": {
            "final_capacity": 1.0,
            "final_capacity_book": 1.0,
            "oos_min_capacity": 1.0,
            "oos_min_capacity_book": 1.0,
        },
        "summary": {
            "locked_combo": {"verdict": "NOT SUPPORTED"},
            "frontier": {
                "continuous": {
                    "t_final_max_exclusive": 1.0,
                    "t_oos_min_max_exclusive": 1.0,
                }
            },
            "impact_grid_range": {
                "min_capacity": 1.0,
                "max_capacity": 2.0,
                "min_arm": "A",
                "max_arm": "B",
            },
        },
    }
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any(
        "used_in_measurement" in message or "prior_context" in message
        for message in missing
    )


def test_validator_flags_inverted_impact_grid_range(reporting):
    incomplete = {
        "measured_a5": {
            "final_capacity": 1.0,
            "final_capacity_book": 1.0,
            "oos_min_capacity": 1.0,
            "oos_min_capacity_book": 1.0,
        },
        "summary": {
            "locked_combo": {"verdict": "NOT SUPPORTED"},
            "frontier": {
                "continuous": {
                    "t_final_max_exclusive": 1.0,
                    "t_oos_min_max_exclusive": 1.0,
                }
            },
            "impact_grid_range": {
                "used_in_measurement": True,
                "min_capacity": 5.0,
                "max_capacity": 1.0,
                "min_arm": "A",
                "max_arm": "B",
            },
        },
    }
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("min > max" in message for message in missing)


def test_example_and_shared_helper_agree(reporting):
    """The example's derivation must equal the shared helper's, and the
    generated artifact must itself satisfy the convention."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("threshold_example", EXAMPLE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    generated = module.build_threshold_sensitivity(SOURCE)
    committed = json.loads(RESULT.read_text(encoding="utf-8"))

    assert generated["matrix"] == committed["matrix"]
    assert generated["summary"]["impact_grid_range"] == committed[
        "summary"
    ]["impact_grid_range"]
    assert generated["reporting"]["cross_check"]["validator_missing"] == []
    assert generated["reporting"]["cross_check"][
        "continuous_frontier_matches_example_derivation"
    ] is True
    assert generated["reporting"]["cross_check"][
        "per_criterion_flips_match_example_derivation"
    ] is True


def test_validator_flags_missing_point_estimates(reporting):
    incomplete = {"summary": {"locked_combo": {"verdict": "NOT SUPPORTED"}}}
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("final_capacity" in m for m in missing)
    assert any("oos_min_capacity" in m for m in missing)


def test_validator_flags_missing_frontier(reporting):
    incomplete = {
        "measured_a5": {
            "final_capacity": 1.0,
            "final_capacity_book": 1.0,
            "oos_min_capacity": 1.0,
            "oos_min_capacity_book": 1.0,
        },
        "summary": {"locked_combo": {"verdict": "NOT SUPPORTED"}},
    }
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("frontier" in m for m in missing)


def test_validator_flags_missing_impact_grid_range(reporting):
    incomplete = {
        "measured_a5": {
            "final_capacity": 1.0,
            "final_capacity_book": 1.0,
            "oos_min_capacity": 1.0,
            "oos_min_capacity_book": 1.0,
        },
        "summary": {
            "locked_combo": {"verdict": "NOT SUPPORTED"},
            "frontier": {
                "continuous": {
                    "t_final_max_exclusive": 1.0,
                    "t_oos_min_max_exclusive": 1.0,
                }
            },
        },
    }
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("impact-grid" in m for m in missing)


JOINT = (
    REPO_ROOT
    / "results"
    / "sector_etf_csmom_capacity_joint_impact_threshold.json"
)


def _arm(
    arm_id: str,
    *,
    include_point_estimates: bool = True,
    include_locked: bool = True,
    include_frontier: bool = True,
    include_flips: bool = True,
) -> dict:
    """Build a minimal single-arm capacity scope for validator tests."""
    measured = {
        "final_capacity": 100.0,
        "final_capacity_book": 100.0,
        "oos_min_capacity": 50.0,
        "oos_min_capacity_book": 50.0,
    }
    if not include_point_estimates:
        measured.pop("final_capacity")

    summary = {
        "locked_combo": {
            "verdict": "NOT SUPPORTED",
            "t_final": 1.0,
            "t_oos_min": 1.0,
        },
        "frontier": {
            "continuous": {
                "t_final_max_exclusive": 100.0,
                "t_oos_min_max_exclusive": 50.0,
            }
        },
        "per_criterion_flip_thresholds": {
            "final_capacity_gt_threshold": {"flips_at": 100.0}
        },
    }
    if not include_locked:
        summary.pop("locked_combo")
    if not include_frontier:
        summary.pop("frontier")
    if not include_flips:
        summary.pop("per_criterion_flip_thresholds")

    return {"arm": arm_id, "measured": measured, "summary": summary}


def _multi_arm(*arms: dict, include_impact_grid_range: bool = True) -> dict:
    result: dict = {"arms": list(arms), "joint_summary": {"locked_pair": {}}}
    if include_impact_grid_range:
        result["impact_grid_range"] = {
            "used_in_measurement": True,
            "min_capacity": 1.0,
            "max_capacity": 2.0,
            "min_arm": "A1",
            "max_arm": "A2",
        }
    return result


def test_committed_joint_impact_threshold_artifact_passes_convention(reporting):
    # The joint impact x threshold artifact is multi-arm: each of the nine arms
    # carries its own point estimates, locked verdict, and frontier, and the
    # top-level impact-grid range is embedded in the current measurement.
    joint = json.loads(JOINT.read_text(encoding="utf-8"))
    assert reporting.validate_capacity_reporting_convention(joint) == []


def test_validator_flags_multi_arm_missing_point_estimate(reporting):
    incomplete = _multi_arm(
        _arm("A1"),
        _arm("A2", include_point_estimates=False),
    )
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("arms[1] (A2)" in m and "final_capacity" in m for m in missing)
    assert not any("arms[0] (A1)" in m for m in missing)


def test_validator_flags_multi_arm_missing_locked_combo(reporting):
    incomplete = _multi_arm(
        _arm("A1"),
        _arm("A2", include_locked=False),
    )
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("arms[1] (A2)" in m and "locked" in m for m in missing)
    assert not any("arms[0] (A1)" in m for m in missing)


def test_validator_flags_multi_arm_missing_frontier(reporting):
    incomplete = _multi_arm(
        _arm("A1"),
        _arm("A2", include_frontier=False, include_flips=False),
    )
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("arms[1] (A2)" in m and "frontier" in m for m in missing)
    assert not any("arms[0] (A1)" in m for m in missing)


def test_validator_flags_multi_arm_missing_impact_grid_range(reporting):
    incomplete = _multi_arm(
        _arm("A1"),
        _arm("A2"),
        include_impact_grid_range=False,
    )
    missing = reporting.validate_capacity_reporting_convention(incomplete)
    assert any("impact-grid" in m for m in missing)


def test_validator_accepts_single_arm_with_top_level_flip_thresholds(reporting):
    # Regression guard for the single-arm path: a top-level per-criterion flip
    # table is an acceptable frontier stand-in (the committed threshold
    # sensitivity artifact uses the nested summary.frontier form, so this covers
    # the legacy shape explicitly).
    incomplete = {
        "measured_a5": {
            "final_capacity": 1.0,
            "final_capacity_book": 1.0,
            "oos_min_capacity": 1.0,
            "oos_min_capacity_book": 1.0,
        },
        "summary": {"locked_combo": {"verdict": "NOT SUPPORTED"}},
        "per_criterion_flip_thresholds": {
            "final_capacity_gt_threshold": {"flips_at": 1.0}
        },
        "impact_grid_range": {
            "used_in_measurement": True,
            "min_capacity": 1.0,
            "max_capacity": 2.0,
            "min_arm": "A",
            "max_arm": "B",
        },
    }
    assert reporting.validate_capacity_reporting_convention(incomplete) == []
