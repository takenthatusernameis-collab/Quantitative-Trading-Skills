#!/usr/bin/env python3
"""
Cross-asset TSMOM backtest-impact isolation.

PRE-REGISTRATION (locked before measurement; see
PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md):
The completed fixed-backtest sensitivity held the walk-forward at the committed
base impact parameters (0.10 / 5 bps) for every arm and varied impact only in
the capacity estimate. This runner recomputes the walk-forward at each arm's
own impact parameters and compares the result with the fixed-backtest record
on the frozen paths and tolerance in the pre-registration.

QUESTION: is the fixed-backtest sensitivity's arm-level OOS Sharpe, book-based
capacity, and committed criteria an artifact of holding the walk-forward fixed?
This is a capacity/liquidity and walk-forward sensitivity only. It is not a
profitability, capacity-threshold adequacy, or production-readiness test. No
held-out evaluation; committed real fixtures only; no carry proxy or fabricated
data. Not a V-number.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import cross_asset_tsmom_impact_sensitivity as sens  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

ISOLATION_PRE_REGISTRATION = (
    "PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md"
)
BASE_RESULT_PATH = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"
FIXED_SENSITIVITY_PATH = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_impact_sensitivity"
    / "record.json"
)
DEFAULT_OUTPUT_DIR = (
    REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation"
)

RTOL = 1e-12
ATOL = 1e-9

COMPARED_FIELDS: list[tuple[str, list[str]]] = [
    (
        "walk_forward",
        [
            "n_periods",
            "oos_observations",
            "oos_sharpe",
            "oos_total_return",
            "pit_passed",
        ],
    ),
    (
        "capacity_analysis",
        [
            "final_capacity",
            "oos_min_capacity",
            "capacity_trend",
            "final_capacity_book",
            "oos_min_capacity_book",
            "capacity_book_trend",
        ],
    ),
    (
        "checks",
        [
            "c1_baseline_reproduces_base_json",
            "c2_impact_binds",
            "c3_final_at_or_below_threshold",
            "c4_oos_min_at_or_below_threshold",
            "c5_trend_above_min",
            "c6_book_final_at_or_below_threshold",
            "c7_book_oos_min_at_or_below_threshold",
            "c8_would_support_all_five",
        ],
    ),
]


def _walkforward_for_arm(
    panel: dict[str, pd.DataFrame],
    impact_coefficient: float,
    max_impact: float,
) -> dict:
    factory = sens._make_strategy_factory("time_series_momentum")
    return walk_forward_analysis(
        data=panel,
        strategy_factory=factory,
        param_grid=sens.TSMOM_PARAM_GRID,
        train_months=sens.WF_TRAIN_MONTHS,
        test_months=sens.WF_TEST_MONTHS,
        step_months=sens.WF_STEP_MONTHS,
        initial_capital=100000.0,
        commission=sens.COMMISSION,
        slippage=sens.SLIPPAGE,
        impact_coefficient=impact_coefficient,
        max_impact=max_impact,
        borrow_cost=sens.BORROW_COST,
        funding_cost=sens.FUNDING_COST,
        validate_pit=True,
        apply_deflation=True,
        n_trials=sens.N_TSMOM_TRIALS,
        panel_pricing="book",
    )


def _compare_values(
    actual: Any,
    expected: Any,
    path: str,
    mismatches: list[dict],
) -> None:
    """Recursively compare actual (isolation) to expected (fixed record)."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or set(actual) != set(expected):
            mismatches.append(
                {
                    "path": path,
                    "reason": "keys",
                    "fixed": sorted(expected) if isinstance(expected, dict) else None,
                    "isolation": sorted(actual) if isinstance(actual, dict) else None,
                }
            )
            return
        for key in expected:
            _compare_values(
                actual[key],
                expected[key],
                f"{path}.{key}",
                mismatches,
            )
        return
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(actual) != len(expected):
            mismatches.append(
                {
                    "path": path,
                    "reason": "list_length",
                    "fixed": len(expected) if isinstance(expected, list) else None,
                    "isolation": len(actual) if isinstance(actual, list) else None,
                }
            )
            return
        for index, (actual_item, expected_item) in enumerate(
            zip(actual, expected)
        ):
            _compare_values(
                actual_item,
                expected_item,
                f"{path}[{index}]",
                mismatches,
            )
        return
    if isinstance(expected, bool):
        if not isinstance(actual, bool) or actual != expected:
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": expected,
                    "isolation": actual,
                }
            )
        return
    if expected is None:
        if actual is not None:
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": None,
                    "isolation": actual,
                }
            )
        return
    if isinstance(expected, str):
        if actual != expected:
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": expected,
                    "isolation": actual,
                }
            )
        return
    if isinstance(expected, (int, float)) and not isinstance(expected, bool):
        if actual is None:
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": expected,
                    "isolation": None,
                }
            )
            return
        try:
            actual_float = float(actual)
            expected_float = float(expected)
        except (TypeError, ValueError):
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": expected,
                    "isolation": actual,
                }
            )
            return
        if math.isfinite(actual_float) and math.isfinite(expected_float):
            ok = math.isclose(
                actual_float,
                expected_float,
                rel_tol=RTOL,
                abs_tol=ATOL,
            )
        else:
            ok = actual_float == expected_float
        if not ok:
            mismatches.append(
                {
                    "path": path,
                    "reason": "value",
                    "fixed": expected,
                    "isolation": actual,
                }
            )
        return
    if actual != expected:
        mismatches.append(
            {
                "path": path,
                "reason": "value",
                "fixed": expected,
                "isolation": actual,
            }
        )


