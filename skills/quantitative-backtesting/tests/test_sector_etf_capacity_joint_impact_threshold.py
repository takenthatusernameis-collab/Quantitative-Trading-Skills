#!/usr/bin/env python3
"""Regression guard for the joint impact-grid x threshold frontier mapping (A1-A9).

Encodes the pre-registered derivation rule from
NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md:

  - 9 arms A1-A9, each with a 5x5 threshold matrix (225 combos total);
  - per-arm SUPPORTED set equals the grid points strictly below the binding
    minima (min of basket/book per side), derived from the source, not hardcoded
    to a count;
  - per-arm continuous frontier equals the shared compute_capacity_frontier
    derivation on the arm's own measured aggregates;
  - all arms are impact-binding with binding asset XLB;
  - the locked pair ($50M/$25M) is NOT SUPPORTED at A5 (matching session 304)
    and SUPPORTED at A3 (capacity above the $50M line);
  - the committed artifact passes validate_capacity_reporting_convention per
    arm and at top level;
  - the CLI reproduces the committed output byte-for-byte;
  - a tampered arm or a missing arm aborts with exit code 2 and writes no output.

This test reads prior session-302 measurements; it does not re-run the backtest.
"""

from __future__ import annotations

import hashlib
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
    / "sector_etf_csmom_capacity_joint_impact_threshold.py"
)
SOURCE = REPO_ROOT / "results" / "sector_etf_csmom_capacity_impact_sensitivity.json"
RESULT = REPO_ROOT / "results" / "sector_etf_csmom_capacity_joint_impact_threshold.json"
REPORTING = REPO_ROOT / "skills" / "quantitative-backtesting" / "scripts" / "reporting.py"

EXPECTED_ARMS = [f"A{i}" for i in range(1, 10)]
LOCKED_T_FINAL = 50_000_000
LOCKED_T_OOS_MIN = 25_000_000
TREND_THRESHOLD = 0.5


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_reporting_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("reporting_module", REPORTING)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _arm_by_id(result: dict, arm_id: str) -> dict:
    for arm in result["arms"]:
        if arm["arm"] == arm_id:
            return arm
    raise AssertionError(f"arm {arm_id} missing from result")


@pytest.fixture
def reporting():
    return _load_reporting_module()


@pytest.fixture
def result():
    return _load(RESULT)


def test_joint_matrix_shape_and_source_guard(reporting, result):
    assert result["source"]["arms"] == 9
    assert result["source"]["sha256"] == _sha256(SOURCE)
    assert result["source"]["baseline_guard"] == "PASS"
    assert result["swept_dimensions"]["total_combos"] == 9 * 25
    assert result["swept_dimensions"]["locked_pair"] == {
        "t_final": LOCKED_T_FINAL,
        "t_oos_min": LOCKED_T_OOS_MIN,
    }
    assert [arm["arm"] for arm in result["arms"]] == EXPECTED_ARMS
    for arm in result["arms"]:
        assert len(arm["matrix"]) == 25


def test_per_arm_supported_set_equals_grid_points_below_binding_minima(result):
    """The SUPPORTED set is derived solely from the locked grid and the source
    aggregates; this test re-derives it independently and compares."""
    source = _load(SOURCE)
    source_arms = {str(arm.get("arm")): arm for arm in source["arms"]}
    expected_supported: set[tuple[str, int, int]] = set()
    for arm_id in EXPECTED_ARMS:
        arm = source_arms[arm_id]
        ca = arm["capacity_analysis"]
        binding_final = min(float(ca["final_capacity"]), float(ca["final_capacity_book"]))
        binding_oos = min(float(ca["oos_min_capacity"]), float(ca["oos_min_capacity_book"]))
        trend = float((ca.get("capacity_trend") or {}).get("min_to_median_ratio"))
        for tf in (10_000_000, 25_000_000, 50_000_000, 100_000_000, 250_000_000):
            for to in (5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000):
                if (
                    tf < binding_final
                    and to < binding_oos
                    and trend > TREND_THRESHOLD
                ):
                    expected_supported.add((arm_id, tf, to))

    actual = {
        (entry[0], entry[1], entry[2]) for entry in result["joint_summary"]["supported_set"]
    }
    assert actual == expected_supported
    n_total = sum(arm["summary"]["n_supported"] for arm in result["arms"])
    assert n_total == len(actual)
    assert result["joint_summary"]["n_supported_total"] == len(actual)
    assert result["joint_summary"]["classification"]["n_not_supported_total"] == 9 * 25 - len(actual)


