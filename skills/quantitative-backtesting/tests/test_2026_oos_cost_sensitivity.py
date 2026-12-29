"""Regression guard for the pre-registered 2026 OOS cost-sensitivity analysis.

Pins the ladder, the L1 reproduction of the committed primary record, the
P2/P3 flags, and the primary-record SHA-256. Also proves validate_record()
catches tampering with a ladder status, the P2/P3 flags, and the P4 hash.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "quantitative-backtesting" / "scripts"))

import run_2026_oos_cost_sensitivity as cs  # noqa: E402

RECORD_PATH = cs.RECORD_PATH
PRIMARY_RECORD = cs.PRIMARY_RECORD
ENGINE_CRITERIA = [name for name, _ in cs.CRITERIA]


@pytest.fixture(scope="module")
def record():
    assert RECORD_PATH.is_file(), "missing 2026 cost-sensitivity record"
    return json.loads(RECORD_PATH.read_text())


@pytest.fixture(scope="module")
def primary():
    assert PRIMARY_RECORD.is_file(), "missing primary 2026 record"
    return json.loads(PRIMARY_RECORD.read_text())


def _ladder(record):
    return {row["level"]: row for row in record["ladder"]}


def test_ladder_matches_preregistration(record):
    assert [row["level"] for row in record["ladder"]] == ["L1", "L5", "L10", "L25", "L50"]
    expected = [
        ("L1", 1, 2.0, 1.0, 3.0),
        ("L5", 5, 10.0, 5.0, 15.0),
        ("L10", 10, 20.0, 10.0, 30.0),
        ("L25", 25, 50.0, 25.0, 75.0),
        ("L50", 50, 100.0, 50.0, 150.0),
    ]
    for row, (level, multiple, comm_bps, slip_bps, rt_bps) in zip(record["ladder"], expected):
        assert row["level"] == level
        assert row["multiple"] == multiple
        assert row["commission_bps"] == pytest.approx(comm_bps)
        assert row["slippage_bps"] == pytest.approx(slip_bps)
        assert row["round_trip_bps"] == pytest.approx(rt_bps)
        assert row["commission"] / row["slippage"] == pytest.approx(2.0)


def test_l1_reproduces_committed_primary(record, primary):
    p1 = record["p1_reproduction"]
    assert p1["supported"] is True
    assert p1["criterion_names_match"] is True
    assert all(p1["all_close"].values())
    l1 = _ladder(record)["L1"]
    pm = primary["primary_2026_oos"]["metrics"]
    pda = pm.get("deflated_alpha") or {}
    assert l1["values"]["sharpe_ratio"] == pytest.approx(pm["sharpe_ratio"], rel=1e-12, abs=0)
    assert l1["values"]["total_return"] == pytest.approx(pm["total_return"], rel=1e-12, abs=0)
    assert l1["values"]["deflated_alpha_ratio"] == pytest.approx(
        pda["deflated_alpha_ratio"], rel=1e-12, abs=0
    )
    assert l1["values"]["capacity"] == pytest.approx(pm["capacity"], rel=1e-12, abs=0)
    assert p1["primary_verdict"] == "NOT SUPPORTED"
    assert set(p1["primary_criterion_names"]) == set(ENGINE_CRITERIA)


def test_criteria_statuses_consistent_with_values(record):
    for row in record["ladder"]:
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


def test_p2_flag_matches_ladder_and_outcome(record):
    p2 = record["p2_cost_robustness_through_25x"]
    ladder = _ladder(record)
    l1 = ladder["L1"]
    expected = all(
        ladder[level]["criteria"] == l1["criteria"] for level in ("L5", "L10", "L25")
    )
    assert p2["supported"] is expected
    assert p2["levels_checked"] == ["L5", "L10", "L25"]
    # Pinned observed outcome: no criterion status changes through 25x.
    assert p2["supported"] is True
    assert p2["status_changes"] == []


def test_p3_first_flip_matches_ladder_and_outcome(record):
    p3 = record["p3_first_flip"]
    ladder = _ladder(record)
    l1 = ladder["L1"]
    expected = None
    for row in record["ladder"][1:]:
        diffs = [
            name for name in ("oos_sharpe_gt_zero", "oos_total_return_positive")
            if row["criteria"][name] != l1["criteria"][name]
        ]
        if diffs:
            expected = row["level"]
            break
    assert p3["first_flip_level"] == expected
    # Pinned observed outcome: no C1/C2 flip through 50x.
    assert expected is None
    assert p3["description"] == "not reached within 50x"


def test_p4_primary_record_sha256(record):
    p4 = record["p4_non_alteration"]
    assert p4["supported"] is True
    assert p4["primary_record_sha256"] == hashlib.sha256(PRIMARY_RECORD.read_bytes()).hexdigest()


def test_validate_record_accepts_committed_record(record):
    assert cs.validate_record(record) == []


def test_validate_record_catches_tampering(record):
    mutated = json.loads(json.dumps(record))
    mutated["ladder"][2]["criteria"]["oos_sharpe_gt_zero"] = not mutated["ladder"][2]["criteria"]["oos_sharpe_gt_zero"]
    assert cs.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p2_cost_robustness_through_25x"]["supported"] = not mutated["p2_cost_robustness_through_25x"]["supported"]
    assert cs.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p3_first_flip"]["first_flip_level"] = "L50"
    assert cs.validate_record(mutated)

    mutated = json.loads(json.dumps(record))
    mutated["p4_non_alteration"]["supported"] = False
    assert cs.validate_record(mutated)


def test_p1_detects_primary_drift(record, primary):
    l1 = _ladder(record)["L1"]
    mutated = json.loads(json.dumps(primary))
    mutated["primary_2026_oos"]["metrics"]["sharpe_ratio"] += 1.0
    check = cs._reproduction_check(l1, mutated)
    assert check["supported"] is False
    assert check["all_close"]["sharpe_ratio"] is False


def test_analysis_reproduces_committed_record(record):
    assert cs.analyze() == record