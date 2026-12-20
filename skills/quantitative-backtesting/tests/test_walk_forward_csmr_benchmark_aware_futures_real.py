#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
CROSS-SECTIONAL MEAN REVERSION (relative-strength reversal) on the committed
REAL-market US futures spot universe (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, 6E)
vs the equal-weight buy-and-hold futures benchmark.

This test fills the V36 pre-registration requirement
(``NEXT_DIRECTION_PREREGISTRATION_V36.md``): real futures spot universe, a
cross_sectional_mean_reversion hypothesis class (rank contracts by trailing
lookback return each rebalance; long bottom long_quantile recent losers, short
top short_quantile recent winners; equal weight 1/n_assets within each leg;
monthly rebalance), Protocol C 24/12/12, 3 bps round-trip costs, book pricing,
``panel_warmup=False``, Deflated Sharpe Ratio multiple-testing correction, and
a benchmark alpha test vs the equal-weight buy-and-hold futures benchmark.

The honest comparative result is reported as a falsification outcome: all
four pre-registered criteria must pass for SUPPORTED; any failure -> honest
NOT SUPPORTED. No parameter tuning after seeing results; grid locked in
pre-registration Section 8.

Held-out period 2024-12-30..2025-12-30 is EXCLUDED from all walk-forward
training/test windows. The exclusion is ENFORCED IN CODE (``_build_panel``
filters the common index to ``< HELD_OUT_START``) and verified by the
``*_held_out_excluded`` test.

Distinct from all closed V1–V35 pairs: futures_real appeared in V23 (CSM) and
V20 (TSMOM) and V35 (cross-sectional low volatility), but futures_real +
cross_sectional_mean_reversion has not been formally evaluated. Does not
re-test any closed pair.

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

# Pre-registered costs: 3 bps round-trip (2 bps commission + 1 bps slippage)
# per notional per trade. Matches the established real-futures convention
# (V20, V23, V35).
COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Held-out period (excluded from all walk-forward windows), enforced in code.
# Per PROVENANCE_FUTURES_REAL.json: held-out is 2024-12-30 to 2025-12-30.
HELD_OUT_START = pd.Timestamp("2024-12-30")

# Pre-registered parameter grid (Section 8, LOCKED).
# Lookback windows: {63, 126, 252} trading days (trailing return per contract).
# long_quantile: {0.2} (bottom 20% = recent losers, expected to mean-revert up).
# short_quantile: {0.3} (top 30% = recent winners, expected to fade).
# Sum 0.2 + 0.3 = 0.5 <= 1.0 -> no long/short overlap.
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "long_quantile": [0.2],
    "short_quantile": [0.3],
}

# Protocol C: train 24 months / test 12 months / step 12 months
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered (Section 2).
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
OOS_SHARPE_THRESHOLD = 0.0

# 10 liquid futures contracts selected for sector diversity and liquidity
# (identical universe to V35 for a clean hypothesis-class comparison).
FUTURES_SYMBOLS = (
    "6E.csv", "CL.csv", "ES.csv",
    "GC.csv", "NG.csv", "NQ.csv",
    "RTY.csv", "ZB.csv", "ZF.csv", "ZN.csv",
)


