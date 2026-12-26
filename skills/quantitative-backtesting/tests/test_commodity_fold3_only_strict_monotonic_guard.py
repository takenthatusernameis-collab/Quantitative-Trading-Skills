#!/usr/bin/env python3
"""Regression guard for the commodity fold-3-only fixed-selection diagnostic.

Canonical artifacts:
  - FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md (locked pre-registration)
  - audit_commodity_fold3_only.py (diagnostic runner)
  - results/commodity_fixed_selection_fold3_only.json (canonical results)

The 2026-12-26 strict-semantics semantics require strict decrease (ties fail)
for c1/c2/f1/f2/f4/f5 while keeping F3's non-strict "uptick disappears" rule
(equality counts as no uptick). Classification must require F1/F2/F3/F4/F5
together, so a tie cannot yield "selection-induced".

This guard exercises the real helper functions with ties/increases, recomputes
the committed JSON strictly, pins the pre-registration/runner/artifact SHAs,
checks the fold-3-only fixed-selection map and the selection-stability
precondition (freely selected periods != 3 reproduce the frictionless
selection at every level; fold 3 is 126 at 0.00 and 63 at >= 0.01), and
verifies the fold-3-only fixed sequence equals the canonical all-period-fixed
sequence within 1e-9. It re-runs the diagnostic to a temporary path
(wall-clock elapsed_s excluded).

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
RUNNER = REPO_ROOT / "audit_commodity_fold3_only.py"
PREREGISTRATION = (
    REPO_ROOT / "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md"
)
CANONICAL_JSON = REPO_ROOT / "results" / "commodity_fixed_selection_fold3_only.json"
LOCKED_JSON = REPO_ROOT / "results" / "cross_asset_borrow_cost_realism.json"
LEVELS = [0.0, 0.01, 0.03, 0.05]
EXPECTED_PREREG_SHA = "44415b5ec739683463f8fdd3a98195aaf6499ea2657e4b0fcdde91b04d709df1"
EXPECTED_RUNNER_SHA = "20923d800b62ae2da95603d2d0412d4b8aefc61fb05521b89547a0545ea76880"
EXPECTED_ARTIFACT_SHA = "ce8d7978108ad8c12aa891ff00557ec3d4e4eb01047fd0d17894175896028915"
EXPECTED_FIXED_SELECTION = {"3": {"lookback": 126, "allow_short": True}}
FRICTIONLESS_SELECTION = {
    str(i): {"lookback": 63 if i < 2 else 126, "allow_short": True}
    for i in range(8)
}
CANONICAL_FIXED_SHARPES = [
    -0.28342510870866183,
    -0.31915076209153925,
    -0.39059175024533643,
    -0.46201812946234466,
]


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "audit_commodity_fold3_only", RUNNER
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
    assert fixed_sharpes == data["fixed_sharpes"]
    assert fixed_returns == data["fixed_returns"]

    normal_sharpes = [r["sharpe_ratio"] for r in normal]
    assert normal_sharpes[1] > normal_sharpes[0]  # the audited uptick present under free selection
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
    assert data["uptick_disappears"] is True

    # Fold-3-only fixed sequence equals the canonical all-period-fixed sequence
    # exactly (within 1e-9); deviation pinned by the runner.
    assert data["within_1e-9_of_canonical"] is True
    assert data["max_deviation_from_canonical_sharpe"] <= 1e-9
    assert all(abs(a - b) <= 1e-9 for a, b in zip(fixed_sharpes, CANONICAL_FIXED_SHARPES))
    canonical_fixed_returns = [
        -0.11339623204169968,
        -0.13212971500799964,
        -0.16841881206143916,
        -0.20319212049644686,
    ]
    assert all(abs(a - b) <= 1e-9 for a, b in zip(fixed_returns, canonical_fixed_returns))


def test_committed_prereg_grid_and_fixed_selection():
    data = json.loads(CANONICAL_JSON.read_text())
    sha = hashlib.sha256(PREREGISTRATION.read_bytes()).hexdigest()
    assert sha == EXPECTED_PREREG_SHA, f"pre-registration SHA changed: {sha}"
    assert data["pre_registration"]["sha256"] == sha
    assert data["pre_registration"]["path"] == (
        "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md"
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
    assert grid["fold_3_only"] is True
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
    # Selection-stability precondition: freely selected periods != 3 reproduce
    # the frictionless selection at every level; fold 3 follows the locked
    # audit pattern (126 at 0.00, 63 at >= 0.01).
    for row in normal:
        bpp = row["best_params_per_period"]
        level = row["borrow_cost"]
        for i in range(8):
            if i == 3:
                expected = (
                    {"lookback": 126, "allow_short": True}
                    if level == 0.0
                    else {"lookback": 63, "allow_short": True}
                )
            else:
                expected = FRICTIONLESS_SELECTION[str(i)]
            assert bpp[i] == expected, (
                f"level {level}: period {i} selection {bpp[i]} != expected {expected}"
            )
    # Fixed rows pin fold 3 at 126 at every level; other periods free == frictionless.
    for row in fixed:
        bpp = row["best_params_per_period"]
        assert bpp[3] == {"lookback": 126, "allow_short": True}
        for i in range(8):
            if i != 3:
                assert bpp[i] == FRICTIONLESS_SELECTION[str(i)]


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


def test_fold3_only_equals_canonical_all_period_fixed():
    data = json.loads(CANONICAL_JSON.read_text())
    canonical = json.loads(
        (REPO_ROOT / "results" / "commodity_fixed_selection_fold3.json").read_text()
    )
    canonical_fixed = [r for r in canonical["rows"] if r["mode"] == "fixed"]
    fixed = [r for r in data["rows"] if r["mode"] == "fixed"]
    for a, b in zip(fixed, canonical_fixed):
        assert abs(a["sharpe_ratio"] - b["sharpe_ratio"]) <= 1e-9
        assert abs(a["total_return"] - b["total_return"]) <= 1e-9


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


def test_artifact_shas_pinned():
    guarded = {
        "pre-registration": PREREGISTRATION,
        "runner": RUNNER,
        "results": CANONICAL_JSON,
        "guard": Path(__file__),
    }
    expected = {
        "pre-registration": EXPECTED_PREREG_SHA,
        "runner": EXPECTED_RUNNER_SHA,
        "results": EXPECTED_ARTIFACT_SHA,
    }
    for label, path in guarded.items():
        if label == "guard":
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == expected[label], (
            f"{label} SHA {digest} != pinned {expected[label]}"
        )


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