def _compare_arms(
    isolation_arm: dict,
    fixed_arm: dict,
) -> list[dict]:
    mismatches: list[dict] = []
    for group, fields in COMPARED_FIELDS:
        for field in fields:
            _compare_values(
                isolation_arm[group][field],
                fixed_arm[group][field],
                f"{group}.{field}",
                mismatches,
            )
    return mismatches


def _preflight_a5(
    panels: dict[str, dict[str, pd.DataFrame]],
    classes: list[str],
    baselines: dict[str, dict],
) -> dict[str, dict]:
    preflight: dict[str, dict] = {}
    for asset_class in classes:
        print(f"\nA5 base-reproduction preflight: {asset_class}", flush=True)
        wf = _walkforward_for_arm(
            panels[asset_class], 0.10, 0.0005
        )
        arm = sens._run_arm(
            panels[asset_class],
            asset_class,
            sens.BASELINE_ARM,
            0.10,
            0.0005,
            baselines[asset_class],
            wf,
        )
        reproduction = arm.get("baseline_reproduction", {})
        preflight[asset_class] = {
            "arm": arm,
            "reproduced": bool(arm["checks"]["c1_baseline_reproduces_base_json"]),
            "mismatches": reproduction.get("mismatches", []),
        }
    return preflight


def _run_isolation(
    panels: dict[str, dict[str, pd.DataFrame]],
    classes: list[str],
    arms: list[str],
    baselines: dict[str, dict],
    fixed_record: dict,
    preflight: dict[str, dict] | None = None,
) -> dict:
    if preflight is None:
        preflight = _preflight_a5(panels, classes, baselines)
        failures = [c for c, value in preflight.items() if not value["reproduced"]]
        if failures:
            return {
                "stopped_before_grid": True,
                "a5_failures": failures,
                "a5_mismatches": {
                    c: preflight[c]["mismatches"] for c in failures
                },
            }

    class_results: dict[str, dict] = {}
    flat_arms: list[dict] = []
    for asset_class in classes:
        print(f"\n=== {asset_class} ===", flush=True)
        fixed_class = fixed_record["asset_classes"][asset_class]
        fixed_arms = fixed_class["arms"]
        class_arms: list[dict] = []
        for arm_id, impact_coefficient, max_impact in sens.IMPACT_GRID:
            if arm_id not in arms:
                continue
            print(
                f"{asset_class} | {arm_id} | coef={impact_coefficient} | "
                f"max_impact={max_impact * 1e4:.1f} bps",
                flush=True,
            )
            if arm_id == sens.BASELINE_ARM:
                arm = preflight[asset_class]["arm"]
            else:
                wf = _walkforward_for_arm(
                    panels[asset_class], impact_coefficient, max_impact
                )
                arm = sens._run_arm(
                    panels[asset_class],
                    asset_class,
                    arm_id,
                    impact_coefficient,
                    max_impact,
                    baselines[asset_class],
                    wf,
                )
            fixed_arm = fixed_arms[arm_id]
            mismatches = _compare_arms(arm, fixed_arm)
            arm["isolation_comparison"] = {
                "compared_fields": [
                    {"group": group, "fields": fields}
                    for group, fields in COMPARED_FIELDS
                ],
                "tolerance": {"rtol": RTOL, "atol": ATOL},
                "match": not mismatches,
                "first_mismatch": mismatches[0]["path"] if mismatches else None,
                "mismatches": mismatches,
            }
            class_arms.append(arm)
            flat_arms.append(arm)

        monotone = sens._monotonicity_checks(class_arms)
        base_arms = [a for a in class_arms if a["is_baseline"]]
        checks = {
            "c1_a5_reproduces_base_json": bool(
                len(base_arms) == 1
                and base_arms[0]["checks"]["c1_baseline_reproduces_base_json"]
            ),
            "c2_impact_binds_every_arm": bool(
                all(a["checks"]["c2_impact_binds"] for a in class_arms)
            ),
            "c3_no_arm_would_support": bool(
                all(not a["checks"]["c8_would_support_all_five"] for a in class_arms)
            ),
            "c4_monotonicity": bool(monotone["c5_monotonicity"]),
            "c5_all_arms_match_fixed_record": bool(
                all(a["isolation_comparison"]["match"] for a in class_arms)
            ),
        }
        first_failure = next(
            (name for name, ok in checks.items() if not ok), None
        )
        class_results[asset_class] = {
            "asset_class_name": sens.ASSET_CLASSES[asset_class]["name"],
            "thresholds": sens.ASSET_CLASSES[asset_class]["thresholds"],
            "arms": {a["arm_id"]: a for a in class_arms},
            "checks": checks,
            "first_failure": first_failure,
            "verdict": (
                "ISOLATION ROBUST" if first_failure is None else "ISOLATION SENSITIVE"
            ),
            "monotonicity": monotone,
        }

    overall_checks = {
        "c1_all_classes_a5_reproduce_base_json": all(
            class_results[c]["checks"]["c1_a5_reproduces_base_json"]
            for c in classes
        ),
        "c2_all_classes_impact_bind": all(
            class_results[c]["checks"]["c2_impact_binds_every_arm"] for c in classes
        ),
        "c3_no_class_arm_would_support": all(
            class_results[c]["checks"]["c3_no_arm_would_support"] for c in classes
        ),
        "c4_all_classes_monotonic": all(
            class_results[c]["checks"]["c4_monotonicity"] for c in classes
        ),
        "c5_all_arms_match_fixed_record": all(
            class_results[c]["checks"]["c5_all_arms_match_fixed_record"]
            for c in classes
        ),
    }
    overall_first_failure = next(
        (name for name, ok in overall_checks.items() if not ok), None
    )

    return {
        "stopped_before_grid": False,
        "hypothesis": (
            "The fixed-backtest sensitivity's arm-level OOS Sharpe, book-based "
            "capacity, and committed criteria are not an artifact of holding the "
            "walk-forward at the committed base impact parameters, and the "
            "capacity ROBUST label still holds when the walk-forward is recomputed "
            "at each arm's own impact parameters."
        ),
        "pre_registration": ISOLATION_PRE_REGISTRATION,
        "base_experiment": "results/cross_asset_tsmom_capacity_hypothesis.json",
        "fixed_sensitivity_record": (
            "results/cross_asset_tsmom_impact_sensitivity/record.json"
        ),
        "fixed_sensitivity_verdict": fixed_record["overall_verdict"],
        "committed_base_verdict": (
            json.loads(BASE_RESULT_PATH.read_text(encoding="utf-8"))[
                "overall_verdict"
            ]
        ),
        "comparison": {
            "fixed_record": (
                "results/cross_asset_tsmom_impact_sensitivity/record.json"
            ),
            "compared_fields": [
                {"group": group, "fields": fields}
                for group, fields in COMPARED_FIELDS
            ],
            "tolerance": {"rtol": RTOL, "atol": ATOL},
            "null_policy": (
                "None equals None; None versus any numeric/string/bool is a mismatch. "
                "Integers, strings, and booleans are exact; finite floats use "
                "rel_tol=1e-12 and abs_tol=1e-9."
            ),
            "n_arm_pairs": len(flat_arms),
            "all_arms_match": all(
                arm["isolation_comparison"]["match"] for arm in flat_arms
            ),
        },
        "grid": fixed_record["grid"],
        "isolation_design": {
            "walk_forward_recomputed_per_arm": True,
            "fixed_walk_forward_parameters": {
                "impact_coefficient": 0.10,
                "max_impact": 0.0005,
            },
            "non_book_capacity_recomputed_at_arm_params": True,
            "book_capacity_from_per_arm_walk_forward": True,
        },
        "fixed_parameters": fixed_record["fixed_parameters"],
        "data": fixed_record["data"],
        "asset_classes": class_results,
        "overall_checks": overall_checks,
        "overall_first_failure": overall_first_failure,
        "overall_isolation_verdict": (
            "ISOLATION ROBUST" if overall_first_failure is None else "ISOLATION SENSITIVE"
        ),
        "arms": flat_arms,
    }


