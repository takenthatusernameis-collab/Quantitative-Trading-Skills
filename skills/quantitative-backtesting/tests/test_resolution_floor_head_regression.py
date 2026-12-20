#!/usr/bin/env python3
"""Regression guard: the committed HEAD resolution_floor captures.

Locks the current HEAD measurement
(``results/resolution_floor_HEAD_20261218/``) so any future change to
``walk_forward.py`` / ``measure_resolution_vs_sample_size.py`` that
unintentionally moves resolution metrics is caught here.

Read-only: only reads the committed captures; never modifies them. This guards
reproducibility of the current measurement -- it does not decouple the
measurement from the worked example's grid (that coupling is accepted per
``RESOLUTION_FLOOR_DECOUPLING_DECISION.md``).

Run with:
    python3 skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py
"""

import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILLS_DIR.parent.parent
CAPTURES = REPO_ROOT / "results" / "resolution_floor_HEAD_20261218"

WF_CAPTURE = CAPTURES / "wf_window_sweep_real_504.json"
COST_CAPTURE = CAPTURES / "cost_sweep_2500_5000_10000.json"

# Locked HEAD (deterministic) values, re-verified against the committed
# captures. A drift here signals an unintended change to the resolution
# machinery, not the worked example's grid (which feeds n_parameter_trials).
HEAD_WF_WINDOW_3_2 = {
    "min_detectable_sharpe": 2.727863592713656,
    "expected_max_sharpe": 1.6007189148335716,
    "min_detectable_alpha": 0.17473421885034635,
    "expected_max_alpha": 0.05321888890759159,
}
HEAD_COST_NOEFFECT_SHIPPED_2500_SEED7_OOS = {
    "min_detectable_sharpe": 2.2097914495002127,
    "expected_max_sharpe": 1.2696188250530371,
    "min_detectable_alpha": 0.10218544872289044,
    "expected_max_alpha": 0.0008551574818717347,
}
PLAUSIBLE_MAX_ANNUALIZED_SHARPE = 2.0
PLAUSIBLE_MAX_ANNUALIZED_ALPHA = 0.10


def _load(path: Path) -> dict:
    raw = path.read_text()
    assert "Infinity" not in raw, f"{path}: contains the Infinity token"
    assert "NaN" not in raw, f"{path}: contains the NaN token"
    return json.loads(raw, parse_constant=lambda c: (_ for _ in ()).throw(
        AssertionError(f"{path}: non-strict JSON constant {c}")))


def _finite(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            _finite(v)
    elif isinstance(obj, list):
        for v in obj:
            _finite(v)
    elif isinstance(obj, float):
        assert math.isfinite(obj), f"non-finite float {obj!r}"


def test_head_captures_exist_and_are_strict_json():
    for path in (WF_CAPTURE, COST_CAPTURE):
        assert path.is_file(), f"committed HEAD capture missing: {path}"
        data = _load(path)
        _finite(data)
        assert "provenance" in data, f"{path}: no provenance block"


def test_head_captures_carry_complete_provenance():
    for path in (WF_CAPTURE, COST_CAPTURE):
        data = _load(path)
        prov = data["provenance"]
        for key in ("command", "description", "environment", "fixture_construction",
                    "measured", "measured_at_utc", "plausibility_bounds",
                    "script_commit"):
            assert key in prov, f"{path}: provenance missing {key}"
        assert prov["script_commit"], f"{path}: provenance script_commit empty"
        env = prov["environment"]
        for key in ("python", "numpy", "pandas"):
            assert key in env, f"{path}: environment missing {key}"
        pb = prov["plausibility_bounds"]
        assert pb["plausible_max_annualized_sharpe"] == PLAUSIBLE_MAX_ANNUALIZED_SHARPE
        assert pb["plausible_max_annualized_alpha"] == PLAUSIBLE_MAX_ANNUALIZED_ALPHA


def _cost_row(rows, cost_regime, bars, seed, series):
    for row in rows:
        if (row.get("cost_regime") == cost_regime
                and row.get("bars") == bars
                and row.get("seed") == seed
                and row.get("series") == series):
            return row
    return None


def test_head_wf_window_3_2_metrics_match_locked_values():
    data = _load(WF_CAPTURE)
    target = None
    for row in data.get("rows", []):
        if row.get("train_months") == 3 and row.get("test_months") == 2:
            target = row
            break
    assert target is not None, "wf_window capture has no 3:2 window row"
    wf = target["paths"]["walk_forward"]
    for key, expected in HEAD_WF_WINDOW_3_2.items():
        actual = wf[key]
        assert actual == expected, (
            f"wf_window 3:2 walk_forward.{key} drifted: {actual} != {expected}"
        )


def test_head_cost_sweep_noeffect_shipped_2500_seed7_oos_matches_locked_values():
    data = _load(COST_CAPTURE)
    no_effect = data["sweeps"]["no_effect"]
    rows = no_effect["rows"]
    row = _cost_row(rows, "shipped", 2500, 7, "no_effect")
    assert row is not None, "cost sweep has no no_effect/shipped/2500/seed=7 row"
    oos = row["paths"]["out_of_sample"]
    for key, expected in HEAD_COST_NOEFFECT_SHIPPED_2500_SEED7_OOS.items():
        actual = oos[key]
        assert actual == expected, (
            f"cost no_effect/shipped/2500/seed=7 out_of_sample.{key} drifted: "
            f"{actual} != {expected}"
        )


def test_head_bound_flags_match_locked_values():
    data = _load(COST_CAPTURE)
    no_effect = data["sweeps"]["no_effect"]
    row = _cost_row(no_effect["rows"], "shipped", 2500, 7, "no_effect")
    assert row is not None
    oos = row["paths"]["out_of_sample"]
    assert oos["sharpe_beyond_plausible_bound"] is True
    assert oos["alpha_beyond_plausible_bound"] is True


TEST_REGISTRY = [
    ("test_head_captures_exist_and_are_strict_json", test_head_captures_exist_and_are_strict_json),
    ("test_head_captures_carry_complete_provenance", test_head_captures_carry_complete_provenance),
    ("test_head_wf_window_3_2_metrics_match_locked_values", test_head_wf_window_3_2_metrics_match_locked_values),
    ("test_head_cost_sweep_noeffect_shipped_2500_seed7_oos_matches_locked_values",
     test_head_cost_sweep_noeffect_shipped_2500_seed7_oos_matches_locked_values),
    ("test_head_bound_flags_match_locked_values", test_head_bound_flags_match_locked_values),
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
            import traceback
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
