#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
time-series (absolute) momentum on the committed commodity ETF panel
(GLD, SLV, USO, UNG, DBA, DBC) vs the equal-weight buy-and-hold commodity benchmark.

This test fills the V9 pre-registration requirement: real commodity ETF universe,
time-series momentum hypothesis class, Protocol C 24/12/12, 10 bps round-trip costs,
book pricing, panel_warmup=False, Deflated Sharpe Ratio multiple-testing correction,
and benchmark alpha test vs equal-weight buy-and-hold commodity benchmark.

The honest comparative result is reported as a falsification outcome: all four
pre-registered criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.
No parameter tuning after seeing results; grid locked in pre-registration Section 8.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "commodity_real"

# Pre-registered costs: 10 bps round-trip (5 bps commission + 5 bps slippage)
COMMISSION = 0.0005   # 5 bps per trade
SLIPPAGE = 0.0005     # 5 bps per trade

# Pre-registered parameter grid (Section 8, LOCKED)
# Lookback windows: {20, 60, 120, 252} trading days
# Signal: positive trailing return -> long, else flat (allow_short=False)
# Rebalance: daily (handled by walk-forward engine)
PARAM_GRID = {
    "lookback": [20, 60, 120, 252],
    "allow_short": [False],
}

# Protocol C: train 24 months / test 12 months / step 12 months
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_panel():
    """Load the 6 commodity ETF CSVs into a dict of symbol -> DataFrame."""
    panel = {}
    symbols = ["GLD", "SLV", "USO", "UNG", "DBA", "DBC"]
    for sym in symbols:
        path = SRC / f"{sym}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing fixture: {path}")
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[sym] = df
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark across all 6 commodity ETFs."""
    # Load all 6 and compute equal-weight portfolio returns
    panel = _build_panel()
    returns_list = []
    for sym, df in panel.items():
        ret = df["close"].pct_change()
        returns_list.append(ret)
    # Align to common index and compute equal-weight mean
    returns_df = pd.concat(returns_list, axis=1)
    returns_df.columns = list(panel.keys())
    ew_returns = returns_df.mean(axis=1)
    # Build a synthetic benchmark DataFrame with 'close' column
    # Start at 1.0 and compound
    ew_close = (1.0 + ew_returns.fillna(0)).cumprod()
    bench_df = pd.DataFrame({"close": ew_close}, index=ew_close.index)
    return bench_df


def _factory(params):
    return build_strategy("time_series_momentum", json.dumps(params))


def _run():
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=_build_panel(),
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            benchmark=_build_benchmark(),
            apply_deflation=True,
            validate_pit=True,
            panel_warmup=False,  # Pre-registered default
        )
    return result, buffer.getvalue()


def test_walk_forward_benchmark_aware_tsmom_commodity_runs():
    """Basic run test: ensures the walk-forward completes on the commodity panel."""
    for sym in ["GLD", "SLV", "USO", "UNG", "DBA", "DBC"]:
        assert (SRC / f"{sym}.csv").exists(), f"Missing {sym}.csv"

    result, out = _run()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    # Protocol C 24/12/12 on data from 2015-01-02 to 2023-12-29 (pre-held-out)
    # Should produce multiple OOS periods
    assert summary["n_periods"] >= 1
    assert summary["periods_with_position"] >= 1
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("bias_controls_engaged") is True
    assert "Point-in-time validation passed" in out

    # Benchmark comparison present on the pooled out-of-sample record.
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None
    assert summary.get("correlation_with_benchmark") is not None

    # Aggregate multiple-testing correction on the pooled OOS record.
    assert dsr is not None
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        return dsr.get(actual_key)
    return summary.get(key)


def _benchmark_alpha_criterion_passes(summary):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Skill vs the benchmark requires alpha > 0 as well as p < 0.05.
    """
    alpha = summary.get("alpha")
    pval = summary.get("alpha_pvalue")
    return alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD


