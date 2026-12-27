#!/usr/bin/env python3
"""Regression guard for the commodity fold-3 pin-sensitivity diagnostic.

Canonical artifacts:
  - FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md (locked pre-registration)
  - audit_commodity_fold3_pin_sensitivity.py (diagnostic runner)
  - results/commodity_fixed_selection_fold3_pin_sensitivity.json (canonical results)

The 2026-12-26 strict-semantics semantics require strict decrease (ties fail)
for c1/c2/f1/f2/f4/f5 while keeping F3's non-strict "uptick disappears" rule
(equality counts as no uptick). Classification must require F1/F2/F3/F4/F5
together, so a tie cannot yield "selection-induced".

This guard exercises the real helper functions with ties/increases, recomputes
the committed JSON strictly, pins the pre-registration/runner/artifact SHAs,
checks the fold-3 pin structure (63 / 126 / 252) and the selection-stability
precondition (freely selected periods != 3 reproduce the frictionless
selection at every level; normal rows reproduce the locked audit pattern
fold 3 = 126 at 0.00 -> 63 at >= 0.01), and verifies the pin-126 fixed
sequence equals the fold-3-only canonical all-period-fixed sequence within
1e-9. It re-runs the diagnostic to a temporary path (wall-clock elapsed_s
excluded).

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
RUNNER = REPO_ROOT / "audit_commodity_fold3_pin_sensitivity.py"
PREREGISTRATION = (
    REPO_ROOT / "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md"
)
CANONICAL_JSON = (
    REPO_ROOT / "results" / "commodity_fixed_selection_fold3_pin_sensitivity.json"
)
FOLD3_ONLY_CANONICAL = REPO_ROOT / "results" / "commodity_fixed_selection_fold3_only.json"
LOCKED_JSON = REPO_ROOT / "results" / "cross_asset_borrow_cost_realism.json"
LEVELS = [0.0, 0.01, 0.03, 0.05]
PINS = [63, 126, 252]
EXPECTED_PREREG_SHA = "99151388ae093784b033c7de55ab22103ff570e0dff0fb3341d60ceaf29642b1"
EXPECTED_RUNNER_SHA = "3881011c1e5b9a660f0260727fb07cdde32d00ea3eccb5402e776d2c0d30105b"
EXPECTED_ARTIFACT_SHA = "63ee8252265c5726acb1caab5e2fa311162286b9ccbb9a1f9338344b370f1028"
FRICTIONLESS_SELECTION = {
    str(i): {"lookback": 63 if i < 2 else 126, "allow_short": True}
    for i in range(8)
}
FOLD3_ONLY_CANONICAL_FIXED_SHARPES = [
    -0.28342510870866183,
    -0.31915076209153925,
    -0.39059175024533643,
    -0.46201812946234466,
]


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "audit_commodity_fold3_pin_sensitivity", RUNNER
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
    dsr = [0.5] * len(sharpes)
    alpha = [0.5] * len(sharpes)
    return runner._criteria(sharpes, returns, dsr, alpha)


def _classify(runner, sharpes, returns):
    dsr = [0.5] * len(sharpes)
    alpha = [0.5] * len(sharpes)
    return runner._classification(runner._criteria(sharpes, returns, dsr, alpha))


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


def test_committed_results_structure():
    data = json.loads(CANONICAL_JSON.read_text())
    assert data["diagnostic"] == "commodity_fixed_selection_fold3_pin_sensitivity"
    assert data["selection_stability_precondition"] is True
    assert data["locked_audit_pattern_reproduced"] is True
    assert set(data["per_pin"].keys()) == {str(p) for p in PINS}
    assert data["normal_sharpes"][1] > data["normal_sharpes"][0]  # audited uptick under free selection

    for pin_key, entry in data["per_pin"].items():
        assert len(entry["fixed_sharpes"]) == 4
        assert len(entry["fixed_returns"]) == 4
        assert set(entry["criteria_fixed"].keys()) >= {
            "f1_fixed_sharpe_monotonic_down",
            "f2_fixed_return_monotonic_down",
            "f3_uptick_disappears",
            "f4_remaining_pairs_decline",
            "f5_fixed_c1_pass",
        }
        assert entry["classification"] in ("selection-induced", "genuine-finite-sample-or-cost-model")
        assert entry["uptick_disappears"] == entry["criteria_fixed"]["f3_uptick_disappears"]

    assert set(data["classification_by_pin"].keys()) == {str(p) for p in PINS}
    assert set(data["uptick_disappears_by_pin"].keys()) == {str(p) for p in PINS}

    rows = data["rows"]
    normal = [r for r in rows if r["mode"] == "normal"]
    fixed = [r for r in rows if r["mode"] == "fixed"]
    assert len(normal) == 4
    assert len(fixed) == 12  # 3 pins x 4 levels
    assert {r["pin"] for r in fixed} == {63, 126, 252}
    assert all(r["pin"] is None for r in normal)
    assert [r["borrow_cost"] for r in normal] == LEVELS


def test_selection_stability_and_audit_pattern():
    data = json.loads(CANONICAL_JSON.read_text())
    normal = [r for r in data["rows"] if r["mode"] == "normal"]
    # Freely selected periods != 3 reproduce the frictionless selection at
    # every level; fold 3 follows the locked audit pattern.
    audit_pattern = {
        0.0: {"lookback": 126, "allow_short": True},
        0.01: {"lookback": 63, "allow_short": True},
        0.03: {"lookback": 63, "allow_short": True},
        0.05: {"lookback": 63, "allow_short": True},
    }
    for row in normal:
        bpp = row["best_params_per_period"]
        level = row["borrow_cost"]
        assert len(bpp) == 8
        for i in range(8):
            expected = (
                audit_pattern[level] if i == 3 else FRICTIONLESS_SELECTION[str(i)]
            )
            assert bpp[i] == expected, (
                f"level {level}: period {i} selection {bpp[i]} != expected {expected}"
            )


def test_pin126_equals_fold3_only_canonical():
    data = json.loads(CANONICAL_JSON.read_text())
    entry = data["per_pin"]["126"]
    assert entry["within_1e-9_of_fold3_only_canonical"] is True
    assert entry["max_deviation_from_fold3_only_canonical_sharpe"] <= 1e-9
    assert all(
        abs(a - b) <= 1e-9
        for a, b in zip(entry["fixed_sharpes"], FOLD3_ONLY_CANONICAL_FIXED_SHARPES)
    )
    # Cross-check against the committed fold-3-only artifact directly.
    fold3_only = json.loads(FOLD3_ONLY_CANONICAL.read_text())
    fold3_only_fixed = [r for r in fold3_only["rows"] if r["mode"] == "fixed"]
    fold3_only_sharpes = [r["sharpe_ratio"] for r in fold3_only_fixed]
    assert all(
        abs(a - b) <= 1e-9
        for a, b in zip(entry["fixed_sharpes"], fold3_only_sharpes)
    )


def test_committed_prereg_grid_and_pins():
    data = json.loads(CANONICAL_JSON.read_text())
    sha = hashlib.sha256(PREREGISTRATION.read_bytes()).hexdigest()
    assert sha == EXPECTED_PREREG_SHA, f"pre-registration SHA changed: {sha}"
    assert data["pre_registration"]["sha256"] == sha
    assert data["pre_registration"]["path"] == (
        "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md"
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
    assert grid["fold_3_pins"] == PINS
    for pin in PINS:
        assert grid["fixed_selection"][str(pin)] == {
            "lookback": pin,
            "allow_short": True,
        }

    for row in data["rows"]:
        assert row["class"] == "commodity"
        assert row["fixture_dir"] == "commodity_real"
        assert row["n_symbols"] == 6
        assert row["n_periods"] == 8
        assert row["periods_with_position"] in (7, 8)
        assert row["point_in_time_passed"] is True
        assert len(row["best_params_per_period"]) == 8


def test_runner_reproduces_committed_metrics():
    data = json.loads(CANONICAL_JSON.read_text())

    def strip(payload):
        payload = json.loads(json.dumps(payload))
        for row in payload["rows"]:
            row.pop("elapsed_s", None)
        for row in payload.get("normal_rows", []):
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
