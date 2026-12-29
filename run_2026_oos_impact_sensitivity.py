#!/usr/bin/env python3
"""Pre-registered market-impact (impact-coefficient) sensitivity of the 2026 OOS SMA-crossover test.

Runs the frozen 2026 rule/date-split/cost setup at ascending market-impact
coefficients (0.05 / 0.1 / 0.2 / 0.5) with costs fixed at the advertised 3 bp
round trip (2 bps commission + 1 bps slippage) and records whether the primary
criterion statuses change. The impact level 0.1 equals the primary's advertised
impact, so the I10 row must reproduce the committed primary record exactly.

This is a separate pre-registered sensitivity, not a re-test or re-tune of the
primary 2026 record; the primary record is never written or modified here.

Frozen by PREREGISTRATION_2026_OOS_IMPACT_SENSITIVITY.md. A completed run exits
0 whether P2 (impact-robustness across 0.05..0.5) is SUPPORTED or FALSIFIED; it
exits 1 if the setup is invalid or P1 (I10 reproduction) fails.
"""
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2026_oos as oos  # noqa: E402
import simple_momentum_hypothesis as smh  # noqa: E402

PRIMARY_RECORD = ROOT / "results" / "2026_oos" / "2026_oos_record.json"
OUT_DIR = ROOT / "results" / "2026_oos_impact_sensitivity"
RECORD_PATH = OUT_DIR / "2026_oos_impact_sensitivity_record.json"
SUMMARY_PATH = OUT_DIR / "2026_oos_impact_sensitivity_summary.md"

STRATEGY = "sma_crossover"
FAST_PERIOD = 10
SLOW_PERIOD = 30
COMMISSION = 0.0002  # 2 bps
SLIPPAGE = 0.0001  # 1 bps
INITIAL_CAPITAL = 100_000.0
SYMBOL_LABEL = "SPY"  # same label the primary run uses for its AAPL data file
RUN_SPLIT = "test"

# (level, impact coefficient) — costs fixed at 3 bp round trip throughout.
LADDER = (
    ("I05", 0.05),
    ("I10", 0.1),
    ("I20", 0.2),
    ("I50", 0.5),
)

# Fixed primary criteria, in primary order (engine criterion names).
CRITERIA = (
    ("oos_sharpe_gt_zero", "sharpe_ratio"),
    ("oos_total_return_positive", "total_return"),
    ("deflated_alpha_ratio_gt_threshold", "deflated_alpha_ratio"),
    ("capacity_gt_initial_capital", "capacity"),
)
C3_THRESHOLD = 0.5
CAPACITY_THRESHOLD = INITIAL_CAPITAL
REPRO_RTOL = 1e-9


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_level(aapl: Path, benches, tmpdir: Path, impact_coefficient: float,
               train_frac: float, val_frac: float, test_frac: float) -> dict:
    """Run one impact level on the frozen panel/split and return metrics.json."""
    out = tmpdir / "results"
    cmd = [
        sys.executable,
        str(smh._scripts_dir() / "run_backtest.py"),
        "--data", str(aapl),
        "--strategy", STRATEGY,
        "--symbol", SYMBOL_LABEL,
        "--params", json.dumps({"fast_period": FAST_PERIOD, "slow_period": SLOW_PERIOD}),
        "--commission", str(COMMISSION),
        "--slippage", str(SLIPPAGE),
        "--train-frac", str(train_frac),
        "--val-frac", str(val_frac),
        "--test-frac", str(test_frac),
        "--run-split", RUN_SPLIT,
        "--output", str(out),
        "--validate-point-in-time",
        "--impact-coefficient", str(impact_coefficient),
    ]
    if benches:
        cmd.extend(["--benchmark"] + [str(bench) for bench in benches])
    result = subprocess.run(cmd, cwd=str(smh._scripts_dir()), capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"run_backtest failed at impact {impact_coefficient}: "
            f"rc={result.returncode}\nSTDOUT:\n{result.stdout[-1200:]}\n"
            f"STDERR:\n{result.stderr[-1200:]}"
        )
    metrics_path = out / "metrics.json"
    if not metrics_path.is_file():
        raise RuntimeError(f"missing metrics.json at impact {impact_coefficient}")
    return json.loads(metrics_path.read_text())


