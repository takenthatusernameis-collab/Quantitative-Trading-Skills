#!/usr/bin/env python3
"""Walk-forward out-of-sample benchmark-aware falsification test for
CROSS-SECTIONAL CARRY on the committed REAL-market US sector SPDR ETF
universe (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) vs the equal-weight
buy-and-hold sector benchmark.

This test fills the V30 pre-registration requirement
(``NEXT_DIRECTION_PREREGISTRATION_V30.md``): real sector ETF universe, a
cross-sectional carry hypothesis class (rank assets by trailing carry each
rebalance; long top ``long_quantile`` high-carry, short bottom
``short_quantile`` low-carry; equal weight ``1 / n_assets`` within each leg;
monthly rebalance via walk-forward step), Protocol C 24/12/12, 3 bps
round-trip costs, book pricing, ``panel_warmup=False``, Deflated Sharpe
Ratio multiple-testing correction, and a benchmark alpha test vs the
equal-weight buy-and-hold sector benchmark.

The honest comparative result is reported as a falsification outcome: all
four pre-registered criteria must pass for SUPPORTED; any failure -> honest
NOT SUPPORTED. No parameter tuning after seeing results; grid locked in
pre-registration Section 8.

Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward
training/test windows. The exclusion is ENFORCED IN CODE (``_build_panel``
filters the common index to ``< HELD_OUT_START``) and verified by the
``*_held_out_excluded`` test.

Distinct from all closed V1–V29 pairs: sector ETFs appeared in V11 (CSMR)
and V27 (CSM); cross-sectional carry on real sector ETFs has not been
formally evaluated. Does not re-test any closed pair.

LIMITATION (honestly reported, not worked around): the committed sector ETF
fixtures are OHLCV-only and contain no ``annualized_carry`` column. The test
derives a deterministic 12-month price-return carry proxy in ``_build_panel``
and feeds it to the registered ``carry`` strategy
(``strategy_builder.py:2641``), which otherwise falls back to computing that
same proxy internally on each test slice -- which under ``panel_warmup=False``
produces an all-NaN signal and a flat book. The result below tests that proxy
honestly, not true carry. True carry requires dividend/roll-yield data not
present in the committed fixtures.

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

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data" / "sector_etf"

# Pre-registered costs: 3 bps round-trip (2 bps commission + 1 bps slippage)
# per notional per trade. Matches the established V24–V29 convention.
COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Held-out period (excluded from all walk-forward windows), enforced in code.
HELD_OUT_START = pd.Timestamp("2024-01-01")

# Pre-registered parameter grid (Section 8, LOCKED).
# Carry lookback windows: {63, 126, 252} trading days (trailing carry proxy
# per asset). carry_threshold 0.0 (fixed): long positive carry, short negative
# carry. allow_short True (fixed): both legs active. position_sizing
# "equal_weight" (fixed): equal notional within each leg; walk-forward book
# pricing normalizes to equal weight 1 / n_assets per leg. Rebalance is
# monthly, handled by the walk-forward step (does not multiply trial count).
PARAM_GRID = {
    "carry_lookback": [63, 126, 252],
    "carry_threshold": [0.0],
    "allow_short": [True],
    "position_sizing": ["equal_weight"],
}

# Protocol C: train 24 months / test 12 months / step 12 months
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Falsification thresholds, pre-registered (Section 2).
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05
OOS_SHARPE_THRESHOLD = 0.50

SECTOR_SYMBOLS = (
    "XLB.csv", "XLE.csv", "XLF.csv", "XLI.csv", "XLK.csv",
    "XLP.csv", "XLU.csv", "XLV.csv", "XLY.csv",
)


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
        "oos_sharpe_gt_0.50": summary.get("oos_sharpe", 0.0) > OOS_SHARPE_THRESHOLD,
        "oos_total_return_gt_benchmark": (
            summary.get("total_oos_return", 0.0) > summary.get("benchmark_total_return", 0.0)
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(summary),
    }


def _build_panel():
    """Load the 9 sector ETF CSVs and EXCLUDE the held-out period in code.

    The common date index is restricted to ``< HELD_OUT_START`` so that no
    walk-forward training or test window can touch 2024-01-01..2025-12-31.
    """
    panel = {}
    common_index = None
    for name in SECTOR_SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        # Carry proxy column consumed by the registered "carry" strategy
        # (strategy_builder.py:2641). The committed OHLCV fixtures carry no
        # annualized_carry / dividend-yield field, so a deterministic 12-month
        # price-return proxy is derived here on the full pre-held-out panel.
        # This is test-side panel construction (fixtures are unmodified) and is
        # NOT a tuned parameter: the series is fixed and reported honestly as a
        # carry-by-momentum proxy, not true carry.
        df["annualized_carry"] = df["close"].pct_change(252)
        panel[Path(name).stem] = df
        if common_index is None:
            common_index = df.index
        else:
            common_index = common_index.intersection(df.index)
    common_index = common_index.sort_values()
    common_index = common_index[common_index < HELD_OUT_START]
    for sym in panel:
        panel[sym] = panel[sym].reindex(common_index)
    return panel


def _build_benchmark():
    """Equal-weight buy-and-hold benchmark of the 9 sector ETF fixtures.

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
    return build_strategy("carry", json.dumps(params))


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