def test_per_arm_continuous_frontier_equals_helper_derivation(reporting, result):
    for arm in result["arms"]:
        measured = arm["measured"]
        frontier = reporting.compute_capacity_frontier(measured)["continuous_frontier"]
        expected_final = min(
            measured["final_capacity"], measured["final_capacity_book"]
        )
        expected_oos = min(measured["oos_min_capacity"], measured["oos_min_capacity_book"])
        assert frontier["t_final_max_exclusive"] == pytest.approx(expected_final)
        assert frontier["t_oos_min_max_exclusive"] == pytest.approx(expected_oos)
        arm_frontier = arm["summary"]["frontier"]["continuous"]
        assert arm_frontier["t_final_max_exclusive"] == pytest.approx(expected_final)
        assert arm_frontier["t_oos_min_max_exclusive"] == pytest.approx(expected_oos)


def test_all_arms_impact_binding_with_xlb(result):
    for arm in result["arms"]:
        assert arm["cross_check"]["impact_binding_matches"] is True
        assert arm["cross_check"]["binding_asset_matches"] is True
    assert all(value is True for value in result["impact_grid_range"]["impact_binding_per_arm"].values())
    assert result["impact_grid_range"]["min_arm"] == "A7"
    assert result["impact_grid_range"]["max_arm"] == "A3"


def test_locked_pair_behavior(result):
    a5 = _arm_by_id(result, "A5")
    a3 = _arm_by_id(result, "A3")
    locked_a5 = next(
        row for row in a5["matrix"]
        if row["t_final"] == LOCKED_T_FINAL and row["t_oos_min"] == LOCKED_T_OOS_MIN
    )
    locked_a3 = next(
        row for row in a3["matrix"]
        if row["t_final"] == LOCKED_T_FINAL and row["t_oos_min"] == LOCKED_T_OOS_MIN
    )
    assert locked_a5["verdict"] == "NOT SUPPORTED"
    assert len(locked_a5["failed_criteria"]) == 4
    assert locked_a3["verdict"] == "SUPPORTED"
    assert result["joint_summary"]["locked_pair"]["per_arm_verdict"]["A5"] == "NOT SUPPORTED"
    assert result["joint_summary"]["locked_pair"]["n_supported_at_locked_pair"] == 1


def test_committed_artifact_passes_convention(reporting, result):
    # Every arm slice must satisfy the reporting convention.
    for arm in result["arms"]:
        assert arm["convention"]["validator_missing"] == []
    # Top level as well.
    assert result["reporting"]["cross_check"]["validator_missing_top_level"] == []
    # And an explicit structural call on the committed artifact (A5 slice + embedded range).
    a5 = _arm_by_id(result, "A5")
    view = {
        "measured": a5["measured"],
        "summary": {
            "locked_combo": a5["summary"]["locked_combo"],
            "frontier": {
                "continuous": result["arms"][4]["summary"]["frontier"]["continuous"]
            },
            "impact_grid_range": result["impact_grid_range"],
        },
    }
    assert reporting.validate_capacity_reporting_convention(view) == []


def test_helper_and_example_agree(reporting, result):
    import importlib.util

    spec = importlib.util.spec_from_file_location("joint_example", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    generated = module.build_joint_mapping(SOURCE)
    assert generated["joint_summary"]["supported_set"] == result["joint_summary"]["supported_set"]
    for gen_arm, com_arm in zip(generated["arms"], result["arms"]):
        assert gen_arm["matrix"] == com_arm["matrix"]
        assert gen_arm["summary"]["frontier"] == com_arm["summary"]["frontier"]
    assert generated["impact_grid_range"] == result["impact_grid_range"]
    assert all(
        problems == []
        for problems in generated["reporting"]["cross_check"]["validator_missing_per_arm"].values()
    )
    assert generated["reporting"]["cross_check"]["validator_missing_top_level"] == []


def test_cli_reproduces_committed_output_byte_identically(tmp_path: Path) -> None:
    output = tmp_path / "joint_impact_threshold.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(SOURCE), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert output.read_bytes() == RESULT.read_bytes()


def test_missing_arm_aborts(tmp_path: Path) -> None:
    source = _load(SOURCE)
    source["arms"] = [arm for arm in source["arms"] if str(arm.get("arm")) != "A4"]
    tampered = tmp_path / "missing_arm.json"
    tampered.write_text(json.dumps(source), encoding="utf-8")

    output = tmp_path / "should_not_exist.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(tampered), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "missing arms" in proc.stderr
    assert not output.exists()


def test_tampered_arm_guard_aborts(tmp_path: Path) -> None:
    source = _load(SOURCE)
    arm = next(item for item in source["arms"] if item["arm"] == "A7")
    arm["capacity_analysis"]["final_capacity"] = float("nan")
    tampered = tmp_path / "tampered_arm.json"
    tampered.write_text(json.dumps(source), encoding="utf-8")

    output = tmp_path / "should_not_exist.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(tampered), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "guard failed" in proc.stderr or "is missing or non-finite" in proc.stderr
    assert not output.exists()
