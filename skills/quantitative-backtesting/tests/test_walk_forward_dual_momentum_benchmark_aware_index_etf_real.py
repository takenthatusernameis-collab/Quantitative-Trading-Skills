#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
DUAL MOMENTUM (absolute + relative momentum) on the committed REAL-market
index ETF universe (SPY, QQQ, IWM, EFA, EEM, VNQ) vs the equal-weight
buy-and-hold benchmark.

V40 pre-registration: index_etf_real + dual_momentum (new hypothesis class
on index_etf_real; dual_momentum not tested on index_etf_real before).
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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "index_etf_real"

COMMISSION = 0.00005
SLIPPAGE = 0.00005

HELD_OUT_START = pd.Timestamp("2024-01-01")

PARAM_GRID = {
    "lookback": [63, 126, 252],
    "top_quantile": [0.2],
    "risk_free_rate": [0.0],
}

TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

INDEX_SYMBOLS = (
    "EEM.csv", "EFA.csv", "IWM.csv", "QQQ.csv", "SPY.csv", "VNQ.csv",
)


def _build_panel():
    panel = {}
    for name in INDEX_SYMBOLS:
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
            panel_warmup=False,
        )
    return result, buffer.getvalue()


def test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_runs():
    for name in INDEX_SYMBOLS:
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


def test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_held_out_excluded():
    panel = _build_panel()
    max_date = max(df.index.max() for df in panel.values())
    assert max_date < HELD_OUT_START
    raw = pd.read_csv(SRC / "SPY.csv")
    raw["date"] = pd.to_datetime(raw["date"])
    assert raw["date"].max() >= HELD_OUT_START
    result, _ = _run()
    oos = result["oos_returns"]
    oos_index = oos.index if hasattr(oos, "index") else None
    if oos_index is not None and len(oos_index) > 0:
        assert max(oos_index) < HELD_OUT_START


def _get(dsr, summary, key):
    actual_key = "p_value" if key == "deflated_sharpe_pvalue" else key
    if key in ("deflated_sharpe_ratio", "deflated_sharpe_pvalue", "p_value",
               "expected_max_sharpe", "n_trials", "n_observations", "skewness",
               "kurtosis", "z_score"):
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


def test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_falsification_criteria():
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    criteria = _falsification_criteria(summary, dsr)
    print("\n=== V40 Index ETF Real Dual Momentum Falsification Criteria ===")
    for name, passed in criteria.items():
        print(f"  {name}: {'PASS' if passed else 'FAIL'}")
    print(f"  Overall verdict: {'SUPPORTED' if all(criteria.values()) else 'NOT SUPPORTED'}")
    assert all(k in criteria for k in [
        "oos_sharpe_gt_zero",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


_EXPECTED = {
    "oos_sharpe": 0.20515140431056383,
    "total_oos_return": 0.24411515567071929,
    "benchmark_total_return": 0.3679286844324432,
    "deflated_sharpe_pvalue": 0.9767241711470963,
    "alpha_pvalue": 0.5193250525433383,
    "n_periods": 6,
    "n_trials": 12,
}


def test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_metrics_pinned():
    if not _EXPECTED or "oos_sharpe" not in _EXPECTED:
        import pytest
        pytest.skip("Pinned metrics not yet established")
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]
    REL_TOL = 1e-3
    for key, exp in _EXPECTED.items():
        got = _get(dsr, summary, key)
        assert got is not None, f"missing {key}"
        if key == "benchmark_total_return":
            assert abs(got - exp) <= 1e-6
        elif key in ("deflated_sharpe_pvalue", "alpha_pvalue"):
            assert abs(got - exp) <= 5e-4
        elif key in ("total_oos_return", "alpha"):
            assert abs(got - exp) <= 1e-3
        elif key in ("n_periods", "periods_with_position", "n_observations", "n_trials"):
            assert got == exp
        else:
            assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9)


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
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
    test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_runs()
    test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_held_out_excluded()
    test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_falsification_criteria()
    test_walk_forward_benchmark_aware_dual_momentum_index_etf_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK")
