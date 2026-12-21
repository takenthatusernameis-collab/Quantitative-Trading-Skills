#!/usr/bin/env python3
"""Regression guard: locked normalized-book TSMOM capacity artifacts.

The REGENERATION_PLAN regenerated every committed TSMOM
``walk_forward_summary.json`` from stale raw-unit values
(capacity_book ≈ 3,182,491 / oos_sharpe ≈ 1.0883) to book-normalized values
(current committed max: capacity_book 11,682,341.15, oos_sharpe 0.8992).

This guard fails if any committed artifact regresses into the stale raw-unit
band, so a future overwrite or regeneration cannot silently reintroduce stale
raw-unit TSMOM capacity artifacts.

Artifacts are discovered dynamically: every committed
``*tsmom*/walk_forward_summary.json`` and
``*time_series_momentum*/walk_forward_summary.json`` under
``skills/quantitative-backtesting/``.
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

# Tolerance: catch the stale base value exactly without flagging legitimate
# normalized values (9,547,472.26 / 11,682,341.15 / ... / None).
REL_TOL = 1e-3
ABS_TOL = 1.0


def _discovered_artifacts():
    patterns = ("*tsmom*/walk_forward_summary.json",
                "*time_series_momentum*/walk_forward_summary.json")
    found = []
    for pattern in patterns:
        found.extend(SKILLS_DIR.rglob(pattern))
    return sorted(set(found))


def _load_summary(path):
    data = json.loads(path.read_text())
    summary = data.get("summary")
    if not isinstance(summary, dict):
        raise AssertionError(f"{path}: missing top-level 'summary' object")
    return summary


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


def test_artifacts_discovered():
    artifacts = _discovered_artifacts()
    assert len(artifacts) > 0, (
        "no *tsmom*/walk_forward_summary.json or "
        "*time_series_momentum*/walk_forward_summary.json artifacts discovered"
    )


def test_no_stale_raw_unit_capacity_book():
    violations = []
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        value = summary.get("capacity_book")
        if _is_stale_capacity_book(value):
            violations.append((str(path), value))
    assert not violations, (
        f"{len(violations)} artifact(s) carry stale raw-unit capacity_book "
        f"(≈{STALE_CAPACITY_BOOK:,}):\n"
        + "\n".join(f"  {p}: {v!r}" for p, v in violations)
    )


def test_no_stale_raw_unit_oos_sharpe():
    violations = []
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        value = summary.get("oos_sharpe")
        if _is_stale_oos_sharpe(value):
            violations.append((str(path), value))
    assert not violations, (
        f"{len(violations)} artifact(s) carry stale raw-unit oos_sharpe "
        f"(≈{STALE_OOS_SHARPE}):\n"
        + "\n".join(f"  {p}: {v!r}" for p, v in violations)
    )


def test_all_artifacts_normalized():
    """Positive assertion: every artifact is normalized (current state)."""
    for path in _discovered_artifacts():
        summary = _load_summary(path)
        capacity_book = summary.get("capacity_book")
        oos_sharpe = summary.get("oos_sharpe")
        assert not _is_stale_capacity_book(capacity_book), (
            f"{path}: capacity_book {capacity_book!r} is stale raw-unit"
        )
        assert not _is_stale_oos_sharpe(oos_sharpe), (
            f"{path}: oos_sharpe {oos_sharpe!r} is stale raw-unit"
        )


TEST_REGISTRY = [
    ("artifacts_discovered", test_artifacts_discovered),
    ("no_stale_raw_unit_capacity_book", test_no_stale_raw_unit_capacity_book),
    ("no_stale_raw_unit_oos_sharpe", test_no_stale_raw_unit_oos_sharpe),
    ("all_artifacts_normalized", test_all_artifacts_normalized),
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
