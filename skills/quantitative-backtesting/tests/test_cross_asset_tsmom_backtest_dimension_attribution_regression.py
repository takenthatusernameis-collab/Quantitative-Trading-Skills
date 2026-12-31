#!/usr/bin/env python3
"""Regression guard: dimension attribution of the largecap A3 book-capacity flip.

The committed isolation record shows largecap A3 (0.05 / 10 bps) recomputing to
a final book capacity of $225,034,502.97 versus $56,258,625.74 for A5
(0.10 / 5 bps). This guard pins the finding that the $168,775,877.23 delta is
the linear capacity estimator's dependence on max_impact / impact_coefficient
(factor 4 = 2 x 2), that the coef and max-impact dimensions each contribute a
factor of 2, that the additive dollar split is path-dependent while the log
shares are 50/50, that max-impact-only steps have zero OOS Sharpe change and
coef-only steps have the committed coef-only Sharpe effect, that the held book
and ADV are invariant, and that the A3 would-support label is a joint
reparameterization/threshold-proximity artifact: A2 and A6 fail only the book
OOS-min criterion and A3 is the only would-support arm.

The guard reads committed records only; it does not re-run the backtest. It is
stdlib-only so it runs with the portable `python3 <file>` convention and is
also pytest-compatible.
"""

from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
ATTRIBUTION_DIR = (
    REPO_ROOT / "results" / "cross_asset_tsmom_backtest_dimension_attribution"
)
ATTRIBUTION_RECORD = ATTRIBUTION_DIR / "record.json"
DIAGNOSTIC = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_backtest_dimension_attribution.py"
)
ISOLATION_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation" / "record.json"
FIXED_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"
DECOMPOSITION_RECORD = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_impact_isolation_decomposition"
    / "record.json"
)
CAPACITY_HYPOTHESIS = REPO_ROOT / "results" / "cross_asset_tsmom_capacity_hypothesis.json"

CLASSES = ("sector_etf", "index_etf", "largecap")
CAPACITY_KEYS = (
    "final_capacity",
    "final_capacity_book",
    "oos_min_capacity",
    "oos_min_capacity_book",
)
REL_TOL = 1e-12
ABS_TOL = 1e-6


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _close(a: float | None, b: float | None, rel_tol: float = REL_TOL, abs_tol: float = ABS_TOL) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)


def _index(arms: list[dict]) -> dict[tuple[str, str], dict]:
    return {(a["asset_class"], a["arm_id"]): a for a in arms}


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


def test_attribution_record_checks_pass() -> None:
    record = _load(ATTRIBUTION_RECORD)
    assert all(record["checks"].values())
    assert record["finding"]["classification"] == "joint_reparameterization_threshold_artifact"
    assert _close(record["finding"]["dimension_factors"]["coef"], 2.0)
    assert _close(record["finding"]["dimension_factors"]["max_impact"], 2.0)
    assert _close(record["finding"]["dimension_factors"]["total"], 4.0)
    assert _close(record["finding"]["log_shares"]["coef"], 0.5)
    assert _close(record["finding"]["log_shares"]["max_impact"], 0.5)
    assert _close(record["would_support_analysis"]["joint_only_largecap"], True)


def test_largecap_dimension_factors_are_two_and_total_four() -> None:
    record = _load(ATTRIBUTION_RECORD)
    for key in CAPACITY_KEYS:
        entry = record["dimension_attribution"]["dimension_factors"]["per_class"][
            "largecap"
        ]["keys"][key]
        assert _close(entry["coef_factor"], 2.0), (key, entry["coef_factor"])
        assert _close(entry["max_impact_factor"], 2.0), (key, entry["max_impact_factor"])
        assert _close(entry["total_factor"], 4.0), (key, entry["total_factor"])
        assert _close(entry["observed_coef_ratio"], 2.0), (key, entry["observed_coef_ratio"])
        assert _close(entry["observed_max_impact_ratio"], 2.0), (key, entry["observed_max_impact_ratio"])
        assert _close(entry["observed_total_ratio"], 4.0), (key, entry["observed_total_ratio"])
        assert entry["ok"] is True


