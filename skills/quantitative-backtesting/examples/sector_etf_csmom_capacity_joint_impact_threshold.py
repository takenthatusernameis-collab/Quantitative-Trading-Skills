#!/usr/bin/env python3
"""Joint impact-grid x decision-threshold frontier mapping for sector_etf CSMOM (A1-A9).

Pre-registration (locked before measurement): see
NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md.

This script does not re-run the backtest. It reads the session-302 impact-sensitivity
artifact, runs the per-arm validity guards (including the A5 session-301 baseline
guard), builds the locked 5x5 threshold matrix for every arm A1-A9 (9x25 = 225
combos), cross-checks each arm's frontier derivation against the shared
compute_capacity_frontier helper, validates each arm slice and the top-level
artifact with validate_capacity_reporting_convention, and reports:

  - the joint SUPPORTED set across all 225 combos,
  - the threshold frontier within each arm,
  - the impact frontier within each threshold combo,
  - which dimension (impact model vs decision threshold) drives each verdict change.

Capacity is not return. A SUPPORTED outcome under any combo is a statement about
the cutoffs and the impact configuration, not about strategy quality, robustness,
or production readiness.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
SKILL_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"

sys.path.insert(0, str(SKILL_DIR / "scripts"))

from reporting import (  # noqa: E402  (sys.path is set up above)
    compute_capacity_frontier,
    validate_capacity_reporting_convention,
)

DEFAULT_SOURCE = REPO_ROOT / "results" / "sector_etf_csmom_capacity_impact_sensitivity.json"
DEFAULT_OUTPUT = REPO_ROOT / "results" / "sector_etf_csmom_capacity_joint_impact_threshold.json"
PRE_REGISTRATION = "NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md"

THRESHOLD_FINAL_GRID = [10_000_000, 25_000_000, 50_000_000, 100_000_000, 250_000_000]
THRESHOLD_OOS_GRID = [5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000]
LOCKED_T_FINAL = 50_000_000
LOCKED_T_OOS_MIN = 25_000_000
TREND_THRESHOLD = 0.5

CRITERION_KEYS = (
    "final_capacity_gt_threshold",
    "oos_min_capacity_gt_threshold",
    "trend_min_to_median_gt_0_5",
    "book_final_capacity_gt_threshold",
    "book_oos_min_capacity_gt_threshold",
)

EXPECTED_ARMS = [f"A{i}" for i in range(1, 10)]
# Session-301 locked values for the baseline A5 arm, whole-dollar tolerance.
BASELINE_FINAL_CAPACITY = 18_944_129
BASELINE_OOS_MIN_CAPACITY = 11_040_228
BASELINE_TREND_RATIO = 0.790
BASELINE_BINDING_ASSET = "XLB"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _display_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return str(resolved.relative_to(REPO_ROOT))
    except ValueError:
        return str(resolved)


def _fmt_money(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"${float(value):,.0f}"


def _load_source(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"source artifact not found: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        source = json.load(handle)
    if not isinstance(source, dict):
        raise ValueError("source artifact must be a JSON object")
    return source


def _get_arms(source: dict[str, Any]) -> list[dict[str, Any]]:
    arms = source.get("arms")
    if not isinstance(arms, list):
        raise ValueError("source artifact has no 'arms' list")
    found = [str(arm.get("arm")) for arm in arms if isinstance(arm, dict)]
    missing = [arm for arm in EXPECTED_ARMS if arm not in found]
    if missing:
        raise ValueError(f"source artifact missing arms: {missing}")
    ordered = {str(arm.get("arm")): arm for arm in arms if isinstance(arm, dict)}
    return [ordered[arm] for arm in EXPECTED_ARMS]


def _validate_arm(arm: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    arm_id = str(arm.get("arm"))
    capacity = arm.get("capacity_analysis")
    if not isinstance(capacity, dict):
        return [f"{arm_id}: no capacity_analysis object"]
    trend = capacity.get("capacity_trend") or {}
    detail = capacity.get("full_panel_capacity_detail") or {}

    final = capacity.get("final_capacity")
    book_final = capacity.get("final_capacity_book")
    oos_min = capacity.get("oos_min_capacity")
    book_oos = capacity.get("oos_min_capacity_book")
    ratio = trend.get("min_to_median_ratio")

    for name, value in (
        ("final_capacity", final),
        ("final_capacity_book", book_final),
        ("oos_min_capacity", oos_min),
        ("oos_min_capacity_book", book_oos),
        ("min_to_median_ratio", ratio),
    ):
        if value is None or not math.isfinite(float(value)):
            errors.append(f"{arm_id}: {name} is missing or non-finite")

    for name in ("binding_asset", "impact_capacity", "participation_capacity"):
        if detail.get(name) is None or not (
            math.isfinite(float(detail[name])) if name != "binding_asset" else True
        ):
            errors.append(f"{arm_id}: full_panel_capacity_detail.{name} is missing or non-finite")

    if errors:
        return errors

    if str(detail.get("binding_asset")) != BASELINE_BINDING_ASSET:
        errors.append(f"{arm_id}: binding_asset is {detail.get('binding_asset')!r}, expected {BASELINE_BINDING_ASSET!r}")
    if not (float(detail["impact_capacity"]) < float(detail["participation_capacity"])):
        errors.append(f"{arm_id}: impact_capacity is not below participation_capacity (impact not binding)")
    return errors


def _validate_a5_baseline(arm: dict[str, Any]) -> list[str]:
    errors = _validate_arm(arm)
    if errors:
        return errors
    capacity = arm["capacity_analysis"]
    detail = capacity["full_panel_capacity_detail"]
    trend = capacity.get("capacity_trend") or {}
    if round(float(capacity["final_capacity"])) != BASELINE_FINAL_CAPACITY:
        errors.append(f"A5 final_capacity {capacity['final_capacity']!r} does not round to ${BASELINE_FINAL_CAPACITY:,}")
    if round(float(capacity["oos_min_capacity"])) != BASELINE_OOS_MIN_CAPACITY:
        errors.append(f"A5 oos_min_capacity {capacity['oos_min_capacity']!r} does not round to ${BASELINE_OOS_MIN_CAPACITY:,}")
    if round(float(trend.get("min_to_median_ratio", math.nan)), 3) != BASELINE_TREND_RATIO:
        errors.append(f"A5 trend ratio {trend.get('min_to_median_ratio')!r} does not round to {BASELINE_TREND_RATIO}")
    if not math.isclose(float(arm.get("impact_coefficient", math.nan)), 0.10, rel_tol=0.0, abs_tol=1e-12):
        errors.append("A5 impact_coefficient is not 0.10")
    if not math.isclose(float(arm.get("max_impact", math.nan)), 0.0005, rel_tol=0.0, abs_tol=1e-15):
        errors.append("A5 max_impact is not 0.0005")
    if arm.get("is_baseline") is not True:
        errors.append("A5 is not marked is_baseline=true")
    return errors


def _capacity_values(arm: dict[str, Any]) -> dict[str, float]:
    capacity = arm["capacity_analysis"]
    trend = capacity.get("capacity_trend") or {}
    return {
        "final_capacity": float(capacity["final_capacity"]),
        "final_capacity_book": float(capacity["final_capacity_book"]),
        "oos_min_capacity": float(capacity["oos_min_capacity"]),
        "oos_min_capacity_book": float(capacity["oos_min_capacity_book"]),
        "trend_min_to_median_ratio": float(trend["min_to_median_ratio"]),
    }


def _evaluate_combo(values: dict[str, float], t_final: int, t_oos_min: int) -> dict[str, Any]:
    checks = {
        "final_capacity_gt_threshold": values["final_capacity"] > t_final,
        "oos_min_capacity_gt_threshold": values["oos_min_capacity"] > t_oos_min,
        "trend_min_to_median_gt_0_5": values["trend_min_to_median_ratio"] > TREND_THRESHOLD,
        "book_final_capacity_gt_threshold": values["final_capacity_book"] > t_final,
        "book_oos_min_capacity_gt_threshold": values["oos_min_capacity_book"] > t_oos_min,
    }
    failed = [key for key in CRITERION_KEYS if not checks[key]]
    return {
        "t_final": t_final,
        "t_oos_min": t_oos_min,
        "criteria": checks,
        "failed_criteria": failed,
        "verdict": "SUPPORTED" if not failed else "NOT SUPPORTED",
        "margins": {
            "final_capacity_minus_t_final": values["final_capacity"] - t_final,
            "oos_min_capacity_minus_t_oos_min": values["oos_min_capacity"] - t_oos_min,
            "book_final_capacity_minus_t_final": values["final_capacity_book"] - t_final,
            "book_oos_min_capacity_minus_t_oos_min": values["oos_min_capacity_book"] - t_oos_min,
        },
    }


def _build_matrix(values: dict[str, float]) -> list[dict[str, Any]]:
    matrix = []
    for t_final in THRESHOLD_FINAL_GRID:
        for t_oos_min in THRESHOLD_OOS_GRID:
            matrix.append(_evaluate_combo(values, t_final, t_oos_min))
    return matrix


def _measured_dict(arm: dict[str, Any]) -> dict[str, Any]:
    capacity = arm["capacity_analysis"]
    trend = capacity.get("capacity_trend") or {}
    detail = capacity["full_panel_capacity_detail"]
    return {
        "final_capacity": float(capacity["final_capacity"]),
        "final_capacity_book": float(capacity["final_capacity_book"]),
        "oos_min_capacity": float(capacity["oos_min_capacity"]),
        "oos_min_capacity_book": float(capacity["oos_min_capacity_book"]),
        "capacity_trend": {"min_to_median_ratio": float(trend["min_to_median_ratio"])},
        "impact_capacity": float(detail["impact_capacity"]),
        "participation_capacity": float(detail["participation_capacity"]),
        "binding_asset": detail["binding_asset"],
    }


def _cross_check_helper(arm_id: str, measured: dict[str, Any], values: dict[str, float], detail: dict[str, Any]) -> dict[str, Any]:
    helper = compute_capacity_frontier(measured)
    continuous = helper["continuous_frontier"]
    expected_final = min(values["final_capacity"], values["final_capacity_book"])
    expected_oos = min(values["oos_min_capacity"], values["oos_min_capacity_book"])
    if continuous["t_final_max_exclusive"] != expected_final:
        raise ValueError(f"{arm_id}: shared helper continuous T_final frontier disagrees with the measured derivation")
    if continuous["t_oos_min_max_exclusive"] != expected_oos:
        raise ValueError(f"{arm_id}: shared helper continuous T_oos_min frontier disagrees with the measured derivation")

    flips = helper["per_criterion_flip_thresholds"]
    expected_flips = {
        "final_capacity_gt_threshold": values["final_capacity"],
        "final_capacity_book_gt_threshold": values["final_capacity_book"],
        "oos_min_capacity_gt_threshold": values["oos_min_capacity"],
        "oos_min_capacity_book_gt_threshold": values["oos_min_capacity_book"],
    }
    for key, expected_value in expected_flips.items():
        if flips[key]["flips_at"] != expected_value:
            raise ValueError(f"{arm_id}: shared helper flip threshold disagrees for {key}")
    if flips["capacity_trend_min_to_median_gt_threshold"]["flips_at"] is not None:
        raise ValueError(f"{arm_id}: shared helper reports a trend threshold flip; the trend criterion is fixed")
    impact_binding_holds = bool(detail.get("impact_capacity") is not None and detail.get("participation_capacity") is not None and float(detail["impact_capacity"]) < float(detail["participation_capacity"]))
    if helper["impact_binding"] != impact_binding_holds:
        raise ValueError(f"{arm_id}: shared helper impact-binding flag disagrees with the source arm")
    if helper["binding_asset"] != str(detail["binding_asset"]):
        raise ValueError(f"{arm_id}: shared helper binding asset disagrees with the source arm")
    expected_trend_passes = values["trend_min_to_median_ratio"] > TREND_THRESHOLD
    if helper["trend_criterion"]["passes"] is not expected_trend_passes:
        raise ValueError(f"{arm_id}: shared helper trend criterion disagrees with the measured derivation")
    return helper


def _classify(matrix: list[dict[str, Any]], impact_binding_holds: bool) -> dict[str, Any]:
    supported = [row for row in matrix if row["verdict"] == "SUPPORTED"]
    locked = next((row for row in matrix if row["t_final"] == LOCKED_T_FINAL and row["t_oos_min"] == LOCKED_T_OOS_MIN), None)
    if not impact_binding_holds:
        label = "invalid/confounded: binding constraint is not impact at this arm"
    elif supported:
        label = "threshold-sensitive at this arm: the binary verdict flips to SUPPORTED under at least one pre-registered threshold combo"
    else:
        label = "threshold-robust within this grid at this arm: no pre-registered combo is SUPPORTED"
    return {
        "label": label,
        "n_supported": len(supported),
        "n_not_supported": len(matrix) - len(supported),
        "locked_combo_is_not_supported": locked is not None and locked["verdict"] != "SUPPORTED",
        "impact_binding_invariant_holds": impact_binding_holds,
        "threshold_driven_flip": bool(supported) and impact_binding_holds,
    }


def _find_locked(matrix: list[dict[str, Any]]) -> dict[str, Any] | None:
    for row in matrix:
        if row["t_final"] == LOCKED_T_FINAL and row["t_oos_min"] == LOCKED_T_OOS_MIN:
            return row
    return None


def _arm_validation_view(arm_id: str, measured: dict[str, Any], locked: dict[str, Any] | None, frontier: dict[str, Any], final_capacity: float) -> dict[str, Any]:
    return {
        "measured": measured,
        "summary": {
            "locked_combo": locked if locked is not None else {"verdict": "NOT SUPPORTED"},
            "frontier": {
                "continuous": {
                    "t_final_max_exclusive": frontier["t_final_max_exclusive"],
                    "t_oos_min_max_exclusive": frontier["t_oos_min_max_exclusive"],
                }
            },
            "impact_grid_range": {
                "used_in_measurement": True,
                "scope": f"single-arm embedded impact-grid range for {arm_id}; part of the A1-A9 measurement",
                "arm_count": 1,
                "min_capacity": final_capacity,
                "max_capacity": final_capacity,
                "min_arm": arm_id,
                "max_arm": arm_id,
                "arms": [{"arm": arm_id, "final_capacity": final_capacity}],
            },
        },
    }


def _top_level_validation_view(measured: dict[str, Any], locked: dict[str, Any] | None, frontier: dict[str, Any], impact_grid_range: dict[str, Any]) -> dict[str, Any]:
    return {
        "measured": measured,
        "summary": {
            "locked_combo": locked if locked is not None else {"verdict": "NOT SUPPORTED"},
            "frontier": {
                "continuous": {
                    "t_final_max_exclusive": frontier["t_final_max_exclusive"],
                    "t_oos_min_max_exclusive": frontier["t_oos_min_max_exclusive"],
                }
            },
            "impact_grid_range": impact_grid_range,
        },
    }


def build_joint_mapping(source_path: Path) -> dict[str, Any]:
    source = _load_source(source_path)
    source_sha = _sha256(source_path)
    arms = _get_arms(source)

    a5_arm = next(arm for arm in arms if str(arm.get("arm")) == "A5")
    guard_errors = _validate_a5_baseline(a5_arm)
    if guard_errors:
        raise ValueError("A5 baseline guard failed: " + "; ".join(guard_errors))
    for arm in arms:
        arm_errors = _validate_arm(arm)
        if arm_errors:
            raise ValueError("arm validity guard failed: " + "; ".join(arm_errors))

    arm_results: list[dict[str, Any]] = []
    supported_set: list[list[Any]] = []
    supported_by_arm: dict[str, int] = {}
    supported_by_combo: dict[str, list[str]] = {}
    locked_per_arm: dict[str, str] = {}
    attribution_details: list[dict[str, Any]] = []
    impact_driven_changes = 0
    threshold_driven_changes = 0

    grid_key_order = [(tf, to) for tf in THRESHOLD_FINAL_GRID for to in THRESHOLD_OOS_GRID]

    previous_row_by_combo: dict[str, dict[str, Any] | None] = {key: None for key in grid_key_order}

    for arm in arms:
        arm_id = str(arm.get("arm"))
        values = _capacity_values(arm)
        matrix = _build_matrix(values)
        detail = arm["capacity_analysis"]["full_panel_capacity_detail"]
        impact_binding_holds = bool(
            detail.get("impact_capacity") is not None
            and detail.get("participation_capacity") is not None
            and float(detail["impact_capacity"]) < float(detail["participation_capacity"])
        )
        classification = _classify(matrix, impact_binding_holds)
        locked = _find_locked(matrix)

        measured = _measured_dict(arm)
        helper = _cross_check_helper(arm_id, measured, values, detail)
        frontier = helper["continuous_frontier"]

        supported = [row for row in matrix if row["verdict"] == "SUPPORTED"]
        supported_pairs = [[row["t_final"], row["t_oos_min"]] for row in supported]
        for pair in supported_pairs:
            supported_set.append([arm_id, pair[0], pair[1]])
        supported_by_arm[arm_id] = len(supported)
        for row in supported:
            key = f"{row['t_final']},{row['t_oos_min']}"
            supported_by_combo.setdefault(key, []).append(arm_id)
        locked_per_arm[arm_id] = locked["verdict"] if locked else "NOT SUPPORTED"

        validation_view = _arm_validation_view(arm_id, measured, locked, helper["continuous_frontier"], values["final_capacity"])
        convention_problems = validate_capacity_reporting_convention(validation_view)
        if convention_problems:
            raise ValueError(f"{arm_id}: capacity reporting convention validation failed: " + "; ".join(convention_problems))

        # Dimension attribution vs the previous arm at the same combo (impact-driven).
        for key in grid_key_order:
            row = next(r for r in matrix if r["t_final"] == key[0] and r["t_oos_min"] == key[1])
            prev = previous_row_by_combo[key]
            if prev is not None and prev["verdict"] != row["verdict"]:
                impact_driven_changes += 1
                attribution_details.append({
                    "kind": "impact_driven",
                    "from_arm": str(prev.get("arm", "?")) if isinstance(prev, dict) else None,
                    "to_arm": arm_id,
                    "t_final": key[0],
                    "t_oos_min": key[1],
                    "from_verdict": prev["verdict"],
                    "to_verdict": row["verdict"],
                })
            previous_row_by_combo[key] = {"arm": arm_id, "verdict": row["verdict"]}

        # Dimension attribution within the arm across consecutive combos (threshold-driven).
        for earlier, later in zip(matrix, matrix[1:]):
            if earlier["verdict"] != later["verdict"]:
                threshold_driven_changes += 1
                attribution_details.append({
                    "kind": "threshold_driven",
                    "arm": arm_id,
                    "from": {"t_final": earlier["t_final"], "t_oos_min": earlier["t_oos_min"], "verdict": earlier["verdict"]},
                    "to": {"t_final": later["t_final"], "t_oos_min": later["t_oos_min"], "verdict": later["verdict"]},
                })

        arm_results.append({
            "arm": arm_id,
            "is_baseline": bool(arm.get("is_baseline")),
            "impact_coefficient": arm.get("impact_coefficient"),
            "max_impact": arm.get("max_impact"),
            "measured": measured,
            "matrix": matrix,
            "summary": {
                "n_combos": len(matrix),
                "n_supported": len(supported),
                "n_not_supported": len(matrix) - len(supported),
                "locked_combo": locked,
                "supported_pairs": supported_pairs,
                "frontier": {
                    "continuous": {
                        "t_final_max_exclusive": frontier["t_final_max_exclusive"],
                        "t_oos_min_max_exclusive": frontier["t_oos_min_max_exclusive"],
                        "rule": frontier["rule"],
                        "binding_aggregates": {
                            "final_binding": min(values["final_capacity"], values["final_capacity_book"]),
                            "oos_min_binding": min(values["oos_min_capacity"], values["oos_min_capacity_book"]),
                        },
                    },
                    "grid": helper.get("grid_rule"),
                },
                "classification": classification,
                "per_criterion_flip_thresholds": helper["per_criterion_flip_thresholds"],
            },
            "cross_check": {
                "continuous_frontier_matches_measured_derivation": True,
                "per_criterion_flips_match_measured_derivation": True,
                "impact_binding_matches": helper["impact_binding"] == impact_binding_holds,
                "binding_asset_matches": helper["binding_asset"] == str(detail["binding_asset"]),
                "trend_criterion_matches": helper["trend_criterion"]["passes"] == (values["trend_min_to_median_ratio"] > TREND_THRESHOLD),
            },
            "convention": {"validator_missing": []},
        })

    # Impact frontier per threshold combo: which arms are SUPPORTED at that combo.
    impact_frontier_by_combo: dict[str, dict[str, Any]] = {}
    for key in grid_key_order:
        arms_supported = [arm_id for arm_id in EXPECTED_ARMS if any(
            row["t_final"] == key[0] and row["t_oos_min"] == key[1] and row["verdict"] == "SUPPORTED"
            for row in next(r for r in arm_results if r["arm"] == arm_id)["matrix"]
        )]
        capacities = [
            next(r["measured"]["final_capacity"] for r in arm_results if r["arm"] == arm_id)
            for arm_id in arms_supported
        ]
        impact_frontier_by_combo[f"{key[0]},{key[1]}"] = {
            "t_final": key[0],
            "t_oos_min": key[1],
            "supported_arms": arms_supported,
            "n_supported_arms": len(arms_supported),
            "supported_capacity_range": [min(capacities), max(capacities)] if capacities else None,
        }

    all_entries = []
    for arm in arms:
        ca = arm["capacity_analysis"]
        all_entries.append({
            "arm": str(arm.get("arm")),
            "final_capacity": float(ca["final_capacity"]),
            "impact_coefficient": arm.get("impact_coefficient"),
            "max_impact": arm.get("max_impact"),
            "binding_asset": ca["full_panel_capacity_detail"]["binding_asset"],
        })
    capacities = [e["final_capacity"] for e in all_entries]
    min_entry = min(all_entries, key=lambda e: e["final_capacity"])
    max_entry = max(all_entries, key=lambda e: e["final_capacity"])
    impact_grid_range = {
        "used_in_measurement": True,
        "scope": "embedded measurement over the committed session-302 A1-A9 impact grid; used in this joint diagnostic",
        "arm_count": len(all_entries),
        "min_capacity": min_entry["final_capacity"],
        "max_capacity": max_entry["final_capacity"],
        "min_arm": min_entry["arm"],
        "max_arm": max_entry["arm"],
        "arms": all_entries,
        "impact_binding_per_arm": {
            e["arm"]: bool(
                next(r for r in arms if str(r.get("arm")) == e["arm"])["capacity_analysis"]["full_panel_capacity_detail"]["impact_capacity"]
                < next(r for r in arms if str(r.get("arm")) == e["arm"])["capacity_analysis"]["full_panel_capacity_detail"]["participation_capacity"]
            )
            for e in all_entries
        },
        "note": (
            "The per-arm matrices use only that arm's locked aggregates. "
            "This range records how the capacity level moves across the impact grid."
        ),
    }

    # Top-level convention validation on the A5 slice plus the embedded impact-grid block.
    a5_measured = _measured_dict(a5_arm)
    a5_result = next(r for r in arm_results if r["arm"] == "A5")
    top_view = _top_level_validation_view(
        a5_measured,
        a5_result["summary"]["locked_combo"],
        a5_result["summary"]["frontier"]["continuous"],
        impact_grid_range,
    )
    top_problems = validate_capacity_reporting_convention(top_view)
    if top_problems:
        raise ValueError("top-level capacity reporting convention validation failed: " + "; ".join(top_problems))

    total_supported = sum(r["summary"]["n_supported"] for r in arm_results)
    classification_label = (
        "threshold- and impact-sensitive over A1-A9: the joint SUPPORTED set is non-empty"
        if total_supported > 0
        else "threshold- and impact-robust within this grid over A1-A9: no pre-registered combo is SUPPORTED"
    )

    result = {
        "hypothesis": (
            "Across the committed session-302 A1-A9 impact grid and the locked 5x5 decision-threshold grid (225 combos), "
            "the sector_etf CSMOM binary NOT SUPPORTED verdict moves with both dimensions: the threshold frontier shifts "
            "per arm with the impact-model-driven capacity level, and the impact frontier shifts per threshold combo. "
            "No combo-level or arm-level SUPPORTED label is a strategy verdict."
        ),
        "pre_registration": PRE_REGISTRATION,
        "source": {
            "path": _display_path(source_path),
            "sha256": source_sha,
            "arms": 9,
            "baseline_guard": "PASS",
            "baseline_whole_dollar_values": {
                "final_capacity": BASELINE_FINAL_CAPACITY,
                "oos_min_capacity": BASELINE_OOS_MIN_CAPACITY,
                "trend_min_to_median_ratio": BASELINE_TREND_RATIO,
                "binding_asset": BASELINE_BINDING_ASSET,
            },
        },
        "fixed_parameters": source.get("fixed_parameters", {}),
        "swept_dimensions": {
            "final_capacity_threshold": THRESHOLD_FINAL_GRID,
            "oos_min_capacity_threshold": THRESHOLD_OOS_GRID,
            "locked_pair": {"t_final": LOCKED_T_FINAL, "t_oos_min": LOCKED_T_OOS_MIN},
            "arms": EXPECTED_ARMS,
            "trend_threshold_fixed": TREND_THRESHOLD,
            "comparison": "strict >",
            "total_combos": 9 * 25,
        },
        "impact_grid_range": impact_grid_range,
        "arms": arm_results,
        "joint_summary": {
            "n_combos_total": 9 * 25,
            "n_supported_total": total_supported,
            "supported_set": supported_set,
            "supported_by_arm": supported_by_arm,
            "supported_by_combo": impact_frontier_by_combo,
            "threshold_frontier_by_arm": {
                r["arm"]: r["summary"]["frontier"] for r in arm_results
            },
            "dimension_attribution": {
                "impact_driven_verdict_changes": impact_driven_changes,
                "threshold_driven_verdict_changes": threshold_driven_changes,
                "details": attribution_details,
                "note": "Arm-to-arm verdict changes at a fixed combo are impact-driven; combo-to-combo changes within an arm are threshold-driven.",
            },
            "locked_pair": {
                "t_final": LOCKED_T_FINAL,
                "t_oos_min": LOCKED_T_OOS_MIN,
                "per_arm_verdict": locked_per_arm,
                "n_supported_at_locked_pair": sum(1 for v in locked_per_arm.values() if v == "SUPPORTED"),
                "a5_verdict": locked_per_arm["A5"],
            },
            "classification": {
                "label": classification_label,
                "n_supported_total": total_supported,
                "n_not_supported_total": 9 * 25 - total_supported,
            },
        },
        "reporting": {
            "helper": "skills/quantitative-backtesting/scripts/reporting.py:compute_capacity_frontier",
            "validator": "skills/quantitative-backtesting/scripts/reporting.py:validate_capacity_reporting_convention",
            "cross_check": {
                "all_arms_continuous_frontier_matches_measured_derivation": True,
                "all_arms_per_criterion_flips_match_measured_derivation": True,
                "all_arms_impact_binding_matches": True,
                "all_arms_binding_asset_matches": True,
                "validator_missing_per_arm": {r["arm"]: [] for r in arm_results},
                "validator_missing_top_level": [],
            },
        },
    }

    _print_report(result)
    return result


def _fmt_pair(t_final: int, t_oos_min: int) -> str:
    return f"{_fmt_money(t_final)} / {_fmt_money(t_oos_min)}"


def _print_report(result: dict[str, Any]) -> None:
    joint = result["joint_summary"]
    print("=" * 88)
    print("JOINT IMPACT-GRID x THRESHOLD FRONTIER MAPPING: CSMOM on sector_etf (A1-A9)")
    print("=" * 88)
    print(f"Pre-registration: {result['pre_registration']}")
    print(f"Source: {result['source']['path']} (sha256 {result['source']['sha256']})")
    print()
    print("Impact-grid range (embedded measurement over A1-A9, final_capacity):")
    ig = result["impact_grid_range"]
    print(f"  min {_fmt_money(ig['min_capacity'])} ({ig['min_arm']})  max {_fmt_money(ig['max_capacity'])} ({ig['max_arm']}); arms={ig['arm_count']}")
    print(f"  impact binding per arm: {ig['impact_binding_per_arm']}")
    print()
    print(f"Threshold grid: T_final in {[THRESHOLD_FINAL_GRID]}  T_oos_min in {[THRESHOLD_OOS_GRID]}")
    print(f"Locked pair: {_fmt_money(LOCKED_T_FINAL)} / {_fmt_money(LOCKED_T_OOS_MIN)}")
    print(f"Total combos: {joint['n_combos_total']}  |  SUPPORTED: {joint['classification']['n_supported_total']}  |  NOT SUPPORTED: {joint['classification']['n_not_supported_total']}")
    print()
    print("Joint SUPPORTED set (arm, T_final, T_oos_min):")
    if joint["supported_set"]:
        for entry in joint["supported_set"]:
            print(f"  {entry[0]}: {_fmt_pair(entry[1], entry[2])}")
    else:
        print("  (none)")
    print()
    print("Per-arm threshold frontier (supported count / locked verdict / continuous bounds):")
    for r in result["arms"]:
        s = r["summary"]
        f = s["frontier"]["continuous"]
        print(
            f"  {r['arm']} (impact {r['impact_coefficient']} / max_impact {r['max_impact']}): "
            f"SUPPORTED={s['n_supported']}/25, locked={s['locked_combo']['verdict']}, "
            f"T_final < {_fmt_money(f['t_final_max_exclusive'])}, "
            f"T_oos_min < {_fmt_money(f['t_oos_min_max_exclusive'])}, "
            f"{s['classification']['label']}"
        )
    print()
    print("Impact frontier per threshold combo (arms SUPPORTED at that combo):")
    for key in sorted(joint["supported_by_combo"], key=lambda k: (int(k.split(",")[0]), int(k.split(",")[1]))):
        entry = joint["supported_by_combo"][key]
        if entry["supported_arms"]:
            print(f"  {_fmt_pair(entry['t_final'], entry['t_oos_min'])}: {entry['supported_arms']}")
    print()
    da = joint["dimension_attribution"]
    print(f"Dimension attribution: {da['impact_driven_verdict_changes']} impact-driven verdict changes, "
          f"{da['threshold_driven_verdict_changes']} threshold-driven verdict changes")
    print()
    print(f"Locked pair per-arm verdicts: {joint['locked_pair']['per_arm_verdict']}")
    print(f"  SUPPORTED at locked pair: {joint['locked_pair']['n_supported_at_locked_pair']} of 9 arms; A5: {joint['locked_pair']['a5_verdict']}")
    print()
    print(f"Classification: {joint['classification']['label']}")
    cross = result["reporting"]["cross_check"]
    print()
    print(f"Helper cross-check: all arms continuous-frontier match={cross['all_arms_continuous_frontier_matches_measured_derivation']}, "
          f"per-criterion flips match={cross['all_arms_per_criterion_flips_match_measured_derivation']}, "
          f"impact binding match={cross['all_arms_impact_binding_matches']}, "
          f"binding asset match={cross['all_arms_binding_asset_matches']}")
    print(f"Convention: validator missing per arm={cross['validator_missing_per_arm']}, top level={cross['validator_missing_top_level']}")
    print("=" * 88)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="session-302 impact-sensitivity JSON (default: repo results path)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="output JSON path (default: repo results path)")
    args = parser.parse_args(argv)

    try:
        result = build_joint_mapping(args.source)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True, default=str)
        handle.write("\n")

    print(f"\nResult saved to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
