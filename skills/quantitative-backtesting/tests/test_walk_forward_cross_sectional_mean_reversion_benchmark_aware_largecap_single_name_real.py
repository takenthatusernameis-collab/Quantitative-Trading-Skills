#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
CROSS-SECTIONAL MEAN REVERSION on the committed REAL-market US large-cap single-name
universe (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM) vs the
equal-weight buy-and-hold largecap benchmark.

V50 pre-registration: largecap_single_name_real + cross_sectional_mean_reversion. Offline, committed fixtures only.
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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "largecap_single_name_real"

COMMISSION = 0.0002
SLIPPAGE = 0.0001

HELD_OUT_START = pd.Timestamp("2024-01-01")

PARAM_GRID = {
    "lookback": [63, 126, 252],
    "long_quantile": [0.2],
    "short_quantile": [0.3],
    "rebalance_freq": ["M"],
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
OOS_SHARPE_THRESHOLD = 0.0

LARGE_CAP_SYMBOLS = (
    "AMZN.csv", "HD.csv", "JNJ.csv", "JPM.csv", "META.csv",
    "NVDA.csv", "PG.csv", "TSLA.csv", "UNH.csv", "XOM.csv",
)


def _build_panel():
    panel = {}
    for name in LARGE_CAP_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        panel[Path(name).stem] = df
    return panel


def _build_benchmark():
    panel = _build_panel()
    returns = {}
    for symbol, df in panel.items():
        returns[symbol] = df["close"].pct_change()
    returns_df = pd.DataFrame(returns)
    ew_returns = returns_df.mean(axis=1)
    ew_prices = (1 + ew_returns.fillna(0)).cumprod() * 100
    benchmark_df = pd.DataFrame({"close": ew_prices}, index=ew_prices.index)
    return benchmark_df


def _factory(params):
    return build_strategy("cross_sectional_mean_reversion", json.dumps(params))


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
            panel_warmup=False,
        )
    return result, buffer.getvalue()


def test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_runs():
    for name in LARGE_CAP_SYMBOLS:
        assert (SRC / name).exists(), f"Missing {name}"
    result, out = _run()
    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0
    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")
    assert summary["n_periods"] >= 1
    assert summary["periods_with_position"] >= 1
    assert result["point_in_time_validation"]["passed"] is True
    assert summary.get("bias_controls_engaged") is True
    assert "Point-in-time validation passed" in out
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None
    assert summary.get("correlation_with_benchmark") is not None
    assert dsr is not None
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1


def test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_held_out_excluded():
    panel = _build_panel()
    max_date = max(df.index.max() for df in panel.values())
    assert max_date < HELD_OUT_START, f"held-out leak: panel max date {max_date} >= {HELD_OUT_START}"
    raw = pd.read_csv(SRC / "AMZN.csv")
    raw["date"] = pd.to_datetime(raw["date"])
    assert raw["date"].max() >= HELD_OUT_START, "raw fixture unexpectedly lacks held-out rows; held-out test is vacuous"
    result, _ = _run()
    oos = result["oos_returns"]
    oos_index = oos.index if hasattr(oos, "index") else None
    if oos_index is not None and len(oos_index) > 0:
        assert max(oos_index) < HELD_OUT_START, f"OOS window leaks into held-out: {max(oos_index)}"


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
        "oos_sharpe_gt_0": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        return dsr.get(actual_key)
    return summary.get(key)


def test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_falsification_criteria():
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    criteria = _falsification_criteria(summary, dsr)

    print("\n=== V50 Large Cap Single Name Cross-Sectional Mean Reversion Falsification Criteria ===")
    for name, passed in criteria.items():
        print(f"  {name}: {'PASS' if passed else 'FAIL'}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    assert all(k in criteria for k in [
        "oos_sharpe_gt_0",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


_EXPECTED = {
    "oos_sharpe": -1.254910793116324,
    "oos_volatility": 0.07079410198328175,
    "total_oos_return": -0.3456935393030649,
    "benchmark_total_return": 1.8329793847250606,
    "benchmark_annualized_return": 0.19145688533025584,
    "alpha": -0.06345621822640138,
    "alpha_pvalue": 0.028724597354726922,
    "correlation_with_benchmark": -0.08583451123073997,
    "beta": -0.026766498161082803,
    "r_squared": 0.007367563318219972,
    "deflated_sharpe_ratio": 1.8287529382210455e-05,
    "deflated_sharpe_pvalue": 0.9999817124706178,
    "expected_max_sharpe": 0.43607222799867557,
    "n_periods": 6,
    "periods_with_position": 6,
    "n_observations": 1498,
    "n_trials": 12,
    "skewness": -0.23341667652790637,
    "kurtosis": 10.745401971338984,
    "z_score": -4.128114123842538,
}


def test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_metrics_pinned():
    if not _EXPECTED or "oos_sharpe" not in _EXPECTED or _EXPECTED.get("oos_sharpe", 0.0) == 0.0:
        import pytest
        pytest.skip("Pinned metrics not yet established; run falsification test first to populate _EXPECTED")
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    REL_TOL = 1e-3
    for key, exp in _EXPECTED.items():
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
    assert not (
        summary["oos_sharpe"] > OOS_SHARPE_THRESHOLD
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
    ), "V50 verdict flipped to SUPPORTED; do not tune to force SUPPORT"


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Guard: a significant NEGATIVE alpha must NOT pass the benchmark criterion.

    V50 measures alpha = -0.0635 (p = 0.0287, significant but negative). A
    p-value-only criterion would wrongly count this as PASS; the signed
    criterion requires alpha > 0 as well, so it FAILS. This pins the
    regression that the old p-value-only rule would have miscounted.
    """
    result, _ = _run()
    summary = result["summary"]

    assert summary["alpha"] < 0, f"alpha should be negative, got {summary['alpha']}"
    assert summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD, (
        f"alpha p-value should be significant, got {summary['alpha_pvalue']}"
    )

    criteria = _falsification_criteria(summary, summary["deflated_sharpe"])
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False, (
        "signed alpha criterion must FAIL on negative alpha even when p < 0.05"
    )
    assert not all(criteria.values()), (
        "V50 must remain NOT SUPPORTED (0/4): "
        f"criteria={criteria}"
    )


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_runs()
    test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_held_out_excluded()
    test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_falsification_criteria()
    test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_largecap_single_name_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V50 largecap single name cross-sectional mean reversion walk-forward test completed")