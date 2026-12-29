"""Regression guard for the pre-registered 2026 OOS joint cost × market-impact sensitivity.

Pins the 5 x 4 grid shape/order, the cost and impact ladder values, the
(L1, I10) anchor-cell reproduction of the committed primary record, the
P1/P2/P3/P4/P5 flags, the capacity observations, and the primary-record
SHA-256. Also proves validate_record() catches tampering with a cell status,
the P2/P3 flags, and the P4 hash.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "quantitative-backtesting" / "scripts"))

import run_2026_oos_joint_cost_impact as ji  # noqa: E402

RECORD_PATH = ji.RECORD_PATH
PRIMARY_RECORD = ji.PRIMARY_RECORD
ENGINE_CRITERIA = [name for name, _ in ji.CRITERIA]


@pytest.fixture(scope="module")
def record():
    assert RECORD_PATH.is_file(), "missing 2026 joint cost-impact record"
    return json.loads(RECORD_PATH.read_text())


@pytest.fixture(scope="module")
def primary():
    assert PRIMARY_RECORD.is_file(), "missing primary 2026 record"
    return json.loads(PRIMARY_RECORD.read_text())


def _cell(record, cost_level, impact_level):
    for row in record["grid"]:
        if row["cost_level"] == cost_level and row["impact_level"] == impact_level:
            return row
    raise AssertionError(f"cell {cost_level}/{impact_level} not found in grid")


def test_grid_shape_and_order(record):
    assert len(record["grid"]) == len(ji.COST_LADDER) * len(ji.IMPACT_LADDER)
    expected_order = [(cl, il) for cl, *_ in ji.COST_LADDER for il, _ in ji.IMPACT_LADDER]
    actual_order = [(r["cost_level"], r["impact_level"]) for r in record["grid"]]
    assert actual_order == expected_order


def test_ladder_matches_preregistration(record):
    expected_cost = [
        ("L1", 1, 2.0, 1.0, 3.0),
        ("L5", 5, 10.0, 5.0, 15.0),
        ("L10", 10, 20.0, 10.0, 30.0),
        ("L25", 25, 50.0, 25.0, 75.0),
        ("L50", 50, 100.0, 50.0, 150.0),
    ]
    for row, (level, multiple, comm_bps, slip_bps, rt_bps) in zip(record["grid"][::4], expected_cost):
        # grid[::4] takes the first impact cell (I05) of each cost level.
        assert row["cost_level"] == level
        assert row["cost_multiple"] == multiple
        assert row["commission_bps"] == pytest.approx(comm_bps)
        assert row["slippage_bps"] == pytest.approx(slip_bps)
        assert row["round_trip_bps"] == pytest.approx(rt_bps)
        assert row["commission"] / row["slippage"] == pytest.approx(2.0)

    expected_impact = [
        ("I05", 0.05),
        ("I10", 0.1),
        ("I20", 0.2),
        ("I50", 0.5),
    ]
    # L1 row: all four impact levels in inner order.
    l1_rows = [r for r in record["grid"] if r["cost_level"] == "L1"]
    for row, (level, impact) in zip(l1_rows, expected_impact):
        assert row["impact_level"] == level
        assert row["impact_coefficient"] == pytest.approx(impact)
        assert row["round_trip_bps"] == pytest.approx(3.0)


def test_anchor_cell_reproduces_committed_primary(record, primary):
    p1 = record["p1_reproduction"]
    assert p1["supported"] is True
    assert p1["criterion_names_match"] is True
    assert all(p1["all_close"].values())
    anchor = _cell(record, "L1", "I10")
    pm = primary["primary_2026_oos"]["metrics"]
    pda = pm.get("deflated_alpha") or {}
    assert anchor["values"]["sharpe_ratio"] == pytest.approx(pm["sharpe_ratio"], rel=1e-12, abs=0)
    assert anchor["values"]["total_return"] == pytest.approx(pm["total_return"], rel=1e-12, abs=0)
    assert anchor["values"]["deflated_alpha_ratio"] == pytest.approx(
        pda["deflated_alpha_ratio"], rel=1e-12, abs=0
    )
    assert anchor["values"]["capacity"] == pytest.approx(pm["capacity"], rel=1e-12, abs=0)
    assert p1["primary_verdict"] == "NOT SUPPORTED"
    assert set(p1["primary_criterion_names"]) == set(ENGINE_CRITERIA)


def test_criteria_statuses_consistent_with_values(record):
    for row in record["grid"]:
        values = row["values"]
        passed = row["criteria"]
        assert passed["oos_sharpe_gt_zero"] == (values["sharpe_ratio"] > 0)
        assert passed["oos_total_return_positive"] == (values["total_return"] > 0)
        assert passed["deflated_alpha_ratio_gt_threshold"] == (
            values["deflated_alpha_ratio"] > 0.5
        )
        assert passed["capacity_gt_initial_capital"] == (values["capacity"] > 100_000)
        assert row["primary_rule_verdict"] == (
            "SUPPORTED" if all(passed.values()) else "NOT SUPPORTED"
        )


def test_p2_flag_matches_grid(record):
    p2 = record["p2_c3_remains_binding"]
    grid = record["grid"]
    expected = all(not r["criteria"]["deflated_alpha_ratio_gt_threshold"] for r in grid)
    assert p2["supported"] is expected
    assert p2["cells_checked"] == len(grid)
    # Internal consistency: reported C3 PASS cells exactly the grid cells where C3 passes.
    reported = {(c["cost_level"], c["impact_level"]) for c in p2["c3_pass_cells"]}
    actual = {(r["cost_level"], r["impact_level"]) for r in grid
              if r["criteria"]["deflated_alpha_ratio_gt_threshold"]}
    assert reported == actual


def test_p3_first_flip_matches_grid(record):
    p3 = record["p3_first_flip"]
    anchor = _cell(record, "L1", "I10")
    expected = None
    for r in record["grid"]:
        diffs = [
            name for name in ("oos_sharpe_gt_zero", "oos_total_return_positive")
            if r["criteria"][name] != anchor["criteria"][name]
        ]
        if diffs:
            expected = {"cost_level": r["cost_level"], "impact_level": r["impact_level"]}
            break
    assert p3["first_flip_cell"] == expected


def test_p4_primary_record_sha256(record):
    p4 = record["p4_non_alteration"]
    assert p4["supported"] is True
    assert p4["primary_record_sha256"] == hashlib.sha256(PRIMARY_RECORD.read_bytes()).hexdigest()


def test_capacity_cost_independence(record):
    cap = record["p4_capacity_cost_independence"]
    assert cap["supported"] is True
    for impact_level, info in cap["per_impact"].items():
        caps = info["capacities"]
        assert all(c is not None for c in caps)
        base = caps[0]
        for c in caps[1:]:
            assert c is not None and abs(float(c) - float(base)) <= 1e-9 * max(1.0, abs(float(base)))


def test_capacity_non_increasing_with_impact(record):
    cap = record["p4_capacity_impact_scaling"]
    assert cap["supported"] is True
    for cost_level, info in cap["per_cost"].items():
        caps = info["capacities"]
        assert all(c is not None for c in caps)
        for i in range(1, len(caps)):
            assert caps[i] <= caps[i - 1] + 1e-9, (
                f"capacity increased {cost_level} {info['levels'][i-1]} -> {info['levels'][i]}"
            )


def test_validate_record_accepts_committed_record(record):
    assert ji.validate_record(record) == []


def test_validate_record_catches_tampering(record):
    mutated = json.loads(json.dumps(record))
    mutated["grid"][0]["criteria"]["oos_sharpe_gt_zero"] = not mutated["grid"][0]["criteria"]["oos_sharpe_gt_zero"]
    assert ji.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p2_c3_remains_binding"]["supported"] = not mutated["p2_c3_remains_binding"]["supported"]
    assert ji.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p3_first_flip"]["first_flip_cell"] = {"cost_level": "L50", "impact_level": "I50"}
    assert ji.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p4_non_alteration"]["supported"] = False
    assert ji.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p4_capacity_cost_independence"]["supported"] = False
    assert ji.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p4_capacity_impact_scaling"]["supported"] = False
    assert ji.validate_record(mutated)


def test_p1_detects_primary_drift(record, primary):
    anchor = _cell(record, "L1", "I10")
    mutated = json.loads(json.dumps(primary))
    mutated["primary_2026_oos"]["metrics"]["sharpe_ratio"] += 1.0
    check = ji._reproduction_check(anchor, mutated)
    assert check["supported"] is False
    assert check["all_close"]["sharpe_ratio"] is False


def test_analysis_reproduces_committed_record(record):
    assert ji.analyze() == record