def _print_report(result: dict, fixed_record: dict) -> None:
    print("\n" + "=" * 100)
    print("CROSS-ASSET TSMOM BACKTEST-IMPACT ISOLATION")
    print("=" * 100)
    if result.get("stopped_before_grid"):
        print(f"STOPPED BEFORE GRID: A5 failures={result['a5_failures']}")
        for asset_class, mismatches in result["a5_mismatches"].items():
            print(f"  {asset_class}: {json.dumps(mismatches, default=str)[:2000]}")
        return
    print(f"Pre-registration: {result['pre_registration']}")
    print(f"Fixed sensitivity: {result['fixed_sensitivity_record']} "
          f"(verdict {result['fixed_sensitivity_verdict']})")
    print(f"Committed base verdict: {result['committed_base_verdict']}")
    print(f"Arm pairs compared: {result['comparison']['n_arm_pairs']}")
    print(f"Tolerance: rtol={result['comparison']['tolerance']['rtol']}, "
          f"atol={result['comparison']['tolerance']['atol']}")
    print(f"All arms match fixed record: {result['comparison']['all_arms_match']}")

    fixed_map = {
        (asset_class, arm_id): arm
        for asset_class, res in fixed_record["asset_classes"].items()
        for arm_id, arm in res["arms"].items()
    }

    print(f"\n{'Class':<12} {'Arm':<4} {'coef':<6} {'maxImp(bps)':<12} "
          f"{'oosSharpe fixed':<18} {'oosSharpe isol':<18} "
          f"{'bookFinal fixed':<20} {'bookFinal isol':<20} {'match':<6} first_mismatch")
    for arm in result["arms"]:
        fixed_arm = fixed_map[(arm["asset_class"], arm["arm_id"])]
        ca = arm["capacity_analysis"]
        fixed_ca = fixed_arm["capacity_analysis"]
        print(
            f"{arm['asset_class']:<12} {arm['arm_id']:<4} "
            f"{arm['impact_coefficient']:<6} {arm['max_impact_bps']:<12.1f} "
            f"{_fmt_num(fixed_arm['walk_forward']['oos_sharpe']):<18} "
            f"{_fmt_num(arm['walk_forward']['oos_sharpe']):<18} "
            f"{_fmt_money(fixed_ca['final_capacity_book']):<20} "
            f"{_fmt_money(ca['final_capacity_book']):<20} "
            f"{'yes' if arm['isolation_comparison']['match'] else 'NO':<6} "
            f"{arm['isolation_comparison']['first_mismatch'] or ''}"
        )

    print("\nPer-class isolation verdicts:")
    for asset_class, res in result["asset_classes"].items():
        print(
            f"  {asset_class:<12} {res['verdict']:<22} checks={res['checks']} "
            f"first_failure={res['first_failure']}"
        )
    print(f"\nOVERALL: {result['overall_isolation_verdict']} "
          f"(first_failure={result['overall_first_failure']})")
    print("  ISOLATION ROBUST = A5 reproduces committed base JSON, impact binds every "
          "arm, no arm would support, monotonicity holds, and every arm matches the "
          "fixed-backtest record within tolerance.")
    print("  ISOLATION SENSITIVE = at least one check fails; first failure is reported. "
          "The fixed ROBUST capacity label and committed NOT SUPPORTED verdict are unchanged.")


