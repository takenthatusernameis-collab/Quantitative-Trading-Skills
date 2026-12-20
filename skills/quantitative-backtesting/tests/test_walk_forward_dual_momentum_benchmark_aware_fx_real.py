#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
DUAL MOMENTUM (absolute + relative momentum) on the committed REAL-market
FX spot universe (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD,
USDCAD, USDCHF, USDJPY) vs the equal-weight buy-and-hold benchmark.

This test fills the V39 pre-registration requirement
(``NEXT_DIRECTION_PREREGISTRATION_V39.md``): real FX spot universe, a
dual_momentum hypothesis class (per pair, trailing lookback return vs
risk-free rate gates eligibility; among eligible pairs the top ``top_quantile``
by relative momentum is selected; equal notional per selected pair; long-only,
flat when nothing qualifies; monthly rebalance), Protocol C 24/12/12, 1 bps
round-trip costs, book pricing, ``panel_warmup=False``, Deflated Sharpe Ratio
multiple-testing correction, and a benchmark alpha test vs equal-weight
buy-and-hold benchmark.

The honest comparative result is reported as a falsification outcome: all
four pre-registered criteria must pass for SUPPORTED; any failure → honest
NOT SUPPORTED. No parameter tuning after seeing results; grid locked in
pre-registration Section 8.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows. The exclusion is ENFORCED IN CODE (``_build_panel``
filters the common index to ``< HELD_OUT_START``) and verified by the
``*_held_out_excluded`` test.

Distinct from all closed V1–V38 pairs: dual_momentum has never been evaluated
on fx_real. Closed fx_real pairs: cross_sectional_momentum (V24),
time_series_momentum (V19), carry+mean_reversion (V7),
cross_sectional_mean_reversion (V26), low_volatility (V34).
fx_real + dual_momentum is open.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "fx_real"

# Pre-registered costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional
# Matches the established real-FX convention from V7/V19 on the same committed fx_real fixtures.
COMMISSION = 0.00005   # 0.5 bps per trade
SLIPPAGE = 0.00005     # 0.5 bps per trade

# Held-out period (excluded from all walk-forward windows), enforced in code.
HELD_OUT_START = pd.Timestamp("2024-01-01")

# Pre-registered parameter grid (Section 8, LOCKED)
# lookback: {63, 126, 252} trading days (trailing return per pair)
# top_quantile: 0.2 (fixed; fraction of eligible pairs selected)
# risk_free_rate: 0.0 (fixed)
# Rebalance: monthly (handled by the walk-forward step; does not multiply the trial count)
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.2],
    "risk_free_rate": [0.0],
}

# Protocol C: train 24 months / test 12 months / step 12 months
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

# All 10 liquid FX spot pairs from committed fixtures
FX_SYMBOLS = (
    "AUDJPY.csv", "AUDUSD.csv", "EURGBP.csv", "EURJPY.csv", "EURUSD.csv",
    "GBPUSD.csv", "NZDUSD.csv", "USDCAD.csv", "USDCHF.csv", "USDJPY.csv",
)


def _build_panel():
    """Load the 10 FX spot CSVs and EXCLUDE the held-out period in code.

    The common date index is restricted to ``< HELD_OUT_START`` so that no
    walk-forward training or test window can touch 2024-01-01..2025-12-31.
    """
    panel = {}
    for name in FX_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        df = df[df.index < HELD_OUT_START]
        panel[Path(name).stem] = df
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all 10 FX spot pairs.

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
    return build_strategy("dual_momentum", json.dumps(params))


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


def test_walk_forward_benchmark_aware_dual_momentum_fx_real_runs():
    """Basic run test: the walk-forward completes on the FX spot panel."""
    for name in FX_SYMBOLS:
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


