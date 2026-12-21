#!/usr/bin/env python3
"""Benchmark-aware falsification test for RSI mean reversion on the
committed three-asset panel (AAPL / MSFT / GOOGL).

Runs the pre-registered BENCHMARK_CRITERIA set (OOS Sharpe > 0, OOS total
return > benchmark total return, Deflated Sharpe p-value < 0.10 across the
pre-registered parameter grid, and raw benchmark alpha p-value < 0.05 vs the
committed MSFT buy-and-hold benchmark) on the same triple where the baseline
two-criterion test was already run. Verdicts are falsification outcomes,
never profitability claims.

METHODOLOGICAL FINDING (committed fixtures only, not evidence about any market):
RSI mean reversion loses about 32% net of 3bp round-trip costs on the held-out
window while buy-and-hold MSFT returns about 90%, the benchmark alpha is not
statistically significant (raw p = 0.60), and the Deflated Sharpe p-value is
not significant (p = 0.98 across 5 trials). Benchmark-aware verdict: NOT
SUPPORTED.

This test pins the observed strategy + benchmark metrics (net of costs) as
regression guards with relative tolerance so any silent change to the backtest
numbers is caught. It also asserts the verdict stays NOT SUPPORTED to enforce
the "do not tune to force SUPPORT" rule: a future change that silently flips
the benchmark-aware verdict to SUPPORTED (parameter hunting) is a regression.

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

from rsi_mean_reversion_hypothesis import (  # noqa: E402
    BENCHMARK_CRITERIA,
    BENCHMARK_FILE,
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


def test_benchmark_aware_hypothesis_runs_on_triple_real_window_rsi_mean_reversion():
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
        name for name, _, _ in BENCHMARK_CRITERIA
    }
    out = buffer.getvalue()
    assert "Chronological: True, Disjoint: True" in out
    assert "Point-in-time validation: True" in out
    assert "VERDICT:" in out
    assert "BENCHMARK" in out.upper() or "Benchmark" in out


def test_benchmark_metrics_pinned_on_triple_real_window_rsi_mean_reversion():
    """Regression guard: the benchmark-aware advertised run on the committed
    triple must reproduce the pinned strategy + benchmark metrics (net of
    costs) so a silent change to the backtest numbers is caught. Relative
    tolerance only, never exact equality.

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
    # This panel is verdict-neutral today (alpha -0.0768, p 0.5958).
    criteria = _falsification_criteria(observed)
    assert criteria == expected_criteria, (
        f"recomputed criteria {criteria} disagree with framework "
        f"criteria {expected_criteria}"
    )
    assert criteria["benchmark_alpha_pvalue_lt_0.05"] == _benchmark_alpha_criterion_passes(observed)
    EXPECTED = {
        "sharpe_ratio": -0.31749066403329423,
        "total_return": -0.05570369996170266,
        "benchmark_total_return": 0.1711375869976839,
        "benchmark_alpha": -0.07675310508834075,
        "benchmark_alpha_pvalue": 0.5958023778108765,
        "correlation_with_benchmark": 0.37495017998904245,
        "deflated_sharpe_pvalue": 0.9798395154991554,
        "n_trials": 5,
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
    test_benchmark_aware_hypothesis_runs_on_triple_real_window_rsi_mean_reversion()
    test_benchmark_metrics_pinned_on_triple_real_window_rsi_mean_reversion()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("OK")
