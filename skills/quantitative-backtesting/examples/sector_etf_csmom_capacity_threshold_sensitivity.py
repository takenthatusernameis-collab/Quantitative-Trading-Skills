#!/usr/bin/env python3
"""Decision-threshold sensitivity of the A5 CSMOM capacity verdict on `sector_etf`.

Pre-registration (locked before measurement): see
NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md.

This script does not re-run the backtest. It reads the session-302 impact-sensitivity
artifact, validates that its A5 arm matches the session-301 locked configuration, and
re-applies a pre-registered 5x5 grid of decision thresholds to the A5 capacity
aggregates. The output is a deterministic threshold matrix plus the continuous and
grid frontiers at which the binary SUPPORTED/NOT SUPPORTED verdict would flip.

Capacity is not return. A SUPPORTED outcome under any threshold combo is a statement
about the cutoffs, not about strategy quality, robustness, or production readiness.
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
DEFAULT_OUTPUT = REPO_ROOT / "results" / "sector_etf_csmom_capacity_threshold_sensitivity.json"
PRE_REGISTRATION = "NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md"

A5_ARM = "A5"
A5_IMPACT_COEFFICIENT = 0.10
A5_MAX_IMPACT = 0.0005

BASELINE_FINAL_CAPACITY = 18_944_129
BASELINE_OOS_MIN_CAPACITY = 11_040_228
BASELINE_TREND_RATIO = 0.790
BASELINE_BINDING_ASSET = "XLB"

TREND_THRESHOLD = 0.5
LOCKED_T_FINAL = 50_000_000
LOCKED_T_OOS_MIN = 25_000_000

THRESHOLD_FINAL_GRID = [10_000_000, 25_000_000, 50_000_000, 100_000_000, 250_000_000]
THRESHOLD_OOS_GRID = [5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000]

CRITERION_KEYS = (
    "final_capacity_gt_threshold",
    "oos_min_capacity_gt_threshold",
    "trend_min_to_median_gt_0_5",
    "book_final_capacity_gt_threshold",
    "book_oos_min_capacity_gt_threshold",
)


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


def _load_source(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"source artifact not found: {path}")
    with open(path, "r", encoding="utf-8") as handle:
        source = json.load(handle)
    if not isinstance(source, dict):
        raise ValueError("source artifact must be a JSON object")
    return source


def _get_a5_arm(source: dict[str, Any]) -> dict[str, Any]:
    arms = source.get("arms")
    if not isinstance(arms, list):
        raise ValueError("source artifact has no 'arms' list")
    matches = [
        arm
        for arm in arms
        if isinstance(arm, dict)
        and (
            arm.get("arm") == A5_ARM
            or (
                math.isclose(float(arm.get("impact_coefficient", math.nan)), A5_IMPACT_COEFFICIENT, rel_tol=0.0, abs_tol=1e-12)
                and math.isclose(float(arm.get("max_impact", math.nan)), A5_MAX_IMPACT, rel_tol=0.0, abs_tol=1e-15)
            )
        )
    ]
    if len(matches) != 1:
        raise ValueError(f"expected exactly one A5 arm, found {len(matches)}")
    return matches[0]


def _validate_a5(arm: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if arm.get("is_baseline") is not True:
        errors.append("A5 is not marked is_baseline=true")
    if not math.isclose(float(arm.get("impact_coefficient", math.nan)), A5_IMPACT_COEFFICIENT, rel_tol=0.0, abs_tol=1e-12):
        errors.append("A5 impact_coefficient is not 0.10")
    if not math.isclose(float(arm.get("max_impact", math.nan)), A5_MAX_IMPACT, rel_tol=0.0, abs_tol=1e-15):
        errors.append("A5 max_impact is not 0.0005")

    capacity = arm.get("capacity_analysis")
    if not isinstance(capacity, dict):
        return errors + ["A5 has no capacity_analysis object"]

    final = capacity.get("final_capacity")
    oos_min = capacity.get("oos_min_capacity")
    book_final = capacity.get("final_capacity_book")
    book_oos = capacity.get("oos_min_capacity_book")
    trend = (capacity.get("capacity_trend") or {}).get("min_to_median_ratio")

    for name, value in (
        ("final_capacity", final),
        ("oos_min_capacity", oos_min),
        ("final_capacity_book", book_final),
        ("oos_min_capacity_book", book_oos),
        ("min_to_median_ratio", trend),
    ):
        if value is None or not math.isfinite(float(value)):
            errors.append(f"A5 {name} is missing or non-finite")

    if errors:
        return errors

    if round(float(final)) != BASELINE_FINAL_CAPACITY:
        errors.append(f"A5 final_capacity {final!r} does not round to ${BASELINE_FINAL_CAPACITY:,}")
    if round(float(oos_min)) != BASELINE_OOS_MIN_CAPACITY:
        errors.append(f"A5 oos_min_capacity {oos_min!r} does not round to ${BASELINE_OOS_MIN_CAPACITY:,}")
    if round(float(trend), 3) != BASELINE_TREND_RATIO:
        errors.append(f"A5 trend ratio {trend!r} does not round to {BASELINE_TREND_RATIO}")

    detail = capacity.get("full_panel_capacity_detail") or {}
    if detail.get("binding_asset") != BASELINE_BINDING_ASSET:
        errors.append(f"A5 binding_asset is {detail.get('binding_asset')!r}, expected {BASELINE_BINDING_ASSET!r}")
    impact_capacity = detail.get("impact_capacity")
    participation_capacity = detail.get("participation_capacity")
    if impact_capacity is None or participation_capacity is None:
        errors.append("A5 full-panel impact/participation capacity is missing")
    elif not (float(impact_capacity) < float(participation_capacity)):
        errors.append("A5 impact_capacity is not below participation_capacity")
    return errors


def _capacity_values(arm: dict[str, Any]) -> dict[str, float]:
    capacity = arm["capacity_analysis"]
    trend = capacity.get("capacity_trend") or {}
    return {
        "final_capacity": float(capacity["final_capacity"]),
        "oos_min_capacity": float(capacity["oos_min_capacity"]),
        "final_capacity_book": float(capacity["final_capacity_book"]),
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


def _derive_frontier(values: dict[str, float], matrix: list[dict[str, Any]]) -> dict[str, Any]:
    binding_final = min(values["final_capacity"], values["final_capacity_book"])
    binding_oos_min = min(values["oos_min_capacity"], values["oos_min_capacity_book"])
    supported = [row for row in matrix if row["verdict"] == "SUPPORTED"]
    supported_pairs = [[row["t_final"], row["t_oos_min"]] for row in supported]

    grid_t_final_supported = sorted({row["t_final"] for row in supported})
    grid_t_oos_supported = sorted({row["t_oos_min"] for row in supported})

    return {
        "continuous": {
            "t_final_max_exclusive": binding_final,
            "t_oos_min_max_exclusive": binding_oos_min,
            "rule": "SUPPORTED requires T_final < min(final_capacity, final_capacity_book) and T_oos_min < min(oos_min_capacity, oos_min_capacity_book), with the trend criterion independent of thresholds",
            "binding_aggregates": {
                "final_capacity": values["final_capacity"],
                "final_capacity_book": values["final_capacity_book"],
                "oos_min_capacity": values["oos_min_capacity"],
                "oos_min_capacity_book": values["oos_min_capacity_book"],
            },
        },
        "grid": {
            "n_supported": len(supported),
            "supported_pairs": supported_pairs,
            "max_t_final_supported": grid_t_final_supported[-1] if grid_t_final_supported else None,
            "max_t_oos_min_supported": grid_t_oos_supported[-1] if grid_t_oos_supported else None,
            "single_point_frontier": len(supported) == 1,
        },
    }


def _per_criterion_flips(values: dict[str, float]) -> dict[str, Any]:
    return {
        "final_capacity_gt_threshold": {
            "flips_at": values["final_capacity"],
            "passes_when": "T_final < final_capacity",
        },
        "oos_min_capacity_gt_threshold": {
            "flips_at": values["oos_min_capacity"],
            "passes_when": "T_oos_min < oos_min_capacity",
        },
        "trend_min_to_median_gt_0_5": {
            "flips_at": None,
            "passes_when": "fixed: 0.790 > 0.5; the swept thresholds do not enter this criterion",
        },
        "book_final_capacity_gt_threshold": {
            "flips_at": values["final_capacity_book"],
            "passes_when": "T_final < final_capacity_book",
        },
        "book_oos_min_capacity_gt_threshold": {
            "flips_at": values["oos_min_capacity_book"],
            "passes_when": "T_oos_min < oos_min_capacity_book",
        },
    }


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


def _cross_check_helper(
    measured: dict[str, Any],
    values: dict[str, float],
    impact_binding_holds: bool,
    binding_asset: str,
) -> dict[str, Any]:
    """Cross-check the example's frontier derivation against the shared helper.

    The shared helper is the single source of truth for the derivation rule.
    If it ever disagrees with the example's matrix logic, the diagnostic aborts
    rather than writing two conflicting frontiers.
    """
    helper = compute_capacity_frontier(measured)
    continuous = helper["continuous_frontier"]
    expected_final = min(values["final_capacity"], values["final_capacity_book"])
    expected_oos = min(values["oos_min_capacity"], values["oos_min_capacity_book"])
    if continuous["t_final_max_exclusive"] != expected_final:
        raise ValueError(
            "shared helper continuous T_final frontier disagrees with the example derivation"
        )
    if continuous["t_oos_min_max_exclusive"] != expected_oos:
        raise ValueError(
            "shared helper continuous T_oos_min frontier disagrees with the example derivation"
        )

    flips = helper["per_criterion_flip_thresholds"]
    expected_flips = {
        "final_capacity_gt_threshold": values["final_capacity"],
        "final_capacity_book_gt_threshold": values["final_capacity_book"],
        "oos_min_capacity_gt_threshold": values["oos_min_capacity"],
        "oos_min_capacity_book_gt_threshold": values["oos_min_capacity_book"],
    }
    for key, expected_value in expected_flips.items():
        if flips[key]["flips_at"] != expected_value:
            raise ValueError(f"shared helper flip threshold disagrees for {key}")
    if flips["capacity_trend_min_to_median_gt_threshold"]["flips_at"] is not None:
        raise ValueError(
            "shared helper reports a trend threshold flip; the trend criterion is fixed"
        )
    if helper["impact_binding"] != impact_binding_holds:
        raise ValueError("shared helper impact-binding flag disagrees with the source A5")
    if helper["binding_asset"] != binding_asset:
        raise ValueError("shared helper binding asset disagrees with the source A5")
    if helper["trend_criterion"]["passes"] is not (
        values["trend_min_to_median_ratio"] > TREND_THRESHOLD
    ):
        raise ValueError("shared helper trend criterion disagrees with the example derivation")
    return helper


def _impact_grid_range_prior_context(
    source: dict[str, Any],
    source_path: Path,
    source_sha: str,
    a5_capacity: float,
) -> dict[str, Any]:
    """Build the labeled prior-context impact-grid range from the source arms.

    This is context only: it is never used in the 25-combo matrix or the
    classification. It records the source path/SHA-256 so a reader can tell a
    cited prior measurement from a new one.
    """
    arms = source.get("arms")
    if not isinstance(arms, list) or not arms:
        raise ValueError("source artifact has no arms list for the impact-grid prior context")
    entries: list[tuple[str, float]] = []
    for arm in arms:
        if not isinstance(arm, dict):
            continue
        capacity = arm.get("capacity_analysis") or {}
        value = capacity.get("final_capacity")
        if value is None or not math.isfinite(float(value)):
            continue
        entries.append((str(arm.get("arm")), float(value)))
    if len(entries) < 2:
        raise ValueError("source artifact has fewer than two finite final_capacity arms")
    min_arm, min_value = min(entries, key=lambda item: item[1])
    max_arm, max_value = max(entries, key=lambda item: item[1])
    a5_matches = any(
        arm == A5_ARM and math.isclose(value, a5_capacity, rel_tol=0.0, abs_tol=1e-6)
        for arm, value in entries
    )
    if not a5_matches:
        raise ValueError("A5 capacity is not within the source impact-grid values")
    source_display = _display_path(source_path)
    return {
        "used_in_measurement": False,
        "scope": (
            "prior session-302 impact-grid measurement (A1-A9), cited as prior "
            "context only; not used in the 25-combo matrix and not re-measured here"
        ),
        "arm_count": len(entries),
        "min_capacity": min_value,
        "max_capacity": max_value,
        "min_arm": min_arm,
        "max_arm": max_arm,
        "a5_capacity": a5_capacity,
        "prior_context": {
            "source_path": source_display,
            "source_sha256": source_sha,
            "label": "prior measurement, not a re-measurement",
        },
        "note": (
            "The matrix and classification use only the locked A5 aggregates. "
            "This range is context for how the level depends on the impact model."
        ),
    }


def _criterion_pass_counts(matrix: list[dict[str, Any]]) -> dict[str, int]:
    return {key: sum(1 for row in matrix if row["criteria"][key]) for key in CRITERION_KEYS}


def _classify(matrix: list[dict[str, Any]], impact_binding_holds: bool) -> dict[str, Any]:
    supported = [row for row in matrix if row["verdict"] == "SUPPORTED"]
    locked = _find_locked(matrix)
    if not impact_binding_holds:
        label = "invalid/confounded: binding constraint is not impact at the source A5"
    elif supported:
        label = "threshold-sensitive at A5: the binary verdict flips to SUPPORTED under at least one pre-registered threshold combo"
    else:
        label = "threshold-robust within this grid at A5: no pre-registered combo is SUPPORTED"
    return {
        "label": label,
        "n_supported": len(supported),
        "n_not_supported": len(matrix) - len(supported),
        "locked_combo_is_not_supported": locked is not None and locked["verdict"] != "SUPPORTED",
        "impact_binding_invariant_holds": impact_binding_holds,
        "threshold_driven_flip": bool(supported) and impact_binding_holds,
        "interpretation": (
            "The flip, when present, is threshold-driven by construction because thresholds are the only varied input. "
            "The location of the measured capacity is impact-model-driven (session 302 shows the level varies across A1-A9). "
            "This diagnostic does not by itself separate impact-model tightness from genuinely low capacity."
        ),
    }


def _find_locked(matrix: list[dict[str, Any]]) -> dict[str, Any] | None:
    for row in matrix:
        if row["t_final"] == LOCKED_T_FINAL and row["t_oos_min"] == LOCKED_T_OOS_MIN:
            return row
    return None


def build_threshold_sensitivity(source_path: Path) -> dict[str, Any]:
    source = _load_source(source_path)
    source_sha = _sha256(source_path)
    arm = _get_a5_arm(source)
    guard_errors = _validate_a5(arm)
    if guard_errors:
        raise ValueError("A5 baseline guard failed: " + "; ".join(guard_errors))

    values = _capacity_values(arm)
    matrix = _build_matrix(values)
    frontier = _derive_frontier(values, matrix)
    detail = arm["capacity_analysis"]["full_panel_capacity_detail"]
    impact_binding_holds = bool(
        detail.get("impact_capacity") is not None
        and detail.get("participation_capacity") is not None
        and float(detail["impact_capacity"]) < float(detail["participation_capacity"])
    )
    classification = _classify(matrix, impact_binding_holds)
    locked = _find_locked(matrix)

    measured = _measured_dict(arm)
    helper = _cross_check_helper(
        measured,
        values,
        impact_binding_holds,
        str(detail["binding_asset"]),
    )
    impact_grid_range = _impact_grid_range_prior_context(
        source, source_path, source_sha, values["final_capacity"]
    )

    result = {
        "hypothesis": (
            "At the locked A5 impact configuration (0.10 / 5 bps), the binary NOT SUPPORTED verdict on the "
            "committed sector_etf CSMOM capacity result is sensitive to the decision thresholds: loosening both "
            "thresholds below the book-based capacities flips the verdict to SUPPORTED, while the measured capacity "
            "level remains impact-bound and unchanged."
        ),
        "pre_registration": PRE_REGISTRATION,
        "source": {
            "path": _display_path(source_path),
            "sha256": source_sha,
            "arm": A5_ARM,
            "impact_coefficient": A5_IMPACT_COEFFICIENT,
            "max_impact": A5_MAX_IMPACT,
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
            "trend_threshold_fixed": TREND_THRESHOLD,
            "comparison": "strict >",
        },
        "measured_a5": {
            **values,
            "full_panel_capacity_detail": {
                "impact_capacity": detail.get("impact_capacity"),
                "participation_capacity": detail.get("participation_capacity"),
                "binding_asset": detail.get("binding_asset"),
                "impact_binds": impact_binding_holds,
            },
        },
        "reporting": {
            "helper": "skills/quantitative-backtesting/scripts/reporting.py:compute_capacity_frontier",
            "helper_continuous_frontier": helper["continuous_frontier"],
            "helper_per_criterion_flip_thresholds": helper["per_criterion_flip_thresholds"],
            "cross_check": {
                "continuous_frontier_matches_example_derivation": True,
                "per_criterion_flips_match_example_derivation": True,
                "impact_binding_matches": True,
                "binding_asset_matches": True,
                "validator_missing": [],
            },
        },
        "matrix": matrix,
        "summary": {
            "n_combos": len(matrix),
            "n_supported": sum(1 for row in matrix if row["verdict"] == "SUPPORTED"),
            "n_not_supported": sum(1 for row in matrix if row["verdict"] != "SUPPORTED"),
            "locked_combo": locked,
            "criterion_pass_counts": _criterion_pass_counts(matrix),
            "per_criterion_flip_thresholds": _per_criterion_flips(values),
            "frontier": frontier,
            "classification": classification,
            "impact_grid_range": impact_grid_range,
        },
    }

    convention_problems = validate_capacity_reporting_convention(result)
    if convention_problems:
        raise ValueError(
            "capacity reporting convention validation failed: " + "; ".join(convention_problems)
        )
    result["reporting"]["cross_check"]["validator_missing"] = convention_problems
    return result


def _fmt_money(value: float | None) -> str:
    if value is None:
        return "N/A"
    return f"${float(value):,.0f}"


def _print_report(result: dict[str, Any]) -> None:
    summary = result["summary"]
    measured = result["measured_a5"]
    print("=" * 88)
    print("CAPACITY THRESHOLD SENSITIVITY: CSMOM ON sector_etf (A5 ONLY)")
    print("=" * 88)
    print(f"Pre-registration: {result['pre_registration']}")
    print(f"Source: {result['source']['path']} (sha256 {result['source']['sha256']})")
    print(f"A5 impact: coefficient={result['source']['impact_coefficient']}, max_impact={result['source']['max_impact']}")
    print()
    print("Measured A5 aggregates (prior sessions 301-302, not re-measured here):")
    print(f"  final basket capacity        {_fmt_money(measured['final_capacity'])}")
    print(f"  oos_min basket capacity      {_fmt_money(measured['oos_min_capacity'])}")
    print(f"  final book capacity          {_fmt_money(measured['final_capacity_book'])}")
    print(f"  oos_min book capacity        {_fmt_money(measured['oos_min_capacity_book'])}")
    print(f"  capacity trend min/median    {measured['trend_min_to_median_ratio']:.6f}")
    print(f"  binding asset / impact binds {result['measured_a5']['full_panel_capacity_detail']['binding_asset']} / "
          f"{result['measured_a5']['full_panel_capacity_detail']['impact_binds']}")
    impact_range = summary.get("impact_grid_range") or {}
    if impact_range:
        prior = impact_range.get("prior_context") or {}
        print()
        print("Impact-grid prior context (NOT used in the matrix):")
        print(f"  range {_fmt_money(impact_range.get('min_capacity'))} ({impact_range.get('min_arm')}) - "
              f"{_fmt_money(impact_range.get('max_capacity'))} ({impact_range.get('max_arm')}); "
              f"A5 {_fmt_money(impact_range.get('a5_capacity'))}; arms={impact_range.get('arm_count')}")
        print(f"  source: {prior.get('source_path')} "
              f"(sha256 {str(prior.get('source_sha256', ''))[:16]}...)")
        print("  labeled prior measurement; not a re-measurement and not part of the 25-combo verdict")
    cross_check = result.get("reporting", {}).get("cross_check", {})
    print()
    print(f"Shared helper cross-check: continuous frontier matches="
          f"{cross_check.get('continuous_frontier_matches_example_derivation')}, "
          f"per-criterion flips match="
          f"{cross_check.get('per_criterion_flips_match_example_derivation')}, "
          f"validator missing={cross_check.get('validator_missing', [])}")
    print()
    print(f"Threshold grid: T_final in {[_fmt_money(v) for v in THRESHOLD_FINAL_GRID]}")
    print(f"                T_oos_min in {[_fmt_money(v) for v in THRESHOLD_OOS_GRID]}")
    print(f"Locked pair: {_fmt_money(LOCKED_T_FINAL)} / {_fmt_money(LOCKED_T_OOS_MIN)}")
    print()
    print(f"{'T_final':>16} {'T_oos_min':>16} {'c1':>3} {'c2':>3} {'c3':>3} {'c4':>3} {'c5':>3} {'passed':>7}  verdict")
    for row in result["matrix"]:
        checks = row["criteria"]
        passed = sum(1 for key in CRITERION_KEYS if checks[key])
        print(
            f"{_fmt_money(row['t_final']):>16} {_fmt_money(row['t_oos_min']):>16} "
            f"{'P' if checks['final_capacity_gt_threshold'] else 'F':>3} "
            f"{'P' if checks['oos_min_capacity_gt_threshold'] else 'F':>3} "
            f"{'P' if checks['trend_min_to_median_gt_0_5'] else 'F':>3} "
            f"{'P' if checks['book_final_capacity_gt_threshold'] else 'F':>3} "
            f"{'P' if checks['book_oos_min_capacity_gt_threshold'] else 'F':>3} "
            f"{passed:>7}  {row['verdict']}"
        )
    print()
    print(f"Combos: {summary['n_combos']} | SUPPORTED: {summary['n_supported']} | NOT SUPPORTED: {summary['n_not_supported']}")
    print(f"Criterion pass counts: {summary['criterion_pass_counts']}")
    print(f"Locked pair result: {summary['locked_combo']['verdict']} "
          f"({len(summary['locked_combo']['failed_criteria'])} failed: {', '.join(summary['locked_combo']['failed_criteria']) or 'none'})")
    print(f"Continuous frontier: T_final < {_fmt_money(summary['frontier']['continuous']['t_final_max_exclusive'])} "
          f"and T_oos_min < {_fmt_money(summary['frontier']['continuous']['t_oos_min_max_exclusive'])}")
    print(f"Grid frontier: max supported T_final={_fmt_money(summary['frontier']['grid']['max_t_final_supported'])}, "
          f"max supported T_oos_min={_fmt_money(summary['frontier']['grid']['max_t_oos_min_supported'])}, "
          f"single-point={summary['frontier']['grid']['single_point_frontier']}")
    print(f"Per-criterion flip thresholds: {summary['per_criterion_flip_thresholds']}")
    print(f"Classification: {summary['classification']['label']}")
    print("  " + summary["classification"]["interpretation"])
    print("=" * 88)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE, help="session-302 impact-sensitivity JSON (default: repo results path)")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="output JSON path (default: repo results path)")
    args = parser.parse_args(argv)

    try:
        result = build_threshold_sensitivity(args.source)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True, default=str)
        handle.write("\n")

    _print_report(result)
    print(f"\nResult saved to: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())