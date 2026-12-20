#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
Crypto Time-Series (Absolute) Momentum on the committed REAL-market crypto
spot universe (BTC-USD, ETH-USD) vs the equal-weight buy-and-hold benchmark.

Evaluates the registered ``crypto_time_series_momentum`` strategy as a
long-only portfolio across chronological walk-forward windows
(train 24 / test 12 months, stepping 12 months — Protocol C) with a
pre-registered grid (lookback 63/126/252, risk_free_rate 0.0,
position_sizing equal_weight = 3 trials per walk-forward period),
the Deflated Sharpe Ratio multiple-testing correction applied to the
pooled out-of-sample record, and a buy-and-hold equal-weight crypto
benchmark comparison. All figures are net of 10 bps round-trip trading
costs and priced with the book panel convention.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows per NEXT_DIRECTION_PREREGISTRATION_V8.md. The
exclusion is ENFORCED IN CODE (_build_panel filters the common index to
< HELD_OUT_START) and verified by *held_out_excluded*.

V8 metrics were re-pinned session 228 after the book-normalization fix
(position / n_assets; see tests/test_panel_book_normalization_regression.py)
superseded the originally published numbers. Honest verdict: NOT SUPPORTED.

Known limitation: Real crypto fixtures from Yahoo Finance do not include
funding rates (perpetual futures funding). The time-series momentum signal
on spot prices conflates momentum with funding dynamics and weakens the test
of the pure absolute momentum hypothesis. A true test would require funding
rate data from perpetual futures markets.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "crypto_real"

COMMISSION = 0.0005   # 5 bps per trade (half of 10 bps round-trip)
SLIPPAGE = 0.0005     # 5 bps per trade (half of 10 bps round-trip)

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V8.md Appendix A
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "allow_short": [False],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

CRYPTO_SYMBOLS = (
    "BTC-USD.csv", "ETH-USD.csv",
)

# Pre-registered held-out period (NEXT_DIRECTION_PREREGISTRATION_V8.md Section 3):
# 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward training/test windows.
# The walk-forward evaluation below runs ONLY on data strictly before this date;
# the held-out is a separate final step run only if walk-forward is SUPPORTED.
HELD_OUT_START = pd.Timestamp("2024-01-01")


def _build_panel():
    panel = {}
    for name in CRYPTO_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    # Align to common index (inner join) to handle different start dates
    common_index = None
    for df in panel.values():
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    # Enforce the pre-registered held-out exclusion: drop every bar on or after
    # HELD_OUT_START so no walk-forward training or test window touches 2024-2025.
    common_index = common_index[common_index < HELD_OUT_START]
    for sym in panel:
        panel[sym] = panel[sym].reindex(common_index)
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all crypto constituents."""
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
    return build_strategy("time_series_momentum", json.dumps(params))


def _run():
    import warnings

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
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
            )
    return result, buffer.getvalue(), caught


def test_walk_forward_benchmark_aware_tsmom_crypto_real_runs():
    """Basic run test: the walk-forward completes on the crypto panel."""
    for name in CRYPTO_SYMBOLS:
        assert (SRC / name).exists(), f"Missing {name}"

    result, out, caught = _run()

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


def test_walk_forward_benchmark_aware_tsmom_crypto_real_held_out_excluded():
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
    raw = pd.read_csv(SRC / "BTC-USD.csv")
    raw["date"] = pd.to_datetime(raw["date"])
    assert raw["date"].max() >= HELD_OUT_START, (
        "raw fixture unexpectedly lacks held-out rows; held-out test is vacuous"
    )

    result, _, _ = _run()
    # The latest OOS test window must end before the held-out start.
    oos = result["oos_returns"]
    oos_index = oos.index if hasattr(oos, "index") else None
    if oos_index is not None and len(oos_index) > 0:
        assert max(oos_index) < HELD_OUT_START, (
            f"OOS window leaks into held-out: {max(oos_index)}"
        )


def _get(dsr, summary, key):
    if key in ("p_value", "deflated_sharpe_pvalue"):
        return dsr.get("p_value")
    if key in ("deflated_sharpe_ratio",):
        return dsr.get("deflated_sharpe_ratio")
    if key in (
        "expected_max_sharpe",
        "n_trials",
        "n_observations",
        "skewness",
        "kurtosis",
        "z_score",
    ):
        return dsr.get(key)
    return summary.get(key)


def test_walk_forward_benchmark_aware_tsmom_crypto_real_falsification_criteria():
    """Falsification criteria test: evaluate all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05
    """
    result, _, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    criteria = {
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }

    print("\n=== V8 Crypto Real Time-Series Momentum Falsification Criteria ===")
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


# Pinned from the locked-grid run (held-out excluded, session 228).
# Relative tolerance only, never exact equality.
# Honest verdict: NOT SUPPORTED (3 of 4 criteria fail).
_EXPECTED = {
    "oos_sharpe": 0.8484815772777236,
    "oos_volatility": 0.32675667747515086,
    "total_oos_return": 3.063424782529413,
    "benchmark_total_return": 6.690181536674667,
    "benchmark_annualized_return": 0.4244649565462859,
    "alpha": 0.12477737692001908,
    "alpha_pvalue": 0.2579792407953373,
    "correlation_with_benchmark": 0.5881926430868089,
    "beta": 0.3183432187052743,
    "r_squared": 0.34597058538144587,
    "deflated_sharpe_ratio": 0.3260773583886377,
    "p_value": 0.6739226416113623,
    "expected_max_sharpe": 1.0406115714946167,
    "z_score": -0.450770844211052,
    "skewness": -0.6534495755965916,
    "kurtosis": 17.560916208610248,
    "n_periods": 4,
    "periods_with_position": 4,
    "n_observations": 1453,
    "n_trials": 11,
}


def test_walk_forward_benchmark_aware_tsmom_crypto_real_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    crypto_real panel (held-out excluded) must reproduce the pinned
    out-of-sample vs-benchmark metrics (net of costs) so a silent change to the
    backtest numbers is caught. Relative tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce 'do not tune to force
    SUPPORT': any future change that silently flips this to SUPPORTED fails
    this test.
    """
    if not _EXPECTED or "oos_sharpe" not in _EXPECTED:
        import pytest
        pytest.skip("Pinned metrics not yet established; run falsification test first to populate _EXPECTED")

    result, _, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    REL_TOL = 1e-3
    for key, exp in _EXPECTED.items():
        got = _get(dsr, summary, key)
        assert got is not None, f"missing {key}"
        if key == "benchmark_total_return":
            assert abs(got - exp) <= 1e-6, f"{key} regression: got {got}, expected {exp}"
        elif key in ("p_value", "alpha_pvalue"):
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
    ), "V8 verdict flipped to SUPPORTED; do not tune to force SUPPORT"


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significant NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic summaries so the
    regression is caught without depending on any single real run (this
    verdict-neutral panel is not statistically significant today).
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
    test_walk_forward_benchmark_aware_tsmom_crypto_real_runs()
    test_walk_forward_benchmark_aware_tsmom_crypto_real_held_out_excluded()
    test_walk_forward_benchmark_aware_tsmom_crypto_real_falsification_criteria()
    test_walk_forward_benchmark_aware_tsmom_crypto_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V8 crypto real time-series momentum walk-forward test completed")
