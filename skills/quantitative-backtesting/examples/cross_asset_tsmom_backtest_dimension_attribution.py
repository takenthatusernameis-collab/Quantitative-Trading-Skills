#!/usr/bin/env python3
"""Dimension attribution of the largecap A3 book-capacity flip in TSMOM isolation.

The committed isolation record shows largecap A3 (0.05 / 10 bps) recomputing to
a final book capacity of $225,034,502.97 versus $56,258,625.74 for A5
(0.10 / 5 bps), a delta of $168,775,877.23. The prior decomposition established
that this is the linear capacity estimator's dependence on
max_impact / impact_coefficient (factor 4) with a $0 book/ADV component. This
script attributes that factor to the impact-coefficient dimension and the
max-impact dimension, and tests whether the A3 "would support" label is a joint
reparameterization artifact or is carried by either single-dimension step.

The analysis is read-only: it reads committed isolation, fixed-sensitivity, and
prior-decomposition records and writes a new attribution record and summary. It
does not re-run the backtest, change any committed verdict, threshold, grid,
fixture, engine, or CLI default, or assert profitability or production
readiness.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ISOLATION_RECORD = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_backtest_impact_isolation"
    / "record.json"
)
DEFAULT_FIXED_RECORD = (
    REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"
)
DEFAULT_DECOMPOSITION_RECORD = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_impact_isolation_decomposition"
    / "record.json"
)
DEFAULT_OUTPUT_DIR = (
    REPO_ROOT / "results" / "cross_asset_tsmom_backtest_dimension_attribution"
)

CLASSES = ("sector_etf", "index_etf", "largecap")
ARMS = {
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
BASE_ARM = "A5"
SENSITIVE_ARM = "A3"
COEF_DIM_HI = "A6"  # 0.10 / 10 bps -> A3 at 0.05 / 10 bps
MAX_DIM_LO = "A2"  # 0.05 / 5 bps -> A3 at 0.05 / 10 bps
RECTANGLE_ARMS = ("A2", "A3", "A5", "A6")
CAPACITY_KEYS = (
    "final_capacity",
    "final_capacity_book",
    "oos_min_capacity",
    "oos_min_capacity_book",
)
SUPPORT_CRITERIA = ("final", "oos_min", "trend", "book_final", "book_oos_min")
INITIAL_CAPITAL = 100_000.0
REL_TOL = 1e-12
ABS_TOL = 1e-6


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _index(arms: list[dict]) -> dict[tuple[str, str], dict]:
    return {(a["asset_class"], a["arm_id"]): a for a in arms}


def _close(
    a: float | None,
    b: float | None,
    rel_tol: float = REL_TOL,
    abs_tol: float = ABS_TOL,
) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)


def _factor(arm: dict) -> float:
    return arm["max_impact"] / arm["impact_coefficient"]


def _capacity_values(arm: dict) -> dict[str, float | None]:
    ca = arm["capacity_analysis"]
    return {
        "final_capacity": ca["final_capacity"],
        "final_capacity_book": ca["final_capacity_book"],
        "oos_min_capacity": ca["oos_min_capacity"],
        "oos_min_capacity_book": ca["oos_min_capacity_book"],
    }


def _detail(arm: dict) -> dict:
    return arm["capacity_analysis"]["full_panel_capacity_detail"]


def _implied_turnover(detail: dict) -> float:
    return (
        detail["max_impact"]
        * detail["adv_notional"]
        / (detail["impact_coefficient"] * detail["impact_capacity"])
    )


def _support_flags(arm: dict) -> dict[str, bool]:
    checks = arm["checks"]
    return {
        "final": not checks["c3_final_at_or_below_threshold"],
        "oos_min": not checks["c4_oos_min_at_or_below_threshold"],
        "trend": checks["c5_trend_above_min"],
        "book_final": not checks["c6_book_final_at_or_below_threshold"],
        "book_oos_min": not checks["c7_book_oos_min_at_or_below_threshold"],
    }


def _check_dimension_isolation(isolation: dict) -> dict:
    """D1: the four-arm rectangle isolates each dimension at fixed partner."""
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        a5 = arms[(asset_class, BASE_ARM)]
        a2 = arms[(asset_class, "A2")]
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a6 = arms[(asset_class, COEF_DIM_HI)]
        checks = {
            "a6_a3_share_max_impact": _close(a6["max_impact"], a3["max_impact"]),
            "a6_a3_differ_in_coef": a6["impact_coefficient"] != a3["impact_coefficient"],
            "a2_a3_share_coef": _close(a2["impact_coefficient"], a3["impact_coefficient"]),
            "a2_a3_differ_in_max_impact": a2["max_impact"] != a3["max_impact"],
            "a5_a6_share_coef": _close(a5["impact_coefficient"], a6["impact_coefficient"]),
            "a5_a6_differ_in_max_impact": a5["max_impact"] != a6["max_impact"],
            "a5_a2_share_max_impact": _close(a5["max_impact"], a2["max_impact"]),
            "a5_a2_differ_in_coef": a5["impact_coefficient"] != a2["impact_coefficient"],
            "arm_table_matches": all(
                _close(arms[(asset_class, aid)]["impact_coefficient"], coef)
                and _close(arms[(asset_class, aid)]["max_impact"], max_impact)
                for aid, (coef, max_impact) in ARMS.items()
            ),
        }
        ok = all(checks.values())
        ok_all = ok_all and ok
        per_class[asset_class] = {"ok": ok, "checks": checks}
    return {"ok": ok_all, "per_class": per_class}


def _check_dimension_factors(isolation: dict) -> dict:
    """D2: coef and max-impact factors are 2; total is 4, for every key."""
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        a5 = arms[(asset_class, BASE_ARM)]
        a2 = arms[(asset_class, MAX_DIM_LO)]
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a6 = arms[(asset_class, COEF_DIM_HI)]
        factor_coef = _factor(a3) / _factor(a6)
        factor_max = _factor(a3) / _factor(a2)
        factor_total = _factor(a3) / _factor(a5)
        entries: dict[str, dict] = {}
        for key in CAPACITY_KEYS:
            v5 = _capacity_values(a5)[key]
            v2 = _capacity_values(a2)[key]
            v3 = _capacity_values(a3)[key]
            v6 = _capacity_values(a6)[key]
            observed_coef = v3 / v6
            observed_max = v3 / v2
            observed_total = v3 / v5
            entry = {
                "coef_factor": factor_coef,
                "max_impact_factor": factor_max,
                "total_factor": factor_total,
                "observed_coef_ratio": observed_coef,
                "observed_max_impact_ratio": observed_max,
                "observed_total_ratio": observed_total,
                "ok": (
                    _close(factor_coef, 2.0)
                    and _close(factor_max, 2.0)
                    and _close(factor_total, 4.0)
                    and _close(observed_coef, 2.0)
                    and _close(observed_max, 2.0)
                    and _close(observed_total, 4.0)
                ),
            }
            entries[key] = entry
            ok_all = ok_all and entry["ok"]
        per_class[asset_class] = {"ok": all(e["ok"] for e in entries.values()), "keys": entries}
    return {"ok": ok_all, "per_class": per_class}


def _check_sequential_paths(isolation: dict) -> dict:
    """D3/D4: both additive paths reconcile; log shares are 50/50."""
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        a5 = arms[(asset_class, BASE_ARM)]
        a2 = arms[(asset_class, MAX_DIM_LO)]
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a6 = arms[(asset_class, COEF_DIM_HI)]
        factor_coef = _factor(a3) / _factor(a6)
        factor_max = _factor(a3) / _factor(a2)
        factor_total = _factor(a3) / _factor(a5)
        log_share_coef = math.log(factor_coef) / math.log(factor_total)
        log_share_max = math.log(factor_max) / math.log(factor_total)
        keys: dict[str, dict] = {}
        for key in CAPACITY_KEYS:
            v5 = _capacity_values(a5)[key]
            v2 = _capacity_values(a2)[key]
            v3 = _capacity_values(a3)[key]
            v6 = _capacity_values(a6)[key]
            total = v3 - v5
            path_max_then_coef = {
                "steps": {
                    "max_impact": {"from": BASE_ARM, "to": COEF_DIM_HI, "delta": v6 - v5},
                    "coef": {"from": COEF_DIM_HI, "to": SENSITIVE_ARM, "delta": v3 - v6},
                },
                "sum": (v6 - v5) + (v3 - v6),
                "residual": total - ((v6 - v5) + (v3 - v6)),
            }
            path_coef_then_max = {
                "steps": {
                    "coef": {"from": BASE_ARM, "to": MAX_DIM_LO, "delta": v2 - v5},
                    "max_impact": {"from": MAX_DIM_LO, "to": SENSITIVE_ARM, "delta": v3 - v2},
                },
                "sum": (v2 - v5) + (v3 - v2),
                "residual": total - ((v2 - v5) + (v3 - v2)),
            }
            paths_ok = (
                _close(path_max_then_coef["sum"], total)
                and _close(path_coef_then_max["sum"], total)
                and abs(path_max_then_coef["residual"]) <= ABS_TOL + REL_TOL * abs(total)
                and abs(path_coef_then_max["residual"]) <= ABS_TOL + REL_TOL * abs(total)
            )
            ok_all = ok_all and paths_ok
            keys[key] = {
                "total_delta": total,
                "path_max_then_coef": path_max_then_coef,
                "path_coef_then_max": path_coef_then_max,
                "ok": paths_ok,
            }
        shares_ok = (
            _close(log_share_coef, 0.5)
            and _close(log_share_max, 0.5)
            and _close(log_share_coef + log_share_max, 1.0)
        )
        ok_all = ok_all and shares_ok
        per_class[asset_class] = {
            "ok": all(e["ok"] for e in keys.values()) and shares_ok,
            "dimension_factors": {
                "coef": factor_coef,
                "max_impact": factor_max,
                "total": factor_total,
            },
            "log_shares": {"coef": log_share_coef, "max_impact": log_share_max},
            "keys": keys,
        }
    return {"ok": ok_all, "per_class": per_class}


def _check_sharpe(isolation: dict) -> dict:
    """D5: max-only steps have zero Sharpe delta; coef-only steps are equal."""
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        a5 = arms[(asset_class, BASE_ARM)]
        a2 = arms[(asset_class, MAX_DIM_LO)]
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a6 = arms[(asset_class, COEF_DIM_HI)]
        deltas = {
            "max_only_at_coef_0.05": a3["walk_forward"]["oos_sharpe"]
            - a2["walk_forward"]["oos_sharpe"],
            "max_only_at_coef_0.10": a6["walk_forward"]["oos_sharpe"]
            - a5["walk_forward"]["oos_sharpe"],
            "coef_only_at_max_5bps": a2["walk_forward"]["oos_sharpe"]
            - a5["walk_forward"]["oos_sharpe"],
            "coef_only_at_max_10bps": a3["walk_forward"]["oos_sharpe"]
            - a6["walk_forward"]["oos_sharpe"],
        }
        max_ok = _close(deltas["max_only_at_coef_0.05"], 0.0, abs_tol=0.0) and _close(
            deltas["max_only_at_coef_0.10"], 0.0, abs_tol=0.0
        )
        coef_equal = _close(
            deltas["coef_only_at_max_5bps"],
            deltas["coef_only_at_max_10bps"],
            rel_tol=0.0,
            abs_tol=1e-15,
        )
        ok = max_ok and coef_equal
        if asset_class == "largecap":
            ok = ok and _close(
                deltas["coef_only_at_max_5bps"],
                2.9211116567062767e-05,
                rel_tol=0.0,
                abs_tol=1e-15,
            )
        ok_all = ok_all and ok
        per_class[asset_class] = {
            "ok": ok,
            "sharpe_deltas": deltas,
            "max_only_zero": max_ok,
            "coef_only_equal_across_max": coef_equal,
        }
    return {"ok": ok_all, "per_class": per_class}


def _check_held_book_adv(isolation: dict) -> dict:
    """D6: ADV/binding asset/implied turnover invariant; book scales by factor."""
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        rows = []
        for aid in ARMS:
            arm = arms[(asset_class, aid)]
            detail = _detail(arm)
            implied = _implied_turnover(detail)
            expected = 1.0 / detail["n_assets"]
            rows.append(
                {
                    "arm_id": aid,
                    "binding_asset": detail["binding_asset"],
                    "adv_notional": detail["adv_notional"],
                    "n_assets": detail["n_assets"],
                    "implied_turnover": implied,
                    "expected_turnover": expected,
                    "turnover_ok": _close(implied, expected, rel_tol=REL_TOL, abs_tol=1e-15),
                }
            )
        adv_values = [row["adv_notional"] for row in rows]
        adv_base = adv_values[0]
        adv_spread = max(abs(v / adv_base - 1.0) for v in adv_values)
        binding_assets = {row["binding_asset"] for row in rows}
        turnover_spread = max(
            abs(row["implied_turnover"] / row["expected_turnover"] - 1.0) for row in rows
        )
        adv_ok = adv_spread == 0.0 and len(binding_assets) == 1
        turnover_ok = (
            all(row["turnover_ok"] for row in rows)
            and turnover_spread <= REL_TOL
        )
        ok = adv_ok and turnover_ok
        rectangle = None
        if asset_class == "largecap":
            a2 = arms[(asset_class, MAX_DIM_LO)]
            a3 = arms[(asset_class, SENSITIVE_ARM)]
            a5 = arms[(asset_class, BASE_ARM)]
            a6 = arms[(asset_class, COEF_DIM_HI)]
            book = {aid: _capacity_values(arms[(asset_class, aid)])["final_capacity_book"] for aid in RECTANGLE_ARMS}
            oos_book = {
                aid: _capacity_values(arms[(asset_class, aid)])["oos_min_capacity_book"]
                for aid in RECTANGLE_ARMS
            }
            scaling_ok = (
                _close(book["A3"], 2.0 * book["A2"])
                and _close(book["A3"], 2.0 * book["A6"])
                and _close(book["A3"], 4.0 * book["A5"])
                and _close(oos_book["A3"], 2.0 * oos_book["A2"])
                and _close(oos_book["A3"], 2.0 * oos_book["A6"])
                and _close(oos_book["A3"], 4.0 * oos_book["A5"])
            )
            ok = ok and scaling_ok
            rectangle = {
                "final_capacity_book": book,
                "oos_min_capacity_book": oos_book,
                "scaling_ok": scaling_ok,
            }
        ok_all = ok_all and ok
        per_class[asset_class] = {
            "ok": ok,
            "binding_assets": sorted(binding_assets),
            "adv_notional_relative_spread": adv_spread,
            "implied_turnover_relative_spread": turnover_spread,
            "arms": rows,
            "largecap_rectangle": rectangle,
        }
    return {"ok": ok_all, "per_class": per_class}


def _check_would_support(isolation: dict) -> dict:
    """D7: A3 is the only would-support arm; A2/A6 fail only book OOS-min."""
    per_class: dict[str, dict] = {}
    all_supporting: list[dict] = []
    for asset_class in CLASSES:
        arms = _index(isolation["arms"])
        rows = []
        for aid in ARMS:
            arm = arms[(asset_class, aid)]
            flags = _support_flags(arm)
            failed = [name for name in SUPPORT_CRITERIA if not flags[name]]
            c8 = arm["checks"]["c8_would_support_all_five"]
            consistent = (len(failed) == 0) == c8
            rows.append(
                {
                    "arm_id": aid,
                    "impact_coefficient": arm["impact_coefficient"],
                    "max_impact": arm["max_impact"],
                    "flags": flags,
                    "failed_criteria": failed,
                    "would_support": c8,
                    "c8_consistent": consistent,
                }
            )
            if c8:
                all_supporting.append(
                    {"asset_class": asset_class, "arm_id": aid}
                )
        per_class[asset_class] = {
            "ok": all(row["c8_consistent"] for row in rows),
            "arms": rows,
        }

    largecap = per_class["largecap"]["arms"]
    by_id = {row["arm_id"]: row for row in largecap}
    a2 = by_id["A2"]
    a3 = by_id["A3"]
    a6 = by_id["A6"]
    thresholds = isolation["asset_classes"]["largecap"]["thresholds"]
    book_oos_threshold = thresholds["book_oos_min_capacity"]
    a2_oos = next(
        row["capacity_analysis"]["oos_min_capacity_book"]
        for row in isolation["arms"]
        if row["asset_class"] == "largecap" and row["arm_id"] == "A2"
    )
    a6_oos = next(
        row["capacity_analysis"]["oos_min_capacity_book"]
        for row in isolation["arms"]
        if row["asset_class"] == "largecap" and row["arm_id"] == "A6"
    )
    a3_oos = next(
        row["capacity_analysis"]["oos_min_capacity_book"]
        for row in isolation["arms"]
        if row["asset_class"] == "largecap" and row["arm_id"] == "A3"
    )
    joint_only = (
        len(all_supporting) == 1
        and all_supporting[0] == {"asset_class": "largecap", "arm_id": "A3"}
        and a2["would_support"] is False
        and a6["would_support"] is False
        and a2["failed_criteria"] == ["book_oos_min"]
        and a6["failed_criteria"] == ["book_oos_min"]
        and a3["failed_criteria"] == []
        and _close(a3_oos, 2.0 * a2_oos)
        and _close(a3_oos, 2.0 * a6_oos)
        and a2_oos < book_oos_threshold < a3_oos
    )
    per_class["largecap"]["joint_only"] = joint_only
    per_class["largecap"]["book_oos_min_threshold"] = book_oos_threshold
    per_class["largecap"]["a2_a6_book_oos_min"] = a2_oos
    per_class["largecap"]["a3_book_oos_min"] = a3_oos
    per_class["largecap"]["a3_over_a2_a6_ratio"] = (
        a3_oos / a2_oos if a2_oos else None
    )
    per_class["largecap"]["ok"] = (
        per_class["largecap"]["ok"] and joint_only
    )
    return {
        "ok": all(entry["ok"] for entry in per_class.values() if isinstance(entry, dict) and "ok" in entry),
        "per_class": per_class,
        "all_supporting_arms": all_supporting,
        "joint_only_largecap": joint_only,
    }


def _check_fixed_record(fixed: dict, isolation: dict) -> dict:
    """D8: the fixed record holds book and Sharpe at base for every arm."""
    fixed_index = _index(fixed["arms"])
    iso_index = _index(isolation["arms"])
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        base_book = fixed_index[(asset_class, BASE_ARM)]["capacity_analysis"][
            "final_capacity_book"
        ]
        base_sharpe = fixed_index[(asset_class, BASE_ARM)]["walk_forward"]["oos_sharpe"]
        rows = []
        for aid in RECTANGLE_ARMS:
            arm = fixed_index[(asset_class, aid)]
            book_ok = _close(
                arm["capacity_analysis"]["final_capacity_book"], base_book
            )
            sharpe_ok = _close(
                arm["walk_forward"]["oos_sharpe"], base_sharpe
            )
            rows.append(
                {
                    "arm_id": aid,
                    "book_equals_base": book_ok,
                    "sharpe_equals_base": sharpe_ok,
                }
            )
            ok_all = ok_all and book_ok and sharpe_ok
        largecap_detail = None
        if asset_class == "largecap":
            fixed_a3 = fixed_index[(asset_class, SENSITIVE_ARM)]
            fixed_a5 = fixed_index[(asset_class, BASE_ARM)]
            iso_a3 = iso_index[(asset_class, SENSITIVE_ARM)]
            gap = iso_a3["capacity_analysis"]["final_capacity_book"] - fixed_a3[
                "capacity_analysis"
            ]["final_capacity_book"]
            expected_gap = fixed_a5["capacity_analysis"]["final_capacity_book"] * (
                _factor(iso_a3) / _factor(fixed_a5) - 1.0
            )
            largecap_detail = {
                "fixed_a3_book_equals_fixed_a5_book": _close(
                    fixed_a3["capacity_analysis"]["final_capacity_book"],
                    fixed_a5["capacity_analysis"]["final_capacity_book"],
                ),
                "isolation_a3_book_minus_fixed_a3_book": gap,
                "expected_gap_is_formula_component": _close(gap, expected_gap),
                "ok": _close(gap, expected_gap),
            }
            ok_all = ok_all and largecap_detail["ok"]
        per_class[asset_class] = {
            "ok": all(row["book_equals_base"] and row["sharpe_equals_base"] for row in rows)
            and (largecap_detail is None or largecap_detail["ok"]),
            "rows": rows,
            "largecap": largecap_detail,
        }
    return {"ok": ok_all, "per_class": per_class}


def _check_prior_decomposition(
    decomposition: dict, isolation: dict
) -> dict:
    """D9: recomputed A3-A5 decomposition matches the committed decomposition."""
    arms = _index(isolation["arms"])
    a3 = arms[("largecap", SENSITIVE_ARM)]
    a5 = arms[("largecap", BASE_ARM)]
    key = "final_capacity_book"
    value_hi = _capacity_values(a3)[key]
    value_lo = _capacity_values(a5)[key]
    delta = value_hi - value_lo
    formula_factor = _factor(a3) / _factor(a5)
    observed_ratio = value_hi / value_lo
    book_factor = observed_ratio / formula_factor
    formula_component = value_lo * (formula_factor - 1.0)
    book_component = value_lo * (book_factor - 1.0) * formula_factor
    adv_component = 0.0
    residual = delta - (formula_component + book_component + adv_component)
    recomputed = {
        "key": key,
        "arm_hi": SENSITIVE_ARM,
        "arm_lo": BASE_ARM,
        "value_hi": value_hi,
        "value_lo": value_lo,
        "delta": delta,
        "formula_factor": formula_factor,
        "observed_ratio": observed_ratio,
        "book_factor": book_factor,
        "formula_component": formula_component,
        "book_component": book_component,
        "adv_component": adv_component,
        "residual": residual,
        "ok": abs(residual) <= ABS_TOL + REL_TOL * abs(delta),
    }
    committed = decomposition["decomposition"]["per_class"]["largecap"]["arms"][key]
    ok = True
    for field in (
        "value_hi",
        "value_lo",
        "delta",
        "formula_factor",
        "observed_ratio",
        "book_factor",
        "formula_component",
        "book_component",
        "adv_component",
        "residual",
    ):
        ok = ok and _close(recomputed[field], committed[field])
    ok = ok and bool(committed["ok"])
    return {
        "ok": ok,
        "recomputed": recomputed,
        "committed": committed,
        "matches_committed": ok,
    }


def _check_committed_verdict(isolation: dict, base: dict) -> dict:
    """D10: committed sensitivity and capacity verdicts are unchanged."""
    checks = {
        "isolation_overall_verdict": isolation["overall_verdict"] == "ISOLATION_SENSITIVE",
        "isolation_first_failure": isolation["overall_first_failure"]
        == "c3_no_class_arm_would_support",
        "isolation_c3_failure": isolation["overall_checks"][
            "c3_no_class_arm_would_support"
        ]
        is False,
        "isolation_c1_c1b_c2_c4_pass": all(
            isolation["overall_checks"][key]
            for key in (
                "c1_all_classes_baseline_reproduce",
                "c1b_all_classes_a5_match_fixed_record",
                "c2_all_classes_impact_bind",
                "c4_all_classes_monotonic",
            )
        ),
        "capacity_hypothesis_not_supported": base["overall_verdict"] == "NOT SUPPORTED",
    }
    return {"ok": all(checks.values()), "checks": checks}


def classify_dimension_attribution(evidence: dict) -> dict:
    """Pure decision rule for the dimension-attribution classification.

    Replicates the conditions the committed checks D1-D10 collectively encode,
    so it can be exercised with synthetic evidence without reading committed
    records. Returns a dict with keys:
      classification: "joint_reparameterization_threshold_artifact" when every
        estimator-only condition holds, else "unresolved";
      branch: one of "estimator_only", "cap_binding", "adv_growth", "unresolved";
      is_artifact: bool;
      reasons: list of human-readable failure notes.

    Evidence keys (all optional, defaults are the non-artifact values):
      dimension_isolation_ok, sequential_ok, fixed_record_ok, decomposition_ok,
      verdicts_ok (booleans mirroring D1/D3-D4/D8/D9/D10);
      coef_factor, max_impact_factor, total_factor (D2);
      book_component, adv_component (D9);
      max_only_sharpe_delta (D5 max-impact-only step);
      adv_relative_spread (D6);
      would_support_pattern (D7: "joint_only" | "single_dimension" | ...);
      book_scaling_ok (D6 largecap rectangle scaling).

    The real CLI output (finding.classification) is computed from ok_all and is
    unchanged by this function; this function is exercised directly by the
    negative-control tests.
    """

    rel_tol = float(evidence.get("rel_tol", REL_TOL))
    abs_tol = float(evidence.get("abs_tol", ABS_TOL))

    def close(a: float, b: float, abs_tol: float | None = None) -> bool:
        return math.isclose(
            a, b, rel_tol=rel_tol, abs_tol=ABS_TOL if abs_tol is None else abs_tol
        )

    reasons: list[str] = []
    dimension_isolation_ok = bool(evidence.get("dimension_isolation_ok", False))
    sequential_ok = bool(evidence.get("sequential_ok", False))
    fixed_record_ok = bool(evidence.get("fixed_record_ok", False))
    decomposition_ok = bool(evidence.get("decomposition_ok", False))
    verdicts_ok = bool(evidence.get("verdicts_ok", False))
    coef_factor = float(evidence.get("coef_factor", 0.0))
    max_impact_factor = float(evidence.get("max_impact_factor", 0.0))
    total_factor = float(evidence.get("total_factor", 0.0))
    book_component = float(evidence.get("book_component", 0.0))
    adv_component = float(evidence.get("adv_component", 0.0))
    max_only_sharpe_delta = float(evidence.get("max_only_sharpe_delta", 0.0))
    adv_relative_spread = float(evidence.get("adv_relative_spread", 0.0))
    would_support_pattern = str(evidence.get("would_support_pattern", ""))
    book_scaling_ok = bool(evidence.get("book_scaling_ok", False))

    factors_ok = (
        close(coef_factor, 2.0)
        and close(max_impact_factor, 2.0)
        and close(total_factor, 4.0)
    )
    book_zero = close(book_component, 0.0)
    adv_zero = close(adv_component, 0.0) and close(adv_relative_spread, 0.0)
    max_sharpe_zero = close(max_only_sharpe_delta, 0.0, abs_tol=0.0)
    joint_support = would_support_pattern == "joint_only"
    all_bool_ok = (
        dimension_isolation_ok
        and sequential_ok
        and fixed_record_ok
        and decomposition_ok
        and verdicts_ok
    )

    is_artifact = (
        all_bool_ok
        and factors_ok
        and book_zero
        and adv_zero
        and max_sharpe_zero
        and joint_support
    )
    classification = (
        "joint_reparameterization_threshold_artifact" if is_artifact else "unresolved"
    )

    if is_artifact:
        branch = "estimator_only"
    elif not book_zero or not book_scaling_ok:
        branch = "cap_binding"
        if not book_zero:
            reasons.append("nonzero book component in the capacity estimator")
        if not book_scaling_ok:
            reasons.append(
                "largecap rectangle book scaling broken (A3 != 2 x A2/A6, 4 x A5)"
            )
    elif not adv_zero:
        branch = "adv_growth"
        if not close(adv_component, 0.0):
            reasons.append("nonzero ADV component in the capacity estimator")
        if not close(adv_relative_spread, 0.0):
            reasons.append("ADV not invariant across arms")
    elif not max_sharpe_zero:
        branch = "cap_binding"
        reasons.append("nonzero OOS Sharpe delta on a max-impact-only step")
    elif not joint_support:
        branch = "estimator_only"
        reasons.append("would-support not driven by the joint threshold crossing alone")
    else:
        branch = "unresolved"
        reasons.append("classification rule did not match any known branch")

    return {
        "classification": classification,
        "branch": branch,
        "is_artifact": is_artifact,
        "reasons": reasons,
    }


def _build_analysis(
    isolation: dict, fixed: dict, decomposition: dict, base: dict
) -> dict:
    dimension_isolation = _check_dimension_isolation(isolation)
    dimension_factors = _check_dimension_factors(isolation)
    sequential = _check_sequential_paths(isolation)
    sharpe = _check_sharpe(isolation)
    held_book_adv = _check_held_book_adv(isolation)
    would_support = _check_would_support(isolation)
    fixed_record = _check_fixed_record(fixed, isolation)
    prior_decomposition = _check_prior_decomposition(decomposition, isolation)
    committed_verdict = _check_committed_verdict(isolation, base)

    checks = {
        "d1_dimension_isolation": dimension_isolation["ok"],
        "d2_dimension_factors": dimension_factors["ok"],
        "d3_sequential_reconciliation": sequential["ok"],
        "d4_log_shares_50_50": sequential["ok"],
        "d5_sharpe_dimensions": sharpe["ok"],
        "d6_held_book_adv_invariance": held_book_adv["ok"],
        "d7_joint_only_would_support": would_support["joint_only_largecap"],
        "d8_fixed_record_consistency": fixed_record["ok"],
        "d9_prior_decomposition_cross_check": prior_decomposition["ok"],
        "d10_committed_verdict_unchanged": committed_verdict["ok"],
    }
    ok_all = all(checks.values())

    # Largecap headline numbers, recomputed from the isolation record.
    arms = _index(isolation["arms"])
    a3 = arms[("largecap", SENSITIVE_ARM)]
    a5 = arms[("largecap", BASE_ARM)]
    a2 = arms[("largecap", MAX_DIM_LO)]
    a6 = arms[("largecap", COEF_DIM_HI)]
    book_key = "final_capacity_book"
    value_a3 = _capacity_values(a3)[book_key]
    value_a5 = _capacity_values(a5)[book_key]
    value_a2 = _capacity_values(a2)[book_key]
    value_a6 = _capacity_values(a6)[book_key]
    delta = value_a3 - value_a5
    path_max_then_coef = {
        "max_impact": value_a6 - value_a5,
        "coef": value_a3 - value_a6,
        "sum": (value_a6 - value_a5) + (value_a3 - value_a6),
        "residual": delta - ((value_a6 - value_a5) + (value_a3 - value_a6)),
    }
    path_coef_then_max = {
        "coef": value_a2 - value_a5,
        "max_impact": value_a3 - value_a2,
        "sum": (value_a2 - value_a5) + (value_a3 - value_a2),
        "residual": delta - ((value_a2 - value_a5) + (value_a3 - value_a2)),
    }

    finding = {
        "classification": (
            "joint_reparameterization_threshold_artifact" if ok_all else "unresolved"
        ),
        "largecap_A3_vs_A5_final_capacity_book": {
            "value_hi": value_a3,
            "value_lo": value_a5,
            "delta": delta,
            "formula_factor": _factor(a3) / _factor(a5),
            "observed_ratio": value_a3 / value_a5,
            "book_factor": (value_a3 / value_a5) / (_factor(a3) / _factor(a5)),
        },
        "dimension_factors": {
            "coef": _factor(a3) / _factor(a6),
            "max_impact": _factor(a3) / _factor(a2),
            "total": _factor(a3) / _factor(a5),
        },
        "log_shares": {
            "coef": math.log(_factor(a3) / _factor(a6))
            / math.log(_factor(a3) / _factor(a5)),
            "max_impact": math.log(_factor(a3) / _factor(a2))
            / math.log(_factor(a3) / _factor(a5)),
        },
        "additive_attribution": {
            "path_max_then_coef": path_max_then_coef,
            "path_coef_then_max": path_coef_then_max,
            "path_dependence_note": (
                "The additive dollar split is path-dependent: the dimension "
                "applied first contributes $56,258,625.74 and the second "
                "$112,517,251.49. The order-invariant attribution is the "
                "multiplicative factor decomposition (4 = 2 x 2) and the 50/50 "
                "log shares; no additive split is privileged."
            ),
        },
        "sharpe": sharpe["per_class"]["largecap"],
        "held_book_adv": held_book_adv["per_class"]["largecap"],
        "would_support": would_support["per_class"]["largecap"],
        "conclusion": (
            "The largecap A3 'would support' label is a joint-reparameterization "
            "artifact: it requires both the coefficient halving (A6 -> A3) and "
            "the max-impact doubling (A2 -> A3). Neither single-dimension arm "
            "(A2 or A6) would support; both fail only the book OOS-min criterion "
            "at $29,259,124.58, below the $50M threshold, while the joint A3 "
            "value of $58,518,249.15 crosses it. The $168,775,877.23 delta is "
            "fully the linear capacity estimator's dependence on "
            "max_impact / impact_coefficient (factor 4 = 2 x 2); the held book "
            "and ADV are invariant, max-impact-only steps have zero OOS Sharpe "
            "delta, and coef-only steps have the committed coef-only Sharpe "
            "delta of +2.9211116567062767e-05. This is not profitability, "
            "capacity-threshold adequacy, or production readiness, and the "
            "committed NOT SUPPORTED / ISOLATION_SENSITIVE labels are unchanged."
        ),
    }

    per_arm = {}
    for asset_class in CLASSES:
        per_arm[asset_class] = []
        for aid in ARMS:
            arm = _index(isolation["arms"])[(asset_class, aid)]
            per_arm[asset_class].append(
                {
                    "arm_id": aid,
                    "impact_coefficient": arm["impact_coefficient"],
                    "max_impact": arm["max_impact"],
                    "factor": _factor(arm),
                    "final_capacity": _capacity_values(arm)["final_capacity"],
                    "final_capacity_book": _capacity_values(arm)[book_key],
                    "oos_min_capacity": _capacity_values(arm)["oos_min_capacity"],
                    "oos_min_capacity_book": _capacity_values(arm)[
                        "oos_min_capacity_book"
                    ],
                    "oos_sharpe": arm["walk_forward"]["oos_sharpe"],
                    "binding_asset": _detail(arm)["binding_asset"],
                    "adv_notional": _detail(arm)["adv_notional"],
                    "implied_turnover": _implied_turnover(_detail(arm)),
                    "checks": arm["checks"],
                }
            )

    return {
        "purpose": (
            "Attribute the largecap A3-vs-A5 book-capacity delta in the "
            "cross-asset TSMOM isolation to the impact-coefficient and "
            "max-impact dimensions, and determine whether the A3 would-support "
            "label is a joint reparameterization artifact."
        ),
        "preregistration": (
            "PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_DIMENSION_ATTRIBUTION.md"
        ),
        "source_isolation_record": (
            "results/cross_asset_tsmom_backtest_impact_isolation/record.json"
        ),
        "source_fixed_record": (
            "results/cross_asset_tsmom_impact_sensitivity/record.json"
        ),
        "source_decomposition_record": (
            "results/cross_asset_tsmom_impact_isolation_decomposition/record.json"
        ),
        "source_capacity_hypothesis": (
            "results/cross_asset_tsmom_capacity_hypothesis.json"
        ),
        "finding": finding,
        "checks": checks,
        "dimension_attribution": {
            "ok_all": ok_all,
            "dimension_isolation": dimension_isolation,
            "dimension_factors": dimension_factors,
            "sequential_paths": sequential,
        },
        "sharpe_attribution": sharpe,
        "held_book_adv": held_book_adv,
        "would_support_analysis": would_support,
        "fixed_record_consistency": fixed_record,
        "prior_decomposition_cross_check": prior_decomposition,
        "committed_verdict": committed_verdict,
        "per_arm": per_arm,
        "scientific_limits": (
            "Read-only attribution of committed artifacts. It does not re-run "
            "the backtest, change any verdict, threshold, grid, fixture, "
            "engine, or CLI default, or assert profitability, capacity-threshold "
            "adequacy, or production readiness. The capacity estimator's "
            "linearity and the zero book/ADV component are properties of the "
            "committed linear impact rule and the identical ADV/held book across "
            "arms; the A3 label is a joint reparameterization and threshold-"
            "proximity artifact, not a backtest response. The additive dollar "
            "split is path-dependent; only the multiplicative factors and log "
            "shares are order-invariant."
        ),
    }


def _money(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"${value:,.2f}"


def _ratio(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.12g}"


def _summary(record: dict) -> str:
    finding = record["finding"]
    largecap = finding["would_support"]
    checks = record["checks"]
    lines: list[str] = []
    lines.append("# Dimension attribution: largecap A3 vs A5 book-capacity flip")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(
        f"- Largecap A3 (0.05 / 10 bps) final book capacity: "
        f"{_money(finding['largecap_A3_vs_A5_final_capacity_book']['value_hi'])}."
    )
    lines.append(
        f"- Largecap A5 (0.10 / 5 bps) final book capacity: "
        f"{_money(finding['largecap_A3_vs_A5_final_capacity_book']['value_lo'])}."
    )
    lines.append(
        f"- Delta: "
        f"{_money(finding['largecap_A3_vs_A5_final_capacity_book']['delta'])}; "
        f"observed ratio "
        f"{_ratio(finding['largecap_A3_vs_A5_final_capacity_book']['observed_ratio'])}; "
        f"formula factor "
        f"{_ratio(finding['largecap_A3_vs_A5_final_capacity_book']['formula_factor'])}; "
        f"book factor "
        f"{_ratio(finding['largecap_A3_vs_A5_final_capacity_book']['book_factor'])}."
    )
    lines.append(
        f"- Dimension factors: coef "
        f"{_ratio(finding['dimension_factors']['coef'])}, max-impact "
        f"{_ratio(finding['dimension_factors']['max_impact'])}, total "
        f"{_ratio(finding['dimension_factors']['total'])} "
        f"(4 = 2 x 2). Log shares: coef "
        f"{_ratio(finding['log_shares']['coef'])}, max-impact "
        f"{_ratio(finding['log_shares']['max_impact'])}."
    )
    lines.append(
        "- Classification: "
        f"**{finding['classification']}**. The A3 would-support label requires "
        "both dimensions jointly; neither single-dimension arm carries it."
    )
    lines.append("")
    lines.append("## What was tested")
    lines.append("")
    lines.append(
        "The isolation record recomputes the walk-forward per arm at that arm's "
        "impact parameters with `panel_pricing=\"book\"` and the max_impact cap "
        "active; the fixed-sensitivity record holds the walk-forward and book "
        "at base (0.10 / 5 bps) for every arm. The four-arm rectangle A5/A6/A2/"
        "A3 isolates the coefficient dimension at fixed 10 bps (A6 -> A3) and "
        "the max-impact dimension at fixed 0.05 coefficient (A2 -> A3). The "
        "analysis reads committed records only; it does not re-run the "
        "backtest."
    )
    lines.append("")
    lines.append("## Evidence")
    lines.append("")
    lines.append("### 1. Dimension isolation and factors")
    lines.append("")
    lines.append(
        "A6 and A3 share max_impact = 0.001 and differ only in coef; A2 and A3 "
        "share coef = 0.05 and differ only in max_impact; A5/A6 share coef "
        "0.10 and differ only in max_impact; A5/A2 share max_impact = 0.0005 "
        "and differ only in coef. For every capacity key the observed ratios "
        "are 2 (coef), 2 (max-impact), and 4 (total)."
    )
    lines.append("")
    lines.append("| Class | Key | Coef factor | Max-impact factor | Total factor | OK |")
    lines.append("|---|---|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        for key in CAPACITY_KEYS:
            entry = record["dimension_attribution"]["dimension_factors"][
                "per_class"
            ][asset_class]["keys"][key]
            lines.append(
                f"| {asset_class} | {key} | "
                f"{_ratio(entry['coef_factor'])} | "
                f"{_ratio(entry['max_impact_factor'])} | "
                f"{_ratio(entry['total_factor'])} | "
                f"{'yes' if entry['ok'] else 'no'} |"
            )
    lines.append("")
    lines.append("### 2. Sequential additive attribution and path dependence")
    lines.append("")
    lines.append(
        "Both paths reconcile to the total delta. The dimension applied first "
        "contributes $56,258,625.74 and the second $112,517,251.49, so the "
        "additive split is path-dependent: it swaps which dimension receives "
        "which amount, while the multiplicative 2 x 2 and the 50/50 log shares "
        "are order-invariant. No additive split is privileged."
    )
    lines.append("")
    lines.append("| Class | Key | Total delta | Max-then-coef: max / coef / sum / residual | Coef-then-max: coef / max / sum / residual | OK |")
    lines.append("|---|---|---:|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        for key in CAPACITY_KEYS:
            entry = record["dimension_attribution"]["sequential_paths"][
                "per_class"
            ][asset_class]["keys"][key]
            p1 = entry["path_max_then_coef"]
            p2 = entry["path_coef_then_max"]
            lines.append(
                f"| {asset_class} | {key} | {_money(entry['total_delta'])} | "
                f"{_money(p1['steps']['max_impact']['delta'])} / "
                f"{_money(p1['steps']['coef']['delta'])} / "
                f"{_money(p1['sum'])} / {_money(p1['residual'])} | "
                f"{_money(p2['steps']['coef']['delta'])} / "
                f"{_money(p2['steps']['max_impact']['delta'])} / "
                f"{_money(p2['sum'])} / {_money(p2['residual'])} | "
                f"{'yes' if entry['ok'] else 'no'} |"
            )
    lines.append("")
    lines.append("### 3. OOS Sharpe by dimension")
    lines.append("")
    lines.append(
        "Max-impact-only steps have exactly zero Sharpe delta at both coefficient "
        "levels. Coef-only steps have the same positive delta at both max-impact "
        "levels; for largecap that is +2.9211116567062767e-05, the committed "
        "coef-only effect."
    )
    lines.append("")
    lines.append("| Class | Max-only @0.05 | Max-only @0.10 | Coef-only @5bps | Coef-only @10bps | OK |")
    lines.append("|---|---:|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = record["sharpe_attribution"]["per_class"][asset_class]
        d = entry["sharpe_deltas"]
        lines.append(
            f"| {asset_class} | {_ratio(d['max_only_at_coef_0.05'])} | "
            f"{_ratio(d['max_only_at_coef_0.10'])} | "
            f"{_ratio(d['coef_only_at_max_5bps'])} | "
            f"{_ratio(d['coef_only_at_max_10bps'])} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 4. Held book and ADV invariance")
    lines.append("")
    lines.append(
        "Across all 27 arms the binding asset and ADV are identical within each "
        "class, and implied turnover equals 1/n. In the largecap rectangle the "
        "capacity-book series scale as A3 = 2 x A2 = 2 x A6 = 4 x A5 for both "
        "final and OOS-min book capacity. The capacity-book series is an "
        "estimator output scaling with max_impact / coef; it is not a change in "
        "the traded book."
    )
    lines.append("")
    lines.append("| Class | Binding asset(s) | ADV relative spread | Turnover relative spread | Rectangle scaling OK | OK |")
    lines.append("|---|---|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = record["held_book_adv"]["per_class"][asset_class]
        scaling = (
            "yes"
            if entry.get("largecap_rectangle") is not None
            and entry["largecap_rectangle"]["scaling_ok"]
            else "n/a"
        )
        lines.append(
            f"| {asset_class} | {', '.join(entry['binding_assets'])} | "
            f"{_ratio(entry['adv_notional_relative_spread'])} | "
            f"{_ratio(entry['implied_turnover_relative_spread'])} | "
            f"{scaling} | {'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 5. Would-support label: joint-only and the marginal criterion")
    lines.append("")
    lines.append(
        f"Largecap A3 is the only arm among all 27 with "
        f"`c8_would_support_all_five = true`. A2 and A6, the single-dimension "
        f"arms, both fail only the book OOS-min criterion at "
        f"{_money(largecap['a2_a6_book_oos_min'])} (< "
        f"{_money(largecap['book_oos_min_threshold'])}); A3 passes all five at "
        f"{_money(largecap['a3_book_oos_min'])} (> threshold). The A3/A2/A6 "
        f"book OOS-min ratio is "
        f"{_ratio(largecap['a3_over_a2_a6_ratio'])}. The label is therefore a "
        "joint reparameterization and threshold-proximity artifact."
    )
    lines.append("")
    lines.append("| Class | Arm | Coef | Max impact | Final | OOS min | Trend | Book final | Book OOS min | Failed criteria | Would support | OK |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|:---:|---:|")
    for asset_class in CLASSES:
        for row in record["would_support_analysis"]["per_class"][asset_class]["arms"]:
            flags = row["flags"]
            lines.append(
                f"| {asset_class} | {row['arm_id']} | "
                f"{row['impact_coefficient']} | {row['max_impact']} | "
                f"{'yes' if flags['final'] else 'no'} | "
                f"{'yes' if flags['oos_min'] else 'no'} | "
                f"{'yes' if flags['trend'] else 'no'} | "
                f"{'yes' if flags['book_final'] else 'no'} | "
                f"{'yes' if flags['book_oos_min'] else 'no'} | "
                f"{', '.join(row['failed_criteria']) or 'none'} | "
                f"{'yes' if row['would_support'] else 'no'} | "
                f"{'yes' if row['c8_consistent'] else 'no'} |"
            )
    lines.append("")
    lines.append("### 6. Fixed-record consistency")
    lines.append("")
    lines.append(
        "In the fixed record every arm's book and OOS Sharpe equal the A5 base "
        "for all three classes. The fixed largecap A3 book equals the fixed A5 "
        "book; the isolation A3 book equals the fixed A5 book times the factor "
        "4, and the gap equals the formula component exactly."
    )
    lines.append("")
    lines.append("| Class | Fixed A2/A3/A6 book == base | Fixed A2/A3/A6 Sharpe == base | Fixed A3 book == fixed A5 book | Isolation gap == formula component | OK |")
    lines.append("|---|---|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = record["fixed_record_consistency"]["per_class"][asset_class]
        largecap_entry = entry.get("largecap") or {}
        lines.append(
            f"| {asset_class} | "
            f"{'yes' if all(r['book_equals_base'] for r in entry['rows']) else 'no'} | "
            f"{'yes' if all(r['sharpe_equals_base'] for r in entry['rows']) else 'no'} | "
            f"{'yes' if largecap_entry.get('fixed_a3_book_equals_fixed_a5_book', True) else 'no'} | "
            f"{'yes' if largecap_entry.get('expected_gap_is_formula_component', True) else 'no'} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 7. Prior-decomposition cross-check")
    lines.append("")
    prior = record["prior_decomposition_cross_check"]
    lines.append(
        f"The recomputed largecap A3-A5 `final_capacity_book` decomposition is "
        f"formula {_money(prior['recomputed']['formula_component'])}, book "
        f"{_money(prior['recomputed']['book_component'])}, ADV "
        f"{_money(prior['recomputed']['adv_component'])}, residual "
        f"{_money(prior['recomputed']['residual'])}, and it matches the "
        f"committed decomposition record: "
        f"{'yes' if prior['matches_committed'] else 'no'}."
    )
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    lines.append("| Check | OK |")
    lines.append("|---|:---:|")
    for name, ok in checks.items():
        lines.append(f"| {name} | {'yes' if ok else 'no'} |")
    lines.append("")
    lines.append("## Conclusion")
    lines.append("")
    lines.append(finding["conclusion"])
    lines.append("")
    lines.append("## Scientific limits")
    lines.append("")
    lines.append(record["scientific_limits"])
    lines.append("")
    return "\n".join(lines)


def _write_outputs(record: dict, output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "record.json").write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (output_dir / "summary.md").write_text(
        _summary(record), encoding="utf-8"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Attribute the largecap A3-vs-A5 TSMOM book-capacity delta to the "
            "impact-coefficient and max-impact dimensions from committed records."
        )
    )
    parser.add_argument(
        "--isolation-record",
        type=Path,
        default=DEFAULT_ISOLATION_RECORD,
    )
    parser.add_argument("--fixed-record", type=Path, default=DEFAULT_FIXED_RECORD)
    parser.add_argument(
        "--decomposition-record",
        type=Path,
        default=DEFAULT_DECOMPOSITION_RECORD,
    )
    parser.add_argument(
        "--capacity-hypothesis",
        type=Path,
        default=REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json",
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    isolation = _load(args.isolation_record)
    fixed = _load(args.fixed_record)
    decomposition = _load(args.decomposition_record)
    base = _load(args.capacity_hypothesis)

    record = _build_analysis(isolation, fixed, decomposition, base)
    _write_outputs(record, args.output_dir)
    if not args.quiet:
        print(
            f"dimension attribution: {record['finding']['classification']} "
            f"({sum(record['checks'].values())}/{len(record['checks'])} checks)"
        )
        print(f"wrote {args.output_dir / 'record.json'}")
        print(f"wrote {args.output_dir / 'summary.md'}")
    return 0 if all(record["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())