def test_sequential_paths_reconcile_and_path_dependence_is_documented() -> None:
    record = _load(ATTRIBUTION_RECORD)
    additive = record["finding"]["additive_attribution"]
    for path_key in ("path_max_then_coef", "path_coef_then_max"):
        path = additive[path_key]
        assert _close(path["sum"], 168_775_877.2290344)
        assert abs(path["residual"]) <= ABS_TOL + REL_TOL * abs(path["sum"])
    # The two paths use the same two magnitudes but swap the dimension labels.
    first = additive["path_max_then_coef"]
    second = additive["path_coef_then_max"]
    assert _close(first["max_impact"], 56_258_625.74301147)
    assert _close(first["coef"], 112_517_251.48602293)
    assert _close(second["coef"], 56_258_625.74301147)
    assert _close(second["max_impact"], 112_517_251.48602293)
    # The per-key sequential_paths entries retain the explicit step detail.
    sequential = record["dimension_attribution"]["sequential_paths"]["per_class"][
        "largecap"
    ]["keys"]["final_capacity_book"]
    assert _close(sequential["path_max_then_coef"]["steps"]["max_impact"]["delta"], 56_258_625.74301147)
    assert _close(sequential["path_max_then_coef"]["steps"]["coef"]["delta"], 112_517_251.48602293)
    assert _close(sequential["path_coef_then_max"]["steps"]["coef"]["delta"], 56_258_625.74301147)
    assert _close(sequential["path_coef_then_max"]["steps"]["max_impact"]["delta"], 112_517_251.48602293)
    assert "path-dependent" in additive["path_dependence_note"].lower()
    assert "no additive split is privileged" in additive["path_dependence_note"].lower()


def test_sharpe_dimensions() -> None:
    record = _load(ATTRIBUTION_RECORD)
    for asset_class in CLASSES:
        entry = record["sharpe_attribution"]["per_class"][asset_class]
        deltas = entry["sharpe_deltas"]
        assert _close(deltas["max_only_at_coef_0.05"], 0.0, abs_tol=0.0), (asset_class, deltas)
        assert _close(deltas["max_only_at_coef_0.10"], 0.0, abs_tol=0.0), (asset_class, deltas)
        assert _close(
            deltas["coef_only_at_max_5bps"],
            deltas["coef_only_at_max_10bps"],
            rel_tol=0.0,
            abs_tol=1e-15,
        ), (asset_class, deltas)
        assert entry["ok"] is True
    largecap = record["sharpe_attribution"]["per_class"]["largecap"]["sharpe_deltas"]
    assert _close(largecap["coef_only_at_max_5bps"], 2.9211116567062767e-05, abs_tol=1e-15)
    assert _close(largecap["coef_only_at_max_10bps"], 2.9211116567062767e-05, abs_tol=1e-15)


def test_held_book_adv_invariance_and_largecap_rectangle_scaling() -> None:
    record = _load(ATTRIBUTION_RECORD)
    for asset_class in CLASSES:
        entry = record["held_book_adv"]["per_class"][asset_class]
        assert entry["ok"] is True, asset_class
        assert entry["adv_notional_relative_spread"] == 0.0, (asset_class, entry["adv_notional_relative_spread"])
        assert len(entry["binding_assets"]) == 1, (asset_class, entry["binding_assets"])
        assert entry["implied_turnover_relative_spread"] <= REL_TOL, (
            asset_class,
            entry["implied_turnover_relative_spread"],
        )
        for row in entry["arms"]:
            expected = 1.0 / row["n_assets"]
            assert _close(row["implied_turnover"], expected, rel_tol=REL_TOL, abs_tol=1e-15), (
                asset_class,
                row["arm_id"],
                row["implied_turnover"],
                expected,
            )
    largecap = record["held_book_adv"]["per_class"]["largecap"]["largecap_rectangle"]
    assert largecap is not None
    book = largecap["final_capacity_book"]
    oos_book = largecap["oos_min_capacity_book"]
    assert _close(book["A3"], 2.0 * book["A2"])
    assert _close(book["A3"], 2.0 * book["A6"])
    assert _close(book["A3"], 4.0 * book["A5"])
    assert _close(oos_book["A3"], 2.0 * oos_book["A2"])
    assert _close(oos_book["A3"], 2.0 * oos_book["A6"])
    assert _close(oos_book["A3"], 4.0 * oos_book["A5"])
    assert largecap["scaling_ok"] is True


def test_joint_only_would_support_and_marginal_criterion() -> None:
    record = _load(ATTRIBUTION_RECORD)
    analysis = record["would_support_analysis"]
    assert analysis["joint_only_largecap"] is True
    assert analysis["all_supporting_arms"] == [{"asset_class": "largecap", "arm_id": "A3"}]
    largecap = analysis["per_class"]["largecap"]
    by_id = {row["arm_id"]: row for row in largecap["arms"]}
    assert by_id["A2"]["failed_criteria"] == ["book_oos_min"]
    assert by_id["A6"]["failed_criteria"] == ["book_oos_min"]
    assert by_id["A3"]["failed_criteria"] == []
    assert by_id["A2"]["would_support"] is False
    assert by_id["A6"]["would_support"] is False
    assert by_id["A3"]["would_support"] is True
    assert _close(largecap["a3_over_a2_a6_ratio"], 2.0)
    assert largecap["a2_a6_book_oos_min"] < largecap["book_oos_min_threshold"] < largecap["a3_book_oos_min"]
    assert _close(largecap["a3_book_oos_min"], 2.0 * largecap["a2_a6_book_oos_min"])
    # Every arm's c8 flag must be consistent with its failed-criteria list.
    for asset_class in CLASSES:
        for row in analysis["per_class"][asset_class]["arms"]:
            assert row["c8_consistent"] is True, (asset_class, row["arm_id"])