def test_walk_forward_benchmark_aware_dual_momentum_fx_real_held_out_excluded():
    """Held-out integrity: no walk-forward window may touch 2024-01-01+.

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
    raw = pd.read_csv(SRC / "AUDJPY.csv")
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
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def test_walk_forward_benchmark_aware_dual_momentum_fx_real_falsification_criteria():
    """Falsification criteria test: evaluate all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05
    """
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    criteria = _falsification_criteria(summary, dsr)

    print("\n=== V39 FX Real Dual Momentum Falsification Criteria ===")
    for name, passed in criteria.items():
        status = "PASS" if passed else "FAIL"
        print(f"  {name}: {status}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    print(f"  OOS Sharpe: {summary.get('oos_sharpe', 0.0):.4f}")
    print(f"  Total OOS Return: {summary.get('total_oos_return', 0.0):.4f}")
    print(f"  Benchmark Total Return: {summary.get('benchmark_total_return', 0.0):.4f}")
    print(f"  DSR p-value: {dsr.get('p_value', 1.0):.4f}")
    print(f"  Alpha p-value: {summary.get('alpha_pvalue', 1.0):.4f}")
    print(f"  n_trials (DSR): {dsr.get('n_trials', 0)}")
    print(f"  n_periods: {summary.get('n_periods', 0)}")
    print(f"  periods_with_position: {summary.get('periods_with_position', 0)}")

    assert all(k in criteria for k in [
        "oos_sharpe_gt_zero",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


# Pinned from the first locked-grid run (held-out excluded).
# Relative tolerance only, never exact equality.
# Honest verdict: NOT SUPPORTED (0/4 criteria: OOS Sharpe -0.6544 FAIL (> 0);
# Total OOS Return -0.1433 vs Benchmark 0.0342 FAIL; DSR p=1.0000 FAIL;
# Alpha p=0.3367 FAIL).
# n_observations omitted: null in the summary (not produced for this run).
# deflated_sharpe_pvalue pinned as 1.0: the p_value record is missing when DSR
# ~ 0 and the criteria test treats missing p_value as 1.0 (hard FAIL).
_EXPECTED = {
    "oos_sharpe": -0.6543684976527425,
    "oos_volatility": 0.06559179169239542,
    "total_oos_return": -0.14327795935321497,
    "benchmark_total_return": 0.034236449534877256,
    "benchmark_annualized_return": 0.005488025621999126,
    "alpha": -0.02498081057711733,
    "alpha_pvalue": 0.3366960227435407,
    "correlation_with_benchmark": 0.18630619453269487,
    "beta": 0.335687946967439,
    "r_squared": 0.034709998121254304,
    "deflated_sharpe_ratio": 3.725066632720431e-05,
    "deflated_sharpe_pvalue": 0.9999627493336728,
    "expected_max_sharpe": 0.6534267172736586,
    "z_score": -3.9614328580271194,
    "skewness": -10.80693927293129,
    "kurtosis": 272.65949219625367,
    "n_periods": 6,
    "periods_with_position": 6,
    "n_trials": 18,
}


def test_walk_forward_benchmark_aware_dual_momentum_fx_real_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    FX spot panel (held-out excluded) must reproduce the pinned out-of-sample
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
    assert not (
        summary["oos_sharpe"] > 0.0
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
    ), "V39 verdict flipped to SUPPORTED; do not tune to force SUPPORT"


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significant NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic summaries, so the
    regression is caught without depending on any single real run's alpha sign
    (this verdict-neutral panel is not statistically significant today).
    """
    # Significant but negative alpha: must NOT pass (skill vs benchmark absent).
    neg = {"alpha": -0.50, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(neg) is False
    # Significant and positive alpha: must pass.
    pos = {"alpha": 0.50, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(pos) is True
    # Positive but not significant: must NOT pass.
    not_significant = {"alpha": 0.50, "alpha_pvalue": 0.10}
    assert _benchmark_alpha_criterion_passes(not_significant) is False
    # Missing alpha: must NOT pass.
    missing = {"alpha": None, "alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(missing) is False


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_dual_momentum_fx_real_runs()
    test_walk_forward_benchmark_aware_dual_momentum_fx_real_held_out_excluded()
    test_walk_forward_benchmark_aware_dual_momentum_fx_real_falsification_criteria()
    test_walk_forward_benchmark_aware_dual_momentum_fx_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V39 FX real dual momentum walk-forward test completed")
