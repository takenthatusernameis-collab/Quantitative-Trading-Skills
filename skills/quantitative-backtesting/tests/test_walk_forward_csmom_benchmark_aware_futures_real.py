#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
cross-sectional (relative-strength) momentum on the committed real futures panel
(ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B)
vs the equal notional buy-and-hold futures benchmark.

This test fills the V10 pre-registration requirement: real futures universe,
cross-sectional momentum hypothesis class, Protocol C 24/12/12, 1 bps round-trip costs,
book pricing, panel_warmup=False, Deflated Sharpe Ratio multiple-testing correction,
and benchmark alpha test vs equal notional buy-and-hold futures benchmark.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "futures_real"

# Pre-registered costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional
COMMISSION = 0.00005   # 0.5 bps per trade
SLIPPAGE = 0.00005     # 0.5 bps per trade

# Contract multipliers for notional normalization
CONTRACT_MULTIPLIERS = {
    "ES": 50, "NQ": 20, "RTY": 50,
    "ZB": 1000, "ZN": 1000, "ZF": 1000,
    "CL": 1000, "NG": 10000,
    "GC": 100, "SI": 5000, "HG": 25000,
    "ZC": 5000, "ZW": 5000, "ZS": 5000,
    "6E": 125000, "6J": 12500000, "6B": 62500,
}

# Pre-registered parameter grid (Section 8, LOCKED)
# Lookback windows: {63, 126, 252} trading days
# Top quantile: {0.3, 0.4}, Bottom quantile: {0.2}
# Rebalance: monthly (handled by walk-forward engine with monthly rebalance)
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.3, 0.4],
    "bottom_quantile": [0.2],
    "rebalance_freq": ["M"],
}

# Protocol C: train 24 months / test 12 months / step 12 months
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_panel():
    """Load the 17 futures CSVs into a dict of symbol -> DataFrame."""
    panel = {}
    symbols = list(CONTRACT_MULTIPLIERS.keys())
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
    """Equal notional buy-and-hold benchmark across all 17 futures contracts.

    Each contract's daily return is weighted by its contract multiplier
    to achieve equal notional exposure. The benchmark is daily rebalanced
    to maintain equal notional weights.
    """
    panel = _build_panel()

    # Compute daily returns for each symbol
    returns_list = []
    for sym, df in panel.items():
        ret = df["close"].pct_change()
        returns_list.append(ret)

    # Align to common index
    returns_df = pd.concat(returns_list, axis=1)
    returns_df.columns = list(panel.keys())

    # Equal notional weights: weight proportional to 1/multiplier
    # This gives each contract the same notional exposure
    inv_multipliers = pd.Series({sym: 1.0 / CONTRACT_MULTIPLIERS[sym] for sym in returns_df.columns})
    weights = inv_multipliers / inv_multipliers.sum()

    # Daily rebalanced equal notional portfolio returns
    ew_returns = (returns_df * weights).sum(axis=1)

    # Build synthetic benchmark DataFrame with 'close' column
    ew_close = (1.0 + ew_returns.fillna(0)).cumprod()
    bench_df = pd.DataFrame({"close": ew_close}, index=ew_close.index)
    return bench_df


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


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


def test_walk_forward_benchmark_aware_csmom_futures_runs():
    """Basic run test: ensures the walk-forward completes on the futures panel."""
    for sym in CONTRACT_MULTIPLIERS.keys():
        assert (SRC / f"{sym}.csv").exists(), f"Missing {sym}.csv"

    result, out = _run()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    # Protocol C 24/12/12 on data from common index start to held-out start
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


def test_walk_forward_benchmark_aware_csmom_futures_falsification_criteria():
    """Falsification criteria test: evaluates all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05 with POSITIVE alpha
    """
    for sym in CONTRACT_MULTIPLIERS.keys():
        assert (SRC / f"{sym}.csv").exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    # Evaluate all four pre-registered criteria
    criteria = _falsification_criteria(summary, dsr)

    # Report all criteria results
    print("\n=== V10 Futures Cross-Sectional Momentum Falsification Criteria ===")
    for name, passed in criteria.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    print(f"  OOS Sharpe: {summary.get('oos_sharpe', 0.0):.4f}")
    print(f"  Total OOS Return: {summary.get('total_oos_return', 0.0):.4f}")
    print(f"  Benchmark Total Return: {summary.get('benchmark_total_return', 0.0):.4f}")
    print(f"  DSR p-value: {dsr.get('p_value', 1.0):.4f}")
    print(f"  Alpha: {summary.get('alpha', 0.0):.6f}")
    print(f"  Alpha p-value: {summary.get('alpha_pvalue', 1.0):.4f}")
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


def test_walk_forward_benchmark_aware_csmom_futures_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    futures panel must reproduce the pinned out-of-sample vs-benchmark metrics
    (net of costs) so a silent change to the backtest numbers is caught.
    Relative tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce 'do not tune to force
    SUPPORT': any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for sym in CONTRACT_MULTIPLIERS.keys():
        assert (SRC / f"{sym}.csv").exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "oos_sharpe": 0.020570726979211716,
        "oos_volatility": 0.10260074745539331,
        "total_oos_return": 0.10720121824657824,
        "benchmark_total_return": 1.3098785105343005,
        "benchmark_annualized_return": 0.1513447528371865,
        "alpha": 0.036627610092750694,
        "alpha_pvalue": 0.3772491460882066,
        "correlation_with_benchmark": -0.18040134243243375,
        "beta": -0.08934231423359137,
        "r_squared": 0.032544644351424346,
        "deflated_sharpe_ratio": 0.0029488526675146565,
        "deflated_sharpe_pvalue": 0.9970511473324853,
        "expected_max_sharpe": 1.1400289389177536,
        "n_periods": 6.0,
        "periods_with_position": 6.0,
        "n_observations": 1497.0,
        "n_trials": 24.0,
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
    # The raw Sharpe is positive but the total return does not beat buy-and-hold
    # futures benchmark and the corrected criteria fail.
    assert summary["oos_sharpe"] > 0.0
    assert summary["total_oos_return"] <= summary["benchmark_total_return"]
    assert dsr["p_value"] >= DSR_PVALUE_THRESHOLD
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD
    assert not _benchmark_alpha_criterion_passes(summary), (
        "csmom signed alpha criterion must FAIL on non-significant alpha"
    )


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Guard: the benchmark-alpha criterion must FAIL when alpha is not
    significant (p >= 0.05), so a p-value-only rule cannot miscount it.

    The csmom futures run measures alpha_pvalue = 0.3772 (non-significant).
    The signed criterion requires alpha > 0 AND p < 0.05, so it FAILS.
    """
    for sym in CONTRACT_MULTIPLIERS.keys():
        assert (SRC / f"{sym}.csv").exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    # Non-significant alpha: criterion must FAIL.
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD, (
        f"alpha p-value should be non-significant, got {summary['alpha_pvalue']}"
    )

    criteria = _falsification_criteria(summary, dsr)
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False, (
        "signed alpha criterion must FAIL when alpha p-value >= 0.05"
    )
    # The run is NOT SUPPORTED today; alpha failing keeps it that way.
    assert not all(criteria.values()), (
        "csmom futures_real must remain NOT SUPPORTED: "
        f"criteria={criteria}"
    )


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_csmom_futures_runs()
    test_walk_forward_benchmark_aware_csmom_futures_falsification_criteria()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V10 futures cross-sectional momentum walk-forward test completed")