def test_fixed_record_consistency() -> None:
    record = _load(ATTRIBUTION_RECORD)
    fixed = _load(FIXED_RECORD)
    iso = _load(ISOLATION_RECORD)
    fixed_index = _index(fixed["arms"])
    iso_index = _index(iso["arms"])
    for asset_class in CLASSES:
        base_book = fixed_index[(asset_class, "A5")]["capacity_analysis"]["final_capacity_book"]
        base_sharpe = fixed_index[(asset_class, "A5")]["walk_forward"]["oos_sharpe"]
        for aid in ("A2", "A3", "A5", "A6"):
            arm = fixed_index[(asset_class, aid)]
            assert _close(arm["capacity_analysis"]["final_capacity_book"], base_book), (asset_class, aid)
            assert _close(arm["walk_forward"]["oos_sharpe"], base_sharpe), (asset_class, aid)
    largecap_fixed_a3 = fixed_index[("largecap", "A3")]
    largecap_fixed_a5 = fixed_index[("largecap", "A5")]
    largecap_iso_a3 = iso_index[("largecap", "A3")]
    assert _close(
        largecap_fixed_a3["capacity_analysis"]["final_capacity_book"],
        largecap_fixed_a5["capacity_analysis"]["final_capacity_book"],
    )
    gap = largecap_iso_a3["capacity_analysis"]["final_capacity_book"] - largecap_fixed_a3[
        "capacity_analysis"
    ]["final_capacity_book"]
    expected_gap = largecap_fixed_a5["capacity_analysis"]["final_capacity_book"] * 3.0
    assert _close(gap, expected_gap)
    assert _close(gap, 168_775_877.2290344)
    entry = record["fixed_record_consistency"]["per_class"]["largecap"]["largecap"]
    assert entry["fixed_a3_book_equals_fixed_a5_book"] is True
    assert entry["expected_gap_is_formula_component"] is True


def test_prior_decomposition_cross_check() -> None:
    record = _load(ATTRIBUTION_RECORD)
    prior = record["prior_decomposition_cross_check"]
    assert prior["ok"] is True
    assert prior["matches_committed"] is True
    recomputed = prior["recomputed"]
    committed = prior["committed"]
    assert _close(recomputed["value_hi"], 225_034_502.97204587)
    assert _close(recomputed["value_lo"], 56_258_625.74301147)
    assert _close(recomputed["delta"], 168_775_877.2290344)
    assert _close(recomputed["formula_component"], 168_775_877.2290344)
    assert _close(recomputed["book_component"], 0.0)
    assert _close(recomputed["adv_component"], 0.0)
    assert _close(recomputed["residual"], 0.0)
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
        assert _close(recomputed[field], committed[field]), field


def test_committed_verdicts_unchanged() -> None:
    record = _load(ATTRIBUTION_RECORD)
    isolation = _load(ISOLATION_RECORD)
    base = _load(CAPACITY_HYPOTHESIS)
    assert record["committed_verdict"]["ok"] is True
    assert isolation["overall_verdict"] == "ISOLATION_SENSITIVE"
    assert isolation["overall_first_failure"] == "c3_no_class_arm_would_support"
    assert isolation["overall_checks"]["c3_no_class_arm_would_support"] is False
    assert base["overall_verdict"] == "NOT SUPPORTED"


def test_diagnostic_reproduces_committed_outputs_byte_for_byte() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "out"
        proc = subprocess.run(
            [
                sys.executable,
                str(DIAGNOSTIC),
                "--output-dir",
                str(out),
                "--quiet",
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        assert (out / "record.json").read_bytes() == ATTRIBUTION_RECORD.read_bytes()
        assert (out / "summary.md").read_bytes() == (ATTRIBUTION_DIR / "summary.md").read_bytes()


def _run_all() -> int:
    failures = 0
    tests = [
        (name, obj)
        for name, obj in sorted(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    for name, test in tests:
        try:
            test()
            print(f"ok {name}")
        except Exception as exc:  # noqa: BLE001 - guard runner reports all failures
            failures += 1
            print(f"FAIL {name}: {exc}")
    print(f"{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_run_all())