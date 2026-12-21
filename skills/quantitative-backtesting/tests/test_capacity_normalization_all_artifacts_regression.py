#!/usr/bin/env python3
"""Regression guard: no capacity-bearing results artifact carries stale raw-unit values.

The REGENERATION_PLAN regenerated every committed TSMOM capacity artifact from
stale raw-unit values (capacity_book ≈ 3,182,491 / oos_sharpe ≈ 1.0883) to
book-normalized values. The existing guards cover the *tsmom* /
*time_series_momentum* ``walk_forward_summary.json`` artifacts and
``capacity_sensitivity.json``, but the remaining top-level
``results_*/walk_forward_summary.json`` artifacts (e.g.
``results_dual_momentum``, ``results_cross_sectional_book``) are capacity-bearing
yet unguarded.

This guard fails if any committed results artifact regresses into the stale
raw-unit band, so a future overwrite or regeneration cannot silently reintroduce
stale raw-unit capacity figures into any results directory.

Discovery covers every results_*/**/walk_forward_summary.json artifact (nested
directories included), which is the full set of 42 capacity-bearing artifacts
listed in the REGENERATION_PLAN coverage audit. The count is pinned at 42 so a
silently-missed directory fails this guard rather than an incomplete glob.

Run with: python3 skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py
"""

import json
import math
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent

# Stale raw-unit baseline (pre-regeneration), per REGENERATION_PLAN §9.
STALE_CAPACITY_BOOK = 3_182_491.0
STALE_OOS_SHARPE = 1.0883

REL_TOL = 1e-3
ABS_TOL = 1.0


def _is_stale_capacity_book(value):
    if value is None:
        return False
    if not isinstance(value, (int, float)):
        return True
    return math.isclose(float(value), STALE_CAPACITY_BOOK,
                        rel_tol=REL_TOL, abs_tol=ABS_TOL)


def _is_stale_oos_sharpe(value):
    if value is None:
        return False
    if not isinstance(value, (int, float)):
        return True
    return math.isclose(float(value), STALE_OOS_SHARPE,
                        rel_tol=REL_TOL, abs_tol=1e-6)


EXPECTED_ARTIFACT_COUNT = 42


def _discovered_artifacts():
    found = []
    for path in SKILLS_DIR.rglob("results_*/**/walk_forward_summary.json"):
        found.append(path)
    return sorted(set(found))


def _load_summary(path):
    data = json.loads(path.read_text())
    if not isinstance(data, dict):
        raise AssertionError(f"{path}: top level must be an object")
    summary = data.get("summary")
    if not isinstance(summary, dict):
        raise AssertionError(f"{path}: missing top-level 'summary' object")
    return summary


def test_artifacts_discovered():
    artifacts = _discovered_artifacts()
    assert len(artifacts) == EXPECTED_ARTIFACT_COUNT, (
        f"expected {EXPECTED_ARTIFACT_COUNT} results_*/**/walk_forward_summary.json "
        f"artifacts, discovered {len(artifacts)}: "
        + "\n".join(f"  {p.relative_to(SKILLS_DIR)}" for p in artifacts)
    )


def test_no_stale_raw_unit_capacity_book():
    violations = []
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        value = summary.get("capacity_book")
        if _is_stale_capacity_book(value):
            violations.append((str(path.relative_to(SKILLS_DIR)), value))
    assert not violations, (
        f"{len(violations)} artifact(s) carry stale raw-unit capacity_book "
        f"(≈{STALE_CAPACITY_BOOK:,}):\n"
        + "\n".join(f"  {rel}: {v!r}" for rel, v in violations)
    )


def test_no_stale_raw_unit_oos_sharpe():
    violations = []
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        value = summary.get("oos_sharpe")
        if _is_stale_oos_sharpe(value):
            violations.append((str(path.relative_to(SKILLS_DIR)), value))
    assert not violations, (
        f"{len(violations)} artifact(s) carry stale raw-unit oos_sharpe "
        f"(≈{STALE_OOS_SHARPE}):\n"
        + "\n".join(f"  {rel}: {v!r}" for rel, v in violations)
    )


def test_all_capacity_values_are_non_stale():
    """Positive assertion: every discovered artifact is free of the stale band."""
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        assert not _is_stale_capacity_book(summary.get("capacity_book")), (
            f"{path.relative_to(SKILLS_DIR)}: capacity_book "
            f"{summary.get('capacity_book')!r} is stale raw-unit"
        )
        assert not _is_stale_oos_sharpe(summary.get("oos_sharpe")), (
            f"{path.relative_to(SKILLS_DIR)}: oos_sharpe "
            f"{summary.get('oos_sharpe')!r} is stale raw-unit"
        )


TEST_REGISTRY = [
    ("artifacts_discovered", test_artifacts_discovered),
    ("no_stale_raw_unit_capacity_book", test_no_stale_raw_unit_capacity_book),
    ("no_stale_raw_unit_oos_sharpe", test_no_stale_raw_unit_oos_sharpe),
    ("all_capacity_values_are_non_stale", test_all_capacity_values_are_non_stale),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
