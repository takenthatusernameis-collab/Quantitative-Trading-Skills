#!/usr/bin/env python3
"""Regression guard: decomposition of the largecap A3 vs A5 book-capacity inflation.

The committed isolation record shows largecap A3 (0.05 / 10 bps) recomputing to
a final book capacity of $225,034,502.97 versus $56,258,625.74 for A5
(0.10 / 5 bps). This guard pins the finding that the $168,775,877.23 delta is
entirely the capacity estimator's linear dependence on
max_impact / impact_coefficient (factor 4), with a $0 book/ADV component, and
that neither the max_impact position cap nor a genuine ADV increase drives it.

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
DECOMP_DIR = REPO_ROOT / "results" / "cross_asset_tsmom_impact_isolation_decomposition"
DECOMP_RECORD = DECOMP_DIR / "record.json"
DIAGNOSTIC = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_impact_isolation_decomposition.py"
)
ISOLATION_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_backtest_impact_isolation" / "record.json"
FIXED_RECORD = REPO_ROOT / "results" / "cross_asset_tsmom_impact_sensitivity" / "record.json"

CLASSES = ("sector_etf", "index_etf", "largecap")
REL_TOL = 1e-12
ABS_TOL = 1e-6


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _close(a: float | None, b: float | None, rel_tol: float = REL_TOL, abs_tol: float = ABS_TOL) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(a, b, rel_tol=rel_tol, abs_tol=abs_tol)


def _decomp_entry(cls: str, key: str) -> dict:
    record = _load(DECOMP_RECORD)
    return record["decomposition"]["per_class"][cls]["arms"][key]


def test_decomposition_record_checks_pass() -> None:
    record = _load(DECOMP_RECORD)
    assert all(record["checks"].values())
    assert record["finding"]["driver"] == "capacity_estimator_parameterization"
    assert record["finding"]["max_impact_cap_binding"] is False
    assert record["finding"]["genuine_adv_increase"] is False


def test_largecap_a3_a5_book_decomposition_is_exact() -> None:
    d = _decomp_entry("largecap", "final_capacity_book")
    assert _close(d["value_hi"], 225_034_502.97204587)
    assert _close(d["value_lo"], 56_258_625.74301147)
    assert _close(d["delta"], 168_775_877.2290344)
    assert _close(d["formula_factor"], 4.0)
    assert _close(d["observed_ratio"], 4.0)
    assert _close(d["book_factor"], 1.0)
    assert _close(d["formula_component"], 168_775_877.2290344)
    assert _close(d["book_component"], 0.0)
    assert _close(d["adv_component"], 0.0)
    assert _close(d["residual"], 0.0)
    assert d["ok"] is True


def test_all_classes_and_keys_are_formula_only() -> None:
    for cls in CLASSES:
        for key in ("final_capacity_book", "final_capacity"):
            d = _decomp_entry(cls, key)
            assert _close(d["formula_factor"], 4.0), (cls, key)
            assert _close(d["book_factor"], 1.0), (cls, key)
            assert _close(d["book_component"], 0.0), (cls, key)
            assert _close(d["adv_component"], 0.0), (cls, key)
            assert _close(d["residual"], 0.0), (cls, key)
            assert d["ok"] is True, (cls, key)


def test_estimator_linearity_and_participation_control() -> None:
    record = _load(DECOMP_RECORD)
    linearity = record["estimator_linearity"]
    assert linearity["ok"] is True
    for cls in CLASSES:
        entries = linearity["per_class"][cls]
        for key, entry in entries.items():
            assert entry["ok"] is True, (cls, key)
            assert entry["max_relative_spread"] <= REL_TOL, (cls, key)
        control = entries["participation_capacity"]
        assert control["ok"] is True
        assert control["max_relative_spread"] == 0.0


def test_sharpe_invariance_within_coefficient() -> None:
    record = _load(DECOMP_RECORD)
    sharpe = record["sharpe_invariance"]
    assert sharpe["ok"] is True
    for cls in CLASSES:
        entry = sharpe["per_class"][cls]
        assert entry["ok"] is True
        for group in entry["within_coef"].values():
            assert group["max_sharpe_difference"] == 0.0
        assert entry["across_coef_sharpe_spread"] > 0.0


def test_implied_basket_turnover_is_one_over_n() -> None:
    record = _load(DECOMP_RECORD)
    turnover = record["implied_basket_turnover"]
    assert turnover["ok"] is True
    for cls in CLASSES:
        entry = turnover["per_class"][cls]
        assert entry["ok"] is True
        assert entry["implied_turnover_constant"] is True
        assert entry["adv_notional_relative_spread"] == 0.0
        assert len(entry["binding_assets"]) == 1
        for row in entry["arms"]:
            expected = 1.0 / row["n_assets"]
            assert _close(row["implied_turnover"], expected), (cls, row["arm_id"])
            assert row["ok"] is True


def test_fixed_record_book_held_at_base_and_gap_is_formula() -> None:
    isolation = _index((_load(ISOLATION_RECORD)["arms"]))
    fixed = _index((_load(FIXED_RECORD)["arms"]))
    for cls in CLASSES:
        fixed_a3 = fixed[(cls, "A3")]
        fixed_a5 = fixed[(cls, "A5")]
        iso_a3 = isolation[(cls, "A3")]
        iso_a5 = isolation[(cls, "A5")]
        assert _close(
            fixed_a3["capacity_analysis"]["final_capacity_book"],
            fixed_a5["capacity_analysis"]["final_capacity_book"],
        )
        assert _close(
            fixed_a3["capacity_analysis"]["final_capacity"],
            iso_a3["capacity_analysis"]["final_capacity"],
        )
        assert _close(
            fixed_a5["capacity_analysis"]["final_capacity"],
            iso_a5["capacity_analysis"]["final_capacity"],
        )
        factor = iso_a3["max_impact"] / iso_a3["impact_coefficient"] / (
            iso_a5["max_impact"] / iso_a5["impact_coefficient"]
        )
        assert _close(factor, 4.0)
        assert _close(
            iso_a3["capacity_analysis"]["final_capacity_book"],
            fixed_a5["capacity_analysis"]["final_capacity_book"] * factor,
        )
        gap = (
            iso_a3["capacity_analysis"]["final_capacity_book"]
            - fixed_a3["capacity_analysis"]["final_capacity_book"]
        )
        expected_gap = _decomp_entry(cls, "final_capacity_book")["formula_component"]
        assert _close(gap, expected_gap), (cls, gap, expected_gap)
        if cls == "largecap":
            assert _close(gap, 168_775_877.2290344)
        assert fixed_a3["walk_forward"]["oos_sharpe"] == fixed_a5["walk_forward"]["oos_sharpe"]
        iso_a2 = isolation[(cls, "A2")]
        assert iso_a3["walk_forward"]["oos_sharpe"] == iso_a2["walk_forward"]["oos_sharpe"]
        assert iso_a3["walk_forward"]["oos_sharpe"] != iso_a5["walk_forward"]["oos_sharpe"]


def test_cap_slack_arithmetic_and_largecap_range() -> None:
    record = _load(DECOMP_RECORD)
    slack = record["cap_slack"]
    assert slack["ok"] is True
    for cls in CLASSES:
        entry = slack["per_class"][cls]
        assert entry["ok"] is True
        for row in (entry["A3"], entry["A5"]):
            assert _close(
                row["implied_capacity_identity"],
                row["gross_impact_capacity"],
            )
            assert row["basket_slack_at_initial_capital"] > 1.0
    largecap = slack["per_class"]["largecap"]
    assert _close(largecap["A3"]["basket_slack_at_initial_capital"], 3181.111, rel_tol=1e-6)
    assert _close(largecap["A5"]["basket_slack_at_initial_capital"], 795.278, rel_tol=1e-6)
    assert _close(
        largecap["A3"]["book_capacity_per_initial_capital"],
        2250.345,
        rel_tol=1e-6,
    )
    assert _close(
        largecap["A5"]["book_capacity_per_initial_capital"],
        562.586,
        rel_tol=1e-6,
    )


def _index(arms: list[dict]) -> dict[tuple[str, str], dict]:
    return {(a["asset_class"], a["arm_id"]): a for a in arms}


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
        assert (out / "record.json").read_bytes() == DECOMP_RECORD.read_bytes()
        assert (out / "summary.md").read_bytes() == (DECOMP_DIR / "summary.md").read_bytes()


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