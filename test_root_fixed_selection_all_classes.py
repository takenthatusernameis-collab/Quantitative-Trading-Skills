#!/usr/bin/env python3
"""Regression guards for the all-class fixed-selection diagnostic.

The diagnostic freezes the frictionless (0.00) per-period selection and
re-runs the locked cost grid. Guards:

  * the fixed 0.00 run reproduces the free 0.00 run exactly for every class
    (Sharpe, total return, per-period params, position counts, PIT status,
    exposure counts) -- the fixed-params path must be equivalent to the
    grid search;
  * commodity's criterion-1 failure flips to PASS under frozen selection,
    while the other five classes do not flip and have no cost-level
    selection changes;
  * criterion 2 (total return) is monotone under both selection modes for
    every class;
  * no row is significant at the audit's thresholds (DSR p >= 0.10,
    alpha p > 0.05), so the diagnostic makes no profitability claim.

The test reads the committed JSON; it does not re-run the 48 walk-forwards.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULT = ROOT / "results" / "fixed_selection_all_classes.json"
SELECTED = {"futures", "fx", "sector_etf", "index_etf", "largecap_single_name"}
BASELINE_KEYS = (
    "sharpe_ratio",
    "total_return",
    "best_params_per_period",
    "periods_with_position",
    "n_periods",
    "point_in_time_passed",
    "periods_gross_book_gt_1",
    "periods_net_exposure_negative",
)


def _load():
    return json.loads(RESULT.read_text())


def test_fixed_baseline_reproduces_free_at_zero_cost():
    data = _load()
    for cls, result in data["class_results"].items():
        free, fixed = result["free_rows"], result["fixed_rows"]
        for key in BASELINE_KEYS:
            assert free[0][key] == fixed[0][key], (cls, key)


def test_commodity_c1_failure_is_selection_induced():
    result = _load()["class_results"]["commodity"]
    assert result["c1_free"] is False
    assert result["c1_fixed"] is True
    assert result["c1_flipped"] is True
    assert result["c2_free"] is True and result["c2_fixed"] is True
    assert result["selection_changes_free"] is True
    assert result["free_sharpes"][0] < result["free_sharpes"][1]
    assert (
        result["fixed_sharpes"][0]
        > result["fixed_sharpes"][1]
        > result["fixed_sharpes"][2]
        > result["fixed_sharpes"][3]
    )


def test_other_classes_are_robust_to_fixed_selection():
    data = _load()
    for cls in SELECTED:
        result = data["class_results"][cls]
        assert result["c1_flipped"] is False, cls
        assert result["c2_flipped"] is False, cls
        assert result["selection_changes_free"] is False, cls
        assert result["c1_free"] is True and result["c1_fixed"] is True, cls
        assert result["c2_free"] is True and result["c2_fixed"] is True, cls


def test_criterion_2_robust_and_no_significance_claim():
    data = _load()
    for cls, result in data["class_results"].items():
        assert result["c2_free"] is True and result["c2_fixed"] is True, cls
    rows = [
        row
        for result in data["class_results"].values()
        for row in result["free_rows"] + result["fixed_rows"]
    ]
    assert min(row["deflated_sharpe_pvalue"] for row in rows) >= 0.10
    assert min(row["benchmark_alpha_pvalue"] for row in rows) > 0.05


def test_summary_flags_and_locked_grid():
    data = _load()
    summary = data["summary"]
    assert summary["all_c2_robust_to_fixed_selection"] is True
    assert summary["selection_artifact_isolated_to_commodity"] is True
    assert summary["all_c1_robust_to_fixed_selection"] is False
    assert data["pre_registration"]["sha256"] == (
        "80500a88fc16eb1e5922c46e8a53cb3e9a659bb8b76a61ae10593699e1702922"
    )
    grid = data["locked_grid"]
    assert grid["strategy"] == "time_series_momentum"
    assert grid["lookback"] == [63, 126, 252]
    assert grid["borrow_cost_levels"] == [0.0, 0.01, 0.03, 0.05]
    assert grid["funding_cost_levels"] == [0.0, 0.01, 0.03, 0.05]
    assert grid["held_out_start"] is None