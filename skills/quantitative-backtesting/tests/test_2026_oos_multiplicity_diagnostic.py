"""Regression guard for the pre-registered 2026 OOS multiplicity diagnostic.

The pre-registration and runner were committed in b995c72, but the executed
record/summary and this guard were missing. This guard pins the completed
ROBUSTNESS_SUPPORTED decision, the N=10 i.i.d.-normal ladder, the recovered
effective-N and crossing values, the 31-run/28-unique/20-distinct sensitivity
corroboration, the input non-alteration hashes, and proves a fresh
``analyze()`` reproduces the committed artifacts byte-for-byte (including a
second consecutive run for D5). It also proves ``validate_record`` catches
tampering with ladder statuses, decision status, checks, counts, hashes,
crossing values, and the non-alteration flag.

Run with: python3 -m pytest tests/test_2026_oos_multiplicity_diagnostic.py -q
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "skills" / "quantitative-backtesting" / "scripts"))

import run_2026_oos_multiplicity_diagnostic as md  # noqa: E402

RECORD_PATH = md.RECORD_PATH
SUMMARY_PATH = md.SUMMARY_PATH
LADDER_N = list(md.LADDER_N)

INPUT_SHA256 = {
    "results/2026_oos/2026_oos_record.json":
        "bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b",
    "results/2026_oos_total_return/2026_oos_total_return_record.json":
        "fcd9a0ad9e3d2583691467b91ffa4e215a1d61aa2d171dacc8475e00ea8fa7c3",
    "results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_record.json":
        "455bef2fed464755a1ce1e97ed1eb84537b482e3218a11eddd56d1d4d926040f",
    "results/2026_oos_impact_sensitivity/2026_oos_impact_sensitivity_record.json":
        "6c10015187eb9a6c1cd54cbee8f15faca0632811d9282547bb32e2b2f902489e",
    "results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_record.json":
        "ff2b7aa0e29e5e6efd93ee84889782af4bbda02235f7c7651446e3b1d3db5277",
}

EXPECTED_N_CROSS = {
    "price_only": 1.0009024652911105,
    "total_return": 1.0010030071083922,
}

EXPECTED_EFFECTIVE_N = {
    "price_only": 1.2671912682684392,
    "total_return": 1.2731300169724473,
}


@pytest.fixture(scope="module")
def record():
    assert RECORD_PATH.is_file(), "missing multiplicity diagnostic record"
    return json.loads(RECORD_PATH.read_text())


@pytest.fixture(scope="module")
def summary_bytes():
    assert SUMMARY_PATH.is_file(), "missing multiplicity diagnostic summary"
    return SUMMARY_PATH.read_bytes()


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _variant(record, label):
    for variant in record["variants"]:
        if variant["label"] == label:
            return variant
    raise AssertionError(f"variant {label!r} not found")


def _recompute_variant(variant):
    """Recompute the analytic quantities and ladder from a record variant."""
    alpha = variant["alpha"]
    vol = variant["annualized_volatility"]
    skew = variant["skewness"]
    kurt = variant["kurtosis"]
    t = variant["n_observations"]
    sr = alpha / vol / math.sqrt(md.ANN_FACTOR)
    sr_star_cross = variant["expected_max_alpha"] / (vol * math.sqrt(md.ANN_FACTOR))
    n_implied = math.exp(sr_star_cross * sr_star_cross * t / 2.0)
    n_cross = math.exp(sr * sr * t / 2.0) if sr > 0.0 else math.inf
    ladder = []
    for n in LADDER_N:
        result = md._dar_iid(alpha, vol, skew, kurt, t, n)
        ladder.append((n, result["dar"], result["p_value"],
                       result["expected_max_alpha"], result["z_score"]))
    return {
        "sr": sr,
        "sr_star_cross": sr_star_cross,
        "n_implied": n_implied,
        "n_cross": n_cross,
        "ladder": ladder,
    }


def _errors(record: dict) -> list:
    """Return a list of invariant violations (empty means valid)."""
    errors = []

    def check(condition, message):
        if not condition:
            errors.append(message)

    check(record.get("schema_version") == 1, "schema_version != 1")
    check(record.get("kind") == "pre_registered_2026_oos_multiplicity_diagnostic",
          "unexpected kind")
    check(record.get("preregistration") ==
          "PREREGISTRATION_2026_OOS_MULTIPLICITY_DIAGNOSTIC.md",
          "preregistration pointer mismatch")
    check(record.get("status") == "completed", "status != completed")
    check(set(record.get("inputs", {})) == set(INPUT_SHA256),
          "input path set mismatch")
    for rel, expected in INPUT_SHA256.items():
        check(record["inputs"].get(rel, {}).get("sha256") == expected,
              f"input SHA drift: {rel}")
        check(_sha256(Path(rel)) == expected, f"current input differs: {rel}")

    decision = record.get("decision", {})
    check(decision.get("status") == "ROBUSTNESS_SUPPORTED",
          "decision status is not ROBUSTNESS_SUPPORTED")
    check("robust" in decision.get("claim", "").lower(),
          "decision claim does not state robustness")
    check(decision.get("primary_verdict_unchanged") == "NOT SUPPORTED",
          "primary verdict was not preserved as NOT SUPPORTED")
    checks = record.get("checks", {})
    check(all(checks.get(key) is True for key in
              ("d1_input_integrity", "d2_estimator_validation",
               "d3_multiplicity_robustness", "d4_non_alteration",
               "d5_determinism")), "a pre-registered check is not PASS")

    variants = record.get("variants", [])
    check(len(variants) == 2, "expected two variants")
    labels = {v.get("label") for v in variants}
    check(labels == {"price_only", "total_return"}, "variant labels mismatch")

    for variant in variants:
        label = variant.get("label")
        recomputed = _recompute_variant(variant)
        check(math.isclose(variant["sharpe_like_ratio"], recomputed["sr"],
                          rel_tol=1e-12, abs_tol=0.0),
              f"{label}: sharpe_like_ratio mismatch")
        check(math.isclose(variant["cross_sectional_sr_star"],
                          recomputed["sr_star_cross"], rel_tol=1e-12, abs_tol=0.0),
              f"{label}: cross-sectional sr_star mismatch")
        check(math.isclose(variant["effective_iid_n"],
                          recomputed["n_implied"], rel_tol=1e-12, abs_tol=0.0),
              f"{label}: effective_iid_n mismatch")
        check(math.isclose(variant["dar_at_effective_n"],
                          variant["primary_dar"], rel_tol=1e-12, abs_tol=0.0),
              f"{label}: DAR at effective N does not reproduce primary DAR")
        check(math.isclose(variant["dar_crossing_n"],
                          recomputed["n_cross"], rel_tol=1e-12, abs_tol=0.0),
              f"{label}: dar_crossing_n mismatch")
        if label in EXPECTED_N_CROSS:
            check(math.isclose(variant["dar_crossing_n"],
                              EXPECTED_N_CROSS[label], rel_tol=1e-15, abs_tol=0.0),
                  f"{label}: pinned crossing mismatch")
        ladder = variant.get("ladder", [])
        check([row["n"] for row in ladder] == LADDER_N,
              f"{label}: ladder N order mismatch")
        check(len(ladder) == len(LADDER_N), f"{label}: ladder length mismatch")
        for row, (n, dar, p_value, expected_max, z_score) in zip(ladder, recomputed["ladder"]):
            check(row["n"] == n, f"{label}: ladder row N mismatch")
            check(math.isclose(row["dar"], dar, rel_tol=1e-12, abs_tol=0.0),
                  f"{label}: ladder DAR mismatch at N={n}")
            check(math.isclose(row["p_value"], p_value, rel_tol=1e-12, abs_tol=0.0),
                  f"{label}: ladder p-value mismatch at N={n}")
            check(math.isclose(row["expected_max_alpha"], expected_max,
                              rel_tol=1e-12, abs_tol=0.0),
                  f"{label}: ladder expected-max mismatch at N={n}")
            check(math.isclose(row["z_score"], z_score, rel_tol=1e-12, abs_tol=0.0),
                  f"{label}: ladder z-score mismatch at N={n}")
            check(row["c3_pass"] == (row["dar"] > md.C3_THRESHOLD),
                  f"{label}: C3 status inconsistent with DAR at N={n}")
        check(all(row["c3_pass"] for row in ladder if row["n"] == 1),
              f"{label}: C3 does not pass at N=1")
        check(not any(row["c3_pass"] for row in ladder if row["n"] >= 2),
              f"{label}: C3 passes at some N >= 2")
        check(variant["c3_fail_for_all_n_ge_2"] is True,
              f"{label}: c3_fail_for_all_n_ge_2 flag is not True")
        check(variant["c3_pass_only_at_n1"] is True,
              f"{label}: c3_pass_only_at_n1 flag is not True")
        check(1.0 < variant["dar_crossing_n"] < 2.0,
              f"{label}: crossing is not in the open interval (1, 2)")

    corroboration = record.get("sensitivity_corroboration", {})
    entries = md._sensitivity_entries()
    expected_total = len(entries) + 2
    expected_distinct = len({round(dar, 15) for _, dar, _ in entries})
    expected_min = min(dar for _, dar, _ in entries)
    expected_max = max(dar for _, dar, _ in entries)
    check(corroboration.get("total_runs") == expected_total == 31,
          "sensitivity total_runs is not 31")
    check(corroboration.get("unique_configurations") == 28,
          "sensitivity unique_configurations is not 28")
    check(corroboration.get("duplicate_anchor_count") == 3,
          "sensitivity duplicate_anchor_count is not 3")
    check(corroboration.get("distinct_dar_values") == expected_distinct == 20,
          "sensitivity distinct_dar_values mismatch")
    check(math.isclose(corroboration.get("min_dar", math.inf), expected_min,
                      rel_tol=1e-15, abs_tol=0.0),
          "sensitivity min_dar mismatch")
    check(math.isclose(corroboration.get("max_dar", -math.inf), expected_max,
                      rel_tol=1e-15, abs_tol=0.0),
          "sensitivity max_dar mismatch")
    check(corroboration.get("all_dar_lt_0_5") is True,
          "sensitivity contains a DAR >= 0.5")
    check(corroboration.get("anchor_differences") ==
          {"cost_L1": 0.0, "impact_I10": 0.0, "joint_L1_I10": 0.0},
          "sensitivity anchor differences are not all zero")

    non_alteration = record.get("non_alteration", {})
    check(non_alteration.get("before_sha256") == non_alteration.get("after_sha256"),
          "non-alteration before/after hashes differ")
    check(non_alteration.get("unchanged") is True,
          "non-alteration flag is not True")
    check(non_alteration.get("before_sha256") == INPUT_SHA256,
          "non-alteration hashes do not match pinned inputs")

    return errors


def validate_record(record: dict) -> list:
    return _errors(record)


def test_record_shape_and_decision(record):
    assert record["status"] == "completed"
    assert record["decision"]["status"] == "ROBUSTNESS_SUPPORTED"
    assert record["decision"]["primary_verdict_unchanged"] == "NOT SUPPORTED"
    assert all(record["checks"][key] is True for key in
               ("d1_input_integrity", "d2_estimator_validation",
                "d3_multiplicity_robustness", "d4_non_alteration",
                "d5_determinism"))


def test_inputs_pinned_to_committed_records(record):
    assert set(record["inputs"]) == set(INPUT_SHA256)
    for rel, expected in INPUT_SHA256.items():
        assert record["inputs"][rel]["sha256"] == expected
        assert _sha256(Path(rel)) == expected


def test_ladder_shape_and_order(record):
    for variant in record["variants"]:
        ladder = variant["ladder"]
        assert [row["n"] for row in ladder] == LADDER_N
        assert len(ladder) == len(LADDER_N)
        for row in ladder:
            assert row["c3_pass"] == (row["dar"] > md.C3_THRESHOLD)


def test_ladder_recomputed_from_moments(record):
    for variant in record["variants"]:
        recomputed = _recompute_variant(variant)
        assert math.isclose(variant["sharpe_like_ratio"], recomputed["sr"],
                           rel_tol=1e-12, abs_tol=0.0)
        assert math.isclose(variant["cross_sectional_sr_star"],
                           recomputed["sr_star_cross"], rel_tol=1e-12, abs_tol=0.0)
        assert math.isclose(variant["effective_iid_n"], recomputed["n_implied"],
                           rel_tol=1e-12, abs_tol=0.0)
        assert math.isclose(variant["dar_at_effective_n"],
                           variant["primary_dar"], rel_tol=1e-12, abs_tol=0.0)
        assert math.isclose(variant["dar_crossing_n"], recomputed["n_cross"],
                           rel_tol=1e-12, abs_tol=0.0)
        for row, (n, dar, p_value, expected_max, z_score) in zip(
                variant["ladder"], recomputed["ladder"]):
            assert row["n"] == n
            assert row["dar"] == pytest.approx(dar, rel=1e-12, abs=0.0)
            assert row["p_value"] == pytest.approx(p_value, rel=1e-12, abs=0.0)
            assert row["expected_max_alpha"] == pytest.approx(
                expected_max, rel=1e-12, abs=0.0)
            assert row["z_score"] == pytest.approx(z_score, rel=1e-12, abs=0.0)


def test_c3_only_passes_at_n1_with_crossing_in_open_interval(record):
    for variant in record["variants"]:
        ladder = variant["ladder"]
        assert ladder[0]["c3_pass"] is True
        assert all(not row["c3_pass"] for row in ladder if row["n"] >= 2)
        assert variant["c3_fail_for_all_n_ge_2"] is True
        assert variant["c3_pass_only_at_n1"] is True
        assert 1.0 < variant["dar_crossing_n"] < 2.0


def test_pinned_crossing_and_effective_n(record):
    for variant in record["variants"]:
        label = variant["label"]
        assert math.isclose(variant["dar_crossing_n"],
                           EXPECTED_N_CROSS[label], rel_tol=1e-15, abs_tol=0.0)
        assert math.isclose(variant["effective_iid_n"],
                           EXPECTED_EFFECTIVE_N[label], rel_tol=1e-15, abs_tol=0.0)
        assert 1.0 < variant["effective_iid_n"] < 2.0


def test_sensitivity_corroboration_recomputed(record):
    corroboration = record["sensitivity_corroboration"]
    entries = md._sensitivity_entries()
    assert len(entries) == 29  # cost 5 + impact 4 + joint 20
    assert corroboration["total_runs"] == len(entries) + 2 == 31
    assert corroboration["unique_configurations"] == 28
    assert corroboration["duplicate_anchor_count"] == 3
    assert corroboration["distinct_dar_values"] == len(
        {round(dar, 15) for _, dar, _ in entries}) == 20
    assert corroboration["min_dar"] == pytest.approx(
        min(dar for _, dar, _ in entries), rel=1e-15, abs=0.0)
    assert corroboration["max_dar"] == pytest.approx(
        max(dar for _, dar, _ in entries), rel=1e-15, abs=0.0)
    assert corroboration["all_dar_lt_0_5"] is True
    assert corroboration["anchor_differences"] == {
        "cost_L1": 0.0, "impact_I10": 0.0, "joint_L1_I10": 0.0,
    }


def test_decision_matches_variant_flags(record):
    decision = record["decision"]
    variants = record["variants"]
    assert decision["c3_fail_all_n_ge_2"] == all(
        v["c3_fail_for_all_n_ge_2"] for v in variants)
    assert decision["c3_pass_only_at_n1"] == all(
        v["c3_pass_only_at_n1"] for v in variants)
    assert decision["crossing_in_open_interval_1_2"] == all(
        v["crossing_in_open_interval_1_2"] for v in variants)
    assert decision["all_sensitivity_n2_dar_lt_0_5"] is True
    assert decision["primary_verdict_unchanged"] == "NOT SUPPORTED"


def test_non_alteration_hashes(record):
    non_alteration = record["non_alteration"]
    assert non_alteration["before_sha256"] == non_alteration["after_sha256"]
    assert non_alteration["unchanged"] is True
    assert non_alteration["before_sha256"] == INPUT_SHA256


def test_fresh_analyze_reproduces_committed_artifacts(record, summary_bytes, tmp_path, monkeypatch):
    monkeypatch.setattr(md, "RECORD_PATH", tmp_path / "record.json")
    monkeypatch.setattr(md, "SUMMARY_PATH", tmp_path / "summary.md")

    first = md.analyze()
    assert first["exit_code"] == 0
    assert first["record"] == record
    assert (tmp_path / "record.json").read_bytes() == RECORD_PATH.read_bytes()
    assert (tmp_path / "summary.md").read_bytes() == summary_bytes

    first_record_bytes = (tmp_path / "record.json").read_bytes()
    first_summary_bytes = (tmp_path / "summary.md").read_bytes()

    second = md.analyze()
    assert second["exit_code"] == 0
    assert (tmp_path / "record.json").read_bytes() == first_record_bytes
    assert (tmp_path / "summary.md").read_bytes() == first_summary_bytes


def test_analyze_is_deterministic_across_two_runs(record, tmp_path, monkeypatch):
    monkeypatch.setattr(md, "RECORD_PATH", tmp_path / "record.json")
    monkeypatch.setattr(md, "SUMMARY_PATH", tmp_path / "summary.md")

    md.analyze()
    first_record = (tmp_path / "record.json").read_bytes()
    first_summary = (tmp_path / "summary.md").read_bytes()
    md.analyze()
    assert (tmp_path / "record.json").read_bytes() == first_record
    assert (tmp_path / "summary.md").read_bytes() == first_summary
    assert first_record == RECORD_PATH.read_bytes()
    assert first_summary == SUMMARY_PATH.read_bytes()


def test_validate_record_accepts_committed_record(record):
    assert validate_record(record) == []


@pytest.mark.parametrize(
    "mutate",
    [
        lambda r: r["variants"][0]["ladder"][1].__setitem__(
            "c3_pass", not r["variants"][0]["ladder"][1]["c3_pass"]),
        lambda r: r["variants"][0].__setitem__("dar_crossing_n", 3.0),
        lambda r: r["variants"][0].__setitem__("effective_iid_n", 999.0),
        lambda r: r.__setitem__("decision", {**r["decision"], "status": "FALSIFIED"}),
        lambda r: r["checks"].__setitem__("d1_input_integrity", False),
        lambda r: r["checks"].__setitem__("d5_determinism", False),
        lambda r: r["sensitivity_corroboration"].__setitem__("total_runs", 30),
        lambda r: r["sensitivity_corroboration"].__setitem__(
            "distinct_dar_values", 21),
        lambda r: r["sensitivity_corroboration"].__setitem__(
            "anchor_differences", {"cost_L1": 1e-6, "impact_I10": 0.0,
                                  "joint_L1_I10": 0.0}),
        lambda r: r["non_alteration"].__setitem__("unchanged", False),
        lambda r: r["inputs"]["results/2026_oos/2026_oos_record.json"].__setitem__(
            "sha256", "0" * 64),
        lambda r: r.__setitem__("status", "invalid"),
    ],
)
def test_validate_record_catches_tampering(record, mutate):
    mutated = json.loads(json.dumps(record))
    mutate(mutated)
    errors = validate_record(mutated)
    assert errors, "tampering was not detected"
    assert len(errors) > 0