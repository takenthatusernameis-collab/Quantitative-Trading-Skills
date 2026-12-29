"""Regression guard for the pre-registered 2026 OOS impact-coefficient (market-impact) sensitivity.

Pins the impact ladder, the I10 reproduction of the committed primary record, the
P2/P3/P4 flags, the capacity-scaling observation, and the primary-record SHA-256.
Also proves validate_record() catches tampering with a ladder status, the P2/P3
flags, and the P4 hash.
"""
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "quantitative-backtesting" / "scripts"))

import run_2026_oos_impact_sensitivity as isen  # noqa: E402

RECORD_PATH = isen.RECORD_PATH
PRIMARY_RECORD = isen.PRIMARY_RECORD
ENGINE_CRITERIA = [name for name, _ in isen.CRITERIA]


@pytest.fixture(scope="module")
def record():
    assert RECORD_PATH.is_file(), "missing 2026 impact-sensitivity record"
    return json.loads(RECORD_PATH.read_text())


@pytest.fixture(scope="module")
def primary():
    assert PRIMARY_RECORD.is_file(), "missing primary 2026 record"
    return json.loads(PRIMARY_RECORD.read_text())


def _ladder(record):
    return {row["level"]: row for row in record["ladder"]}


def test_ladder_matches_preregistration(record):
    assert [row["level"] for row in record["ladder"]] == ["I05", "I10", "I20", "I50"]
    expected = [
        ("I05", 0.05),
        ("I10", 0.1),
        ("I20", 0.2),
        ("I50", 0.5),
    ]
    for row, (level, impact) in zip(record["ladder"], expected):
        assert row["level"] == level
        assert row["impact_coefficient"] == pytest.approx(impact)
        assert row["round_trip_bps"] == pytest.approx(3.0)
        assert row["commission"] / row["slippage"] == pytest.approx(2.0)


def test_i10_reproduces_committed_primary(record, primary):
    p1 = record["p1_reproduction"]
    assert p1["supported"] is True
    assert p1["criterion_names_match"] is True
    assert all(p1["all_close"].values())
    i10 = _ladder(record)["I10"]
    pm = primary["primary_2026_oos"]["metrics"]
    pda = pm.get("deflated_alpha") or {}
    assert i10["values"]["sharpe_ratio"] == pytest.approx(pm["sharpe_ratio"], rel=1e-12, abs=0)
    assert i10["values"]["total_return"] == pytest.approx(pm["total_return"], rel=1e-12, abs=0)
    assert i10["values"]["deflated_alpha_ratio"] == pytest.approx(
        pda["deflated_alpha_ratio"], rel=1e-12, abs=0
    )
    assert i10["values"]["capacity"] == pytest.approx(pm["capacity"], rel=1e-12, abs=0)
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
    p2 = record["p2_impact_robustness"]
    ladder = _ladder(record)
    i10 = ladder["I10"]
    expected = all(
        ladder[level]["criteria"] == i10["criteria"] for level in ("I05", "I20", "I50")
    )
    assert p2["supported"] is expected
    assert p2["levels_checked"] == ["I05", "I20", "I50"]
    # Pinned observed outcome: no criterion status changes across the ladder.
    assert p2["supported"] is True
    assert p2["status_changes"] == []


def test_p3_first_flip_matches_ladder_and_outcome(record):
    p3 = record["p3_first_flip"]
    ladder = _ladder(record)
    i10 = ladder["I10"]
    expected = None
    for row in record["ladder"][1:]:
        diffs = [
            name for name in ("oos_sharpe_gt_zero", "oos_total_return_positive")
            if row["criteria"][name] != i10["criteria"][name]
        ]
        if diffs:
            expected = row["level"]
            break
    assert p3["first_flip_level"] == expected
    # Pinned observed outcome: no C1/C2 flip across the ladder.
    assert expected is None
    assert p3["description"] == "not reached within 0.5"


def test_p4_primary_record_sha256(record):
    p4 = record["p4_non_alteration"]
    assert p4["supported"] is True
    assert p4["primary_record_sha256"] == hashlib.sha256(PRIMARY_RECORD.read_bytes()).hexdigest()


def test_capacity_scales_non_increasing_with_impact(record):
    cap = record["capacity_scaling"]
    assert cap["supported"] is True
    levels = cap["levels"]
    caps = cap["capacities"]
    assert levels == ["I05", "I10", "I20", "I50"]
    for i in range(1, len(caps)):
        assert caps[i] is not None and caps[i - 1] is not None
        assert caps[i] <= caps[i - 1] + 1e-9, f"capacity increased {levels[i-1]} -> {levels[i]}"


def test_validate_record_accepts_committed_record(record):
    assert isen.validate_record(record) == []


def test_validate_record_catches_tampering(record):
    mutated = json.loads(json.dumps(record))
    mutated["ladder"][2]["criteria"]["oos_sharpe_gt_zero"] = not mutated["ladder"][2]["criteria"]["oos_sharpe_gt_zero"]
    problems = isen.validate_record(mutated)
    assert problems

    mutated = json.loads(json.dumps(record))
    mutated["p2_impact_robustness"]["supported"] = not mutated["p2_impact_robustness"]["supported"]
    problems = isen.validate_record(mutated)
    assert problems

    mutated = json.loads(json.dumps(record))
    mutated["p3_first_flip"]["first_flip_level"] = "I50"
    problems = isen.validate_record(mutated)
    assert problems

    mutated = json.loads(json.dumps(record))
    mutated["p4_non_alteration"]["supported"] = False
    problems = isen.validate_record(mutated)
    assert problems

    mutated = json.loads(json.dumps(record))
    mutated["capacity_scaling"]["supported"] = not mutated["capacity_scaling"]["supported"]
    problems = isen.validate_record(mutated)
    assert problems


def test_p1_detects_primary_drift(record, primary):
    i10 = _ladder(record)["I10"]
    mutated = json.loads(json.dumps(primary))
    mutated["primary_2026_oos"]["metrics"]["sharpe_ratio"] += 1.0
    check = isen._reproduction_check(i10, mutated)
    assert check["supported"] is False
    assert check["all_close"]["sharpe_ratio"] is False


def test_analysis_reproduces_committed_record(record):
    assert isen.analyze() == record