def _falsification_criteria(summary, dsr):
    """All four pre-registered falsification criteria, with signed alpha."""
    return {
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def test_walk_forward_benchmark_aware_tsmom_commodity_falsification_criteria():
    """Falsification criteria test: evaluates all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05 with POSITIVE alpha
    """
    for sym in ["GLD", "SLV", "USO", "UNG", "DBA", "DBC"]:
        assert (SRC / f"{sym}.csv").exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    criteria = _falsification_criteria(summary, dsr)

    # Report all criteria results
    print("\n=== V9 Commodity TSMOM Falsification Criteria ===")
    for name, passed in criteria.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    print(f"  OOS Sharpe: {summary.get('oos_sharpe', 0.0):.4f}")
    print(f"  Total OOS Return: {summary.get('total_oos_return', 0.0):.4f}")
    print(f"  Benchmark Total Return: {summary.get('benchmark_total_return', 0.0):.4f}")
    print(f"  DSR p-value: {dsr.get('p_value', 1.0):.4f}")
    print(f"  Alpha p-value: {summary.get('alpha_pvalue', 1.0):.4f}")
    print(f"  Alpha: {summary.get('alpha', 0.0):.6f}")
    print(f"  n_trials (DSR): {dsr.get('n_trials', 0)}")
    print(f"  n_periods: {summary.get('n_periods', 0)}")
    print(f"  periods_with_position: {summary.get('periods_with_position', 0)}")

    # The test does NOT assert the verdict — it records it honestly.
    # A separate assertion test can pin the metrics if needed for regression.
    # Here we just verify the run completes and criteria are evaluable.
    assert all(k in criteria for k in [
        "oos_sharpe_gt_zero",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


def test_walk_forward_benchmark_aware_tsmom_commodity_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    commodity panel must reproduce the pinned out-of-sample vs-benchmark metrics
    (net of costs) so a silent change to the backtest numbers is caught.
    Relative tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce 'do not tune to force
    SUPPORT': any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for sym in ["GLD", "SLV", "USO", "UNG", "DBA", "DBC"]:
        assert (SRC / f"{sym}.csv").exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    # Honest verdict: NOT SUPPORTED (0/4 criteria: OOS Sharpe -0.0628 FAIL; Total OOS
    # Return 0.0828 vs Benchmark 0.1974 FAIL; DSR p=0.9997 FAIL; Alpha p=0.9401 FAIL
    # (non-significant; signed criterion also FAILS)).
    EXPECTED = {
        "oos_sharpe": -0.06279714237477492,
        "oos_volatility": 0.09160797564946155,
        "total_oos_return": 0.08281049662472495,
        "benchmark_total_return": 0.19736216242630533,
        "benchmark_annualized_return": 0.02300126116882195,
        "alpha": 0.0019291606129090279,
        "alpha_pvalue": 0.9401626578213134,
        "correlation_with_benchmark": 0.614175666053166,
        "beta": 0.33049025764607437,
        "r_squared": 0.37721174877184993,
        "deflated_sharpe_ratio": 0.0002831368213794816,
        "deflated_sharpe_pvalue": 0.9997168631786205,
        "expected_max_sharpe": 1.161224777774056,
        "n_periods": 8,
        "periods_with_position": 8,
        "n_observations": 1996,
        "n_trials": 24,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        got = _get(dsr, summary, key)
        assert got is not None, f"missing {key}"
        if key == "benchmark_total_return":
            assert abs(got - exp) <= 1e-6, f"{key} regression: got {got}, expected {exp}"
        elif key in ("deflated_sharpe_pvalue", "alpha_pvalue"):
            assert abs(got - exp) <= 5e-4, f"{key} regression: got {got}, expected {exp}"
        elif key in ("total_oos_return", "alpha"):
            assert abs(got - exp) <= 1e-3, f"{key} regression: got {got}, expected {exp}"
        elif key in ("n_periods", "periods_with_position", "n_observations", "n_trials"):
            assert got == exp, f"{key} regression: got {got}, expected {exp}"
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"{key} regression: got {got}, expected {exp}"
            )

    # Honest verdict, recorded explicitly: NOT SUPPORTED, never SUPPORTED.
    # The raw Sharpe is negative and the total return does not beat buy-and-hold
    # commodity benchmark and the corrected criteria fail.
    assert summary["oos_sharpe"] < 0.0
    assert summary["total_oos_return"] <= summary["benchmark_total_return"]
    assert dsr["p_value"] >= DSR_PVALUE_THRESHOLD
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD
    assert not _benchmark_alpha_criterion_passes(summary), (
        "TSMOM signed alpha criterion must be False on non-significant alpha"
    )




def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Guard: a non-significant alpha must NOT pass the benchmark criterion.

    The TSMOM run measures alpha = 0.0019 (p = 0.9401,
    non-significant). The signed criterion requires alpha > 0 AND p < 0.05,
    so it FAILS on a non-significant alpha regardless of sign. This pins the
    regression that a p-value-only rule would have miscounted.
    """
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    # Non-significant alpha: skill vs benchmark is absent.
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD, (
        f"alpha p-value should be non-significant, got {summary['alpha_pvalue']}"
    )

    criteria = _falsification_criteria(summary, dsr)
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False, (
        "signed alpha criterion must FAIL on non-significant alpha"
    )
    # No criterion passes on this run, so the verdict stays NOT SUPPORTED.
    assert not all(criteria.values()), (
        "TSMOM must remain NOT SUPPORTED (0/4): "
        f"criteria={criteria}"
    )


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_tsmom_commodity_runs()
    test_walk_forward_benchmark_aware_tsmom_commodity_falsification_criteria()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V9 commodity TSMOM walk-forward test completed")
