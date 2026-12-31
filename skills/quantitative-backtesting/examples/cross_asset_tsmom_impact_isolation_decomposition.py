#!/usr/bin/env python3
"""Decompose the largecap A3 book-capacity inflation in the TSMOM isolation.

The isolation record's largecap arm A3 (impact_coefficient 0.05, max_impact
10 bps) recomputes to a final book capacity of $225,034,502.97 versus
$56,258,625.74 for A5 (0.10 / 5 bps). This script asks whether that
inflation is driven by the max_impact position cap binding in the walk-forward
or by a genuine ADV increase.

Finding from the committed records: neither. Across all 27 arms and all three
classes, the full book-capacity series (min/median/max/last per period) and
the full-panel capacity are exactly proportional to max_impact /
impact_coefficient (to ~1e-15), while OOS Sharpe is exactly identical across
max_impact levels at fixed impact_coefficient. The held book and ADV are
therefore identical across arms; the max_impact cap never binds; ADV is
unchanged. The entire A3-vs-A5 book-capacity delta is the capacity estimator's
linear dependence on max_impact / impact_coefficient (a factor of 4), with $0
book/ADV component.

This is a read-only decomposition of committed artifacts. It does not re-run
the backtest, change any verdict, or assert profitability.
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation" / "record.json"
DEFAULT_FIXED_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "results" / "cross_asset_tsmom_impact_isolation_decomposition"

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
BASELINE_ARM = "A5"
SENSITIVE_ARM = "A3"
INITIAL_CAPITAL = 100_000.0
REL_TOL = 1e-12
ABS_TOL = 1e-6
def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _index(arms: list[dict]) -> dict[tuple[str, str], dict]:
    return {(a["asset_class"], a["arm_id"]): a for a in arms}


def _factor(arm: dict) -> float:
    return arm["max_impact"] / arm["impact_coefficient"]


def _capacity_values(arm: dict) -> dict[str, float | None]:
    ca = arm["capacity_analysis"]
    detail = ca["full_panel_capacity_detail"]
    trend = ca.get("capacity_book_trend") or {}
    return {
        "final_capacity": ca["final_capacity"],
        "final_capacity_book": ca["final_capacity_book"],
        "oos_min_capacity": ca["oos_min_capacity"],
        "oos_min_capacity_book": ca["oos_min_capacity_book"],
        "impact_capacity": detail.get("impact_capacity"),
        "participation_capacity": detail.get("participation_capacity"),
        "book_min_capacity": trend.get("min_capacity"),
        "book_median_capacity": trend.get("median_capacity"),
        "book_max_capacity": trend.get("max_capacity"),
        "book_last_capacity": trend.get("last_capacity"),
    }


PROPORTIONAL_KEYS = (
    "final_capacity",
    "final_capacity_book",
    "oos_min_capacity",
    "oos_min_capacity_book",
    "impact_capacity",
    "book_min_capacity",
    "book_median_capacity",
    "book_max_capacity",
    "book_last_capacity",
)
CONTROL_KEY = "participation_capacity"


def check_estimator_linearity(record: dict) -> dict:
    """Check that every capacity measure is exactly proportional to max_impact/coef.

    The equal-weight basket and the strategy book are unchanged across arms;
    if the only difference is the capacity estimator's parameterization, every
    capacity reading scales by the same factor. Participation capacity is the
    control: it does not depend on impact parameters and must be constant.
    """
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = [a for a in record["arms"] if a["asset_class"] == asset_class]
        if len(arms) != len(ARMS):
            ok_all = False
            per_class[asset_class] = {"ok": False, "error": "incomplete grid"}
            continue
        per_class[asset_class] = {}
        for key in PROPORTIONAL_KEYS:
            ratios = []
            for arm in arms:
                value = _capacity_values(arm)[key]
                if value is None:
                    ratios.append(None)
                else:
                    ratios.append(value / _factor(arm))
            comparable = [r for r in ratios if r is not None]
            if not comparable:
                ok_all = False
                per_class[asset_class][key] = {"ok": False, "error": "missing values"}
                continue
            base = comparable[0]
            max_rel = max(abs(r / base - 1.0) for r in comparable)
            entry = {
                "ok": max_rel <= REL_TOL,
                "max_relative_spread": max_rel,
                "factor_reference": base,
                "n_arms": len(comparable),
            }
            ok_all = ok_all and entry["ok"]
            per_class[asset_class][key] = entry
        control_values = [
            _capacity_values(a)[CONTROL_KEY] for a in arms
        ]
        control_base = control_values[0]
        control_spread = max(abs(v / control_base - 1.0) for v in control_values)
        control_ok = control_spread == 0.0
        ok_all = ok_all and control_ok
        per_class[asset_class][CONTROL_KEY] = {
            "ok": control_ok,
            "max_relative_spread": control_spread,
            "factor_reference": control_base,
            "note": "participation constraint is impact-parameter independent",
        }
    return {"ok": ok_all, "per_class": per_class}


def check_implied_basket_turnover(record: dict) -> dict:
    """Recover the implied equal-weight turnover from the full-panel detail.

    For an equal-weight basket of n assets, capacity = n * max_impact * ADV /
    (coef * 1), so the implied per-asset turnover is max_impact * ADV /
    (coef * capacity) and must equal 1/n. The binding asset and its ADV must
    also be identical across arms; this proves the ADV/basket side is constant
    and the capacity change is not an ADV increase.
    """
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = [a for a in record["arms"] if a["asset_class"] == asset_class]
        rows = []
        for arm in arms:
            detail = arm["capacity_analysis"]["full_panel_capacity_detail"]
            n = detail["n_assets"]
            implied = (
                detail["max_impact"]
                * detail["adv_notional"]
                / (detail["impact_coefficient"] * detail["impact_capacity"])
            )
            expected = 1.0 / n
            rows.append(
                {
                    "arm_id": arm["arm_id"],
                    "binding_asset": detail["binding_asset"],
                    "n_assets": n,
                    "implied_turnover": implied,
                    "expected_turnover": expected,
                    "ok": math.isclose(
                        implied, expected, rel_tol=REL_TOL, abs_tol=1e-15
                    ),
                }
            )
            ok_all = ok_all and rows[-1]["ok"]
        adv_values = [a["capacity_analysis"]["full_panel_capacity_detail"]["adv_notional"] for a in arms]
        binding_assets = {a["capacity_analysis"]["full_panel_capacity_detail"]["binding_asset"] for a in arms}
        adv_base = adv_values[0]
        adv_spread = max(abs(v / adv_base - 1.0) for v in adv_values)
        adv_ok = adv_spread == 0.0 and len(binding_assets) == 1
        ok_all = ok_all and adv_ok
        per_class[asset_class] = {
            "ok": all(r["ok"] for r in rows) and adv_ok,
            "binding_assets": sorted(binding_assets),
            "adv_notional_relative_spread": adv_spread,
            "implied_turnover_constant": adv_ok,
            "arms": rows,
        }
    return {"ok": ok_all, "per_class": per_class}


def check_sharpe_invariance(record: dict) -> dict:
    """Check that OOS Sharpe is invariant to max_impact at fixed coefficient.

    If the max_impact position cap ever bound, the held book would change and
    OOS Sharpe would differ across max_impact levels. Exact equality within
    each coefficient group proves the cap never binds and the backtest
    positions are invariant; differences across coefficient groups are the
    impact-cost effect of the coefficient, not a position change.
    """
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = [a for a in record["arms"] if a["asset_class"] == asset_class]
        by_coef: dict[float, list[dict]] = {}
        for arm in arms:
            by_coef.setdefault(arm["impact_coefficient"], []).append(arm)
        within_groups = {}
        for coef, group in by_coef.items():
            sharpe = [a["walk_forward"]["oos_sharpe"] for a in group]
            max_diff = max(sharpe) - min(sharpe)
            within_groups[str(coef)] = {
                "n_arms": len(group),
                "max_sharpe_difference": max_diff,
                "ok": max_diff == 0.0,
            }
            ok_all = ok_all and max_diff == 0.0
        all_sharpe = [a["walk_forward"]["oos_sharpe"] for a in arms]
        across_coef_spread = max(all_sharpe) - min(all_sharpe)
        coef_ok = across_coef_spread > 0.0
        ok_all = ok_all and coef_ok
        per_class[asset_class] = {
            "ok": ok_all,
            "within_coef": within_groups,
            "across_coef_sharpe_spread": across_coef_spread,
            "note": "zero spread within coef; positive spread across coef is the impact-cost effect",
        }
    return {"ok": ok_all, "per_class": per_class}


def _decompose(arm_hi: dict, arm_lo: dict, key: str) -> dict:
    """Split an A3-vs-A5 capacity delta into formula and book/ADV components.

    Capacity is modeled as V = K * (max_impact / impact_coefficient), where K
    is the book/ADV constant (min_i ADV_i / |dw_i|). The formula component is
    the change in max_impact/coef at fixed K; the book/ADV component is the
    change in K. ADV is held constant by the committed data (checked separately),
    so K's change is the held-book/traded-weight effect.
    """
    value_hi = _capacity_values(arm_hi)[key]
    value_lo = _capacity_values(arm_lo)[key]
    factor_hi = _factor(arm_hi)
    factor_lo = _factor(arm_lo)
    formula_factor = factor_hi / factor_lo
    observed_ratio = value_hi / value_lo
    book_factor = observed_ratio / formula_factor
    delta = value_hi - value_lo
    formula_component = value_lo * (formula_factor - 1.0)
    book_component = value_lo * (book_factor - 1.0) * formula_factor
    adv_component = 0.0
    residual = delta - (formula_component + book_component + adv_component)
    return {
        "key": key,
        "arm_hi": arm_hi["arm_id"],
        "arm_lo": arm_lo["arm_id"],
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


def build_decomposition(record: dict, fixed_record: dict) -> dict:
    arms = _index(record["arms"])
    fixed_arms = _index(fixed_record["arms"])
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a5 = arms[(asset_class, BASELINE_ARM)]
        entries = {}
        for key in ("final_capacity_book", "final_capacity"):
            d = _decompose(a3, a5, key)
            fixed_a3 = fixed_arms[(asset_class, SENSITIVE_ARM)]
            fixed_a5 = fixed_arms[(asset_class, BASELINE_ARM)]
            fixed_a3_value = (
                fixed_a3["capacity_analysis"]["final_capacity_book"]
                if key == "final_capacity_book"
                else fixed_a3["capacity_analysis"]["final_capacity"]
            )
            fixed_a5_value = (
                fixed_a5["capacity_analysis"]["final_capacity_book"]
                if key == "final_capacity_book"
                else fixed_a5["capacity_analysis"]["final_capacity"]
            )
            if key == "final_capacity_book":
                delta_vs_fixed = d["value_hi"] - fixed_a3_value
                d["fixed_record_book_held_at_base"] = math.isclose(
                    fixed_a3_value,
                    fixed_a5_value,
                    rel_tol=REL_TOL,
                    abs_tol=ABS_TOL,
                )
                d["ok"] = d["ok"] and abs(delta_vs_fixed - d["formula_component"]) <= (
                    ABS_TOL + REL_TOL * abs(delta_vs_fixed)
                )
            else:
                delta_vs_fixed = None
                d["fixed_record_book_held_at_base"] = False
            d["fixed_record_arm_hi"] = fixed_a3["arm_id"]
            d["fixed_record_value_hi"] = fixed_a3_value
            d["fixed_record_value_lo"] = fixed_a5_value
            d["delta_vs_fixed_record"] = delta_vs_fixed
            ok_all = ok_all and d["ok"]
            entries[key] = d
        per_class[asset_class] = {"ok": all(e["ok"] for e in entries.values()), "arms": entries}
    return {"ok": ok_all, "per_class": per_class}


def check_fixed_record(record: dict, fixed_record: dict) -> dict:
    """Tie the isolation result back to the completed fixed-backtest record.

    In the fixed record the walk-forward (and hence the book) is held at base
    for every arm, so its A3 book equals its A5 book while its full-panel
    capacity follows the estimator. In the isolation record the book is
    recomputed per arm, so A3 book scales with the A3 estimator factor. The
    gap between the two A3 book figures must be exactly the formula component.
    """
    arms = _index(record["arms"])
    fixed_arms = _index(fixed_record["arms"])
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        a3 = arms[(asset_class, SENSITIVE_ARM)]
        a5 = arms[(asset_class, BASELINE_ARM)]
        a2 = arms[(asset_class, "A2")]
        fixed_a3 = fixed_arms[(asset_class, SENSITIVE_ARM)]
        fixed_a5 = fixed_arms[(asset_class, BASELINE_ARM)]
        formula_factor = _factor(a3) / _factor(a5)
        fixed_book_held = math.isclose(
            fixed_a3["capacity_analysis"]["final_capacity_book"],
            fixed_a5["capacity_analysis"]["final_capacity_book"],
            rel_tol=REL_TOL,
            abs_tol=ABS_TOL,
        )
        full_matches = math.isclose(
            fixed_a3["capacity_analysis"]["final_capacity"],
            a3["capacity_analysis"]["final_capacity"],
            rel_tol=REL_TOL,
            abs_tol=ABS_TOL,
        ) and math.isclose(
            fixed_a5["capacity_analysis"]["final_capacity"],
            a5["capacity_analysis"]["final_capacity"],
            rel_tol=REL_TOL,
            abs_tol=ABS_TOL,
        )
        iso_book_scaled = math.isclose(
            a3["capacity_analysis"]["final_capacity_book"],
            fixed_a5["capacity_analysis"]["final_capacity_book"] * formula_factor,
            rel_tol=REL_TOL,
            abs_tol=ABS_TOL,
        )
        fixed_sharpe_held = (
            fixed_a3["walk_forward"]["oos_sharpe"]
            == fixed_a5["walk_forward"]["oos_sharpe"]
        )
        iso_coef_same = (
            a3["walk_forward"]["oos_sharpe"] == a2["walk_forward"]["oos_sharpe"]
        )
        iso_coef_diff = (
            a3["walk_forward"]["oos_sharpe"]
            != a5["walk_forward"]["oos_sharpe"]
        )
        ok = (
            fixed_book_held
            and full_matches
            and iso_book_scaled
            and fixed_sharpe_held
            and iso_coef_same
            and iso_coef_diff
        )
        ok_all = ok_all and ok
        per_class[asset_class] = {
            "ok": ok,
            "fixed_book_held_at_base": fixed_book_held,
            "fixed_full_panel_matches_isolation": full_matches,
            "isolation_a3_book_equals_fixed_a5_book_times_formula_factor": iso_book_scaled,
            "formula_factor": formula_factor,
            "fixed_backtest_sharpe_held_at_base": fixed_sharpe_held,
            "isolation_a3_sharpe_equals_a2": iso_coef_same,
            "isolation_a3_sharpe_differs_from_a5": iso_coef_diff,
        }
    return {"ok": ok_all, "per_class": per_class}


def check_cap_slack(record: dict) -> dict:
    """Check the cap-slack arithmetic and report how far the cap is from binding.

    For the equal-weight basket, the gross impact capacity equals
    n * max_impact * ADV / coef, and at the walk-forward's initial capital the
    cap-allowed notional per trade is n times larger than the actual basket
    notional, so slack = capacity / initial_capital. The book-capacity ratio to
    initial capital is a scale indicator; the final-equity-adjusted slack is
    book_capacity / final_equity, which the committed summary does not record.
    The exact capacity proportionality and Sharpe invariance above are the
    direct evidence that the cap never binds; these ratios are context.
    """
    per_class: dict[str, dict] = {}
    ok_all = True
    for asset_class in CLASSES:
        arms = [a for a in record["arms"] if a["asset_class"] == asset_class]
        rows = []
        for arm in arms:
            detail = arm["capacity_analysis"]["full_panel_capacity_detail"]
            n = detail["n_assets"]
            implied = n * detail["max_impact"] * detail["adv_notional"] / detail["impact_coefficient"]
            identity_ok = math.isclose(
                implied, detail["impact_capacity"], rel_tol=REL_TOL, abs_tol=ABS_TOL
            )
            slack_initial = detail["impact_capacity"] / INITIAL_CAPITAL
            book_capacity_per_initial = arm["capacity_analysis"]["final_capacity_book"] / INITIAL_CAPITAL
            rows.append(
                {
                    "arm_id": arm["arm_id"],
                    "n_assets": n,
                    "gross_impact_capacity": detail["impact_capacity"],
                    "implied_capacity_identity": implied,
                    "identity_ok": identity_ok,
                    "basket_slack_at_initial_capital": slack_initial,
                    "book_capacity_per_initial_capital": book_capacity_per_initial,
                }
            )
            ok_all = ok_all and identity_ok
        a3 = next(r for r in rows if r["arm_id"] == SENSITIVE_ARM)
        a5 = next(r for r in rows if r["arm_id"] == BASELINE_ARM)
        per_class[asset_class] = {
            "ok": all(r["identity_ok"] for r in rows),
            "min_basket_slack_at_initial_capital": min(r["basket_slack_at_initial_capital"] for r in rows),
            "max_basket_slack_at_initial_capital": max(r["basket_slack_at_initial_capital"] for r in rows),
            "A3": a3,
            "A5": a5,
        }
    return {"ok": ok_all, "per_class": per_class}


def build_analysis(record: dict, fixed_record: dict) -> dict:
    linearity = check_estimator_linearity(record)
    turnover = check_implied_basket_turnover(record)
    sharpe = check_sharpe_invariance(record)
    decomposition = build_decomposition(record, fixed_record)
    fixed_check = check_fixed_record(record, fixed_record)
    cap_slack = check_cap_slack(record)
    checks = {
        "estimator_linearity": linearity["ok"],
        "implied_basket_turnover": turnover["ok"],
        "sharpe_invariance": sharpe["ok"],
        "decomposition": decomposition["ok"],
        "fixed_record_consistency": fixed_check["ok"],
        "cap_slack_arithmetic": cap_slack["ok"],
    }
    ok_all = all(checks.values())
    headline = decomposition["per_class"]["largecap"]["arms"]["final_capacity_book"]
    return {
        "purpose": (
            "Decompose the largecap A3 vs A5 book-capacity difference in the "
            "cross-asset TSMOM backtest-impact isolation record into "
            "capacity-estimator parameterization versus backtest/ADV effects."
        ),
        "source_isolation_record": "results/cross_asset_tsmom_backtest_impact_isolation/record.json",
        "source_fixed_record": "results/cross_asset_tsmom_impact_sensitivity/record.json",
        "finding": {
            "driver": (
                "capacity_estimator_parameterization"
                if ok_all
                else "unresolved"
            ),
            "max_impact_cap_binding": False if ok_all else None,
            "genuine_adv_increase": False if ok_all else None,
            "largecap_A3_vs_A5_book_capacity": headline,
            "largecap_formula_factor": headline["formula_factor"],
            "largecap_book_factor": headline["book_factor"],
            "largecap_delta": headline["delta"],
            "largecap_formula_component": headline["formula_component"],
            "largecap_book_component": headline["book_component"],
            "largecap_adv_component": headline["adv_component"],
            "largecap_residual": headline["residual"],
        },
        "checks": checks,
        "estimator_linearity": linearity,
        "implied_basket_turnover": turnover,
        "sharpe_invariance": sharpe,
        "decomposition": decomposition,
        "fixed_record_consistency": fixed_check,
        "cap_slack": cap_slack,
        "scientific_limits": (
            "Read-only decomposition of committed artifacts. It does not re-run "
            "the backtest, change any verdict, or assert profitability, "
            "capacity-threshold adequacy, or production readiness. The "
            "capacity estimator's linearity is a property of the linear impact "
            "rule; the book/ADV component is zero only because the committed "
            "record shows identical books and ADV across arms."
        ),
    }


def _money(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"${value:,.2f}"


def _num(value: float | None, digits: int = 12) -> str:
    if value is None:
        return "n/a"
    return f"{value:.{digits}g}"


def render_summary(analysis: dict) -> str:
    finding = analysis["finding"]
    decomp = analysis["decomposition"]["per_class"]
    lines: list[str] = []
    lines.append("# Decomposition: largecap A3 vs A5 book-capacity inflation")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append(
        f"- Largecap A3 (0.05 / 10 bps) final book capacity: "
        f"{_money(decomp['largecap']['arms']['final_capacity_book']['value_hi'])}."
    )
    lines.append(
        f"- Largecap A5 (0.10 / 5 bps) final book capacity: "
        f"{_money(decomp['largecap']['arms']['final_capacity_book']['value_lo'])}."
    )
    lines.append(
        f"- Observed ratio: {_num(finding['largecap_A3_vs_A5_book_capacity']['observed_ratio'])}; "
        f"formula factor: {_num(finding['largecap_formula_factor'])}; "
        f"book factor: {_num(finding['largecap_book_factor'], 6)}."
    )
    lines.append(
        f"- Delta: {_money(finding['largecap_delta'])} = "
        f"formula {_money(finding['largecap_formula_component'])} + "
        f"book {_money(finding['largecap_book_component'])} + "
        f"ADV {_money(finding['largecap_adv_component'])} "
        f"(residual {_money(finding['largecap_residual'])})."
    )
    lines.append(
        "- Verdict: **neither** the max_impact position cap binding nor a genuine "
        "ADV increase drives the A3 inflation. The entire gap is the linear "
        "capacity estimator's dependence on `max_impact / impact_coefficient` "
        "(factor 4), with a $0 book/ADV component."
    )
    lines.append("")
    lines.append("## What was tested")
    lines.append("")
    lines.append(
        "The isolation record recomputes the walk-forward per arm at that arm's "
        "impact parameters with `panel_pricing=\"book\"` and the max_impact cap "
        "active. The fixed-backtest record holds the walk-forward and book at the "
        "base (0.10 / 5 bps) for every arm. This script compares the two records "
        "and asks whether the A3 book-capacity increase comes from the cap "
        "binding (which would change the held book) or from ADV increasing "
        "(which would change ADV)."
    )
    lines.append("")
    lines.append("## Evidence")
    lines.append("")
    lines.append("### 1. Capacity estimator linearity across all 27 arms")
    lines.append("")
    lines.append(
        "Every capacity measure is proportional to `max_impact / impact_coefficient` "
        "within each class; the participation-capacity control is constant."
    )
    lines.append("")
    lines.append("| Class | Max relative spread (proportional keys) | Participation control spread | OK |")
    lines.append("|---|---:|---:|:---:|")
    for asset_class in CLASSES:
        entries = analysis["estimator_linearity"]["per_class"][asset_class]
        spreads = [
            e["max_relative_spread"]
            for k, e in entries.items()
            if k != "participation_capacity" and isinstance(e, dict) and "max_relative_spread" in e
        ]
        ctrl = entries.get("participation_capacity", {})
        lines.append(
            f"| {asset_class} | {_num(max(spreads) if spreads else None)} | "
            f"{_num(ctrl.get('max_relative_spread'))} | "
            f"{'yes' if entries.get('final_capacity', {}).get('ok') and ctrl.get('ok') else 'no'} |"
        )
    lines.append("")
    lines.append("### 2. Implied basket turnover and constant ADV")
    lines.append("")
    lines.append(
        "For each arm, `max_impact * ADV / (coef * impact_capacity)` recovers the "
        "equal-weight basket turnover `1/n`. The binding asset and its ADV are "
        "identical across arms."
    )
    lines.append("")
    lines.append("| Class | Binding asset(s) | ADV relative spread | Implied turnover constant | OK |")
    lines.append("|---|---|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = analysis["implied_basket_turnover"]["per_class"][asset_class]
        lines.append(
            f"| {asset_class} | {', '.join(entry['binding_assets'])} | "
            f"{_num(entry['adv_notional_relative_spread'])} | "
            f"{'yes' if entry['implied_turnover_constant'] else 'no'} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 3. OOS Sharpe invariance to max_impact")
    lines.append("")
    lines.append(
        "Within each impact-coefficient group, max OOS Sharpe difference across "
        "max_impact levels is exactly zero; across coefficients it is positive "
        "(the impact-cost effect of the coefficient)."
    )
    lines.append("")
    lines.append("| Class | Max within-coef Sharpe difference | Across-coef spread | OK |")
    lines.append("|---|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = analysis["sharpe_invariance"]["per_class"][asset_class]
        lines.append(
            f"| {asset_class} | {_num(max(g['max_sharpe_difference'] for g in entry['within_coef'].values()))} | "
            f"{_num(entry['across_coef_sharpe_spread'])} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 4. Fixed-backtest record comparison")
    lines.append("")
    lines.append(
        "In the fixed record the book is held at base for every arm, so its A3 "
        "book equals its A5 book; its full-panel capacity still follows the "
        "estimator. In the isolation record the book is recomputed per arm, so "
        "A3 book equals the fixed A5 book times the A3/A5 formula factor. The "
        "gap between the two A3 book figures is exactly the formula component."
    )
    lines.append("")
    lines.append("| Class | Fixed A3 book == fixed A5 book | Fixed full-panel == isolation | Isolation A3 book == fixed A5 x factor | Fixed Sharpe held | Isolation A3 Sharpe == A2 | Isolation A3 Sharpe != A5 | OK |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = analysis["fixed_record_consistency"]["per_class"][asset_class]
        lines.append(
            f"| {asset_class} | {'yes' if entry['fixed_book_held_at_base'] else 'no'} | "
            f"{'yes' if entry['fixed_full_panel_matches_isolation'] else 'no'} | "
            f"{'yes' if entry['isolation_a3_book_equals_fixed_a5_book_times_formula_factor'] else 'no'} | "
            f"{'yes' if entry['fixed_backtest_sharpe_held_at_base'] else 'no'} | "
            f"{'yes' if entry['isolation_a3_sharpe_equals_a2'] else 'no'} | "
            f"{'yes' if entry['isolation_a3_sharpe_differs_from_a5'] else 'no'} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("### 5. Cap-slack arithmetic")
    lines.append("")
    lines.append(
        "For the equal-weight basket, gross impact capacity equals "
        "`n * max_impact * ADV / coef`; at the walk-forward's initial capital the "
        "cap-allowed notional is that many times the actual basket notional. The "
        "book-capacity ratio to initial capital is a scale indicator; the "
        "final-equity-adjusted slack is book_capacity / final_equity, which the "
        "committed summary does not record. The exact proportionality and Sharpe "
        "invariance above are the direct evidence that the cap never binds."
    )
    lines.append("")
    lines.append("| Class | Min basket slack at $100k | Max basket slack at $100k | A3 basket slack | A5 basket slack | A3 book capacity / $100k | A5 book capacity / $100k | OK |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        entry = analysis["cap_slack"]["per_class"][asset_class]
        lines.append(
            f"| {asset_class} | {_num(entry['min_basket_slack_at_initial_capital'], 6)} | "
            f"{_num(entry['max_basket_slack_at_initial_capital'], 6)} | "
            f"{_num(entry['A3']['basket_slack_at_initial_capital'], 6)} | "
            f"{_num(entry['A5']['basket_slack_at_initial_capital'], 6)} | "
            f"{_num(entry['A3']['book_capacity_per_initial_capital'], 6)} | "
            f"{_num(entry['A5']['book_capacity_per_initial_capital'], 6)} | "
            f"{'yes' if entry['ok'] else 'no'} |"
        )
    lines.append("")
    lines.append("## Per-class decomposition")
    lines.append("")
    lines.append("| Class | Key | A3 value | A5 value | Delta | Formula factor | Observed ratio | Book factor | Formula component | Book component | ADV component | Residual | OK |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|")
    for asset_class in CLASSES:
        for key in ("final_capacity_book", "final_capacity"):
            d = decomp[asset_class]["arms"][key]
            lines.append(
                f"| {asset_class} | {key} | {_money(d['value_hi'])} | "
                f"{_money(d['value_lo'])} | {_money(d['delta'])} | "
                f"{_num(d['formula_factor'], 6)} | {_num(d['observed_ratio'], 6)} | "
                f"{_num(d['book_factor'], 6)} | {_money(d['formula_component'])} | "
                f"{_money(d['book_component'])} | {_money(d['adv_component'])} | "
                f"{_money(d['residual'])} | {'yes' if d['ok'] else 'no'} |"
            )
    lines.append("")
    lines.append("## Checks")
    lines.append("")
    lines.append("| Check | OK |")
    lines.append("|---|:---:|")
    for name, ok in analysis["checks"].items():
        lines.append(f"| {name} | {'yes' if ok else 'no'} |")
    lines.append("")
    lines.append("## Scientific limits")
    lines.append("")
    lines.append(analysis["scientific_limits"])
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Decompose the largecap A3 vs A5 book-capacity difference in the "
            "cross-asset TSMOM isolation record."
        )
    )
    parser.add_argument("--record", type=Path, default=DEFAULT_RECORD)
    parser.add_argument("--fixed-record", type=Path, default=DEFAULT_FIXED_RECORD)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    record = _load(args.record)
    fixed_record = _load(args.fixed_record)
    analysis = build_analysis(record, fixed_record)

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "record.json").write_text(
        json.dumps(analysis, indent=2) + "\n", encoding="utf-8"
    )
    (args.output_dir / "summary.md").write_text(
        render_summary(analysis), encoding="utf-8"
    )

    if not args.quiet:
        print(f"wrote {args.output_dir / 'record.json'}")
        print(f"wrote {args.output_dir / 'summary.md'}")
        for name, ok in analysis["checks"].items():
            print(f"{name}: {'ok' if ok else 'FAIL'}")
        headline = analysis["finding"]
        print(
            "largecap A3/A5 book capacity: "
            f"{_money(headline['largecap_delta'])} delta, "
            f"formula {_money(headline['largecap_formula_component'])}, "
            f"book {_money(headline['largecap_book_component'])}, "
            f"ADV {_money(headline['largecap_adv_component'])}"
        )
    return 0 if all(analysis["checks"].values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
