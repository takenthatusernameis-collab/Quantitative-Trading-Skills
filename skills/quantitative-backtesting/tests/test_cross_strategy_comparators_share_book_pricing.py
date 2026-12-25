#!/usr/bin/env python3
"""Regression guard: the three cost/capacity comparators share one pricing mode.

``REAL_IMPACT_COST_COMPARISON.md`` warns that a cross-strategy comparison mixing
``net-exposure`` and ``book`` panel pricing is invalid.  The three baselines in
that report (cross-sectional momentum, dual momentum, time-series momentum) must
all be book-priced and must match the locked ``capacity_sensitivity.json``
coeff=1.0 points.  This guard fails if a comparator artifact is regenerated under
a different pricing mode, or if its reported metrics drift from the locked
cross-check, so an invalid like-for-like comparison cannot be reintroduced
silently.

The walk-forward summary's ``summary.panel_pricing`` is authoritative.  A
``config.panel_pricing`` key, when present, must agree with it; two of the three
committed artifacts omit the key from ``config`` while recording ``book`` in the
summary, which is why the guard reads the summary rather than the config block.

Run with: python3 skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py
"""

import json
import math
import sys
import traceback
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = SKILLS_DIR / "results_capacity"

COMPARATORS = ("cross_sectional_momentum", "dual_momentum", "time_series_momentum")
EXPECTED_PRICING = "book"
EXPECTED_COEFF = 1.0

REL_TOL = 1e-9
ABS_TOL = 1e-12


def _load_summary(strategy):
    path = RESULTS_DIR / strategy / "walk_forward_summary.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    summary = data.get("summary")
    if not isinstance(summary, dict):
        raise AssertionError(f"{path}: missing top-level 'summary' object")
    return path, data, summary


def _locked_points():
    data = json.loads(
        (RESULTS_DIR / "capacity_sensitivity.json").read_text(encoding="utf-8")
    )
    points = {}
    for strategy in COMPARATORS:
        block = data["strategies"][strategy]
        matches = [p for p in block if p.get("impact_coefficient") == EXPECTED_COEFF]
        assert len(matches) == 1, (
            f"{strategy}: expected one coeff={EXPECTED_COEFF} point, "
            f"found {len(matches)}"
        )
        points[strategy] = matches[0]
    return points


def test_all_comparators_are_book_priced():
    violations = []
    for strategy in COMPARATORS:
        path, _data, summary = _load_summary(strategy)
        mode = summary.get("panel_pricing")
        if mode != EXPECTED_PRICING:
            violations.append(f"{path}: summary.panel_pricing={mode!r}")
        config_mode = _data.get("config", {}).get("panel_pricing")
        if config_mode not in (None, EXPECTED_PRICING):
            violations.append(f"{path}: config.panel_pricing={config_mode!r}")
    assert not violations, (
        "cross-strategy comparators must all use the same pricing mode "
        f"({EXPECTED_PRICING}); mixed modes make the comparison invalid:\n"
        + "\n".join(violations)
    )


def test_comparator_metrics_match_locked_cross_check():
    locked = _locked_points()
    violations = []
    for strategy in COMPARATORS:
        _path, _data, summary = _load_summary(strategy)
        point = locked[strategy]
        for field in ("total_oos_return", "oos_sharpe", "capacity_book"):
            actual = summary.get(field)
            expected = point.get(field)
            if actual is None or expected is None:
                violations.append(f"{strategy}: {field} missing/null (actual={actual!r})")
                continue
            if not math.isclose(
                float(actual), float(expected), rel_tol=REL_TOL, abs_tol=ABS_TOL
            ):
                violations.append(
                    f"{strategy}: {field} summary={actual!r} != "
                    f"capacity_sensitivity c={EXPECTED_COEFF} {expected!r}"
                )
    assert not violations, (
        "comparator summaries no longer match the locked coeff=1.0 cross-check:\n"
        + "\n".join(violations)
    )


def test_no_comparator_uses_net_exposure():
    """Positive assertion: current state is all-book (not just internally consistent)."""
    for strategy in COMPARATORS:
        _path, _data, summary = _load_summary(strategy)
        assert summary.get("panel_pricing") == EXPECTED_PRICING, (
            f"{strategy}: expected {EXPECTED_PRICING!r}, "
            f"got {summary.get('panel_pricing')!r}"
        )


TEST_REGISTRY = [
    ("all_comparators_are_book_priced", test_all_comparators_are_book_priced),
    ("comparator_metrics_match_locked_cross_check",
     test_comparator_metrics_match_locked_cross_check),
    ("no_comparator_uses_net_exposure", test_no_comparator_uses_net_exposure),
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