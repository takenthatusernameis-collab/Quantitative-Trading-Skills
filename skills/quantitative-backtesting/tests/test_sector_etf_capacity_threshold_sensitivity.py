#!/usr/bin/env python3
"""Regression guard for the A5 decision-threshold sensitivity diagnostic.

Encodes the pre-registered derivation rule and the source-A5 baseline guard:
  - the 5x5 threshold matrix has one SUPPORTED combo, ($10M, $5M);
  - the locked ($50M, $25M) pair is NOT SUPPORTED with four failed criteria;
  - the continuous frontier equals the min of the relevant basket/book aggregates;
  - the committed output reproduces byte-for-byte from the script;
  - a tampered A5 final capacity aborts with exit code 2 and writes no output.

This test reads prior sessions 301-302 measurements; it does not re-run the backtest.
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
    / "sector_etf_csmom_capacity_threshold_sensitivity.py"
)
SOURCE = REPO_ROOT / "results" / "sector_etf_csmom_capacity_impact_sensitivity.json"
RESULT = REPO_ROOT / "results" / "sector_etf_csmom_capacity_threshold_sensitivity.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_committed_matrix_matches_locked_derivation() -> None:
    result = _load(RESULT)
    matrix = result["matrix"]

    assert len(matrix) == 25
    supported = [(row["t_final"], row["t_oos_min"]) for row in matrix if row["verdict"] == "SUPPORTED"]
    assert supported == [(10_000_000, 5_000_000)]

    locked = result["summary"]["locked_combo"]
    assert (locked["t_final"], locked["t_oos_min"]) == (50_000_000, 25_000_000)
    assert locked["verdict"] == "NOT SUPPORTED"
    assert len(locked["failed_criteria"]) == 4

    measured = result["measured_a5"]
    expected_final = min(measured["final_capacity"], measured["final_capacity_book"])
    expected_oos = min(measured["oos_min_capacity"], measured["oos_min_capacity_book"])
    frontier = result["summary"]["frontier"]["continuous"]
    assert frontier["t_final_max_exclusive"] == pytest.approx(expected_final)
    assert frontier["t_oos_min_max_exclusive"] == pytest.approx(expected_oos)

    grid = result["summary"]["frontier"]["grid"]
    assert grid["max_t_final_supported"] == 10_000_000
    assert grid["max_t_oos_min_supported"] == 5_000_000
    assert grid["single_point_frontier"] is True

    counts = result["summary"]["criterion_pass_counts"]
    assert counts["final_capacity_gt_threshold"] == 5
    assert counts["oos_min_capacity_gt_threshold"] == 10
    assert counts["trend_min_to_median_gt_0_5"] == 25
    assert counts["book_final_capacity_gt_threshold"] == 5
    assert counts["book_oos_min_capacity_gt_threshold"] == 5

    assert result["summary"]["classification"]["label"].startswith("threshold-sensitive at A5")
    assert result["source"]["baseline_guard"] == "PASS"
    assert result["source"]["sha256"] == _sha256(SOURCE)


def test_cli_reproduces_committed_output_byte_identically(tmp_path: Path) -> None:
    output = tmp_path / "threshold_sensitivity.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(SOURCE), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert output.read_bytes() == RESULT.read_bytes()


def test_tampered_a5_baseline_guard_aborts(tmp_path: Path) -> None:
    source = _load(SOURCE)
    arm = next(item for item in source["arms"] if item["arm"] == "A5")
    arm["capacity_analysis"]["final_capacity"] += 1_000_000
    tampered = tmp_path / "tampered_source.json"
    tampered.write_text(json.dumps(source), encoding="utf-8")

    output = tmp_path / "should_not_exist.json"
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--source", str(tampered), "--output", str(output)],
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 2
    assert "baseline guard failed" in proc.stderr
    assert not output.exists()