def _fmt_money(v):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not math.isfinite(fv):
        return "N/A"
    return f"${fv:,.0f}"


def _fmt_num(v, nd=6):
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return "N/A"
    if not math.isfinite(fv):
        return "N/A"
    return f"{fv:.{nd}f}"


def _write_summary(result: dict, path: Path) -> None:
    lines = [
        "# Cross-Asset TSMOM Backtest-Impact Isolation",
        "",
        f"Pre-registration: `{result['pre_registration']}`  ",
        f"Fixed sensitivity record: `{result['fixed_sensitivity_record']}` "
        f"(verdict {result['fixed_sensitivity_verdict']})  ",
        f"Committed base verdict: `{result['committed_base_verdict']}`  ",
        f"Arm pairs compared: {result['comparison']['n_arm_pairs']}  ",
        f"Tolerance: rtol={result['comparison']['tolerance']['rtol']}, "
        f"atol={result['comparison']['tolerance']['atol']}",
        "",
        "## Design",
        "",
        "- The fixed sensitivity held the walk-forward at 0.10 / 5 bps for every "
        "arm and varied impact only in the capacity estimate.",
        "- This runner recomputes the walk-forward at each arm's own "
        "`impact_coefficient` / `max_impact`, recomputes the non-book capacity "
        "analysis and participation sweep at the arm's parameters, and compares "
        "every frozen path with the fixed record.",
        "- A5 (0.10 / 5 bps) is the base arm and must reproduce "
        "`results/cross_asset_tsmom_capacity_hypothesis.json` per class.",
        "",
        "## Compared paths and tolerance",
        "",
        f"- `{json.dumps(result['comparison']['compared_fields'], sort_keys=True)}`",
        "- Finite floats: `rel_tol=1e-12`, `abs_tol=1e-9`; integers, strings, "
        "booleans, and nulls are exact; `None == None` only.",
        "",
        "## A5 base reproduction",
        "",
        "| Class | Reproduced | Mismatches |",
        "|---|---|---|",
    ]
    for asset_class, res in result["asset_classes"].items():
        arm = res["arms"]["A5"]
        reproduction = arm.get("baseline_reproduction", {})
        mismatches = reproduction.get("mismatches", [])
        lines.append(
            f"| {asset_class} | "
            f"{'yes' if arm['checks']['c1_baseline_reproduces_base_json'] else 'NO'} "
            f"| {len(mismatches)} |"
        )

    lines += [
        "",
        "## Arm comparison",
        "",
        "| Class | Arm | coef | maxImp(bps) | match | first mismatch |",
        "|---|---|---|---|---|---|",
    ]
    for arm in result["arms"]:
        comparison = arm["isolation_comparison"]
        lines.append(
            f"| {arm['asset_class']} | {arm['arm_id']} | "
            f"{arm['impact_coefficient']} | {arm['max_impact_bps']:.1f} | "
            f"{'yes' if comparison['match'] else 'NO'} | "
            f"{comparison['first_mismatch'] or ''} |"
        )

    lines += [
        "",
        "## Per-class isolation verdicts",
        "",
    ]
    for asset_class, res in result["asset_classes"].items():
        lines.append(f"### `{asset_class}` — {res['verdict']}")
        lines.append("")
        lines.append(f"- Checks: `{json.dumps(res['checks'], sort_keys=True)}`")
        lines.append(f"- First failure: `{res['first_failure']}`")
        lines.append(
            f"- Monotonicity: `{json.dumps(res['monotonicity'], sort_keys=True, default=str)[:2000]}`"
        )
        lines.append("")

    lines += [
        "## Overall",
        "",
        f"**{result['overall_isolation_verdict']}** "
        f"(first failure: `{result['overall_first_failure']}`)",
        "",
        "ISOLATION ROBUST requires A5 reproduction of the committed base JSON, "
        "impact binding in every arm, no arm would support the hypothesis, "
        "monotonicity, and every arm matching the fixed-backtest record within "
        "the frozen tolerance. ISOLATION SENSITIVE reports the first failure. "
        "The fixed ROBUST capacity label and the committed NOT SUPPORTED verdict "
        "are not changed by this isolation.",
        "",
        "## Scientific limits",
        "",
        "Capacity/liquidity and walk-forward sensitivity only. Not a "
        "profitability, capacity-threshold adequacy, or production-readiness "
        "result. No held-out evaluation, no new data, no carry proxy or "
        "fabricated data, and no V-number. A ROBUST isolation label is not a "
        "trading recommendation.",
        "",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_interruption(result: dict, output_dir: Path) -> None:
    record = {
        "stopped_before_grid": True,
        "a5_failures": result["a5_failures"],
        "a5_mismatches": result["a5_mismatches"],
        "pre_registration": ISOLATION_PRE_REGISTRATION,
        "base_experiment": "results/cross_asset_tsmom_capacity_hypothesis.json",
        "fixed_sensitivity_record": (
            "results/cross_asset_tsmom_impact_sensitivity/record.json"
        ),
        "overall_first_failure": "a5_base_reproduction",
        "overall_isolation_verdict": "ISOLATION SENSITIVE",
    }
    (output_dir / "record.json").write_text(
        json.dumps(record, indent=2, default=str) + "\n", encoding="utf-8"
    )
    (output_dir / "summary.md").write_text(
        "# Cross-Asset TSMOM Backtest-Impact Isolation\n\n"
        "**STOPPED BEFORE GRID**: A5 base reproduction failed for "
        f"`{', '.join(result['a5_failures'])}`. No grid result was accepted. "
        "See `record.json` for mismatch details.\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Cross-asset TSMOM backtest-impact isolation vs the fixed-backtest "
            "sensitivity (pre-registered)."
        )
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for record.json and summary.md.",
    )
    parser.add_argument(
        "--classes",
        default="sector_etf,index_etf,largecap",
        help="Comma-separated asset classes (default: all three).",
    )
    parser.add_argument(
        "--arms",
        default=",".join(aid for aid, _, _ in sens.IMPACT_GRID),
        help="Comma-separated impact arm IDs (default: all nine).",
    )
    parser.add_argument("--quiet", action="store_true", help="Suppress per-arm progress output.")
    args = parser.parse_args()

    classes = [c.strip() for c in args.classes.split(",") if c.strip()]
    arms = [a.strip() for a in args.arms.split(",") if a.strip()]
    unknown_classes = [c for c in classes if c not in sens.ASSET_CLASSES]
    unknown_arms = [a for a in arms if a not in {aid for aid, _, _ in sens.IMPACT_GRID}]
    if unknown_classes:
        parser.error(f"Unknown asset classes: {unknown_classes}")
    if unknown_arms:
        parser.error(f"Unknown impact arms: {unknown_arms}")
    if not classes or not arms:
        parser.error("At least one class and one arm are required.")

    if not BASE_RESULT_PATH.exists():
        raise FileNotFoundError(f"Committed base result not found: {BASE_RESULT_PATH}")
    if not FIXED_SENSITIVITY_PATH.exists():
        raise FileNotFoundError(
            f"Fixed sensitivity record not found: {FIXED_SENSITIVITY_PATH}"
        )

    baselines = sens._load_committed_baselines()
    fixed_record = json.loads(FIXED_SENSITIVITY_PATH.read_text(encoding="utf-8"))
    panels = {
        asset_class: sens._align_panel_to_common_dates(sens._load_panel(asset_class))
        for asset_class in classes
    }

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    preflight = _preflight_a5(panels, classes, baselines)
    failures = [c for c, value in preflight.items() if not value["reproduced"]]
    if failures:
        _write_interruption(
            {
                "a5_failures": failures,
                "a5_mismatches": {
                    c: preflight[c]["mismatches"] for c in failures
                },
            },
            output_dir,
        )
        if not args.quiet:
            print(f"\nA5 base reproduction FAILED for: {failures}")
            for asset_class in failures:
                print(
                    f"{asset_class}: "
                    f"{json.dumps(preflight[asset_class]['mismatches'], default=str)[:2000]}"
                )
        return 2

    result = _run_isolation(
        panels, classes, arms, baselines, fixed_record, preflight=preflight
    )
    if result.get("stopped_before_grid"):
        _write_interruption(result, output_dir)
        return 2

    with open(output_dir / "record.json", "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, default=str)
    _write_summary(result, output_dir / "summary.md")

    if not args.quiet:
        _print_report(result, fixed_record)
    print(f"\nRecord saved to: {output_dir / 'record.json'}")
    print(f"Summary saved to: {output_dir / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())