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
    # The threshold-sensitivity result carries point estimates + frontier;
    # impact-grid range is documented cross-referenced rather than in-JSON, so
    # we add it here to build a fully convention-compliant artifact for the
    # structural check.
    complete = dict(result)
    complete["impact_grid_range"] = {
        "min_capacity": 4_736_032,
        "max_capacity": 75_776_515,
        "min_arm": "A7",
        "max_arm": "A3",
    }
    assert reporting.validate_capacity_reporting_convention(complete) == []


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
