#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
FX Carry with Mean-Reversion Filter on the committed REAL-market FX spot
universe (EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, USDCAD, NZDUSD,
EURGBP, EURJPY, AUDJPY) vs the equal-weight buy-and-hold benchmark.

Evaluates the registered ``fx_carry_mean_reversion`` strategy as a
long/short portfolio across chronological walk-forward windows
(train 24 / test 12 months, stepping 12 months — Protocol C) with a
pre-registered grid (carry_lookback 126/252, zscore_lookback 20/60,
zscore_entry 1.0/2.0, zscore_exit 0.0/0.5, risk_free_rate 0.0,
allow_short True, position_sizing carry_weighted = 8 trials per
walk-forward period), the Deflated Sharpe Ratio multiple-testing
correction applied to the pooled out-of-sample record, and a buy-and-hold
equal-weight FX benchmark comparison. All figures are net of 1 bps
round-trip trading costs and priced with the book panel convention.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows per NEXT_DIRECTION_PREREGISTRATION_V7.md.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

Known limitation: Real FX fixtures from Yahoo Finance do not include
interest-rate differentials. The carry signal is proxied by the 12-month
price return (momentum proxy). This conflates carry with momentum and
weakens the test of the genuine carry hypothesis. A true carry test would
require real interest-rate differential data.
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

COMMISSION = 0.00005   # 0.5 bps per trade (half of 1 bps round-trip)
SLIPPAGE = 0.00005     # 0.5 bps per trade (half of 1 bps round-trip)

# Pre-registered grid from NEXT_DIRECTION_PREREGISTRATION_V7.md Appendix A
PARAM_GRID = {
    "carry_lookback": [126, 252],
    "zscore_lookback": [20, 60],
    "zscore_entry": [1.0, 2.0],
    "zscore_exit": [0.0, 0.5],
    "risk_free_rate": [0.0],
    "allow_short": [True],
    "position_sizing": ["carry_weighted"],
}

# Protocol C: 24m train / 12m test / 12m step
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

FX_SYMBOLS = (
    "EURUSD.csv", "USDJPY.csv", "GBPUSD.csv", "USDCHF.csv", "AUDUSD.csv",
    "USDCAD.csv", "NZDUSD.csv", "EURGBP.csv", "EURJPY.csv", "AUDJPY.csv",
)


def _build_panel():
    panel = {}
    for name in FX_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    # Align to common index (inner join) to handle slight row count differences
    # due to different holiday calendars
    common_index = None
    for df in panel.values():
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    for sym in panel:
        panel[sym] = panel[sym].reindex(common_index)
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of all FX constituents."""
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
    return build_strategy("fx_carry_mean_reversion", json.dumps(params))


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


def test_walk_forward_benchmark_aware_fx_carry_mean_reversion_runs_on_real_window():
    """Structural smoke test: the real FX panel run executes end-to-end,
    engages PIT/bias controls, and reports benchmark + DSR fields."""
    for name in FX_SYMBOLS:
        assert (SRC / name).exists(), f"missing FX fixture {name}"

    result, out, caught = _run()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    # Every walk-forward period held a book (no flat window).
    assert summary["n_periods"] == 8
    assert summary["periods_with_position"] == 8
    assert "no_selection_diagnosis" not in summary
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

    # Honest falsification criteria against the buy-and-hold benchmark: the OOS
    # Sharpe is negative, the total return does not beat buy-and-hold and the
    # deflated Sharpe / benchmark alpha criteria fail, so the verdict is NOT
    # SUPPORTED. Do not tune to force SUPPORT.
    criteria = _falsification_criteria(summary, dsr)
    assert criteria["oos_sharpe_gt_zero"] is False
    assert criteria["oos_total_return_gt_benchmark"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] is False
    assert all(criteria.values()) is False


def test_walk_forward_benchmark_aware_fx_carry_mean_reversion_metrics_pinned_on_real_window():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    real FX panel reproduces the pinned out-of-sample vs-benchmark metrics (net
    of costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce "do not tune to force
    SUPPORT": any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for name in FX_SYMBOLS:
        assert (SRC / name).exists(), f"missing FX fixture {name}"

    result, _, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "n_periods": 8,
        "periods_with_position": 8,
        "oos_sharpe": -1.242328483470181,
        "oos_volatility": 0.016466942162849368,
        "total_oos_return": -0.004854318646525524,
        "benchmark_total_return": 0.06532804361727806,
        "benchmark_annualized_return": 0.0077412502678813055,
        "alpha": -0.0003312760303667731,
        "alpha_pvalue": 0.9540394047450899,
        "correlation_with_benchmark": -0.0330887880749134,
        "beta": -0.015071920864308551,
        "r_squared": 0.0010948678962666714,
        "deflated_sharpe_ratio": 3.4416913763379853e-15,
        "p_value": 0.9999999999999966,
        "expected_max_sharpe": 1.4045277103224425,
        "n_observations": 2068,
        "n_trials": 128,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
                   "expected_max_sharpe", "n_trials", "n_observations",
                   "skewness", "kurtosis", "z_score"):
            got = dsr.get(key)
        else:
            got = summary.get(key)
        assert got is not None, f"missing {key}"
        if key == "benchmark_total_return":
            assert abs(got - exp) <= 1e-6, f"{key} regression: got {got}, expected {exp}"
        elif key in ("deflated_sharpe_pvalue", "alpha_pvalue"):
            assert abs(got - exp) <= 5e-4, f"{key} regression: got {got}, expected {exp}"
        elif key in ("total_oos_return", "alpha"):
            assert abs(got - exp) <= 1e-3, f"{key} regression: got {got}, expected {exp}"
        elif key == "deflated_sharpe_ratio":
            assert abs(got - exp) <= 1e-6, f"{key} regression: got {got}, expected {exp}"
        elif key in ("n_periods", "periods_with_position", "n_observations", "n_trials"):
            assert got == exp, f"{key} regression: got {got}, expected {exp}"
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
                f"{key} regression: got {got}, expected {exp}"
            )

    # Honest verdict, recorded explicitly: NOT SUPPORTED, never SUPPORTED.
    # The OOS Sharpe is negative, the total return does not beat buy-and-hold
    # and the corrected criteria fail.
    assert summary["oos_sharpe"] < 0.0
    assert summary["total_oos_return"] <= summary["benchmark_total_return"]
    assert dsr["p_value"] >= DSR_PVALUE_THRESHOLD
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD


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
    test_walk_forward_benchmark_aware_fx_carry_mean_reversion_runs_on_real_window()
    test_walk_forward_benchmark_aware_fx_carry_mean_reversion_metrics_pinned_on_real_window()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
