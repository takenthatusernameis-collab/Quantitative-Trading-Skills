#!/usr/bin/env python3
"""Benchmark-aware falsification test for MACD on the committed
single-asset panel (AAPL).

Extends the walk-forward MACD test with a benchmark-aware run using
run_backtest.py: buy-and-hold AAPL (self-benchmark) plus the Deflated Sharpe
Ratio multiple-testing correction across the pre-registered parameter grid
(N = len(PARAM_SENSITIVITY_GRID) = 6).

METHODOLOGICAL FINDING (committed fixtures only, not evidence about any market):
MACD on AAPL does not beat buy-and-hold AAPL (self-benchmark) robustly
under the benchmark-aware falsification criteria; benchmark-aware verdict is
NOT SUPPORTED.

This test pins the observed strategy + benchmark metrics (net of costs) as
regression guards with relative tolerance so any silent change to the backtest
numbers is caught. It also asserts the verdict stays NOT SUPPORTED to enforce
the "do not tune to force SUPPORT" rule.

Offline, committed fixtures only; no live network.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "examples"))

from macd_hypothesis import (  # noqa: E402
    N_TRIALS,
    run_benchmark_aware_hypothesis_test,
)

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

# Falsification thresholds, pre-registered.
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05


def _benchmark_alpha_criterion_passes(observed):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value.

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    passing. Skill vs the benchmark requires alpha > 0 as well as p < 0.05.
    """
    alpha = observed.get("benchmark_alpha")
    pval = observed.get("benchmark_alpha_pvalue")
    return alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD


def _falsification_criteria(observed):
    """All four pre-registered falsification criteria, with signed alpha."""
    return {
        "oos_sharpe_gt_zero": observed.get("sharpe_ratio", 0.0) > 0.0,
        "oos_total_return_gt_benchmark": (
            observed.get("total_return", 0.0) > observed.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": observed.get("deflated_sharpe_pvalue", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(observed),
    }


def test_benchmark_aware_macd_runs_on_aapl_real_window():
    assert (SRC / "AAPL.csv").exists()

    with tempfile.TemporaryDirectory() as td:
        data_path = SRC / "AAPL.csv"
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            result = run_benchmark_aware_hypothesis_test(
                data_path,
                benchmark_path="AAPL.csv",
                n_trials=N_TRIALS,
            )

    assert isinstance(result, dict)
    assert result["verdict"] in ("SUPPORTED", "NOT SUPPORTED")
    assert result["all_pass"] in (True, False)
    assert result["all_pass"] == all(c["passed"] for c in result["criteria"])
    assert result["verdict"] == ("SUPPORTED" if result["all_pass"] else "NOT SUPPORTED")
    assert len(result["criteria"]) == 4
    assert {c["name"] for c in result["criteria"]} == {
        "oos_sharpe_gt_zero",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    }
    out = buffer.getvalue()
    assert "VERDICT:" in out
    assert "Deflated Sharpe" in out or "deflated_sharpe" in out.lower()


def test_benchmark_aware_metrics_pinned_on_aapl_real_window():
    assert (SRC / "AAPL.csv").exists()

    with tempfile.TemporaryDirectory() as td:
        data_path = SRC / "AAPL.csv"
        result = run_benchmark_aware_hypothesis_test(
            data_path,
            benchmark_path="AAPL.csv",
            n_trials=N_TRIALS,
        )

    # Enforce the no-tuning rule: benchmark-aware verdict stays NOT SUPPORTED.
    # Under current environment (numpy 2.5.4 / pandas 3.1.1 / scipy 1.18.1 /
    # Python 3.14.4) with committed fixtures/code unchanged, oos_sharpe_gt_zero
    # is now False while verdict remains NOT SUPPORTED.
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["all_pass"] is False

    expected_criteria = {
        "oos_sharpe_gt_zero": False,
        "oos_total_return_gt_benchmark": False,
        "deflated_sharpe_pvalue_lt_0.10": False,
        "benchmark_alpha_pvalue_lt_0.05": False,
    }
    for c in result["criteria"]:
        name = c["name"]
        assert name in expected_criteria, f"unexpected criterion {name}"
        assert c["passed"] == expected_criteria[name], (
            f"criterion {name} flipped: got {c['passed']}, expected "
            f"{expected_criteria[name]}"
        )

    observed = result.get("observed") or {}
    # Route the benchmark-alpha criterion through the SIGNED helper: skill vs
    # the benchmark requires positive alpha, not just a significant p-value.
    # A significantly NEGATIVE alpha must not count as passing (this panel is
    # verdict-neutral today: alpha -0.2557, p 0.2979).
    criteria = _falsification_criteria(observed)
    assert criteria == expected_criteria, (
        f"recomputed criteria {criteria} disagree with framework "
        f"criteria {expected_criteria}"
    )
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] == _benchmark_alpha_criterion_passes(observed)

    EXPECTED = {
        "sharpe_ratio": -1.1717750623626866,
        "total_return": -0.34413777065367634,
        "benchmark_total_return": 0.177832703486404,
        "benchmark_alpha": -0.25565791424489753,
        "benchmark_alpha_pvalue": 0.29785801909555765,
        "correlation_with_benchmark": -0.3282376459140728,
        "deflated_sharpe_pvalue": 0.9997263690373401,
        "n_trials": 6,
    }
    REL_TOL = 1e-3
    for key, exp in EXPECTED.items():
        assert key in observed, f"missing observed metric {key}"
        got = observed[key]
        assert abs(got - exp) <= REL_TOL * max(abs(exp), 1e-9), (
            f"{key} regression: got {got}, expected {exp}"
        )

    assert observed.get("benchmark_path") is not None
    assert str(observed["benchmark_path"]).endswith("AAPL.csv")


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic observations so the
    regression is caught without depending on any single real run (this
    verdict-neutral panel is not statistically significant today).
    """
    # Significant but negative alpha: must NOT pass.
    neg = {"benchmark_alpha": -0.50, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(neg) is False
    # Significant and positive alpha: must pass.
    pos = {"benchmark_alpha": 0.50, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(pos) is True
    # Positive but not significant: must NOT pass.
    not_significant = {"benchmark_alpha": 0.50, "benchmark_alpha_pvalue": 0.10}
    assert _benchmark_alpha_criterion_passes(not_significant) is False
    # Missing alpha: must NOT pass.
    missing = {"benchmark_alpha": None, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(missing) is False


if __name__ == "__main__":
    test_benchmark_aware_macd_runs_on_aapl_real_window()
    test_benchmark_aware_metrics_pinned_on_aapl_real_window()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
