#!/usr/bin/env python3
"""Regression guard: the committed cross-asset class TSMOM capacity result.

The result ``results/cross_asset_tsmom_capacity_hypothesis.json`` records a
pre-registered falsification test across three committed real panels (sector
ETFs, index ETFs, large-cap single names) with the full book-priced cost model.
It currently had no regression guard, so an overwrite or silent regeneration
could change a central NOT SUPPORTED result without any test noticing.

This guard pins:

- the overall verdict and the per-class verdict / ``all_pass`` structure;
- the reported capacity metrics, trend ratios, binding assets, asset counts,
  walk-forward summaries, and thresholds;
- that every criterion flag equals the threshold comparison on the recorded
  metrics, and that ``all_pass`` equals all criteria passing;
- the participation-rate sweep is locked to 5/10/15/20%, is impact-bound
  (participation capacity rises with the cap while cost-adjusted capacity is
  flat), and uses the same binding asset as the base analysis;
- the example CLI reproduces the committed JSON byte-for-byte in a clean
  working directory, without modifying committed artifacts.

Read-only with respect to committed artifacts: the CLI subprocess runs with
``cwd`` set to pytest's temporary directory.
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
    / "cross_asset_tsmom_capacity_hypothesis.py"
)
RESULT = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"

CLASS_SPECS = {
    "sector_etf": {
        "asset_class_name": "Sector ETFs",
        "binding_asset": "XLB",
        "n_assets": 9,
        "final_capacity": 18_944_128.66339919,
        "oos_min_capacity": 11_040_227.833068822,
        "trend_ratio": 0.7904602608446366,
        "final_capacity_book": 17_743_166.508083723,
        "oos_min_capacity_book": 4_498_262.74579525,
        "oos_sharpe": 0.10113978862546957,
        "n_periods": 9,
        "book_n_periods": 350,
        "thresholds": {
            "final_capacity": 50_000_000,
            "oos_min_capacity": 25_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 50_000_000,
            "book_oos_min_capacity": 25_000_000,
        },
    },
    "index_etf": {
        "asset_class_name": "Index ETFs",
        "binding_asset": "VNQ",
        "n_assets": 6,
        "final_capacity": 9_848_204.526100246,
        "oos_min_capacity": 9_333_752.540032282,
        "trend_ratio": 0.6916010905697475,
        "final_capacity_book": 30_270_154.404035572,
        "oos_min_capacity_book": 5_727_831.299454117,
        "oos_sharpe": 0.19844286992984236,
        "n_periods": 9,
        "book_n_periods": 258,
        "thresholds": {
            "final_capacity": 100_000_000,
            "oos_min_capacity": 50_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 100_000_000,
            "book_oos_min_capacity": 50_000_000,
        },
    },
    "largecap": {
        "asset_class_name": "Large-cap Single Names",
        "binding_asset": "PG",
        "n_assets": 10,
        "final_capacity": 79_523_076.40587622,
        "oos_min_capacity": 28_619_168.707373656,
        "trend_ratio": 0.6026379112281315,
        "final_capacity_book": 56_258_625.74301147,
        "oos_min_capacity_book": 14_629_562.288227078,
        "oos_sharpe": 0.7985598835991359,
        "n_periods": 9,
        "book_n_periods": 376,
        "thresholds": {
            "final_capacity": 100_000_000,
            "oos_min_capacity": 50_000_000,
            "trend_min_to_median": 0.5,
            "book_final_capacity": 100_000_000,
            "book_oos_min_capacity": 50_000_000,
        },
    },
}

PARTICIPATION_LEVELS = (0.05, 0.10, 0.15, 0.20)


def _load_result() -> dict:
    return json.loads(RESULT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def result() -> dict:
    return _load_result()


def _expected_criteria(
    capacity_analysis: dict, thresholds: dict
) -> list[tuple[str, bool]]:
    return [
        (
            f"capacity_final_gt_{thresholds['final_capacity'] // 1_000_000}m",
            capacity_analysis["final_capacity"] > thresholds["final_capacity"],
        ),
        (
            f"oos_min_capacity_gt_{thresholds['oos_min_capacity'] // 1_000_000}m",
            capacity_analysis["oos_min_capacity"]
            > thresholds["oos_min_capacity"],
        ),
        (
            "capacity_trend_min_to_median_gt_0_5",
            capacity_analysis["capacity_trend"]["min_to_median_ratio"]
            > thresholds["trend_min_to_median"],
        ),
        (
            f"capacity_book_final_gt_{thresholds['book_final_capacity'] // 1_000_000}m",
            capacity_analysis["final_capacity_book"]
            > thresholds["book_final_capacity"],
        ),
        (
            f"oos_min_capacity_book_gt_{thresholds['book_oos_min_capacity'] // 1_000_000}m",
            capacity_analysis["oos_min_capacity_book"]
            > thresholds["book_oos_min_capacity"],
        ),
    ]


def test_committed_artifact_structure(result: dict) -> None:
    assert set(result) == {
        "hypothesis",
        "overall_verdict",
        "overall_all_pass",
        "asset_classes",
    }
    assert result["overall_verdict"] == "NOT SUPPORTED"
    assert result["overall_all_pass"] is False
    assert set(result["asset_classes"]) == set(CLASS_SPECS)
    for asset_class, spec in CLASS_SPECS.items():
        entry = result["asset_classes"][asset_class]
        assert entry["asset_class"] == asset_class
        assert entry["asset_class_name"] == spec["asset_class_name"]
        assert entry["verdict"] == "NOT SUPPORTED"
        assert entry["all_pass"] is False
        assert len(entry["criteria"]) == 5
        assert sum(1 for criterion in entry["criteria"] if criterion["passed"]) == 1


def test_pinned_capacity_metrics_and_binding_assets(result: dict) -> None:
    for asset_class, spec in CLASS_SPECS.items():
        entry = result["asset_classes"][asset_class]
        capacity = entry["capacity_analysis"]

        assert capacity["final_capacity"] == spec["final_capacity"]
        assert capacity["oos_min_capacity"] == spec["oos_min_capacity"]
        assert (
            capacity["capacity_trend"]["min_to_median_ratio"]
            == spec["trend_ratio"]
        )
        assert capacity["final_capacity_book"] == spec["final_capacity_book"]
        assert (
            capacity["oos_min_capacity_book"] == spec["oos_min_capacity_book"]
        )

        detail = capacity["full_panel_capacity_detail"]
        assert detail["binding_asset"] == spec["binding_asset"]
        assert detail["n_assets"] == spec["n_assets"]
        assert detail["estimated_capacity"] == spec["final_capacity"]
        assert detail["cost_adjusted_capacity"] == spec["final_capacity"]
        assert detail["estimated_capacity"] <= detail["impact_capacity"]
        assert detail["impact_model"] == "linear"
        assert detail["impact_coefficient"] == 0.1
        assert detail["max_impact"] == 0.0005
        assert detail["max_participation_rate"] == 0.10

        assert entry["walk_forward"]["n_periods"] == spec["n_periods"]
        assert (
            entry["walk_forward"]["oos_sharpe"] == spec["oos_sharpe"]
        )
        assert (
            capacity["capacity_book_trend"]["n_periods"]
            == spec["book_n_periods"]
        )


def test_criterion_flags_match_thresholds_and_all_pass(result: dict) -> None:
    for asset_class, spec in CLASS_SPECS.items():
        entry = result["asset_classes"][asset_class]
        expected = _expected_criteria(entry["capacity_analysis"], entry["thresholds"])
        actual = [
            (criterion["name"], criterion["passed"])
            for criterion in entry["criteria"]
        ]
        assert actual == expected
        assert entry["all_pass"] is all(passed for _, passed in expected)

    overall_expected = all(
        entry["all_pass"] for entry in result["asset_classes"].values()
    )
    assert result["overall_all_pass"] is overall_expected
    assert result["overall_verdict"] == (
        "SUPPORTED" if overall_expected else "NOT SUPPORTED"
    )


def test_participation_sweep_is_locked_and_impact_bound(result: dict) -> None:
    for asset_class, spec in CLASS_SPECS.items():
        entry = result["asset_classes"][asset_class]
        sweep = entry["participation_sensitivity_sweep"]
        assert [row["max_participation_rate"] for row in sweep] == list(
            PARTICIPATION_LEVELS
        )
        assert all(
            row["binding_asset"] == spec["binding_asset"] for row in sweep
        )
        assert len({row["cost_adjusted_capacity"] for row in sweep}) == 1
        assert all(
            row["cost_adjusted_capacity"] == entry["capacity_analysis"]["final_capacity"]
            for row in sweep
        )

        base = sweep[1]
        assert base["max_participation_rate"] == 0.10
        assert base["estimated_capacity"] == spec["final_capacity"]
        assert base["cost_adjusted_capacity"] == spec["final_capacity"]
        assert base["impact_capacity"] >= base["cost_adjusted_capacity"]
        assert base["participation_capacity"] > base["impact_capacity"]

        assert all(
            row["impact_capacity"] < row["participation_capacity"]
            for row in sweep
        )
        assert all(
            sweep[index]["participation_capacity"]
            < sweep[index + 1]["participation_capacity"]
            for index in range(len(sweep) - 1)
        )


def test_cli_reproduces_committed_json_byte_for_byte(tmp_path: Path) -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=tmp_path,
        check=False,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    output = tmp_path / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
    assert output.read_bytes() == RESULT.read_bytes()