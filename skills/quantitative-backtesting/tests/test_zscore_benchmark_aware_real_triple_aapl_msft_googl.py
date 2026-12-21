#!/usr/bin/env python3
"""Benchmark-aware falsification test for multi-pair z-score mean reversion on
the committed three-asset panel (AAPL / MSFT / GOOGL).

Extends test_zscore_hypothesis_real_triple_aapl_msft_googl.py with the
benchmark-aware run: buy-and-hold MSFT (the strongest name on the panel over
the held-out window, ~90% total return) plus the Deflated Sharpe Ratio
multiple-testing correction across the pre-registered parameter grid
(N = len(PARAM_SENSITIVITY_GRID) = 6).

METHODOLOGICAL FINDING (committed fixtures only, not evidence about any market):
multi-pair z-score mean reversion posts a positive out-of-sample Sharpe
(0.23, net of 3bps round-trip costs) but does NOT beat buy-and-hold MSFT
(return 8.9% vs 90.2%), the benchmark alpha is not statistically significant
(raw p = 0.61), and the Deflated Sharpe p-value is not significant (p = 0.94
across 6 trials). Benchmark-aware verdict: NOT SUPPORTED.

This test pins the observed strategy + benchmark metrics (net of costs) as
regression guards with relative tolerance so any silent change to the backtest
numbers is caught. It also asserts the verdict stays NOT SUPPORTED to enforce
the "do not tune to force SUPPORT" rule: a future change that silently flips
the benchmark-aware verdict to SUPPORTED (parameter hunting) is a regression.

The ``multi_pair_zscore_mean_reversion`` strategy trades every pair in the
panel and aggregates into a book priced under ``--panel-pricing book``; the
single-pair guard on ``MeanReversionZScore`` (exactly two assets) is left
untouched.

Offline, committed fixtures only; no live network.
"""
import contextlib
import io
import sys
import tempfile
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "examples"))

from zscore_mean_reversion_hypothesis import (  # noqa: E402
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


def _build_triple_csv(dest: Path) -> Path:
    frames = []
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        frame = pd.read_csv(SRC / name)
        frame["symbol"] = Path(name).stem
        frames.append(frame)
    combined = pd.concat(frames, ignore_index=True)
    out = dest / "aapl_msft_googl_triple.csv"
    combined.to_csv(out, index=False)
    return out


def test_benchmark_aware_zscore_runs_on_triple_real_window():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        data_path = _build_triple_csv(d)
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            result = run_benchmark_aware_hypothesis_test(
                data_path,
                benchmark_path="MSFT.csv",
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


def test_benchmark_aware_metrics_pinned_on_triple_real_window():
    """Regression guard: the benchmark-aware run on the committed triple must
    reproduce the pinned out-of-sample vs-benchmark metrics so a silent change
    to the backtest numbers is caught. Relative tolerance only, never exact
    equality (last decimals depend on the numpy/pandas build).

    The verdict is pinned as NOT SUPPORTED to enforce "do not tune to force
    SUPPORT": any future change that silently flips this to SUPPORTED fails
    this test.
    """
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists()

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        data_path = _build_triple_csv(d)
        result = run_benchmark_aware_hypothesis_test(
            data_path,
            benchmark_path="MSFT.csv",
            n_trials=N_TRIALS,
        )

    # Enforce the no-tuning rule: benchmark-aware verdict stays NOT SUPPORTED.
    assert result["verdict"] == "NOT SUPPORTED"
    assert result["all_pass"] is False

    expected_criteria = {
        "oos_sharpe_gt_zero": True,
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
    # This triple has POSITIVE alpha (+3.40%) but p 0.5543, so it must NOT
    # pass; a p-value-only rule would wrongly count it as passing.
    assert not _benchmark_alpha_criterion_passes(observed), (
        "benchmark-alpha criterion flipped to PASS; do not tune to force SUPPORT"
    )

    # Cross-check the framework criteria against the independently recomputed
    # pre-registered set (signed alpha), so the pinned verdict cannot drift.
    criteria = _falsification_criteria(observed)
    assert criteria == expected_criteria, (
        f"recomputed criteria {criteria} disagree with framework "
        f"criteria {expected_criteria}"
    )
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] == _benchmark_alpha_criterion_passes(observed)

    # Re-pinned session 231 after multi_pair gross normalization (aggregate
    # book divided by the pair count); verdict unchanged: NOT SUPPORTED.
    EXPECTED = {
        "sharpe_ratio": 0.31260756502368003,
        "total_return": 0.04612079755320053,
        "benchmark_total_return": 0.1711375869976839,
        "benchmark_alpha": 0.03396380089080431,
        "benchmark_alpha_pvalue": 0.5542675639771097,
        "correlation_with_benchmark": 0.13610995979168747,
        "deflated_sharpe_pvalue": 0.9407069167712884,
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
    assert str(observed["benchmark_path"]).endswith("MSFT.csv")


def test_benchmark_alpha_criterion_requires_positive_alpha():
    """Unit guard: the benchmark-alpha criterion is SIGNED (alpha > 0 AND p < 0.05).

    A p-value-only rule would wrongly count a significantly NEGATIVE alpha as
    PASS. This pins the helper directly with synthetic observations so the
    regression is caught without depending on any single real run. This triple
    has positive alpha but a non-significant p-value (0.5543), which is the
    key case: positive alpha alone must not pass.
    """
    # Significant but negative alpha: must NOT pass.
    neg = {"benchmark_alpha": -0.50, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(neg) is False
    # Significant and positive alpha: must pass.
    pos = {"benchmark_alpha": 0.50, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(pos) is True
    # Positive but not significant: must NOT pass (this triple's actual case).
    not_significant = {"benchmark_alpha": 0.0340, "benchmark_alpha_pvalue": 0.5543}
    assert _benchmark_alpha_criterion_passes(not_significant) is False
    # Missing alpha: must NOT pass.
    missing = {"benchmark_alpha": None, "benchmark_alpha_pvalue": 0.01}
    assert _benchmark_alpha_criterion_passes(missing) is False


if __name__ == "__main__":
    test_benchmark_aware_zscore_runs_on_triple_real_window()
    test_benchmark_aware_metrics_pinned_on_triple_real_window()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
