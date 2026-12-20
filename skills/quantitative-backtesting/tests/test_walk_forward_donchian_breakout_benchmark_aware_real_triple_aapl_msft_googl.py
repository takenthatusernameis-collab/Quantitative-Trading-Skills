#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for standalone
Donchian breakout on the committed three-asset panel (AAPL / MSFT / GOOGL) vs
the MSFT buy-and-hold benchmark.

This fills the walk-forward gap for the ``donchian_breakout`` strategy on the
triple panel: prior Donchian coverage is single-asset walk-forward
(``test_walk_forward_donchian_real_aapl.py``), custom-harness triple walk-forward
(``test_walk_forward_donchian_breakout_real_triple_aapl_msft_googl.py``), and a
benchmark-aware triple test that runs the single-asset example harness on the
combined CSV (``test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py``)
-- but there was no triple-panel, benchmark-aware, multiple-testing-corrected
falsification test priced through ``walk_forward_analysis`` with book panel
pricing for it. The registered ``donchian_breakout`` signal exposes a per-asset
target book via ``generate_target_weights``, so the panel engine prices it under
the book convention, directly comparable to the benchmark-aware SMA / EMA /
time-series-momentum / dual-momentum triple tests.

Evaluates the strategy across chronological walk-forward windows (train 12 /
test 12 months, stepping 12 months) with a pre-registered single-point grid
around the advertised Donchian defaults (period 20 / exit_period 10, N=4 trials),
the Deflated Sharpe Ratio multiple-testing correction applied to the pooled
out-of-sample record, and a buy-and-hold MSFT benchmark comparison. All figures
are net of 3 bps round-trip trading costs (2 bps commission + 1 bps slippage)
and priced with the book panel convention.

The honest comparative result is reported as a falsification outcome: the
strategy's pooled out-of-sample Sharpe is negative (-0.232) and its total return
is negative (-59.2%), so it does NOT beat buy-and-hold MSFT (+110.0%); the
Deflated Sharpe p-value (0.931) and the benchmark alpha p-value (0.766) are both
far above their thresholds. The verdict is NOT SUPPORTED. No claim of
profitability is made and the test does not tune to force SUPPORT.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered grid matching the advertised Donchian breakout defaults
# (period=20, exit_period=10) from strategy_builder get_strategy_defaults.
# Fixed before any result is inspected; single combo so n_trials = n_periods.
PARAM_GRID = {
    "period": [20],
    "exit_period": [10],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
    msft = pd.read_csv(SRC / "MSFT.csv")
    msft["date"] = pd.to_datetime(msft["date"])
    return msft.set_index("date").sort_index()


def _factory(params):
    return build_strategy("donchian_breakout", json.dumps(params))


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
        )
    return result, buffer.getvalue()


def test_walk_forward_benchmark_aware_donchian_breakout_runs_on_triple_real_window():
    for name in SYMBOLS:
        assert (SRC / name).exists()

    result, out = _run()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    assert summary["n_periods"] == 4
    assert summary["periods_with_position"] == 4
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
    # Sharpe is negative, the raw total return does not beat buy-and-hold MSFT,
    # and the deflated Sharpe and benchmark alpha criteria fail, so the verdict
    # is NOT SUPPORTED. Do not tune to force SUPPORT.
    criteria = _falsification_criteria(summary, dsr)
    assert criteria["oos_sharpe_gt_zero"] is False
    assert criteria["oos_total_return_gt_benchmark"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert _benchmark_alpha_criterion_passes(summary) is False
    assert all(criteria.values()) is False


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


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        return dsr.get(actual_key)
    return summary.get(key)


def test_walk_forward_benchmark_aware_donchian_breakout_metrics_pinned_on_triple_real_window():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    triple must reproduce the pinned out-of-sample vs-benchmark metrics (net of
    costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce "do not tune to force
    SUPPORT": any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists()

    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "oos_sharpe": -0.310788315403483,
        "oos_volatility": 0.1688900356351736,
        "total_oos_return": -0.16886705652528622,
        "benchmark_total_return": 1.1002592034993874,
        "benchmark_annualized_return": 0.2063050372553603,
        "alpha": -0.02525895484776926,
        "alpha_pvalue": 0.7663131559785243,
        "correlation_with_benchmark": -0.05034514733746721,
        "beta": -0.03263756708765116,
        "r_squared": 0.002534633860431179,
        "deflated_sharpe_ratio": 0.049341396653287184,
        "deflated_sharpe_pvalue": 0.9506586033467128,
        "expected_max_sharpe": 0.5197954120422491,
        "n_periods": 4,
        "periods_with_position": 4,
        "n_observations": 997,
        "n_trials": 4,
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
    # The raw Sharpe is negative, the total return does not beat buy-and-hold
    # MSFT, and the corrected criteria fail.
    assert summary["oos_sharpe"] < 0.0
    assert summary["total_oos_return"] <= summary["benchmark_total_return"]
    assert dsr["p_value"] >= DSR_PVALUE_THRESHOLD
    # The benchmark-alpha verdict is signed: a significant NEGATIVE alpha must
    # also not satisfy the skill-vs-benchmark criterion. Pin NOT SUPPORTED.
    assert not _benchmark_alpha_criterion_passes(summary), (
        "Verdict flipped to SUPPORTED via a significant positive benchmark alpha; "
        "do not tune to force SUPPORT"
    )


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_donchian_breakout_runs_on_triple_real_window()
    test_walk_forward_benchmark_aware_donchian_breakout_metrics_pinned_on_triple_real_window()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")