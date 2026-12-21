#!/usr/bin/env python3
"""Regression guard: locked normalized-book values in ``capacity_sensitivity.json``.

The REGENERATION_PLAN regenerated every committed TSMOM capacity artifact from
stale raw-unit values (capacity_book ≈ 3,182,491 / oos_sharpe ≈ 1.0883) to
book-normalized values. ``results_capacity/capacity_sensitivity.json`` carries
the cross-check TSMOM coeff sweep (0.5/1.0/2.0/5.0) plus the CSMOM and dual
momentum blocks; session 333 confirmed all 4 TSMOM points match independent
fresh regenerations exactly and the file did not need regeneration.

This guard fails if any committed point regresses into the stale raw-unit band,
so a future overwrite or regeneration cannot silently reintroduce stale raw-unit
capacity figures into the cross-check file.

Run with: python3 skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py
"""

import json
import math
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
JSON_PATH = SKILLS_DIR / "results_capacity" / "capacity_sensitivity.json"

# Stale raw-unit baseline (pre-regeneration), per REGENERATION_PLAN §9.
STALE_CAPACITY_BOOK = 3_182_491.0
STALE_OOS_SHARPE = 1.0883

REL_TOL = 1e-3
ABS_TOL = 1.0

EXPECTED_STRATEGIES = (
    "cross_sectional_momentum",
    "dual_momentum",
    "time_series_momentum",
)
EXPECTED_COEFFS = (0.5, 1.0, 2.0, 5.0)


def _load():
    with open(JSON_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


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


def test_file_loads_and_has_expected_blocks():
    data = _load()
    assert isinstance(data, dict), "capacity_sensitivity.json top level must be an object"
    assert "strategies" in data and isinstance(data["strategies"], dict)
    for name in EXPECTED_STRATEGIES:
        assert name in data["strategies"], f"missing strategy block {name}"
        block = data["strategies"][name]
        assert isinstance(block, list) and len(block) == len(EXPECTED_COEFFS), (
            f"{name} block must have one point per coeff {EXPECTED_COEFFS}"
        )
        for point, coeff in zip(block, EXPECTED_COEFFS):
            assert point.get("impact_coefficient") == coeff, (
                f"{name} point expects coeff {coeff}, got {point.get('impact_coefficient')}"
            )


def test_no_stale_raw_unit_capacity_book():
    data = _load()
    violations = []
    for name, block in data["strategies"].items():
        for point in block:
            value = point.get("capacity_book")
            if _is_stale_capacity_book(value):
                violations.append((name, point.get("impact_coefficient"), value))
    assert not violations, (
        f"{len(violations)} point(s) carry stale raw-unit capacity_book "
        f"(≈{STALE_CAPACITY_BOOK:,}):\n"
        + "\n".join(f"  {name} c={coeff}: {v!r}" for name, coeff, v in violations)
    )


def test_no_stale_raw_unit_oos_sharpe():
    data = _load()
    violations = []
    for name, block in data["strategies"].items():
        for point in block:
            value = point.get("oos_sharpe")
            if _is_stale_oos_sharpe(value):
                violations.append((name, point.get("impact_coefficient"), value))
    assert not violations, (
        f"{len(violations)} point(s) carry stale raw-unit oos_sharpe "
        f"(≈{STALE_OOS_SHARPE}):\n"
        + "\n".join(f"  {name} c={coeff}: {v!r}" for name, coeff, v in violations)
    )


def test_all_points_normalized():
    """Positive assertion: every committed point is normalized (current state)."""
    data = _load()
    for name, block in data["strategies"].items():
        for point in block:
            assert not _is_stale_capacity_book(point.get("capacity_book")), (
                f"{name} c={point.get('impact_coefficient')}: capacity_book "
                f"{point.get('capacity_book')!r} is stale raw-unit"
            )
            assert not _is_stale_oos_sharpe(point.get("oos_sharpe")), (
                f"{name} c={point.get('impact_coefficient')}: oos_sharpe "
                f"{point.get('oos_sharpe')!r} is stale raw-unit"
            )


TEST_REGISTRY = [
    ("file_loads_and_has_expected_blocks", test_file_loads_and_has_expected_blocks),
    ("no_stale_raw_unit_capacity_book", test_no_stale_raw_unit_capacity_book),
    ("no_stale_raw_unit_oos_sharpe", test_no_stale_raw_unit_oos_sharpe),
    ("all_points_normalized", test_all_points_normalized),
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
