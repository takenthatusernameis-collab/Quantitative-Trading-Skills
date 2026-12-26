#!/usr/bin/env python3
"""Regression guard for the commodity fold-3 fixed-selection diagnostic.

Canonical artifacts:
  - FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md (locked pre-registration)
  - audit_commodity_fixed_selection.py (diagnostic runner)
  - results/commodity_fixed_selection_fold3.json (canonical results)

The 2026-12-26 strict-semantics addendum requires strict decrease (ties fail)
for c1/c2/f1/f2/f4/f5 while keeping F3's non-strict "uptick disappears" rule
(equality counts as no uptick). Classification must require F1/F2/F3/F4/F5
together, so a tie cannot yield "selection-induced".

This guard exercises the real helper functions with ties/increases, recomputes
the committed JSON strictly, pins the pre-registration SHA and locked grid,
checks the fixed-selection map and normal-vs-audit reproduction, and re-runs
the diagnostic to a temporary path (wall-clock elapsed_s excluded).

Read-only, committed fixtures/artifacts only; no profitability claim.
"""

import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
RUNNER = REPO_ROOT / "audit_commodity_fixed_selection.py"
PREREGISTRATION = (
    REPO_ROOT / "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md"
)
ADDENDUM = REPO_ROOT / "STRICT_SEMANTICS_ADDENDUM_COMMODITY_FOLD3.md"
CANONICAL_JSON = REPO_ROOT / "results" / "commodity_fixed_selection_fold3.json"
LOCKED_JSON = REPO_ROOT / "results" / "cross_asset_borrow_cost_realism.json"
REPORT = REPO_ROOT / "COMMODITY_FIXED_SELECTION_DIAGNOSTIC.md"
LEVELS = [0.0, 0.01, 0.03, 0.05]
EXPECTED_FIXED_SELECTION = {
    str(i): {"lookback": 63 if i < 2 else 126, "allow_short": True}
    for i in range(8)
}


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "audit_commodity_fixed_selection", RUNNER
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _row(sharpe, total_return, dsr_p=0.5, alpha_p=0.5):
    return {
        "sharpe_ratio": sharpe,
        "total_return": total_return,
        "deflated_sharpe_pvalue": dsr_p,
        "benchmark_alpha_pvalue": alpha_p,
    }


def _rows(sharpe_seq, return_seq, dsr_p=0.5, alpha_p=0.5):
    return [_row(s, r, dsr_p, alpha_p) for s, r in zip(sharpe_seq, return_seq)]


def _criteria(runner, sharpes, returns):
    return runner._criteria(_rows(sharpes, returns))


def _classify(runner, sharpes, returns):
    return runner._classification(_criteria(runner, sharpes, returns))


def test_strict_criteria_reject_ties_and_require_decline():
    runner = _load_runner()

    # Tie at 0.00 -> 0.01; remaining pairs strictly decline.
    c = _criteria(runner, [0.10, 0.10, 0.05, 0.04], [0.05, 0.05, 0.04, 0.03])
    assert c["c1_sharpe_monotonic_down"] is False
    assert c["c2_return_monotonic_down"] is False
    assert c["f1_fixed_sharpe_monotonic_down"] is False
    assert c["f2_fixed_return_monotonic_down"] is False
    assert c["f3_uptick_disappears"] is True  # equality = no uptick
    assert c["f4_remaining_pairs_decline"] is True
    assert c["f5_fixed_c1_pass"] is False
    assert _classify(runner, [0.10, 0.10, 0.05, 0.04], [0.05, 0.05, 0.04, 0.03]) != "selection-induced"

    # Tie at 0.01 -> 0.03; the uptick disappeared earlier but the sequence
    # is not strictly decreasing.
    c = _criteria(runner, [0.10, 0.09, 0.09, 0.04], [0.05, 0.04, 0.04, 0.03])
    assert c["c1_sharpe_monotonic_down"] is False
    assert c["f1_fixed_sharpe_monotonic_down"] is False
    assert c["f3_uptick_disappears"] is True
    assert c["f4_remaining_pairs_decline"] is False
    assert c["f5_fixed_c1_pass"] is False
    assert _classify(runner, [0.10, 0.09, 0.09, 0.04], [0.05, 0.04, 0.04, 0.03]) != "selection-induced"

    # Strictly decreasing Sharpe and total return: all criteria pass.
    c = _criteria(runner, [0.10, 0.09, 0.08, 0.04], [0.05, 0.04, 0.03, 0.01])
    assert c["c1_sharpe_monotonic_down"] is True
    assert c["c2_return_monotonic_down"] is True
    assert c["f1_fixed_sharpe_monotonic_down"] is True
    assert c["f2_fixed_return_monotonic_down"] is True
    assert c["f3_uptick_disappears"] is True
    assert c["f4_remaining_pairs_decline"] is True
    assert c["f5_fixed_c1_pass"] is True
    assert _classify(runner, [0.10, 0.09, 0.08, 0.04], [0.05, 0.04, 0.03, 0.01]) == "selection-induced"

    # Uptick persists at 0.00 -> 0.01.
    c = _criteria(runner, [0.10, 0.11, 0.09, 0.04], [0.05, 0.06, 0.04, 0.01])
    assert c["f3_uptick_disappears"] is False
    assert c["f1_fixed_sharpe_monotonic_down"] is False
    assert _classify(runner, [0.10, 0.11, 0.09, 0.04], [0.05, 0.06, 0.04, 0.01]) != "selection-induced"

    # Uptick disappears but a later pair rises: f3 alone must not classify.
    c = _criteria(runner, [0.10, 0.09, 0.095, 0.04], [0.05, 0.04, 0.039, 0.01])
    assert c["f3_uptick_disappears"] is True
    assert c["f1_fixed_sharpe_monotonic_down"] is False
    assert c["f4_remaining_pairs_decline"] is False
    assert _classify(runner, [0.10, 0.09, 0.095, 0.04], [0.05, 0.04, 0.039, 0.01]) != "selection-induced"

    # Strict Sharpe but a tie in total return: f2 must fail.
    c = _criteria(runner, [0.10, 0.09, 0.08, 0.04], [0.05, 0.05, 0.04, 0.01])
    assert c["c1_sharpe_monotonic_down"] is True
    assert c["f1_fixed_sharpe_monotonic_down"] is True
    assert c["c2_return_monotonic_down"] is False
    assert c["f2_fixed_return_monotonic_down"] is False
    assert _classify(runner, [0.10, 0.09, 0.08, 0.04], [0.05, 0.05, 0.04, 0.01]) != "selection-induced"


