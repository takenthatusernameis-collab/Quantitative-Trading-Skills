#!/usr/bin/env python3
"""Negative-control validation of the dimension-attribution diagnostic.

Validates that `classify_dimension_attribution` (the pure decision rule in
`cross_asset_tsmom_backtest_dimension_attribution.py`) correctly distinguishes
a genuine estimator-only / joint-reparameterization artifact from two
real-response mechanisms the diagnostic must NOT mistake for one:

  (a) cap binding        - max_impact changes the held book/ADV (nonzero book
                           component, broken book scaling) -> not estimator-only
  (b) ADV growth         - ADV differs across arms (nonzero ADV component /
                           nonzero ADV spread) -> not estimator-only
  (c) coef-only cost     - book/ADV zero, max-only Sharpe delta zero, coef-only
                           nonzero -> joint_reparameterization_threshold_artifact

The diagnostic's classification logic cannot be exercised on fully independent
synthetic records through its existing CLI because several checks hardcode the
real committed values (e.g. the largecap coef-only Sharpe delta, the committed
decomposition record, the committed verdicts). Per the handoff, the smallest
refactor isolates the decision rule into this testable pure function. The real
CLI outputs remain byte-for-byte identical (existing guard unchanged).

Fixture -> diagnostic branch table:

| Fixture | Scenario | book_component | adv_component/spread | max-only Sharpe delta | Expected classification | Expected branch |
|---|---|---|---|---|---|---|
| coef_only_constant_adv | (c) coef-only cost | 0 | 0 / 0 | 0 | joint_reparameterization_threshold_artifact | estimator_only |
| cap_binding            | (a) cap binding   | nonzero | 0 / 0 | 0 | unresolved | cap_binding |
| adv_growth             | (b) ADV growth    | 0 | nonzero / nonzero | 0 | unresolved | adv_growth |

The guard reads committed records only for the fidelity check; it does not
re-run the backtest, change any committed verdict/threshold/grid/fixture/
engine/CLI default, or assert profitability. Stdlib-only and pytest-compatible.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DIAGNOSTIC = (
    REPO_ROOT
    / "skills"
    / "quantitative-backtesting"
    / "examples"
    / "cross_asset_tsmom_backtest_dimension_attribution.py"
)
ATTRIBUTION_RECORD = (
    REPO_ROOT
    / "results"
    / "cross_asset_tsmom_backtest_dimension_attribution"
    / "record.json"
)

REL_TOL = 1e-12
ABS_TOL = 1e-6


def _load(path: Path) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# Load the pure decision rule from the diagnostic without executing its main().
_spec = importlib.util.spec_from_file_location(
    "cross_asset_tsmom_backtest_dimension_attribution", DIAGNOSTIC
)
_diagnostic = importlib.util.module_from_spec(_spec)  # type: ignore[attr-defined]
_spec.loader.exec_module(_diagnostic)  # type: ignore[union-attr]
classify_dimension_attribution = _diagnostic.classify_dimension_attribution


def _real_evidence() -> dict:
    """Evidence reconstructed from the committed attribution record (fidelity)."""
    record = _load(ATTRIBUTION_RECORD)
    finding = record["finding"]
    recomputed = record["prior_decomposition_cross_check"]["recomputed"]
    sharpe = record["sharpe_attribution"]["per_class"]["largecap"]["sharpe_deltas"]
    held = record["held_book_adv"]["per_class"]["largecap"]
    rectangle = held["largecap_rectangle"] or {}
    return {
        "dimension_isolation_ok": True,
        "sequential_ok": record["checks"]["d3_sequential_reconciliation"],
        "fixed_record_ok": record["checks"]["d8_fixed_record_consistency"],
        "decomposition_ok": record["checks"]["d9_prior_decomposition_cross_check"],
        "verdicts_ok": record["checks"]["d10_committed_verdict_unchanged"],
        "coef_factor": finding["dimension_factors"]["coef"],
        "max_impact_factor": finding["dimension_factors"]["max_impact"],
        "total_factor": finding["dimension_factors"]["total"],
        "book_component": recomputed["book_component"],
        "adv_component": recomputed["adv_component"],
        "max_only_sharpe_delta": sharpe["max_only_at_coef_0.05"],
        "adv_relative_spread": held["adv_notional_relative_spread"],
        "would_support_pattern": "joint_only",
        "book_scaling_ok": bool(rectangle.get("scaling_ok", False)),
    }


def _base_evidence() -> dict:
    """Estimator-only evidence: coef-only cost with constant book/ADV."""
    return {
        "dimension_isolation_ok": True,
        "sequential_ok": True,
        "fixed_record_ok": True,
        "decomposition_ok": True,
        "verdicts_ok": True,
        "coef_factor": 2.0,
        "max_impact_factor": 2.0,
        "total_factor": 4.0,
        "book_component": 0.0,
        "adv_component": 0.0,
        "max_only_sharpe_delta": 0.0,
        "adv_relative_spread": 0.0,
        "would_support_pattern": "joint_only",
        "book_scaling_ok": True,
    }


def test_coef_only_constant_adv_is_estimator_only() -> None:
    """Fixture (c): pure coef-only cost, constant ADV -> estimator_only artifact."""
    result = classify_dimension_attribution(_base_evidence())
    assert result["classification"] == "joint_reparameterization_threshold_artifact"
    assert result["branch"] == "estimator_only"
    assert result["is_artifact"] is True
    assert result["reasons"] == []


def test_cap_binding_is_not_estimator_only() -> None:
    """Fixture (a): cap binding (nonzero book component, broken scaling) -> cap_binding."""
    evidence = dict(_base_evidence())
    evidence["book_component"] = 1_000_000.0
    evidence["book_scaling_ok"] = False
    result = classify_dimension_attribution(evidence)
    assert result["classification"] == "unresolved"
    assert result["branch"] == "cap_binding"
    assert result["is_artifact"] is False
    assert any("book component" in r for r in result["reasons"])


def test_adv_growth_is_not_estimator_only() -> None:
    """Fixture (b): ADV growth (nonzero ADV component/spread) -> adv_growth."""
    evidence = dict(_base_evidence())
    evidence["adv_component"] = 1_000_000.0
    evidence["adv_relative_spread"] = 0.05
    result = classify_dimension_attribution(evidence)
    assert result["classification"] == "unresolved"
    assert result["branch"] == "adv_growth"
    assert result["is_artifact"] is False
    assert any("ADV" in r for r in result["reasons"])


def test_pure_function_matches_real_record() -> None:
    """Fidelity: evidence reconstructed from the committed record -> estimator_only."""
    result = classify_dimension_attribution(_real_evidence())
    assert result["classification"] == "joint_reparameterization_threshold_artifact"
    assert result["branch"] == "estimator_only"
    assert result["is_artifact"] is True
    assert result["reasons"] == []
    # Cross-check against the real CLI output on the committed record.
    record = _load(ATTRIBUTION_RECORD)
    assert record["finding"]["classification"] == result["classification"]


def test_max_impact_sharpe_response_is_cap_binding() -> None:
    """A nonzero max-impact-only Sharpe delta is a real response, not estimator-only."""
    evidence = dict(_base_evidence())
    evidence["max_only_sharpe_delta"] = 0.001
    result = classify_dimension_attribution(evidence)
    assert result["classification"] == "unresolved"
    assert result["branch"] == "cap_binding"


def test_single_dimension_would_support_is_not_estimator_only() -> None:
    """would-support driven by a single dimension -> not a joint artifact."""
    evidence = dict(_base_evidence())
    evidence["would_support_pattern"] = "single_dimension"
    result = classify_dimension_attribution(evidence)
    assert result["classification"] == "unresolved"
    assert result["branch"] == "estimator_only"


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
