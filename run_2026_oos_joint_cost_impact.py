#!/usr/bin/env python3
"""Pre-registered joint cost × market-impact sensitivity of the 2026 OOS SMA-crossover test.

Runs the frozen 2026 rule/date-split at a 5 x 4 grid of commission+slippage
levels (3 bp..150 bp round trip, commission:slippage 2:1) × market-impact
coefficients (0.05 / 0.1 / 0.2 / 0.5) = 20 cells, and records whether the
primary criterion statuses change across the grid. Cell (L1, I10) uses the
primary's advertised cost (3 bp round trip) and impact (0.1), so it must
reproduce the committed primary record exactly.

This is a separate pre-registered sensitivity, not a re-test or re-tune of the
primary 2026 record; the primary record is never written or modified here.

Frozen by PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md. A completed run exits
0 whether P2 (C3 remains FAIL at all cells) is SUPPORTED or FALSIFIED; it exits
1 if the setup is invalid or P1 ((L1, I10) reproduction) fails.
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
OUT_DIR = ROOT / "results" / "2026_oos_joint_cost_impact"
RECORD_PATH = OUT_DIR / "2026_oos_joint_cost_impact_record.json"
SUMMARY_PATH = OUT_DIR / "2026_oos_joint_cost_impact_summary.md"

STRATEGY = "sma_crossover"
FAST_PERIOD = 10
SLOW_PERIOD = 30
INITIAL_CAPITAL = 100_000.0
SYMBOL_LABEL = "SPY"  # same label the primary run uses for its AAPL data file
RUN_SPLIT = "test"

# Cost levels: (level, multiple, commission, slippage) — 2:1 commission:slippage.
COST_LADDER = (
    ("L1", 1, 0.0002, 0.0001),      # 3 bp round trip
    ("L5", 5, 0.0010, 0.0005),      # 15 bp
    ("L10", 10, 0.0020, 0.0010),    # 30 bp
    ("L25", 25, 0.0050, 0.0025),    # 75 bp
    ("L50", 50, 0.0100, 0.0050),    # 150 bp
)

# Impact coefficients — costs fixed at the advertised 3 bp round trip per cell.
IMPACT_LADDER = (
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
REPRO_LEVEL = "L1"
REPRO_IMPACT = "I10"

# Cell order: cost levels outer, impact levels inner.
CELL_ORDER = [(cl, il) for cl, *_ in COST_LADDER for il, _ in IMPACT_LADDER]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _run_cell(aapl: Path, benches, tmpdir: Path, commission: float, slippage: float,
              impact_coefficient: float,
              train_frac: float, val_frac: float, test_frac: float) -> dict:
    """Run one grid cell on the frozen panel/split and return metrics.json."""
    out = tmpdir / "results"
    cmd = [
        sys.executable,
        str(smh._scripts_dir() / "run_backtest.py"),
        "--data", str(aapl),
        "--strategy", STRATEGY,
        "--symbol", SYMBOL_LABEL,
        "--params", json.dumps({"fast_period": FAST_PERIOD, "slow_period": SLOW_PERIOD}),
        "--commission", str(commission),
        "--slippage", str(slippage),
        "--train-frac", str(train_frac),
        "--val-frac", str(val_frac),
        "--test-frac", str(test_frac),
        "--run-split", RUN_SPLIT,
        "--output", str(out),
        "--validate-point-in-time",
        "--impact-coefficient", str(impact_coefficient),
    ]
    if benches:
        # --benchmark is nargs="+"; repeating the flag would overwrite the
        # previous list and silently drop benchmarks (1 -> no deflated alpha).
        cmd.extend(["--benchmark"] + [str(bench) for bench in benches])
    result = subprocess.run(cmd, cwd=str(smh._scripts_dir()), capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(
            f"run_backtest failed at cell: "
            f"rc={result.returncode}\nSTDOUT:\n{result.stdout[-1200:]}\n"
            f"STDERR:\n{result.stderr[-1200:]}"
        )
    metrics_path = out / "metrics.json"
    if not metrics_path.is_file():
        raise RuntimeError(f"missing metrics.json at cell commission={commission} slippage={slippage} impact={impact_coefficient}")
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


def _reproduction_check(cell: dict, primary: dict) -> dict:
    pm = primary.get("primary_2026_oos", {}).get("metrics", {})
    pda = pm.get("deflated_alpha") or {}
    values = cell["values"]
    checks = {
        "sharpe_ratio": {
            "cell": values["sharpe_ratio"],
            "primary": pm.get("sharpe_ratio"),
        },
        "total_return": {
            "cell": values["total_return"],
            "primary": pm.get("total_return"),
        },
        "deflated_alpha_ratio": {
            "cell": values["deflated_alpha_ratio"],
            "primary": pda.get("deflated_alpha_ratio"),
        },
        "capacity": {
            "cell": values["capacity"],
            "primary": pm.get("capacity"),
        },
    }
    close = {}
    for name, pair in checks.items():
        a, b = pair["cell"], pair["primary"]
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


def _capacity_cost_independence(ladder: list[dict]) -> dict:
    """Descriptive check: for each fixed impact level, capacity identical across cost levels."""
    impact_levels = [il for il, _ in IMPACT_LADDER]
    per_impact = {}
    for il in impact_levels:
        rows = [r for r in ladder if r["impact_level"] == il]
        caps = [r["values"]["capacity"] for r in rows]
        identical = all(
            caps[i] is not None and caps[0] is not None
            and abs(float(caps[i]) - float(caps[0])) <= 1e-9 * max(1.0, abs(float(caps[0])))
            for i in range(len(caps))
        )
        per_impact[il] = {
            "levels": [r["cost_level"] for r in rows],
            "capacities": caps,
            "cost_independent": identical,
        }
    supported = all(v["cost_independent"] for v in per_impact.values())
    return {"supported": supported, "per_impact": per_impact}


def _capacity_impact_scaling(ladder: list[dict]) -> dict:
    """Descriptive check: capacity non-increasing as impact rises (for fixed cost)."""
    cost_levels = [cl for cl, *_ in COST_LADDER]
    per_cost = {}
    for cl in cost_levels:
        rows = [r for r in ladder if r["cost_level"] == cl]
        caps = [r["values"]["capacity"] for r in rows]
        levels = [r["impact_level"] for r in rows]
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
        per_cost[cl] = {
            "levels": levels,
            "capacities": caps,
            "non_increasing": non_increasing,
            "step_details": details,
        }
    supported = all(v["non_increasing"] for v in per_cost.values())
    return {"supported": supported, "per_cost": per_cost}


def analyze() -> dict:
    oos._verify_snapshot_hashes()
    oos._verify_committed_fixtures()

    primary_sha_before = _sha256(PRIMARY_RECORD)
    primary = _load_primary()

    with tempfile.TemporaryDirectory(prefix="oos2026_joint_") as tmp:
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

        grid = []
        for cost_level, cost_multiple, commission, slippage in COST_LADDER:
            for impact_level, impact_coefficient in IMPACT_LADDER:
                metrics = _run_cell(
                    aapl, benches, tmp_path / f"{cost_level}_{impact_level}",
                    commission, slippage, impact_coefficient,
                    train_frac, val_frac, test_frac,
                )
                crit = _criteria(metrics)
                da = metrics.get("deflated_alpha") or {}
                res = metrics.get("test_resolution") or {}
                grid.append({
                    "cost_level": cost_level,
                    "cost_multiple": cost_multiple,
                    "commission": commission,
                    "slippage": slippage,
                    "impact_level": impact_level,
                    "impact_coefficient": impact_coefficient,
                    "commission_bps": round(commission * 10_000, 10),
                    "slippage_bps": round(slippage * 10_000, 10),
                    "round_trip_bps": round((commission + slippage) * 10_000, 10),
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

    anchor = next(r for r in grid if r["cost_level"] == REPRO_LEVEL and r["impact_level"] == REPRO_IMPACT)
    p1 = _reproduction_check(anchor, primary)
    p1["supported"] = p1["supported"] and p1["all_close"] and p1["criterion_names_match"]

    anchor_criteria = anchor["criteria"]

    # P2: C3 FAIL at all 20 cells.
    c3_fails = [r for r in grid if not r["criteria"]["deflated_alpha_ratio_gt_threshold"]]
    p2 = {
        "supported": len(c3_fails) == len(grid),
        "cells_checked": len(grid),
        "c3_pass_cells": [{"cost_level": r["cost_level"], "impact_level": r["impact_level"],
                           "deflated_alpha_ratio": r["values"]["deflated_alpha_ratio"],
                           "min_detectable_alpha": r["metrics"]["min_detectable_alpha"]}
                          for r in grid if r["criteria"]["deflated_alpha_ratio_gt_threshold"]],
        "claim": "criterion 3 (deflated alpha ratio > 0.5) FAILs at all 20 cost × impact cells; "
                 "joint extremes do not resolve the deflated-alpha underpowering",
    }

    # P3: first C1/C2 flip vs anchor, in fixed grid order.
    first_flip = None
    flip_details = []
    for r in grid:
        diffs = [name for name in ("oos_sharpe_gt_zero", "oos_total_return_positive")
                 if r["criteria"][name] != anchor_criteria[name]]
        if diffs:
            first_flip = {"cost_level": r["cost_level"], "impact_level": r["impact_level"]}
            flip_details = diffs
            break
    p3 = {
        "first_flip_cell": first_flip,
        "flipped_criteria": flip_details,
        "description": (
            f"first C1/C2 status change at cost={first_flip['cost_level']} "
            f"impact={first_flip['impact_level']}: {flip_details}"
            if first_flip else "not reached within the grid"
        ),
    }

    primary_sha_after = _sha256(PRIMARY_RECORD)
    p4 = {
        "supported": primary_sha_before == primary_sha_after,
        "primary_record_sha256": primary_sha_after,
    }

    p4b_capacity_cost = _capacity_cost_independence(grid)
    p4c_capacity_impact = _capacity_impact_scaling(grid)

    record = {
        "schema_version": 1,
        "kind": "pre_registered_2026_oos_joint_cost_impact_record",
        "preregistration": "PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md",
        "status": "completed",
        "question": (
            "Is the primary 2026 NOT SUPPORTED verdict attributable to the joint "
            "cost × market-impact assumptions, or does the binding constraint "
            "remain criterion 3 (multiple-benchmark deflated-alpha underpowering) "
            "across the full 5 x 4 grid?"
        ),
        "method": {
            "strategy": STRATEGY,
            "fast_period": FAST_PERIOD,
            "slow_period": SLOW_PERIOD,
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
            "cost_ladder": [
                {"level": level, "multiple": multiple,
                 "commission_bps": round(commission * 10_000, 10),
                 "slippage_bps": round(slippage * 10_000, 10),
                 "round_trip_bps": round((commission + slippage) * 10_000, 10)}
                for level, multiple, commission, slippage in COST_LADDER
            ],
            "impact_ladder": [
                {"level": level, "impact_coefficient": impact_coefficient}
                for level, impact_coefficient in IMPACT_LADDER
            ],
            "grid_cells": len(grid),
            "cell_order": "cost levels outer (L1,L5,L10,L25,L50), impact levels inner (I05,I10,I20,I50)",
            "impact_model": "linear",
            "impact_aggregation": "panel",
            "criteria": {
                "oos_sharpe_gt_zero": "sharpe_ratio > 0 (C1)",
                "oos_total_return_positive": "total_return > 0 (C2)",
                "deflated_alpha_ratio_gt_threshold": "deflated_alpha_ratio > 0.5 (C3)",
                "capacity_gt_initial_capital": "capacity > 100000 (C4)",
            },
        },
        "grid": grid,
        "anchor_cell": {"cost_level": anchor["cost_level"], "impact_level": anchor["impact_level"]},
        "p1_reproduction": p1,
        "p2_c3_remains_binding": p2,
        "p3_first_flip": p3,
        "p4_non_alteration": p4,
        "p4_capacity_cost_independence": p4b_capacity_cost,
        "p4_capacity_impact_scaling": p4c_capacity_impact,
        "interpretation": (
            "Primary 2026 verdict remains NOT SUPPORTED. P2_SUPPORTED means C3 FAILs at "
            "every cost × impact cell, i.e. neither cost nor impact, nor their joint "
            "extreme, resolves the deflated-alpha underpowering; P2_FALSIFIED means at "
            "least one cell flips C3 to PASS and is reported as a falsification of that "
            "claim with the cell's DAR and min-detectable alpha. C1/C2 flips are "
            "descriptive breakeven findings and do not alter any committed verdict. "
            "Capacity is invariant to cost by construction and impact-adjusted by "
            "construction; both observations are reported descriptively."
        ),
        "limitations": [
            "single pair (AAPL vs MSFT), single 2026 window, price returns only (dividends excluded)",
            "fixed engine linear impact model with panel aggregation; no fill latency",
            "capacity is invariant to commission/slippage by construction and impact-adjusted by construction",
            "20 cells share one rebuilt panel and one split; not independent out-of-sample draws",
            "not evidence of profitability, post-selection significance, or production readiness",
        ],
    }
    return record


def validate_record(record: dict) -> list:
    """Return a list of consistency problems; empty means the record is coherent."""
    problems = []
    grid = record.get("grid", [])
    expected_order = [(cl, il) for cl, *_ in COST_LADDER for il, _ in IMPACT_LADDER]
    actual_order = [(r.get("cost_level"), r.get("impact_level")) for r in grid]
    if actual_order != expected_order:
        problems.append("grid cell order does not match the pre-registered fixed order")
    if len(grid) != len(COST_LADDER) * len(IMPACT_LADDER):
        problems.append(f"grid has {len(grid)} cells, expected {len(COST_LADDER) * len(IMPACT_LADDER)}")
    for row in grid:
        for name, _ in CRITERIA:
            if name not in row.get("criteria", {}):
                problems.append(f"{row.get('cost_level')}/{row.get('impact_level')} missing criterion {name}")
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
                problems.append(f"{row.get('cost_level')}/{row.get('impact_level')} {name} status inconsistent with values")
        if row.get("primary_rule_verdict") != ("SUPPORTED" if all(expected.values()) else "NOT SUPPORTED"):
            problems.append(f"{row.get('cost_level')}/{row.get('impact_level')} primary_rule_verdict inconsistent")
    anchor = next((r for r in grid if r.get("cost_level") == REPRO_LEVEL and r.get("impact_level") == REPRO_IMPACT), None)
    if anchor is None:
        problems.append("anchor cell (L1/I10) missing")
        return problems
    p1 = record.get("p1_reproduction", {})
    if p1.get("supported") is not True:
        problems.append("P1 reproduction not supported")
    if p1.get("criterion_names_match") is not True:
        problems.append("P1 criterion-name match missing")
    p2 = record.get("p2_c3_remains_binding", {})
    recomputed_c3_fail = all(
        not r["criteria"]["deflated_alpha_ratio_gt_threshold"] for r in grid
    )
    if p2.get("supported") is not recomputed_c3_fail:
        problems.append("P2 supported flag inconsistent with grid C3 statuses")
    p3 = record.get("p3_first_flip", {})
    expected_flip = None
    for r in grid:
        diffs = [n for n in ("oos_sharpe_gt_zero", "oos_total_return_positive")
                if r["criteria"][n] != anchor["criteria"][n]]
        if diffs:
            expected_flip = {"cost_level": r["cost_level"], "impact_level": r["impact_level"]}
            break
    if p3.get("first_flip_cell") != expected_flip:
        problems.append("P3 first-flip cell inconsistent with grid")
    p4 = record.get("p4_non_alteration", {})
    if p4.get("supported") is not True:
        problems.append("P4 primary-record non-alteration not supported")
    p4b = record.get("p4_capacity_cost_independence", {})
    if p4b.get("supported") is not True:
        problems.append("capacity cost-independence observation missing or not supported")
    p4c = record.get("p4_capacity_impact_scaling", {})
    if p4c.get("supported") is not True:
        problems.append("capacity impact-scaling observation missing or not supported")
    if len(record.get("limitations", [])) < 4:
        problems.append("limitations missing")
    return problems


def _write_summary(record: dict) -> None:
    rows = []
    rows.append("# 2026 OOS Joint Cost × Market-Impact Sensitivity Result — Pre-registered")
    rows.append("")
    rows.append("Pre-registration: `PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md`")
    rows.append("Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)")
    rows.append(f"Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 ({record['method']['panel_rows']} rows), "
                f"2 benchmarks, date-defined split.")
    rows.append("")
    rows.append(f"## Grid ({len(record['grid'])} cells: 5 cost levels x 4 impact levels)")
    rows.append("")
    rows.append("Cost ladder (round-trip bps, commission:slippage 2:1):")
    rows.append("")
    for cl in record["method"]["cost_ladder"]:
        rows.append(f"- {cl['level']} ({cl['multiple']}x): commission {cl['commission_bps']:.0f} bps, "
                    f"slippage {cl['slippage_bps']:.2f} bps, round trip {cl['round_trip_bps']:.0f} bps")
    rows.append("")
    rows.append("Impact ladder (cost fixed at 3 bp round trip per cell):")
    rows.append("")
    for il in record["method"]["impact_ladder"]:
        rows.append(f"- {il['level']}: impact coefficient {il['impact_coefficient']}")
    rows.append("")
    rows.append("## Cell table (cost levels outer, impact levels inner)")
    rows.append("")
    rows.append("| Cost | Impact | Comm bps | Slip bps | Round-trip bps | Sharpe | Total return | Deflated alpha ratio | Capacity | C1 | C2 | C3 | C4 | Primary rule |")
    rows.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for row in record["grid"]:
        v = row["values"]
        c = row["criteria"]
        rows.append(
            f"| {row['cost_level']} | {row['impact_level']} | {row['commission_bps']:.0f} | "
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
    rows.append("## Capacity observations (descriptive, non-gating)")
    rows.append("")
    cap_cost = record["p4_capacity_cost_independence"]
    rows.append(f"- Capacity cost-independence (identical across cost levels at each fixed impact): "
                f"{'SUPPORTED' if cap_cost['supported'] else 'CONTRADICTED'}.")
    cap_impact = record["p4_capacity_impact_scaling"]
    rows.append(f"- Capacity non-increasing as impact rises (for each fixed cost): "
                f"{'SUPPORTED' if cap_impact['supported'] else 'CONTRADICTED'}.")
    rows.append("")
    rows.append("## Pre-registered checks")
    rows.append("")
    p1 = record["p1_reproduction"]
    rows.append(f"- **P1 Reproduction ((L1,I10) == committed primary):** "
                f"{'SUPPORTED' if p1['supported'] else 'FAILED'} "
                f"(verdict `{p1.get('primary_verdict')}`; all four pinned metrics close: "
                f"{p1.get('all_close')}; criterion names match: {p1.get('criterion_names_match')}).")
    p2 = record["p2_c3_remains_binding"]
    rows.append(f"- **P2 C3 remains binding (FAIL at all {p2['cells_checked']} cells):** "
                f"{'SUPPORTED' if p2['supported'] else 'FALSIFIED'} "
                f"(C3 PASS cells: {p2['c3_pass_cells'] or 'none'}).")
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
    print("2026 OOS joint cost × impact sensitivity complete")
    for row in record["grid"]:
        v = row["values"]
        print(f"  {row['cost_level']}/{row['impact_level']:>3} "
              f"rt={row['round_trip_bps']:>4.0f}bp imp={row['impact_coefficient']}: "
              f"Sharpe {v['sharpe_ratio']:.4f}  Return {v['total_return']:.4%}  "
              f"DAR {v['deflated_alpha_ratio']:.4f}  Cap {v['capacity']:,.0f}  "
              f"{row['primary_rule_verdict']}")
    print(f"  P1 reproduction (L1/I10 == primary): {'SUPPORTED' if record['p1_reproduction']['supported'] else 'FAILED'}")
    print(f"  P2 C3 FAIL at all cells: {'SUPPORTED' if record['p2_c3_remains_binding']['supported'] else 'FALSIFIED'}")
    print(f"  P3 first C1/C2 flip: {record['p3_first_flip']['description']}")
    print(f"  P4 primary unmodified: {record['p4_non_alteration']['supported']}")
    print(f"  Capacity cost-independent: {record['p4_capacity_cost_independence']['supported']}")
    print(f"  Capacity non-increasing w/ impact: {record['p4_capacity_impact_scaling']['supported']}")
    print(f"Record: {RECORD_PATH}")
    print(f"Summary: {SUMMARY_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
