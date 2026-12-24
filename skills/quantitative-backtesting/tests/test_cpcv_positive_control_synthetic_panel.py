#!/usr/bin/env python3
"""Combinatorially Purged Cross-Validation (CPCV) POSITIVE CONTROL on a deterministic synthetic panel.

WHAT THIS IS
    A check on the *test machinery*, not on any strategy, security or market.

    The real-data CPCV tests (test_cpcv_*_real_*.py) all report the honest
    verdict NOT SUPPORTED. That is a valid falsification result only if the
    CPCV machinery is capable of returning SUPPORTED when a genuine edge exists.
    This control proves that capability: ``cpcv_analysis`` prices a per-asset
    SMA crossover on a synthetic trending panel and must return SUPPORTED with
    the injected effect, and NOT SUPPORTED with the effect removed.

    NOTE on criteria: unlike the walk-forward control, raw ``total_return >
    benchmark_total_return`` is NOT a sound skill measure here -- buy-and-hold
    on the trending benchmark asset captures the full trend, so the strategy's
    risk-adjusted edge (positive benchmark alpha, significant deflated Sharpe)
    is the criterion, mirroring the signed benchmark-alpha criterion already
    established in the walk-forward positive control.

THE CONSTRUCTION
    Reuses the walk-forward positive control's synthetic panel: a three-asset
    panel (A, B, C), each ~10 years of business days, alternating trend regimes
    (~6 months each) with constant per-bar log drift +/- CONTROL_DRIFT (the
    injected effect) plus seeded N(0, CONTROL_VOLATILITY) noise. The no-effect
    control is the identical construction with the regime drift removed -- the
    same seeded noise draws, the same OHLC micro-structure, a driftless random
    walk. The two fixtures differ by exactly one thing: the injected drift.

NOTHING HERE IS EVIDENCE ABOUT A REAL SECURITY. The panel is produced by the
formula below; it is not a quotation of anything, and the numbers are
properties of a formula and of the test machinery, nothing more.

Offline, synthetic only, deterministic (seeded), no live network, no engine
changes, no tuning to force SUPPORTED.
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

from walk_forward import cpcv_analysis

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

# CPCV grid search over sequential groups. n_splits=5 keeps the synthetic run
# fast (~0.3s) while still exercising purging/embargo and the deflation
# correction over multiple train/test splits.
CPCV_N_SPLITS = 5
CPCV_TEST_SIZE = 0.1
CPCV_PURGE_SIZE = 0.0
CPCV_EMBARGO_SIZE = 0.0


def _run_cpcv(inject_effect=True):
    """Run cpcv_analysis on the synthetic panel with a single buy-and-hold
    benchmark (asset A). Returns (result, stdout)."""
    panel = _build_panel(inject_effect=inject_effect)
    benchmark = _build_benchmark(panel)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = cpcv_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            n_splits=CPCV_N_SPLITS,
            test_size=CPCV_TEST_SIZE,
            purge_size=CPCV_PURGE_SIZE,
            embargo_size=CPCV_EMBARGO_SIZE,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            apply_deflation=True,
            validate_pit=True,
            benchmark=benchmark,
        )
    return result, buffer.getvalue()


def _cpcv_criteria(summary):
    """Falsification criteria for the CPCV path (single-benchmark branch).

    Skill vs the benchmark requires a positive, significant benchmark alpha
    AND a significant deflated Sharpe on the pooled out-of-sample record.
    Raw total return vs buy-and-hold is deliberately NOT a criterion here
    (buy-and-hold captures the trend too).
    """
    dsr = summary.get("deflated_sharpe") or {}
    return {
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_positive": float(summary.get("alpha", 0.0)) > 0.0,
        "benchmark_alpha_pvalue_lt_0.05": float(
            summary.get("alpha_pvalue", 1.0)
        ) < ALPHA_PVALUE_THRESHOLD,
    }


def test_cpcv_positive_control_supported_with_injected_effect():
    """With the injected drift the CPCV machinery must return SUPPORTED:
    positive significant benchmark alpha and significant deflated Sharpe."""
    result, out = _run_cpcv(inject_effect=True)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    assert result["point_in_time_validation"]["passed"] is True
    assert "Point-in-time validation passed" in out

    # Aggregate multiple-testing correction on the pooled OOS record.
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1

    # Benchmark comparison present on the pooled out-of-sample record.
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None

    criteria = _cpcv_criteria(summary)
    assert all(criteria.values()), criteria


def test_cpcv_positive_control_not_supported_without_injected_effect():
    """With the drift removed (same seeded noise, driftless random walk) the
    CPCV machinery must return NOT SUPPORTED: no edge survives the corrected
    criteria."""
    result, _ = _run_cpcv(inject_effect=False)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    assert result["point_in_time_validation"]["passed"] is True

    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None

    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1

    criteria = _cpcv_criteria(summary)
    # At least one corrected criterion must fail: NOT SUPPORTED on noise.
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False
    assert all(criteria.values()) is False


def test_cpcv_positive_control_metrics_pinned_with_injected_effect():
    """Regression guard: pin the CPCV injected-effect metrics so a silent
    change to the CPCV path -- including one that quietly removes the
    framework's ability to detect a genuine edge -- is caught. Relative
    tolerance only; counts exact.

    The verdict is pinned as SUPPORTED on this synthetic fixture: any future
    change that silently flips it to NOT SUPPORTED fails this test."""
    result, _ = _run_cpcv(inject_effect=True)
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "oos_sharpe": 7.211594523019903,
        "total_oos_return": 0.5460367840632472,
        "benchmark_total_return": 0.8210533148279011,
        "alpha": 0.36010565585289483,
        "alpha_pvalue": 5.07633750002073e-09,
        "deflated_sharpe_pvalue": 1.425526363618701e-13,
        "n_trials": 18,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        got = dsr.get("p_value") if key == "deflated_sharpe_pvalue" else summary.get(key)
        if key == "n_trials":
            got = dsr.get("n_trials")
        assert got is not None, f"missing {key}"
        if key in ("alpha_pvalue", "deflated_sharpe_pvalue"):
            assert abs(got - exp) <= 5e-4, f"{key} regression: got {got}, expected {exp}"
        elif key in ("total_oos_return", "alpha", "benchmark_total_return"):
            assert abs(got - exp) <= 1e-3, f"{key} regression: got {got}, expected {exp}"
        elif key == "n_trials":
            assert got == exp, f"{key} regression: got {got}, expected {exp}"
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"{key} regression: got {got}, expected {exp}"
            )


def _run_cpcv_list(inject_effect=True):
    """Run the multi-benchmark (list) branch of cpcv_analysis on the synthetic
    panel. The list is the buy-and-hold asset A plus a copy with an interior
    ``splits`` bar, mirroring the walk-forward and out-of-sample list branches
    and exercising the split-aware per-benchmark statistics inside the
    cross-benchmark correction.
    """
    panel = _build_panel(inject_effect=inject_effect)
    plain = _build_benchmark(panel)
    split = plain.copy()
    split["splits"] = 0.0
    split_pos = len(split) // 2
    split.iloc[split_pos, split.columns.get_loc("splits")] = 2.0
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = cpcv_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            n_splits=CPCV_N_SPLITS,
            test_size=CPCV_TEST_SIZE,
            purge_size=CPCV_PURGE_SIZE,
            embargo_size=CPCV_EMBARGO_SIZE,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            apply_deflation=True,
            validate_pit=True,
            benchmark=[plain, split],
        )
    return result, buffer.getvalue()


def _cpcv_list_criteria(summary):
    """Falsification criteria for the CPCV list branch (list mode).

    List mode does NOT populate the top-level ``alpha``/``alpha_pvalue``
    keys (same documented interface difference as the out-of-sample list
    branch); the primary benchmark's corrected statistics live in
    ``benchmark_metrics[0]`` and the aggregate correction in
    ``deflated_alpha``. Skill therefore requires a positive, significant
    primary-benchmark alpha AND a significant aggregate Deflated Alpha
    correction AND a significant deflated Sharpe.
    """
    primary = None
    bm = summary.get("benchmark_metrics")
    if isinstance(bm, list) and bm and isinstance(bm[0], dict):
        primary = bm[0]
    dsr = summary.get("deflated_sharpe") or {}
    da = summary.get("deflated_alpha") or {}
    if not isinstance(primary, dict):
        return {
            "multiple_benchmarks": False,
            "has_primary": False,
            "deflated_sharpe_pvalue_lt_0.10": False,
            "primary_benchmark_alpha_positive": False,
            "primary_benchmark_alpha_pvalue_lt_0.05": False,
            "deflated_alpha_pvalue_lt_0.10": False,
        }
    return {
        "multiple_benchmarks": (
            summary.get("multiple_benchmarks") is True
            and summary.get("benchmark_count") == 2
        ),
        "has_primary": True,
        "deflated_sharpe_pvalue_lt_0.10": (
            dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD
        ),
        "primary_benchmark_alpha_positive": float(primary.get("alpha", 0.0)) > 0.0,
        "primary_benchmark_alpha_pvalue_lt_0.05": float(
            primary.get("alpha_pvalue", 1.0)
        ) < ALPHA_PVALUE_THRESHOLD,
        "deflated_alpha_pvalue_lt_0.10": da.get("p_value", 1.0) < 0.10,
    }


def test_cpcv_positive_control_multi_benchmark_list_supported_with_injected_effect():
    """With the injected drift the CPCV list branch must return SUPPORTED:
    positive significant primary-benchmark alpha, a significant aggregate
    Deflated Alpha correction, and a significant deflated Sharpe."""
    result, out = _run_cpcv_list(inject_effect=True)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}
    da = summary.get("deflated_alpha") or {}

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    assert result["point_in_time_validation"]["passed"] is True
    assert "Point-in-time validation passed" in out

    assert summary.get("benchmark_count") == 2
    assert summary.get("multiple_benchmarks") is True
    assert len(summary.get("benchmark_metrics") or []) == 2
    assert da.get("n_benchmarks") == 2
    assert da.get("p_value") is not None
    assert all("alpha_pvalue_original" in bm for bm in summary["benchmark_metrics"])
    assert all("alpha_pvalue" in bm for bm in summary["benchmark_metrics"])

    criteria = _cpcv_list_criteria(summary)
    assert all(criteria.values()), criteria


def test_cpcv_positive_control_multi_benchmark_list_not_supported_without_injected_effect():
    """With the drift removed the CPCV list branch must return NOT SUPPORTED:
    no corrected benchmark alpha or aggregate Deflated Alpha correction is
    significant, and the deflated Sharpe does not clear its threshold."""
    result, _ = _run_cpcv_list(inject_effect=False)
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe") or {}
    da = summary.get("deflated_alpha") or {}

    assert isinstance(result, dict)
    assert len(result["oos_returns"]) > 0
    assert result["point_in_time_validation"]["passed"] is True

    assert summary.get("benchmark_count") == 2
    assert len(summary.get("benchmark_metrics") or []) == 2
    assert da.get("n_benchmarks") == 2
    assert da.get("p_value") is not None

    criteria = _cpcv_list_criteria(summary)
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert criteria["deflated_alpha_pvalue_lt_0.10"] is False
    assert criteria["primary_benchmark_alpha_pvalue_lt_0.05"] is False
    assert all(criteria.values()) is False


def test_cpcv_positive_control_multi_benchmark_list_metrics_pinned_with_injected_effect():
    """Regression guard: pin the CPCV list-branch correction so a silent
    regression -- e.g. dropping the cross-benchmark Deflated Alpha
    correction, losing a benchmark, or recomputing it with a different
    multiple -- is caught. Relative tolerance only; counts and the exact
    duplicate-benchmark equality are exact.

    The verdict is pinned as SUPPORTED on this synthetic fixture."""
    result, _ = _run_cpcv_list(inject_effect=True)
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    da = summary["deflated_alpha"]
    primary = summary["benchmark_metrics"][0]
    secondary = summary["benchmark_metrics"][1]

    EXPECTED = {
        "oos_sharpe": 7.211594523019903,
        "total_oos_return": 0.5460367840632472,
        "primary_benchmark_total_return": 0.8210533148279011,
        "primary_alpha": 0.36010565585289483,
        "primary_alpha_pvalue_original": 5.07633750002073e-09,
        "primary_alpha_pvalue": 2.0424868463209123e-09,
        "deflated_alpha_pvalue": 2.0424868463209123e-09,
        "deflated_alpha_ratio": 0.9999999979575132,
        "deflated_alpha_expected_max_alpha": 0.07356690831706636,
        "deflated_sharpe_pvalue": 1.425526363618701e-13,
        "n_trials": 18,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        if key == "oos_sharpe":
            got = summary.get("oos_sharpe")
        elif key == "total_oos_return":
            got = summary.get("total_oos_return")
        elif key == "primary_benchmark_total_return":
            got = primary.get("benchmark_total_return")
        elif key == "primary_alpha":
            got = primary.get("alpha")
        elif key == "primary_alpha_pvalue_original":
            got = primary.get("alpha_pvalue_original")
        elif key == "primary_alpha_pvalue":
            got = primary.get("alpha_pvalue")
        elif key == "deflated_alpha_pvalue":
            got = da.get("p_value")
        elif key == "deflated_alpha_ratio":
            got = da.get("deflated_alpha_ratio")
        elif key == "deflated_alpha_expected_max_alpha":
            got = da.get("expected_max_alpha")
        elif key == "deflated_sharpe_pvalue":
            got = dsr.get("p_value")
        elif key == "n_trials":
            got = dsr.get("n_trials")
        else:
            raise AssertionError(f"unhandled key {key}")
        assert got is not None, f"missing {key}"
        if key == "n_trials":
            assert got == exp, f"{key} regression: got {got}, expected {exp}"
        elif key in (
            "alpha_pvalue_original",
            "alpha_pvalue",
            "deflated_alpha_pvalue",
            "deflated_sharpe_pvalue",
        ):
            assert abs(got - exp) <= 5e-4, f"{key} regression: got {got}, expected {exp}"
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"{key} regression: got {got}, expected {exp}"
            )

    # The list is asset A plus an exact copy (with a splits bar), so both
    # per-benchmark records must be present and identical; a silent drop or
    # recompute of either benchmark must fail this pin.
    assert secondary["alpha"] == primary["alpha"]
    assert secondary["alpha_pvalue"] == primary["alpha_pvalue"]
    assert secondary["alpha_pvalue_original"] == primary["alpha_pvalue_original"]


if __name__ == "__main__":
    test_cpcv_positive_control_supported_with_injected_effect()
    test_cpcv_positive_control_not_supported_without_injected_effect()
    test_cpcv_positive_control_metrics_pinned_with_injected_effect()
    test_cpcv_positive_control_multi_benchmark_list_supported_with_injected_effect()
    test_cpcv_positive_control_multi_benchmark_list_not_supported_without_injected_effect()
    test_cpcv_positive_control_multi_benchmark_list_metrics_pinned_with_injected_effect()
    print("OK")
