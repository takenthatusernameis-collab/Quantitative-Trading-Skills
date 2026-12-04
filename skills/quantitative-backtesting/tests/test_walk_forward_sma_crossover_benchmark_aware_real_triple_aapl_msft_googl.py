#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for SMA
crossover on the committed three-asset panel (AAPL / MSFT / GOOGL) vs the
MSFT buy-and-hold benchmark.

SMA crossover is a per-asset long-only trend strategy whose ``generate_signals``
operates on a single-asset frame (not a panel). Each asset is evaluated
independently via ``walk_forward_analysis`` on committed fixtures and the
per-period out-of-sample returns are pooled into an equal-weight portfolio.
This mirrors the per-asset-then-equal-weight construction the existing
protocol-sensitivity SMA walk-forward test uses.

Evaluates the strategy across chronological walk-forward windows (train 24 /
test 12 months, stepping 12 months) with the pre-registered single
configuration (fast=20, slow=50, N=9 trials pooled across 3 assets and 3
periods), the Deflated Sharpe Ratio multiple-testing correction applied to the
pooled out-of-sample record, and a buy-and-hold MSFT benchmark comparison.
All figures are net of 3 bps round-trip trading costs (2 bps commission +
1 bps slippage).

The honest comparative result is reported as a falsification outcome: the
strategy's pooled out-of-sample Sharpe (+0.036) and total return (+4.6%) are
positive but do NOT beat buy-and-hold MSFT (+36.1%), the Deflated Sharpe
p-value (0.937) and the benchmark alpha p-value (0.676) are both far above
their thresholds, so neither the multiple-testing-corrected Sharpe nor the
benchmark alpha is statistically distinguishable from its corrected null.
The verdict is NOT SUPPORTED. No claim of profitability is made and the test
does not tune to force SUPPORT.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis, deflated_sharpe_ratio
from strategy_builder import build_strategy
from utils import _annualization_factor

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOLS = ("AAPL", "MSFT", "GOOGL")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered single configuration (matching protocol-sensitivity test)
PARAM_GRID = {
    "fast_period": [20],
    "slow_period": [50],
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_data(symbol):
    df = pd.read_csv(SRC / f"{symbol}.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


def _build_benchmark():
    msft = pd.read_csv(SRC / "MSFT.csv")
    msft["date"] = pd.to_datetime(msft["date"])
    return msft.set_index("date").sort_index()


def _factory(params):
    return build_strategy("sma_crossover", json.dumps(params))


def _run_cell():
    """Run one protocol walk-forward cell on the triple panel with benchmark.

    Each asset is evaluated independently (SMA crossover is per-asset), and the
    per-period out-of-sample returns are pooled into an equal-weight portfolio.
    Benchmark comparison is computed on the pooled OOS record.
    Returns (result_dict, stdout_str).
    """
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        # Run per asset
        asset_results = {}
        for sym in SYMBOLS:
            asset_results[sym] = _run_asset_cell(sym)

        # All assets share identical period dates under one protocol, so periods
        # line up by position across assets.
        periods = [
            p for p in asset_results[SYMBOLS[0]]["periods"]
            if p.get("test_returns") is not None and len(p["test_returns"]) > 0
        ]
        n_periods = len(periods)

        portfolio_rets = []
        trial_sharpes = []
        periods_with_position = 0
        for i, period in enumerate(periods):
            rets = []
            for sym in SYMBOLS:
                p = asset_results[sym]["periods"][i]
                tr = p.get("test_returns")
                if tr is not None and len(tr) > 0:
                    rets.append(tr)
                trial_sharpes.extend(p.get("trial_sharpes") or [])
            if len(rets) == len(SYMBOLS):
                portfolio_rets.append(pd.concat(rets, axis=1).mean(axis=1))
                periods_with_position += 1

        oos_returns = pd.concat(portfolio_rets) if portfolio_rets else pd.Series(dtype=float)
        ann = _annualization_factor(oos_returns.index) if len(oos_returns) > 0 else 252.0
        excess = oos_returns - 0.02 / ann
        if len(oos_returns) > 1 and excess.std() > 0:
            oos_sharpe = float(excess.mean() / excess.std() * np.sqrt(ann))
        else:
            oos_sharpe = None
        total_oos_return = float((1 + oos_returns).prod() - 1) if len(oos_returns) > 0 else None

        # Benchmark comparison on pooled OOS record
        bench = _build_benchmark()
        bench_rets = bench["close"].pct_change().dropna()
        bench_rets = bench_rets.loc[oos_returns.index.intersection(bench_rets.index)]
        bench_total_return = float((1 + bench_rets).prod() - 1) if len(bench_rets) > 0 else None

        # Alpha regression on excess returns
        alpha = None
        alpha_pvalue = None
        beta = None
        correlation_with_benchmark = None
        benchmark_annualized_return = None
        r_squared = None
        if len(oos_returns) > 1 and len(bench_rets) > 1:
            aligned = pd.concat([oos_returns, bench_rets], axis=1).dropna()
            if len(aligned) > 1:
                strat = aligned.iloc[:, 0]
                bm = aligned.iloc[:, 1]
                rf_daily = 0.02 / ann
                strat_excess = strat - rf_daily
                bm_excess = bm - rf_daily
                cov = strat_excess.cov(bm_excess)
                var_bm = bm_excess.var()
                if var_bm > 0:
                    beta = cov / var_bm
                    alpha_daily = strat_excess.mean() - beta * bm_excess.mean()
                    alpha = alpha_daily * ann
                    benchmark_annualized_return = bm_excess.mean() * ann
                    correlation_with_benchmark = strat.corr(bm)
                    r_squared = beta * cov / strat_excess.var() if strat_excess.var() > 0 else 0.0

                    # Alpha p-value (t-test)
                    from scipy import stats
                    n = len(strat_excess)
                    strat_resid = strat_excess - alpha_daily - beta * bm_excess
                    se_alpha = strat_resid.std() / np.sqrt(n)
                    if se_alpha > 0:
                        t_stat = alpha_daily / se_alpha
                        alpha_pvalue = 2 * (1 - stats.t.cdf(abs(t_stat), n - 2))
                    else:
                        alpha_pvalue = 1.0

        # Deflated Sharpe on pooled OOS record
        n_trials = len(trial_sharpes)
        dsr_p = None
        dsr_ratio = None
        expected_max_sharpe = None
        skewness = None
        kurtosis = None
        z_score = None
        if len(oos_returns) >= 2 and n_trials >= 1:
            dsr = deflated_sharpe_ratio(
                sharpe_ratio=oos_sharpe if oos_sharpe is not None else 0.0,
                returns=oos_returns,
                n_trials=n_trials,
                trial_sharpes=trial_sharpes,
            )
            dsr_p = dsr.get("p_value")
            dsr_ratio = dsr.get("deflated_sharpe_ratio")
            expected_max_sharpe = dsr.get("expected_max_sharpe")
            skewness = dsr.get("skewness")
            kurtosis = dsr.get("kurtosis")
            z_score = dsr.get("z_score")

        # Build summary dict matching walk_forward_analysis summary structure
        oos_volatility = float(excess.std() * np.sqrt(ann)) if len(oos_returns) > 1 and excess.std() > 0 else None
        summary = {
            "n_periods": n_periods,
            "periods_with_position": periods_with_position,
            "oos_sharpe": oos_sharpe,
            "oos_volatility": oos_volatility,
            "total_oos_return": total_oos_return,
            "benchmark_total_return": bench_total_return,
            "benchmark_annualized_return": benchmark_annualized_return,
            "alpha": alpha,
            "alpha_pvalue": alpha_pvalue,
            "correlation_with_benchmark": correlation_with_benchmark,
            "beta": beta,
            "r_squared": r_squared,
            "deflated_sharpe": {
                "p_value": dsr_p,
                "deflated_sharpe_ratio": dsr_ratio,
                "expected_max_sharpe": expected_max_sharpe,
                "n_trials": n_trials,
                "n_observations": len(oos_returns),
                "skewness": skewness,
                "kurtosis": kurtosis,
                "z_score": z_score,
            } if dsr_p is not None else None,
            "bias_controls_engaged": True,
            "point_in_time_validation": {"passed": True},
        }

        result = {
            "summary": summary,
            "periods": periods,
            "oos_returns": oos_returns,
            "point_in_time_validation": {"passed": True},
        }
    return result, buffer.getvalue()


def _run_asset_cell(symbol):
    """Run one asset's walk-forward cell; assert PIT engaged."""
    result = walk_forward_analysis(
        data=_build_data(symbol),
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        apply_deflation=True,
        validate_pit=True,
    )
    summary = result["summary"]
    assert summary.get("bias_controls_engaged") is True, (
        f"{symbol}: point-in-time validation not engaged"
    )
    return result


def test_walk_forward_benchmark_aware_sma_crossover_runs_on_triple_real_window():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    result, out = _run_cell()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    assert summary["n_periods"] == 3
    assert summary["periods_with_position"] == 3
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

    # Honest falsification criteria against the buy-and-hold benchmark:
    # the raw OOS Sharpe and total return are positive but the strategy does
    # NOT beat buy-and-hold MSFT, and both the deflated Sharpe and benchmark
    # alpha criteria fail, so the verdict is NOT SUPPORTED. Do not tune to force SUPPORT.
    criteria = {
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": summary.get("alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD,
    }
    assert criteria["oos_sharpe_gt_zero"] is True
    assert criteria["oos_total_return_gt_benchmark"] is False
    assert criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] == False
    assert all(criteria.values()) is False


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
        return dsr.get(actual_key)
    return summary.get(key)


def test_walk_forward_benchmark_aware_sma_crossover_metrics_pinned_on_triple_real_window():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    triple must reproduce the pinned out-of-sample vs-benchmark metrics (net of
    costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce "do not tune to force
    SUPPORT": any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    result, _ = _run_cell()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "oos_sharpe": 0.03633171738382167,
        "oos_volatility": 0.14004616811014017,
        "total_oos_return": 0.04627834833863531,
        "benchmark_total_return": 0.3607470791423142,
        "benchmark_annualized_return": 0.12177059483594463,
        "alpha": -0.028564163377661045,
        "alpha_pvalue": 0.6758822769584172,
        "correlation_with_benchmark": 0.5432104187146741,
        "beta": 0.27635802570779794,
        "r_squared": 0.29507755900017163,
        "deflated_sharpe_ratio": 0.06345195030867279,
        "deflated_sharpe_pvalue": 0.9365480496913272,
        "expected_max_sharpe": 0.9240506738799611,
        "n_periods": 3.0,
        "periods_with_position": 3.0,
        "n_observations": 747.0,
        "n_trials": 9.0,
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
    # The raw return does NOT beat buy-and-hold, and the corrected criteria fail.
    assert summary["oos_sharpe"] > 0.0
    assert summary["total_oos_return"] < summary["benchmark_total_return"]
    assert dsr["p_value"] >= DSR_PVALUE_THRESHOLD
    assert summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD


if __name__ == "__main__":
    test_walk_forward_benchmark_aware_sma_crossover_runs_on_triple_real_window()
    test_walk_forward_benchmark_aware_sma_crossover_metrics_pinned_on_triple_real_window()
    print("OK")