def test_committed_results_recompute_strictly():
    data = json.loads(CANONICAL_JSON.read_text())
    normal = [r for r in data["rows"] if r["mode"] == "normal"]
    fixed = [r for r in data["rows"] if r["mode"] == "fixed"]
    assert len(normal) == 4 and len(fixed) == 4
    assert [r["borrow_cost"] for r in normal] == LEVELS
    assert [r["borrow_cost"] for r in fixed] == LEVELS

    runner = _load_runner()
    assert runner._criteria(normal) == data["criteria_normal"]
    assert runner._criteria(fixed) == data["criteria_fixed"]

    fixed_sharpes = [r["sharpe_ratio"] for r in fixed]
    fixed_returns = [r["total_return"] for r in fixed]
    assert all(b < a for a, b in zip(fixed_sharpes, fixed_sharpes[1:]))
    assert all(b < a for a, b in zip(fixed_returns, fixed_returns[1:]))

    normal_sharpes = [r["sharpe_ratio"] for r in normal]
    assert normal_sharpes[1] > normal_sharpes[0]  # the audited uptick
    remaining = list(zip(normal_sharpes, normal_sharpes[1:]))[1:]
    assert all(b < a for a, b in remaining)

    assert data["classification"] == "selection-induced"
    assert data["criteria_fixed"]["f3_uptick_disappears"] is True
    assert data["criteria_fixed"]["f1_fixed_sharpe_monotonic_down"] is True
    assert data["criteria_fixed"]["f2_fixed_return_monotonic_down"] is True
    assert data["criteria_fixed"]["f4_remaining_pairs_decline"] is True
    assert data["criteria_fixed"]["f5_fixed_c1_pass"] is True
    assert data["criteria_fixed"]["c3_sharpe_positive_frictionless"] is False
    assert data["criteria_fixed"]["c4_dsr_pvalue_lt_0.10_all_levels"] is False
    assert data["criteria_fixed"]["c5_benchmark_alpha_pvalue_lt_0.05_all_levels"] is False