def test_walk_forward_benchmark_aware_carry_sector_etf_real_runs():
    """Basic run test: the walk-forward completes on the sector ETF panel."""
    for name in SECTOR_SYMBOLS:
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


def test_walk_forward_benchmark_aware_carry_sector_etf_real_held_out_excluded():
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
    raw = pd.read_csv(SRC / "XLB.csv")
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
        return dsr.get(actual_key)
    return summary.get(key)


def test_walk_forward_benchmark_aware_carry_sector_etf_real_falsification_criteria():
    """Falsification criteria test: evaluate all four pre-registered criteria.

    The honest verdict is NOT SUPPORTED unless ALL four criteria pass:
    1. OOS Sharpe Ratio > 0.50
    2. Total OOS Return > Benchmark total return
    3. Deflated Sharpe Ratio (DSR) p-value < 0.10
    4. Benchmark Alpha p-value < 0.05
    """
    result, _ = _run()
    summary = result["summary"]
    dsr = summary["deflated_sharpe"]

    criteria = _falsification_criteria(summary, dsr)

    print("\n=== V30 Sector ETF Cross-Sectional Carry Falsification Criteria ===")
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
        "oos_sharpe_gt_0.50",
        "oos_total_return_gt_benchmark",
        "deflated_sharpe_pvalue_lt_0.10",
        "benchmark_alpha_pvalue_lt_0.05",
    ])


# Pinned from the first locked-grid run (held-out excluded).
# Relative tolerance only, never exact equality.
# Honest verdict: NOT SUPPORTED (0/4 criteria: OOS Sharpe 0.0838 < 0.50 FAIL;
# Total OOS Return 0.1486 vs Benchmark 0.6730 FAIL; DSR p=0.9740 FAIL;
# Alpha p=0.4866 FAIL — positive alpha 0.0178 but not significant, so the
# signed criterion FAILS).
_EXPECTED = {
    "oos_sharpe": 0.0837572574313515,
    "oos_volatility": 0.06380290467376727,
    "total_oos_return": 0.1485813987793505,
    "benchmark_total_return": 0.6730029073361559,
    "benchmark_annualized_return": 0.09042945675495173,
    "alpha": 0.017785153796366533,
    "alpha_pvalue": 0.48657344167941596,
    "correlation_with_benchmark": 0.21924165868455314,
    "beta": 0.07138268196869732,
    "r_squared": 0.04806690490275389,
    "deflated_sharpe_ratio": 0.02595470146261264,
    "deflated_sharpe_pvalue": 0.9740452985373873,
    "expected_max_sharpe": 0.8833247270012401,
    "z_score": -1.943884316584525,
    "skewness": -0.9440885934425816,
    "kurtosis": 11.879291551181966,
    "n_periods": 6,
    "periods_with_position": 6,
    "n_observations": 1498,
    "n_trials": 13,
}


def test_walk_forward_benchmark_aware_carry_sector_etf_real_metrics_pinned():
    """Regression guard: the benchmark-aware walk-forward run on the committed
    sector ETF panel (held-out excluded) must reproduce the pinned
    out-of-sample vs-benchmark metrics (net of costs) so a silent change to the
    backtest numbers is caught. Relative tolerance only, never exact equality.

    The verdict is pinned as NOT SUPPORTED to enforce 'do not tune to force
    SUPPORT': any future change that silently flips this to SUPPORTED fails
    this test.

    NOTE: This test skips until the first run populates _EXPECTED.
    """
    if not _EXPECTED or "oos_sharpe" not in _EXPECTED or _EXPECTED["oos_sharpe"] == 0.0:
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
        summary["oos_sharpe"] > OOS_SHARPE_THRESHOLD
        and summary["total_oos_return"] > summary["benchmark_total_return"]
        and dsr["p_value"] < DSR_PVALUE_THRESHOLD
        and _benchmark_alpha_criterion_passes(summary)
    ), "V30 verdict flipped to SUPPORTED; do not tune to force SUPPORT"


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
    test_walk_forward_benchmark_aware_carry_sector_etf_real_runs()
    test_walk_forward_benchmark_aware_carry_sector_etf_real_held_out_excluded()
    test_walk_forward_benchmark_aware_carry_sector_etf_real_falsification_criteria()
    test_walk_forward_benchmark_aware_carry_sector_etf_real_metrics_pinned()
    test_benchmark_alpha_criterion_requires_positive_alpha()
    print("\nOK - V30 sector ETF cross-sectional carry walk-forward test completed")