def _criteria(metrics: dict) -> dict:
    da = metrics.get("deflated_alpha") or {}
    values = {
        "sharpe_ratio": metrics.get("sharpe_ratio"),
        "total_return": metrics.get("total_return"),
        "deflated_alpha_ratio": da.get("deflated_alpha_ratio"),
        "capacity": metrics.get("capacity"),
    }
    passed = {
        "oos_sharpe_gt_zero": values["sharpe_ratio"] is not None and float(values["sharpe_ratio"]) > 0.0,
        "oos_total_return_positive": values["total_return"] is not None and float(values["total_return"]) > 0.0,
        "deflated_alpha_ratio_gt_threshold": (
            values["deflated_alpha_ratio"] is not None
            and float(values["deflated_alpha_ratio"]) > C3_THRESHOLD
        ),
        "capacity_gt_initial_capital": (
            values["capacity"] is not None and float(values["capacity"]) > CAPACITY_THRESHOLD
        ),
    }
    return {"values": values, "passed": passed}


def _all_pass(criteria: dict) -> bool:
    return all(criteria["passed"].values())


def _load_primary() -> dict:
    if not PRIMARY_RECORD.is_file():
        raise FileNotFoundError(f"missing primary 2026 record: {PRIMARY_RECORD}")
    return json.loads(PRIMARY_RECORD.read_text())


def _reproduction_check(i10: dict, primary: dict) -> dict:
    pm = primary.get("primary_2026_oos", {}).get("metrics", {})
    pda = pm.get("deflated_alpha") or {}
    i10_values = i10["values"]
    checks = {
        "sharpe_ratio": {
            "i10": i10_values["sharpe_ratio"],
            "primary": pm.get("sharpe_ratio"),
        },
        "total_return": {
            "i10": i10_values["total_return"],
            "primary": pm.get("total_return"),
        },
        "deflated_alpha_ratio": {
            "i10": i10_values["deflated_alpha_ratio"],
            "primary": pda.get("deflated_alpha_ratio"),
        },
        "capacity": {
            "i10": i10_values["capacity"],
            "primary": pm.get("capacity"),
        },
    }
    close = {}
    for name, pair in checks.items():
        a, b = pair["i10"], pair["primary"]
        if a is None or b is None:
            close[name] = False
            continue
        close[name] = abs(float(a) - float(b)) <= REPRO_RTOL * max(1.0, abs(float(b)))
    pinned_names = {c["name"] for c in primary.get("primary_2026_oos", {}).get("criteria", [])}
    return {
        "supported": all(close.values()) and primary.get("primary_2026_oos", {}).get("verdict") == "NOT SUPPORTED",
        "checks": checks,
        "all_close": close,
        "primary_verdict": primary.get("primary_2026_oos", {}).get("verdict"),
        "primary_criterion_names": sorted(pinned_names),
        "sensitivity_criterion_names": [c[0] for c in CRITERIA],
        "criterion_names_match": pinned_names == {c[0] for c in CRITERIA},
    }


def _capacity_scaling(ladder: list[dict]) -> dict:
    """Descriptive check: capacity non-increasing as impact rises."""
    levels = [row["level"] for row in ladder]
    caps = [row["values"]["capacity"] for row in ladder]
    non_increasing = True
    details = []
    for i in range(1, len(caps)):
        prev, curr = caps[i - 1], caps[i]
        if prev is None or curr is None:
            non_increasing = False
            details.append({"from": levels[i - 1], "to": levels[i], "reason": "missing capacity"})
            continue
        ok = float(curr) <= float(prev) + 1e-9
        non_increasing = non_increasing and ok
        details.append({
            "from": levels[i - 1],
            "to": levels[i],
            "from_capacity": prev,
            "to_capacity": curr,
            "non_increasing": ok,
        })
    return {"supported": non_increasing, "levels": levels, "capacities": caps, "step_details": details}