def test_committed_prereg_grid_and_fixed_selection():
    data = json.loads(CANONICAL_JSON.read_text())
    sha = hashlib.sha256(PREREGISTRATION.read_bytes()).hexdigest()
    assert data["pre_registration"]["sha256"] == sha
    assert data["pre_registration"]["path"] == (
        "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md"
    )

    grid = data["locked_grid"]
    assert grid["strategy"] == "time_series_momentum"
    assert grid["allow_short"] is True
    assert grid["lookback"] == [63, 126, 252]
    assert (grid["train_months"], grid["test_months"], grid["step_months"]) == (24, 12, 12)
    assert grid["panel_pricing"] == "book"
    assert grid["commission"] == 0.0002
    assert grid["slippage"] == 0.0001
    assert grid["borrow_cost_levels"] == LEVELS
    assert grid["funding_cost_levels"] == LEVELS
    assert grid["apply_deflation"] is True
    assert grid["validate_pit"] is True
    assert grid["panel_warmup"] is False
    assert grid["held_out_start"] is None
    assert grid["fixed_selection"] == EXPECTED_FIXED_SELECTION

    for row in data["rows"]:
        assert row["class"] == "commodity"
        assert row["fixture_dir"] == "commodity_real"
        assert row["n_symbols"] == 6
        assert row["n_periods"] == 8
        assert row["periods_with_position"] == 8
        assert row["point_in_time_passed"] is True
        assert row["periods_gross_book_gt_1"] == 0
        assert len(row["best_params_per_period"]) == 8

    normal = [r for r in data["rows"] if r["mode"] == "normal"]
    fixed = [r for r in data["rows"] if r["mode"] == "fixed"]
    frictionless = normal[0]["best_params_per_period"]
    assert frictionless == [EXPECTED_FIXED_SELECTION[str(i)] for i in range(8)]
    for row in fixed:
        assert row["best_params_per_period"] == [
            EXPECTED_FIXED_SELECTION[str(i)] for i in range(8)
        ]
    # Normal fold-3 selection is 126 at 0.00 and 63 at every cost level >= 0.01.
    for row in normal:
        fold3 = row["best_params_per_period"][3]
        expected = (
            {"lookback": 126, "allow_short": True}
            if row["borrow_cost"] == 0.0
            else {"lookback": 63, "allow_short": True}
        )
        assert fold3 == expected


def test_normal_rows_reproduce_locked_audit_commodity():
    data = json.loads(CANONICAL_JSON.read_text())
    locked = json.loads(LOCKED_JSON.read_text())
    locked_rows = {
        r["borrow_cost"]: r
        for r in locked["rows"]
        if r["class"] == "commodity"
    }
    assert set(locked_rows) == set(LEVELS)

    normal = [r for r in data["rows"] if r["mode"] == "normal"]
    for row in normal:
        ref = locked_rows[row["borrow_cost"]]
        for key in (
            "sharpe_ratio",
            "total_return",
            "deflated_sharpe_pvalue",
            "benchmark_alpha_pvalue",
        ):
            assert abs(float(row[key]) - float(ref[key])) < 1e-9
        assert row["best_params_per_period"] == ref["best_params_per_period"]
        assert row["n_periods"] == ref["n_periods"]

    assert locked_rows[0.0]["best_params_per_period"][3] == {
        "lookback": 126,
        "allow_short": True,
    }
    for level in (0.01, 0.03, 0.05):
        assert locked_rows[level]["best_params_per_period"][3] == {
            "lookback": 63,
            "allow_short": True,
        }


def test_runner_reproduces_committed_metrics():
    data = json.loads(CANONICAL_JSON.read_text())

    def strip(payload):
        payload = json.loads(json.dumps(payload))
        for row in payload["rows"]:
            row.pop("elapsed_s", None)
        return payload

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "repro.json"
        proc = subprocess.run(
            [sys.executable, str(RUNNER), "--output", str(out)],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 0, proc.stderr
        repro = json.loads(out.read_text())
        assert strip(repro) == strip(data)


def test_report_artifact_shas_match():
    report = REPORT.read_text()
    guarded = {
        "pre-registration": PREREGISTRATION,
        "runner": RUNNER,
        "results": CANONICAL_JSON,
        "addendum": ADDENDUM,
        "guard": Path(__file__),
    }
    for label, path in guarded.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest in report, f"report does not pin current {label} SHA-256 {digest}"


def test_addendum_and_report_reference_canonical_artifacts():
    addendum = ADDENDUM.read_text()
    lowered = addendum.lower()
    for phrase in ("strict", "tie", "f3", "selection-induced", "d72b85df"):
        assert phrase in lowered, f"addendum missing {phrase!r}"

    report = REPORT.read_text()
    assert "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md" in report
    assert "results/commodity_fixed_selection_fold3.json" in report
    assert "STRICT_SEMANTICS_ADDENDUM_COMMODITY_FOLD3.md" in report
    assert "test_commodity_fixed_selection_strict_monotonic_guard.py" in report


def _main():
    tests = [
        (name, obj)
        for name, obj in sorted(globals().items())
        if name.startswith("test_") and callable(obj)
    ]
    failures = 0
    for name, test in tests:
        try:
            test()
            print(f"PASS {name}")
        except Exception:
            failures += 1
            print(f"FAIL {name}")
            traceback.print_exc()
    print(f"\n{len(tests) - failures}/{len(tests)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(_main())