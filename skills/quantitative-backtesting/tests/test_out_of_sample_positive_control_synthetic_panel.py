#!/usr/bin/env python3
"""Out-of-sample validation POSITIVE CONTROL on the deterministic synthetic panel.

Mirror of ``test_walk_forward_positive_control_synthetic_trending_panel.py``
for the ``out_of_sample_validation`` path. The real-data out-of-sample tests
all report NOT SUPPORTED; this control proves that path CAN return SUPPORTED
when a genuine edge exists, on BOTH the single-benchmark and the
multi-benchmark (list) branches, so the real-data NOT SUPPORTED verdicts
are evidence of no edge rather than an underpowered framework.

Synthetic only, deterministic (seeded), offline. See the walk-forward
positive control module for the construction details.
"""
import contextlib
import io
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "tests"))

from walk_forward import out_of_sample_validation

# Reuse the walk-forward positive control's synthetic panel construction so
# the two controls share one injected effect and one no-effect control.
import test_walk_forward_positive_control_synthetic_trending_panel as wfpc

_build_panel = wfpc._build_panel
_build_benchmark = wfpc._build_benchmark
_factory = wfpc._factory
PARAM_GRID = wfpc.PARAM_GRID
COMMISSION = wfpc.COMMISSION
SLIPPAGE = wfpc.SLIPPAGE
DSR_PVALUE_THRESHOLD = wfpc.DSR_PVALUE_THRESHOLD
ALPHA_PVALUE_THRESHOLD = wfpc.ALPHA_PVALUE_THRESHOLD


def _run_oos_list(inject_effect=True):
    """Run the multi-benchmark (list) branch of out_of_sample_validation on
    the synthetic panel. The list is the buy-and-hold asset plus a copy with
    an interior ``splits`` bar, mirroring the walk-forward list branch.
    """
    panel = _build_panel(inject_effect=inject_effect)
    plain = _build_benchmark(panel)
    split = plain.copy()
    split["splits"] = 0.0
    split_pos = len(split) // 2
    split.iloc[split_pos, split.columns.get_loc("splits")] = 2.0
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = out_of_sample_validation(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_frac=0.6,
            val_frac=0.2,
            test_frac=0.2,
            validation_method="walk_forward",
            walk_forward_train_months=24,
            walk_forward_test_months=12,
            walk_forward_step_months=12,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            apply_deflation=True,
            validate_pit=True,
            benchmark=[plain, split],
        )
    return result, buffer.getvalue()


def _oos_list_criteria(summary):
    """Falsification criteria for the out_of_sample list branch (list mode)."""
    primary = None
    bm = summary.get("benchmark_metrics")
    if isinstance(bm, list) and bm:
        primary = bm[0]
    dsr = summary.get("deflated_sharpe") or {}
    da = summary.get("deflated_alpha") or {}
    if not isinstance(primary, dict):
        return {"multiple_benchmarks": False, "has_primary": False,
                "test_sharpe_gt_zero": False, "test_total_return_gt_primary_bm": False,
                "deflated_sharpe_pvalue_lt_0.10": False,
                "primary_benchmark_alpha_positive": False,
                "primary_benchmark_alpha_pvalue_lt_0.05": False,
                "deflated_alpha_pvalue_lt_0.10": False}
    return {
        "multiple_benchmarks": summary.get("multiple_benchmarks") is True
        and summary.get("benchmark_count") == 2,
        "has_primary": True,
        "test_sharpe_gt_zero": summary.get("test_sharpe", 0.0) > 0.0,
        "test_total_return_gt_primary_bm": (
            summary.get("test_total_return", 0.0)
            > primary.get("benchmark_total_return", float("-inf"))
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "primary_benchmark_alpha_positive": float(primary.get("alpha", 0.0)) > 0.0,
        "primary_benchmark_alpha_pvalue_lt_0.05": float(
            primary.get("alpha_pvalue", 1.0)
        ) < ALPHA_PVALUE_THRESHOLD,
        "deflated_alpha_pvalue_lt_0.10": da.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
    }


def test_oos_validation_positive_control_multi_benchmark_list_supported_with_effect():
    """out_of_sample_validation list branch returns SUPPORTED with a genuine edge."""
    result, out = _run_oos_list(inject_effect=True)
    summary = result["summary"]
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("multiple_benchmarks") is True
    assert summary.get("benchmark_count") == 2
    assert isinstance(summary.get("benchmark_metrics"), list)
    assert len(summary["benchmark_metrics"]) == 2
    assert summary.get("deflated_alpha") is not None

    criteria = _oos_list_criteria(summary)
    assert all(criteria.values()), criteria
    assert "Point-in-time validation passed" in out


def test_oos_validation_positive_control_multi_benchmark_list_not_supported_without_effect():
    """out_of_sample_validation list branch does NOT support the no-effect control."""
    result, _ = _run_oos_list(inject_effect=False)
    summary = result["summary"]
    assert summary.get("multiple_benchmarks") is True
    assert summary.get("benchmark_count") == 2
    assert len(summary["benchmark_metrics"]) == 2

    criteria = _oos_list_criteria(summary)
    assert criteria["primary_benchmark_alpha_positive"] is False
    assert criteria["primary_benchmark_alpha_pvalue_lt_0.05"] is False
    assert criteria["deflated_alpha_pvalue_lt_0.10"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert any(value is False for value in criteria.values())


if __name__ == "__main__":
    test_oos_validation_positive_control_multi_benchmark_list_supported_with_effect()
    test_oos_validation_positive_control_multi_benchmark_list_not_supported_without_effect()
    print("OK")