def analyze() -> dict:
    oos._verify_snapshot_hashes()
    oos._verify_committed_fixtures()

    primary_sha_before = _sha256(PRIMARY_RECORD)
    primary = _load_primary()

    with tempfile.TemporaryDirectory(prefix="oos2026_impact_") as tmp:
        tmp_path = Path(tmp)
        panels = oos._build_panels(tmp_path)
        n = len(panels["AAPL"])
        n_train = int((panels["AAPL"]["date"] <= oos.TRAIN_END).sum())
        n_val = int(((panels["AAPL"]["date"] >= oos.VAL_START)
                    & (panels["AAPL"]["date"] <= oos.VAL_END)).sum())
        n_test = int((panels["AAPL"]["date"] >= oos.TEST_START).sum())
        if n != n_train + n_val + n_test:
            raise RuntimeError("panel year counts do not sum to total")
        train_frac, val_frac, test_frac = oos._fractions_for_boundaries(
            n, n_train, n_train + n_val
        )
        aapl = tmp_path / "AAPL_2020_2026.csv"
        msft = tmp_path / "MSFT_2020_2026.csv"
        benches = smh._resolve_benchmarks(aapl, msft)

        ladder = []
        for level, impact_coefficient in LADDER:
            metrics = _run_level(
                aapl, benches, tmp_path / level, impact_coefficient,
                train_frac, val_frac, test_frac,
            )
            crit = _criteria(metrics)
            da = metrics.get("deflated_alpha") or {}
            res = metrics.get("test_resolution") or {}
            ladder.append({
                "level": level,
                "impact_coefficient": impact_coefficient,
                "commission": COMMISSION,
                "slippage": SLIPPAGE,
                "commission_bps": round(COMMISSION * 10_000, 10),
                "slippage_bps": round(SLIPPAGE * 10_000, 10),
                "round_trip_bps": round((COMMISSION + SLIPPAGE) * 10_000, 10),
                "metrics": {
                    "sharpe_ratio": metrics.get("sharpe_ratio"),
                    "total_return": metrics.get("total_return"),
                    "capacity": metrics.get("capacity"),
                    "deflated_alpha_ratio": da.get("deflated_alpha_ratio"),
                    "deflated_alpha_p_value": da.get("p_value"),
                    "n_benchmarks": da.get("n_benchmarks"),
                    "n_test_observations": res.get("n_test_observations"),
                    "min_detectable_alpha": res.get("min_detectable_alpha"),
                    "alpha_beyond_plausible_bound": res.get("alpha_beyond_plausible_bound"),
                },
                "criteria": crit["passed"],
                "values": crit["values"],
                "primary_rule_verdict": "SUPPORTED" if _all_pass(crit) else "NOT SUPPORTED",
            })

    i10 = next(row for row in ladder if row["level"] == "I10")
    p1 = _reproduction_check(i10, primary)
    p1["supported"] = p1["supported"] and p1["all_close"] and p1["criterion_names_match"]

    levels_checked = ["I05", "I20", "I50"]
    changes = []
    for level in levels_checked:
        row = next(r for r in ladder if r["level"] == level)
        diffs = [name for name in (c[0] for c in CRITERIA) if row["criteria"][name] != i10["criteria"][name]]
        if diffs:
            changes.append({"level": level, "changed_criteria": diffs})
    p2 = {
        "supported": not changes,
        "levels_checked": levels_checked,
        "status_changes": changes,
        "claim": "impact assumptions across 0.05..0.5 are not the binding constraint on the primary verdict",
    }

    first_flip = None
    flip_details = []
    for row in ladder[1:]:
        diffs = [name for name in ("oos_sharpe_gt_zero", "oos_total_return_positive")
                 if row["criteria"][name] != i10["criteria"][name]]
        if diffs:
            first_flip = row["level"]
            flip_details = diffs
            break
    p3 = {
        "first_flip_level": first_flip,
        "flipped_criteria": flip_details,
        "description": (
            f"first C1/C2 status change at {first_flip}: {flip_details}"
            if first_flip else "not reached within 0.5"
        ),
    }

    primary_sha_after = _sha256(PRIMARY_RECORD)
    p4 = {
        "supported": primary_sha_before == primary_sha_after,
        "primary_record_sha256": primary_sha_after,
    }

    capacity = _capacity_scaling(ladder)

    record = {
        "schema_version": 1,
        "kind": "pre_registered_2026_oos_impact_sensitivity_record",
        "preregistration": "PREREGISTRATION_2026_OOS_IMPACT_SENSITIVITY.md",
        "status": "completed",
        "question": (
            "Is the primary 2026 NOT SUPPORTED verdict attributable to the advertised "
            "market-impact assumption (coefficient 0.1), or does the binding constraint "
            "remain the multiple-benchmark deflated-alpha underpowering (criterion 3) "
            "that already fails at the advertised cost and impact?"
        ),
        "method": {
            "strategy": STRATEGY,
            "fast_period": FAST_PERIOD,
            "slow_period": SLOW_PERIOD,
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "round_trip_bps": round((COMMISSION + SLIPPAGE) * 10_000, 10),
            "initial_capital": INITIAL_CAPITAL,
            "symbol_label": SYMBOL_LABEL,
            "run_split": RUN_SPLIT,
            "benchmarks": ["AAPL (strategy universe)", "MSFT (second benchmark)"],
            "n_benchmarks": len(benches),
            "panel_rows": n,
            "panel_range": [str(oos.TRAIN_START.date()), str(oos.TEST_END.date())],
            "split": {
                "train": [str(oos.TRAIN_START.date()), str(oos.TRAIN_END.date()), n_train],
                "validation": [str(oos.VAL_START.date()), str(oos.VAL_END.date()), n_val],
                "test": [str(oos.TEST_START.date()), str(oos.TEST_END.date()), n_test],
                "fractions": {
                    "train": train_frac,
                    "validation": val_frac,
                    "test": test_frac,
                },
            },
            "impact_ladder": [
                {"level": level, "impact_coefficient": impact_coefficient}
                for level, impact_coefficient in LADDER
            ],
            "impact_model": "linear",
            "impact_aggregation": "panel",
            "criteria": {
                "oos_sharpe_gt_zero": "sharpe_ratio > 0 (C1)",
                "oos_total_return_positive": "total_return > 0 (C2)",
                "deflated_alpha_ratio_gt_threshold": "deflated_alpha_ratio > 0.5 (C3)",
                "capacity_gt_initial_capital": "capacity > 100000 (C4)",
            },
        },
        "ladder": ladder,
        "p1_reproduction": p1,
        "p2_impact_robustness": p2,
        "p3_first_flip": p3,
        "p4_non_alteration": p4,
        "capacity_scaling": capacity,
        "interpretation": (
            "Primary 2026 verdict remains NOT SUPPORTED. P2_SUPPORTED means every "
            "criterion status is unchanged from I10 across I05/I20/I50, i.e. impact "
            "assumptions across 0.05..0.5 are not the binding constraint; P2_FALSIFIED "
            "means at least one criterion status changed, reported as a falsification "
            "of that claim. C3's failure is the underpowering/min-detectable-alpha "
            "result already documented for the primary; C1/C2 flips at higher impact "
            "are descriptive breakeven findings and do not alter any committed verdict."
        ),
        "limitations": [
            "single pair (AAPL vs MSFT), single 2026 window, price returns only (dividends excluded)",
            "fixed advertised cost 3 bp round trip (2 bps commission + 1 bps slippage); ladder varies only impact coefficient",
            "linear impact model with panel aggregation (engine defaults); no fill latency",
            "capacity is impact-adjusted by construction and reported descriptively",
            "not evidence of profitability, post-selection significance, or production readiness",
        ],
    }
    return record


