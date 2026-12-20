#!/usr/bin/env python3
"""CPCV benchmark-aware falsification test for cross-sectional momentum
on the committed pair (AAPL / GOOGL) vs the MSFT buy-and-hold benchmark.

Evaluates the strategy with Combinatorially Purged Cross-Validation on
committed fixtures only, with the Deflated Sharpe Ratio multiple-testing
correction applied to the pooled out-of-sample record and a buy-and-hold
MSFT benchmark comparison. Asymmetric quantiles are used so the strategy
takes a genuine directional position under book pricing.

The honest comparative result is reported as a falsification outcome: the
strategy does not beat the benchmark and the deflated Sharpe is not
statistically distinguishable from the multiple-testing-corrected null.
No claim of profitability is made.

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

from walk_forward import cpcv_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

N_SPLITS = 5
TEST_SIZE = 0.2
PARAM_GRID = {"lookback": [60], "top_quantile": [0.4], "bottom_quantile": [0.2]}

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _build_pair_data():
    aapl = pd.read_csv(SRC / "AAPL.csv")
    googl = pd.read_csv(SRC / "GOOGL.csv")
    aapl["date"] = pd.to_datetime(aapl["date"])
    googl["date"] = pd.to_datetime(googl["date"])
    aapl = aapl.set_index("date").sort_index()
    googl = googl.set_index("date").sort_index()
    return {"AAPL": aapl, "GOOGL": googl}


def _build_benchmark():
    msft = pd.read_csv(SRC / "MSFT.csv")
    msft["date"] = pd.to_datetime(msft["date"])
    return msft.set_index("date").sort_index()


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _run():
    data = _build_pair_data()
    benchmark = _build_benchmark()
    buffer = io.StringIO()
    with warnings_context():
        with contextlib.redirect_stdout(buffer):
            result = cpcv_analysis(
                data=data,
                strategy_factory=_factory,
                param_grid=PARAM_GRID,
                n_splits=N_SPLITS,
                test_size=TEST_SIZE,
                n_jobs=1,
                panel_pricing="book",
                benchmark=benchmark,
                apply_deflation=True,
                validate_pit=True,
            )
    return result


class warnings_context:
    def __enter__(self):
        import warnings
        warnings.simplefilter("always")
        return self

    def __exit__(self, *args):
        return False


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


def test_cpcv_benchmark_aware_runs_on_pair_real_window():
    for name in ("AAPL.csv", "GOOGL.csv", "MSFT.csv"):
        assert (SRC / name).exists()

    result = _run()

    assert isinstance(result, dict)
    assert "summary" in result and "oos_returns" in result
    assert len(result["oos_returns"]) > 0

    summary = result["summary"]
    dsr = summary.get("deflated_sharpe")

    # Point-in-time controls engaged on the input data.
    pit = result.get("point_in_time_validation")
    assert pit is not None and pit.get("passed") is True
    assert summary.get("bias_controls_engaged") is True

    # Benchmark comparison present on the pooled out-of-sample record.
    assert summary.get("benchmark_total_return") is not None
    assert summary.get("alpha") is not None
    assert summary.get("alpha_pvalue") is not None
    assert summary.get("correlation_with_benchmark") is not None

    # Aggregate multiple-testing correction on the pooled OOS record.
    assert dsr is not None
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials") is not None and dsr["n_trials"] >= 1

    # Falsification criteria against the buy-and-hold benchmark (honest:
    # every criterion fails, so the verdict is NOT SUPPORTED).
    criteria = _falsification_criteria(summary, dsr)
    failed = [name for name, passed in criteria.items() if not passed]
    assert len(failed) == len(criteria), (
        "expected all falsification criteria to fail (NOT SUPPORTED), "
        f"failed={failed}"
    )


def test_cpcv_benchmark_aware_metrics_pinned_on_pair_real_window():
    result = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    EXPECTED = {
        "total_oos_return": 0.007647309805853153,
        "oos_sharpe": -0.03565004751766523,
        "benchmark_total_return": 0.199265292227355,
        "alpha": 0.02260543793253493,
        "alpha_pvalue": 0.8590210920490734,
        "correlation_with_benchmark": -0.06138435868310325,
        "beta": -0.030554496724447523,
        "r_squared": 0.0037680394909358483,
        "deflated_sharpe_ratio": 0.3951676557854952,
        "deflated_sharpe_pvalue": 0.6048323442145048,
        "expected_max_sharpe": 0.24199474690579673,
        "dsr_n_trials": 4,
        "dsr_n_observations": 232,
    }

    # Strategy/benchmark metrics
    for k in ["total_oos_return", "oos_sharpe", "benchmark_total_return",
              "alpha", "alpha_pvalue", "correlation_with_benchmark", "beta", "r_squared"]:
        assert abs(summary[k] - EXPECTED[k]) < 1e-3, f"{k}: got {summary[k]}, exp {EXPECTED[k]}"

    # DSR metrics
    assert abs(dsr["deflated_sharpe_ratio"] - EXPECTED["deflated_sharpe_ratio"]) < 1e-3
    assert abs(dsr["p_value"] - EXPECTED["deflated_sharpe_pvalue"]) < 1e-3
    assert abs(dsr["expected_max_sharpe"] - EXPECTED["expected_max_sharpe"]) < 1e-3
    assert dsr["n_trials"] == EXPECTED["dsr_n_trials"]
    assert dsr["n_observations"] == EXPECTED["dsr_n_observations"]

    # Honest verdict routed through the SIGNED benchmark-alpha criterion: a
    # significant NEGATIVE alpha must not count as passing. V-cpcv is
    # verdict-neutral today (alpha +0.0226, p 0.8590), so this is defense-in-
    # depth and the count is unchanged (0/4 -> NOT SUPPORTED).
    assert not (
        summary["oos_sharpe"] > 0.0
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
    ), "verdict flipped to SUPPORTED; do not tune to force SUPPORT"


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significant NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic summaries so the
    regression is caught without depending on any single real run (this
    verdict-neutral panel is not statistically significant today).
    """
    # Significant but negative alpha: must NOT pass.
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
    test_cpcv_benchmark_aware_runs_on_pair_real_window()
    test_cpcv_benchmark_aware_metrics_pinned_on_pair_real_window()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