def _build_panel():
    """Load the 10 futures spot CSVs and EXCLUDE the held-out period in code.

    The common date index is restricted to ``< HELD_OUT_START`` so that no
    walk-forward training or test window can touch 2024-12-30..2025-12-30.
    Row counts vary slightly due to different holiday calendars;
    alignment uses an inner join on the common index.
    """
    panel = {}
    common_index = None
    for name in FUTURES_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        panel[Path(name).stem] = df
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    for sym in panel:
        panel[sym] = panel[sym].reindex(common_index)
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of the 10 futures spot fixtures.

    Derived from the same held-out-excluded panel as the strategy, so the
    benchmark and the strategy see an identical date range.
    """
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
            panel_warmup=False,  # Pre-registered default
        )
    return result, buffer.getvalue()


def test_walk_forward_benchmark_aware_csmr_futures_real_runs():
    """Basic run test: the walk-forward completes on the futures spot panel."""
    for name in FUTURES_SYMBOLS:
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

    # Benchmark comparison present on the pooled out-of-sample record.
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None
    assert summary.get("correlation_with_benchmark") is not None

    # Aggregate multiple-testing correction on the pooled OOS record.
    assert dsr is not None
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1


def test_walk_forward_benchmark_aware_csmr_futures_real_held_out_excluded():
    """Held-out integrity: no walk-forward window may touch 2024-12-30+.

    The exclusion is enforced in ``_build_panel`` (code), not just documented.
    This test verifies the panel max date is strictly before the held-out start
    and that the held-out rows are genuinely absent from the strategy input.
    """
    panel = _build_panel()
    max_date = max(df.index.max() for df in panel.values())
    assert max_date < HELD_OUT_START, (
        f"held-out leak: panel max date {max_date} >= {HELD_OUT_START}"
    )

    # The raw fixtures DO contain the held-out rows; only the code filter drops
    # them. Confirm the filter is what removes them (guards against a fixture
    # that silently lacks the held-out and a no-op filter passing vacuously).
    raw = pd.read_csv(SRC / "ES.csv")
    raw["date"] = pd.to_datetime(raw["date"])
    assert raw["date"].max() >= HELD_OUT_START, (
        "raw fixture unexpectedly lacks held-out rows; held-out test is vacuous"
    )

    result, _ = _run()
    # The latest OOS test window must end before the held-out start.
    oos = result["oos_returns"]
    oos_index = oos.index if hasattr(oos, "index") else None
    if oos_index is not None and len(oos_index) > 0:
        assert max(oos_index) < HELD_OUT_START, (
            f"OOS window leaks into held-out: {max(oos_index)}"
        )


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        # p_value may be missing from the DSR record when DSR ~ 0; default to
        # 1.0 so the missing-p_value case compares as a hard FAIL (< 0.10).
        return dsr.get(actual_key, 1.0)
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
        "oos_sharpe_gt_0.00": summary.get("oos_sharpe", 0.0) > OOS_SHARPE_THRESHOLD,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def test_walk_forward_benchmark_aware_csmr_futures_real_falsification_criteria():
    """Falsification criteria test: evaluate all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0.00
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05 with POSITIVE alpha
    """
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    criteria = _falsification_criteria(summary, dsr)

    print("\n=== V36 Futures Real Cross-Sectional Mean Reversion Falsification Criteria ===")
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

    assert all(k in criteria for k in [
        "oos_sharpe_gt_0.00",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


# Pinned from the first locked-grid run (held-out excluded).
# Relative tolerance only, never exact equality.
# Honest verdict: NOT SUPPORTED (0/4 criteria: OOS Sharpe -0.7389 FAIL (> 0);
# Total OOS Return -0.4483 vs Benchmark -0.0056 FAIL; DSR p-value missing/None
# -> treated as 1.0 FAIL (< 0.10); Alpha p=0.0300 would pass p-value-only, but
# alpha=-0.1163 is negative, so the signed criterion FAILS; verdict remains NOT
# SUPPORTED (0/4)).
_EXPECTED = {
    "oos_sharpe": -0.7388957737325557,
    "oos_volatility": 0.1673818619166227,
    "total_oos_return": -0.44830473955988903,
    "benchmark_total_return": -0.005636714254514175,
    "benchmark_annualized_return": -0.0011407514446268863,
    "alpha": -0.11626826258784859,
    "alpha_pvalue": 0.030046213650938965,
    "correlation_with_benchmark": 0.7027731456031544,
    "beta": 0.5879138383099579,
    "r_squared": 0.4938900941809522,
    "deflated_sharpe_ratio": 1.1335334194562119e-05,
    "deflated_sharpe_pvalue": 1.0,
    "expected_max_sharpe": 0.4590104119537823,
    "z_score": -4.236821041892866,
    "skewness": -18.96613327687202,
    "kurtosis": 514.9559887764487,
    "n_periods": 5,
    "periods_with_position": 5,
    "n_observations": 1248,
    "n_trials": 10,
}


def test_walk_forward_benchmark_aware_csmr_futures_real_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    futures spot panel (held-out excluded) must reproduce the pinned out-of-sample
    vs-benchmark metrics (net of costs) so a silent change to the backtest
    numbers is caught. Relative tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce 'do not tune to force
    SUPPORT': any future change that silently flips this to SUPPORTED fails
    this test.

    NOTE: This test skips until the first run populates _EXPECTED.
    """
    if not _EXPECTED or "oos_sharpe" not in _EXPECTED:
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

    # Honest verdict, recorded explicitly: NOT SUPPORTED, never SUPPORTED.
    # All four criteria must pass for SUPPORTED; any failure -> NOT SUPPORTED.
    # Criterion 4 is the signed benchmark-alpha criterion (alpha > 0 AND
    # p < 0.05); a p-value-only rule would wrongly count a negative alpha.
    assert not (
        summary["oos_sharpe"] > OOS_SHARPE_THRESHOLD
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
    ), "V36 verdict flipped to SUPPORTED; do not tune to force SUPPORT"


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Guard: a significant NEGATIVE alpha must NOT pass the benchmark criterion.

    The futures run measures alpha = -0.1163 (p = 0.0300, significant but
    negative). A p-value-only criterion would wrongly count this as PASS; the
    signed criterion requires alpha > 0 as well, so it FAILS. This pins the
    regression that the old p-value-only rule would have miscounted.
    """
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    # Significant but negative alpha: skill vs benchmark is absent.
    assert summary["alpha"] < 0, f"alpha should be negative, got {summary['alpha']}"
    assert summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD, (
        f"alpha p-value should be significant, got {summary['alpha_pvalue']}"
    )

    criteria = _falsification_criteria(summary, dsr)
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False, (
        "signed alpha criterion must FAIL on negative alpha even when p < 0.05"
    )
    # The other three criteria also FAIL on this run, so no criterion passes.
    assert not all(criteria.values()), (
        "V36 futures CSMR must remain NOT SUPPORTED (0/4): "
        f"criteria={criteria}"
    )


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_csmr_futures_real_runs()
    test_walk_forward_benchmark_aware_csmr_futures_real_held_out_excluded()
    test_walk_forward_benchmark_aware_csmr_futures_real_falsification_criteria()
    test_walk_forward_benchmark_aware_csmr_futures_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V36 Futures Real cross-sectional mean reversion walk-forward test completed")