def validate_record(record: dict) -> list:
    """Return a list of consistency problems; empty means the record is coherent."""
    problems = []
    ladder = record.get("ladder", [])
    if [row.get("level") for row in ladder] != [level for level, _ in LADDER]:
        problems.append("ladder levels/order do not match the pre-registered ladder")
    for row in ladder:
        for name, _ in CRITERIA:
            if name not in row.get("criteria", {}):
                problems.append(f"{row.get('level')} missing criterion {name}")
        values = row.get("values", {})
        expected = {
            "oos_sharpe_gt_zero": values.get("sharpe_ratio") is not None and float(values["sharpe_ratio"]) > 0,
            "oos_total_return_positive": values.get("total_return") is not None and float(values["total_return"]) > 0,
            "deflated_alpha_ratio_gt_threshold": (
                values.get("deflated_alpha_ratio") is not None
                and float(values["deflated_alpha_ratio"]) > C3_THRESHOLD
            ),
            "capacity_gt_initial_capital": (
                values.get("capacity") is not None and float(values["capacity"]) > CAPACITY_THRESHOLD
            ),
        }
        for name, ok in expected.items():
            if row.get("criteria", {}).get(name) != ok:
                problems.append(f"{row.get('level')} {name} status inconsistent with values")
        if row.get("primary_rule_verdict") != ("SUPPORTED" if all(expected.values()) else "NOT SUPPORTED"):
            problems.append(f"{row.get('level')} primary_rule_verdict inconsistent")
    i10 = next((r for r in ladder if r.get("level") == "I10"), None)
    if i10 is None:
        problems.append("I10 row missing")
        return problems
    p1 = record.get("p1_reproduction", {})
    if p1.get("supported") is not True:
        problems.append("P1 reproduction not supported")
    if p1.get("criterion_names_match") is not True:
        problems.append("P1 criterion-name match missing")
    p2 = record.get("p2_impact_robustness", {})
    recomputed = all(
        next(r for r in ladder if r.get("level") == level)["criteria"] == i10["criteria"]
        for level in ("I05", "I20", "I50")
    )
    if p2.get("supported") is not recomputed:
        problems.append("P2 supported flag inconsistent with ladder statuses")
    p3 = record.get("p3_first_flip", {})
    expected_flip = None
    for row in ladder[1:]:
        diffs = [n for n in ("oos_sharpe_gt_zero", "oos_total_return_positive")
                if row["criteria"][n] != i10["criteria"][n]]
        if diffs:
            expected_flip = row["level"]
            break
    if p3.get("first_flip_level") != expected_flip:
        problems.append("P3 first-flip level inconsistent with ladder")
    p4 = record.get("p4_non_alteration", {})
    if p4.get("supported") is not True:
        problems.append("P4 primary-record non-alteration not supported")
    cap = record.get("capacity_scaling", {})
    if cap.get("supported") is not True:
        problems.append("capacity scaling observation missing or not supported")
    if len(record.get("limitations", [])) < 4:
        problems.append("limitations missing")
    return problems


