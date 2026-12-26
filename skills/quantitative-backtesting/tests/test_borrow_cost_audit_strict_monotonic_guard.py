#!/usr/bin/env python3
"""Regression guard for strict monotonicity in the cross-asset borrow-cost audit.

The pre-registration requires net OOS Sharpe and total return to *decrease* at
every adjacent borrow/funding cost level. The committed runner originally used a
non-strict ``>=`` comparison, so an equal adjacent value would have passed the
directional claim. This guard exercises the real ``_criteria`` helper with ties
and increases, and recomputes the committed JSON verdicts from its rows using
strict ``<``.

Read-only, committed fixtures/artifacts only; no profitability claim.
"""

import hashlib
import importlib.util
import json
import re
import sys
import traceback
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
AUDIT_RUNNER = REPO_ROOT / "audit_cross_asset_borrow_cost_realism.py"
AUDIT_JSON = REPO_ROOT / "results" / "cross_asset_borrow_cost_realism.json"
AUDIT_DOC = REPO_ROOT / "AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md"
PREREGISTRATION = (
    REPO_ROOT
    / "NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md"
)


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "audit_cross_asset_borrow_cost_realism", AUDIT_RUNNER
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


def _strict_decreases(values):
    return all(b < a for a, b in zip(values, values[1:]))


def test_strict_sharpe_rejects_tie():
    runner = _load_runner()
    criteria = runner._criteria(_rows([0.10, 0.10], [0.05, 0.04]))
    assert criteria["c1_sharpe_monotonic_down"] is False, (
        "equal adjacent Sharpe must fail strict monotonic decrease"
    )
    assert criteria["c2_return_monotonic_down"] is True


def test_strict_sharpe_rejects_increase():
    runner = _load_runner()
    criteria = runner._criteria(_rows([0.10, 0.1000001], [0.05, 0.04]))
    assert criteria["c1_sharpe_monotonic_down"] is False
    assert criteria["c2_return_monotonic_down"] is True


def test_strict_sharpe_accepts_decrease():
    runner = _load_runner()
    criteria = runner._criteria(_rows([0.20, 0.10, 0.05], [0.05, 0.04, 0.03]))
    assert criteria["c1_sharpe_monotonic_down"] is True
    assert criteria["c2_return_monotonic_down"] is True


def test_strict_return_rejects_tie_and_increase():
    runner = _load_runner()
    tied = runner._criteria(_rows([0.20, 0.10], [0.05, 0.05]))
    assert tied["c2_return_monotonic_down"] is False
    assert tied["c1_sharpe_monotonic_down"] is True

    increased = runner._criteria(_rows([0.20, 0.10], [0.05, 0.0500001]))
    assert increased["c2_return_monotonic_down"] is False


def test_thresholds_are_strict():
    runner = _load_runner()
    boundary = _rows([0.10, 0.05], [0.05, 0.04], dsr_p=0.10, alpha_p=0.05)
    criteria = runner._criteria(boundary)
    assert criteria["c4_dsr_pvalue_lt_0.10_all_levels"] is False
    assert criteria["c5_benchmark_alpha_pvalue_lt_0.05_all_levels"] is False

    just_inside = _rows([0.10, 0.05], [0.05, 0.04], dsr_p=0.0999, alpha_p=0.0499)
    criteria = runner._criteria(just_inside)
    assert criteria["c4_dsr_pvalue_lt_0.10_all_levels"] is True
    assert criteria["c5_benchmark_alpha_pvalue_lt_0.05_all_levels"] is True


def test_committed_json_verdicts_match_strict_recomputation():
    data = json.loads(AUDIT_JSON.read_text())
    rows = data["rows"]
    by_class = {}
    for row in rows:
        by_class.setdefault(row["class"], []).append(row)

    assert len(rows) == 24
    assert set(by_class) == {
        "futures",
        "fx",
        "commodity",
        "sector_etf",
        "index_etf",
        "largecap_single_name",
    }

    directional = []
    for cls, class_rows in by_class.items():
        class_rows.sort(key=lambda r: float(r["borrow_cost"]))
        assert len(class_rows) == 4
        sharpes = [r["sharpe_ratio"] for r in class_rows]
        returns = [r["total_return"] for r in class_rows]
        assert not any(b == a for a, b in zip(sharpes, sharpes[1:])), (
            f"{cls}: committed Sharpe contains an adjacent tie"
        )
        assert not any(b == a for a, b in zip(returns, returns[1:])), (
            f"{cls}: committed total return contains an adjacent tie"
        )

        c1 = _strict_decreases(sharpes)
        c2 = _strict_decreases(returns)
        stored = data["criteria_by_class"][cls]
        assert stored["c1_sharpe_monotonic_down"] is c1, cls
        assert stored["c2_return_monotonic_down"] is c2, cls
        if c1 and c2:
            directional.append(cls)

    assert data["directional_claim_pass_classes"] == directional or (
        set(data["directional_claim_pass_classes"]) == set(directional)
        and len(data["directional_claim_pass_classes"]) == len(directional)
    )
    assert data["criteria_by_class"]["commodity"]["c1_sharpe_monotonic_down"] is False
    assert set(directional) == {
        "futures",
        "fx",
        "sector_etf",
        "index_etf",
        "largecap_single_name",
    }


def test_doc_hashes_match_artifacts():
    doc = AUDIT_DOC.read_text()

    def doc_sha(label):
        pattern = re.compile(r"^\*\*" + re.escape(label) + r":\*\*.*sha256 `([0-9a-f]{64})`", re.M)
        match = pattern.search(doc)
        assert match, f"AUDIT doc is missing a {label} sha256"
        return match.group(1)

    assert doc_sha("Pre-registration") == hashlib.sha256(
        PREREGISTRATION.read_bytes()
    ).hexdigest()
    assert doc_sha("Runner") == hashlib.sha256(
        AUDIT_RUNNER.read_bytes()
    ).hexdigest()
    assert doc_sha("Raw results") == hashlib.sha256(
        AUDIT_JSON.read_bytes()
    ).hexdigest()


def test_runner_source_has_no_non_strict_comparison():
    source = AUDIT_RUNNER.read_text()
    assert 'a["sharpe_ratio"] >= b["sharpe_ratio"]' not in source
    assert 'a["total_return"] >= b["total_return"]' not in source


TEST_REGISTRY = [
    ("strict_sharpe_rejects_tie", test_strict_sharpe_rejects_tie),
    ("strict_sharpe_rejects_increase", test_strict_sharpe_rejects_increase),
    ("strict_sharpe_accepts_decrease", test_strict_sharpe_accepts_decrease),
    ("strict_return_rejects_tie_and_increase", test_strict_return_rejects_tie_and_increase),
    ("thresholds_are_strict", test_thresholds_are_strict),
    ("committed_json_verdicts_match_strict_recomputation", test_committed_json_verdicts_match_strict_recomputation),
    ("doc_hashes_match_artifacts", test_doc_hashes_match_artifacts),
    ("runner_source_has_no_non_strict_comparison", test_runner_source_has_no_non_strict_comparison),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            traceback.print_exc()
            print(f"FAIL  {name}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())