def _write_summary(record: dict) -> None:
    rows = []
    rows.append("# 2026 OOS Impact-Coefficient Sensitivity Result — Pre-registered")
    rows.append("")
    rows.append("Pre-registration: `PREREGISTRATION_2026_OOS_IMPACT_SENSITIVITY.md`  ")
    rows.append("Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)  ")
    rows.append(f"Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 ({record['method']['panel_rows']} rows), "
                f"2 benchmarks, fixed cost 3 bp round trip (2 bps commission + 1 bps slippage), "
                f"linear impact model, panel aggregation, date-defined split.")
    rows.append("")
    rows.append("## Ladder (market-impact coefficient, cost fixed at 3 bp round trip)")
    rows.append("")
    rows.append("| Level | Impact coeff. | Comm bps | Slip bps | Round-trip bps | Sharpe | Total return | Deflated alpha ratio | Capacity | C1 | C2 | C3 | C4 | Primary rule |")
    rows.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in record["ladder"]:
        v = row["values"]
        c = row["criteria"]
        rows.append(
            f"| {row['level']} | {row['impact_coefficient']} | {row['commission_bps']:.0f} | "
            f"{row['slippage_bps']:.2f} | {row['round_trip_bps']:.0f} | "
            f"{v['sharpe_ratio']:.4f} | {v['total_return']:.4%} | "
            f"{v['deflated_alpha_ratio']:.4f} | {v['capacity']:,.0f} | "
            f"{'PASS' if c['oos_sharpe_gt_zero'] else 'FAIL'} | "
            f"{'PASS' if c['oos_total_return_positive'] else 'FAIL'} | "
            f"{'PASS' if c['deflated_alpha_ratio_gt_threshold'] else 'FAIL'} | "
            f"{'PASS' if c['capacity_gt_initial_capital'] else 'FAIL'} | "
            f"{row['primary_rule_verdict']} |"
        )
    rows.append("")
    rows.append("## Capacity scaling with impact (descriptive, non-gating)")
    rows.append("")
    cap = record["capacity_scaling"]
    rows.append(f"- Non-increasing capacity as impact rises: {'SUPPORTED' if cap['supported'] else 'CONTRADICTED'}.")
    rows.append(f"  Levels: {cap['levels']}; capacities: {[format(c, ',.0f') if c is not None else None for c in cap['capacities']]}.")
    for step in cap["step_details"]:
        rows.append(f"  {step['from']} -> {step['to']}: {step['from_capacity']:,.0f} -> {step['to_capacity']:,.0f} "
                    f"({'non-increasing' if step['non_increasing'] else 'increasing'}).")
    rows.append("")
    rows.append("## Pre-registered checks")
    rows.append("")
    p1 = record["p1_reproduction"]
    rows.append(f"- **P1 Reproduction (I10 == committed primary):** "
                f"{'SUPPORTED' if p1['supported'] else 'FAILED'} "
                f"(verdict `{p1.get('primary_verdict')}`; all four pinned metrics close: "
                f"{p1.get('all_close')}; criterion names match: {p1.get('criterion_names_match')}).")
    p2 = record["p2_impact_robustness"]
    rows.append(f"- **P2 Impact-robustness across 0.05..0.5:** "
                f"{'SUPPORTED' if p2['supported'] else 'FALSIFIED'} "
                f"(levels checked: {', '.join(p2['levels_checked'])}; "
                f"status changes: {p2['status_changes'] or 'none'}).")
    p3 = record["p3_first_flip"]
    rows.append(f"- **P3 First C1/C2 flip:** {p3['description']}.")
    p4 = record["p4_non_alteration"]
    rows.append(f"- **P4 Primary record unmodified:** {'SUPPORTED' if p4['supported'] else 'FAILED'} "
                f"(SHA-256 `{p4.get('primary_record_sha256')}`).")
    rows.append("")
    rows.append("## Interpretation")
    rows.append("")
    rows.append(record["interpretation"])
    rows.append("")
    rows.append("## Limitations")
    rows.append("")
    rows.extend(f"- {x}" for x in record["limitations"])
    SUMMARY_PATH.write_text("\n".join(rows) + "\n")


def main() -> int:
    record = analyze()
    problems = validate_record(record)
    if problems:
        print("RECORD CONSISTENCY PROBLEMS:")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RECORD_PATH.write_text(json.dumps(record, indent=2, default=str) + "\n")
    _write_summary(record)
    print("2026 OOS impact-sensitivity complete")
    for row in record["ladder"]:
        v = row["values"]
        print(f"  {row['level']:>3} impact={row['impact_coefficient']}: "
              f"Sharpe {v['sharpe_ratio']:.4f}  Return {v['total_return']:.4%}  "
              f"DAR {v['deflated_alpha_ratio']:.4f}  Cap {v['capacity']:,.0f}  "
              f"{row['primary_rule_verdict']}")
    print(f"  P1 reproduction (I10 == primary): {'SUPPORTED' if record['p1_reproduction']['supported'] else 'FAILED'}")
    print(f"  P2 robust across 0.05..0.5: {'SUPPORTED' if record['p2_impact_robustness']['supported'] else 'FALSIFIED'}")
    print(f"  P3 first C1/C2 flip: {record['p3_first_flip']['description']}")
    print(f"  P4 primary unmodified: {record['p4_non_alteration']['supported']}")
    print(f"  Capacity non-increasing with impact: {record['capacity_scaling']['supported']}")
    print(f"Record: {RECORD_PATH}")
    print(f"Summary: {SUMMARY_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
