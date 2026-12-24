#!/usr/bin/env python3
"""End-to-end machinery check: CarryStrategy through walk_forward_analysis
with panel book pricing on a synthetic annualized_carry panel.

WHAT THIS IS
    A check on the *test machinery*, not on any strategy, security or market.

    CarryStrategy was recently hardened so that it never silently substitutes
    the 12-month price-return momentum proxy: it requires ``annualized_carry``
    (or the documented MultiIndex ``carry`` alias) and raises by default. This
    test drives that machinery end-to-end through ``walk_forward_analysis``
    with ``panel_pricing="book"`` on a synthetic panel that carries an
    ``annualized_carry`` column per asset, proving the carry strategy, the
    book-pricing engine, and the Deflated Sharpe correction compose correctly.

    Synthetic only, deterministic (seeded), offline, no live network, no
    engine changes, no tuning. NOT evidence about any security or market.

OBSERVATION (not a regression): walk_forward_analysis wraps the per-period
book construction in ``try/except Exception`` (walk_forward.py:938-941) so a
carry strategy missing ``annualized_carry`` degrades to ``total_oos_return=None``
rather than raising. The strategy itself still raises directly
(test_carry_strategy_requires_explicit_carry.py); this test only covers the
happy path with valid carry data.

VERDICT-PATH CONTROL (added in the follow-up to the alias end-to-end test):
the same MultiIndex alias is driven through the multi-benchmark (list) branch
with a drift injected on the long leg (asset A). With the drift the panel is
SUPPORTED on the corrected primary alpha, the aggregate Deflated Alpha and the
Deflated Sharpe; the identical panel without the drift is NOT SUPPORTED. The
benchmark is asset A without the drift, built from the same seed, so the only
difference between the two runs is the injected drift. This is synthetic
machinery coverage, not evidence about any security or market.
"""
import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))
sys.path.insert(0, str(SKILLS_DIR / "tests"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Falsification thresholds, pre-registered (same convention as the
# positive-control tests: alpha p < 0.05, DSR / Deflated Alpha p < 0.10).
ALPHA_PVALUE_THRESHOLD = 0.05
DSR_PVALUE_THRESHOLD = 0.10

PARAM_GRID = {"carry_threshold": [0.0], "carry_lookback": [21]}


def _ohlc_with_carry(periods=500, seed=0, carry=0.02):
    """One asset's OHLCV plus a constant annualized_carry column."""
    rng = np.random.default_rng(seed)
    index = pd.bdate_range("2020-01-01", periods=periods)
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods)))
    return pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "volume": 1_000_000.0,
            "annualized_carry": carry,
        },
        index=index,
    )


def _panel():
    """Two-asset panel with opposing carry signs so the long/short book is
    exercised (A carries positive, B carries negative)."""
    return {
        "A": _ohlc_with_carry(seed=0, carry=0.02),
        "B": _ohlc_with_carry(seed=1, carry=-0.01),
    }


def _factory(params):
    return build_strategy("carry", json.dumps(params))


def _run(panel):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=12,
            test_months=3,
            step_months=3,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
        )
    return result, buffer.getvalue()


def test_carry_walk_forward_book_runs_end_to_end():
    """walk_forward_analysis with panel_pricing="book" must complete on a
    synthetic annualized_carry panel and surface a well-formed summary."""
    result, out = _run(_panel())
    summary = result["summary"]

    assert isinstance(result, dict)
    assert "summary" in result
    assert summary.get("panel_pricing") == "book"
    assert summary.get("periods_with_position", 0) >= 1, "carry book should take positions"
    assert summary.get("total_oos_return") is not None
    assert summary.get("n_periods", 0) >= 1
    dsr = summary.get("deflated_sharpe") or {}
    assert dsr.get("p_value") is not None
    assert dsr.get("n_trials", 0) >= 1


def test_carry_book_diagnostic_is_present():
    """In book mode the engine surfaces the per-asset book diagnostic for a
    carry strategy that exposes a per-asset target book."""
    result, _ = _run(_panel())
    diag = result["summary"].get("book_diagnostic")
    assert diag is not None, "book diagnostic must be present for a book-priced panel"
    assert diag.get("gross_book") is not None
    assert diag.get("net_exposure") is not None
    assert diag.get("cost_basis") == "book"
    # The carry strategy trades both legs, so turnover should be nonzero.
    assert diag.get("gross_turnover", 0.0) > 0.0


def _multiindex_panel(carry_field, periods=500, seed=0, a_drift=0.0):
    """Single MultiIndex OHLCV panel with per-asset carry under the given
    column name (the documented bare ``carry`` alias or the explicit
    ``annualized_carry``). Both panels carry identical OHLCV and carry values
    so they are directly comparable end-to-end.

    ``a_drift`` adds a constant log-return drift to asset A only (the long
    leg). The verdict-path helper pairs this with ``_clean_asset_a`` built
    from the same seed and no drift, so the only difference between the
    with-drift and no-drift runs is the injected drift.
    """
    index = pd.bdate_range("2020-01-01", periods=periods)
    columns, data = [], {}
    for i, (symbol, carry) in enumerate((("A", 0.02), ("B", -0.01))):
        rng = np.random.default_rng(seed + i)
        drift = a_drift if i == 0 else 0.0
        close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods) + drift))
        open_ = close * (1.0 + rng.normal(0.0, 0.002, periods))
        high = np.maximum(open_, close) * (1.0 + np.abs(rng.normal(0.0, 0.002, periods)))
        low = np.minimum(open_, close) * (1.0 - np.abs(rng.normal(0.0, 0.002, periods)))
        volume = np.full(periods, 1_000_000.0)
        for level, values in (
            ("open", open_),
            ("high", high),
            ("low", low),
            ("close", close),
            ("volume", volume),
            (carry_field, np.full(periods, carry)),
        ):
            columns.append((level, symbol))
            data[(level, symbol)] = values
    return pd.DataFrame(
        np.column_stack([data[c] for c in columns]),
        index=index,
        columns=pd.MultiIndex.from_tuples(columns),
    )


def test_carry_multiindex_alias_runs_end_to_end_and_matches_explicit():
    """The documented bare MultiIndex ``carry`` alias must drive the same
    book-priced walk-forward result as the explicit ``annualized_carry``
    column. This covers engine composition (the alias survives into the
    book-priced path); the unit-level proof that the alias is true carry and
    not a momentum proxy lives in
    test_carry_strategy_requires_explicit_carry.py."""
    alias_result, _ = _run(_multiindex_panel("carry"))
    explicit_result, _ = _run(_multiindex_panel("annualized_carry"))

    alias_summary = alias_result["summary"]
    explicit_summary = explicit_result["summary"]

    assert alias_summary.get("panel_pricing") == "book"
    assert alias_summary.get("periods_with_position", 0) >= 1
    assert alias_summary.get("total_oos_return") is not None
    alias_diagnostic = alias_summary.get("book_diagnostic") or {}
    assert alias_diagnostic.get("cost_basis") == "book"
    assert alias_diagnostic.get("gross_turnover", 0.0) > 0.0
    assert (alias_summary.get("deflated_sharpe") or {}).get("p_value") is not None

    # Same OHLCV and carry values, different column label: results must match.
    assert explicit_summary.get("total_oos_return") is not None
    assert alias_summary["total_oos_return"] == pytest.approx(
        explicit_summary["total_oos_return"], rel=0.0, abs=0.0
    )
    assert (alias_summary.get("deflated_sharpe") or {}).get("p_value") == pytest.approx(
        (explicit_summary.get("deflated_sharpe") or {}).get("p_value"),
        rel=0.0,
        abs=0.0,
    )


def _clean_asset_a(periods=500, seed=0):
    """Asset A without the injected drift, using the same seed and noise as
    the strategy panel so the only difference between the two runs is the
    injected drift."""
    index = pd.bdate_range("2020-01-01", periods=periods)
    rng = np.random.default_rng(seed)
    close = 100.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, periods)))
    open_ = close * (1.0 + rng.normal(0.0, 0.002, periods))
    high = np.maximum(open_, close) * (1.0 + np.abs(rng.normal(0.0, 0.002, periods)))
    low = np.minimum(open_, close) * (1.0 - np.abs(rng.normal(0.0, 0.002, periods)))
    volume = np.full(periods, 1_000_000.0)
    return pd.DataFrame(
        {"open": open_, "high": high, "low": low, "close": close, "volume": volume},
        index=index,
    )


def _alias_benchmark(periods=500, seed=0):
    """Two-entry benchmark list for the list-branch verdict path: buy-and-hold
    asset A without the injected drift plus a copy with an interior ``splits``
    bar (the same construction as the positive-control list branch)."""
    plain = _clean_asset_a(periods=periods, seed=seed)
    split = plain.copy()
    split["splits"] = 0.0
    split.iloc[len(split) // 2, split.columns.get_loc("splits")] = 2.0
    return [plain, split]


def _run_alias_verdict(carry_field, a_drift):
    """Run the MultiIndex carry panel through the multi-benchmark (list) branch
    against the drift-free benchmark list, using book pricing and deflation."""
    panel = _multiindex_panel(carry_field, a_drift=a_drift)
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=12,
            test_months=3,
            step_months=3,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
            benchmark=_alias_benchmark(),
        )
    return result, buffer.getvalue()


def _alias_verdict_criteria(summary):
    """The falsification criteria for the multi-benchmark (list) branch.

    In list mode the per-benchmark stats live in ``summary["benchmark_metrics"]``
    (primary = entry 0) and the aggregate cross-benchmark correction in
    ``summary["deflated_alpha"]``; the list branch does not emit the
    single-benchmark top-level alpha keys. The primary's ``alpha_pvalue`` is
    the corrected p-value across the benchmark set.
    """
    benchmark_metrics = summary.get("benchmark_metrics")
    primary = benchmark_metrics[0] if isinstance(benchmark_metrics, list) and benchmark_metrics else None
    dsr = summary.get("deflated_sharpe") or {}
    deflated_alpha = summary.get("deflated_alpha") or {}
    if not isinstance(primary, dict):
        return {
            "multiple_benchmarks": False,
            "has_primary_benchmark_metrics": False,
            "oos_sharpe_gt_zero": False,
            "oos_total_return_gt_primary_benchmark": False,
            "deflated_sharpe_pvalue_lt_0.10": False,
            "primary_benchmark_alpha_positive": False,
            "primary_benchmark_alpha_pvalue_lt_0.05": False,
            "deflated_alpha_pvalue_lt_0.10": False,
        }
    return {
        "multiple_benchmarks": summary.get("multiple_benchmarks") is True
        and summary.get("benchmark_count") == 2,
        "has_primary_benchmark_metrics": True,
        "oos_sharpe_gt_zero": summary.get("oos_sharpe", 0.0) > 0.0,
        "oos_total_return_gt_primary_benchmark": (
            summary.get("total_oos_return", 0.0)
            > primary.get("benchmark_total_return", float("-inf"))
        ),
        "deflated_sharpe_pvalue_lt_0.10": dsr.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
        "primary_benchmark_alpha_positive": float(primary.get("alpha", 0.0)) > 0.0,
        "primary_benchmark_alpha_pvalue_lt_0.05": float(
            primary.get("alpha_pvalue", 1.0)
        ) < ALPHA_PVALUE_THRESHOLD,
        "deflated_alpha_pvalue_lt_0.10": deflated_alpha.get("p_value", 1.0) < DSR_PVALUE_THRESHOLD,
    }


def _assert_verdict_flip(carry_field):
    """Run the no-drift control and the with-drift case and assert the
    list-branch verdict flips from NOT SUPPORTED to SUPPORTED."""
    no_drift, _ = _run_alias_verdict(carry_field, 0.0)
    with_drift, _ = _run_alias_verdict(carry_field, 0.004)
    no_summary = no_drift["summary"]
    with_summary = with_drift["summary"]

    for summary in (no_summary, with_summary):
        assert summary.get("multiple_benchmarks") is True
        assert summary.get("benchmark_count") == 2
        assert len(summary.get("benchmark_metrics") or []) == 2
        assert summary.get("periods_with_position", 0) >= 1
        assert summary.get("total_oos_return") is not None
        assert (summary.get("deflated_sharpe") or {}).get("p_value") is not None
        assert (summary.get("deflated_alpha") or {}).get("p_value") is not None

    no_criteria = _alias_verdict_criteria(no_summary)
    with_criteria = _alias_verdict_criteria(with_summary)

    # No-drift control: the carry book's edge is within noise, so the corrected
    # alpha and the aggregate/deflated p-values must all fail their thresholds.
    assert no_criteria["primary_benchmark_alpha_positive"] is False
    assert no_criteria["primary_benchmark_alpha_pvalue_lt_0.05"] is False
    assert no_criteria["deflated_alpha_pvalue_lt_0.10"] is False
    assert no_criteria["deflated_sharpe_pvalue_lt_0.10"] is False
    assert any(value is False for value in no_criteria.values())

    # With-drift: the same machinery must return SUPPORTED.
    assert all(with_criteria.values()), with_criteria

    # List-mode arithmetic pins: the with-drift primary alpha and aggregate
    # Deflated Alpha p are stable; the no-drift primary is negative/insignificant.
    primary_with = with_summary["benchmark_metrics"][0]
    assert primary_with["alpha"] == pytest.approx(1.008301554712228, rel=1e-12)
    assert primary_with["alpha_pvalue"] == pytest.approx(
        0.0015869252392320954, rel=1e-12
    )
    assert with_summary["deflated_alpha"]["p_value"] == pytest.approx(
        0.0015869252392320954, rel=1e-12
    )
    primary_without = no_summary["benchmark_metrics"][0]
    assert primary_without["alpha"] < 0.0
    assert primary_without["alpha_pvalue"] > ALPHA_PVALUE_THRESHOLD


def test_carry_multiindex_alias_verdict_flips_with_injected_drift():
    """The bare MultiIndex ``carry`` alias must reach the list-branch verdict
    criteria and flip with an injected drift. Without the drift the carry
    book's edge is within noise (NOT SUPPORTED); with a relative drift on the
    long leg (asset A) the same panel beats the drift-free benchmark on the
    corrected alpha, aggregate Deflated Alpha and Deflated Sharpe (SUPPORTED).
    This covers the alias through the criteria, not only the machinery."""
    _assert_verdict_flip("carry")


def test_carry_explicit_column_verdict_flips_with_injected_drift():
    """Same drift control for the explicit ``annualized_carry`` field, so the
    verdict flip is a property of the panel and not the alias label."""
    _assert_verdict_flip("annualized_carry")


def test_carry_strategy_raises_without_annualized_carry():
    """The carry strategy itself raises on missing ``annualized_carry`` (no
    silent momentum proxy) — direct call, mirroring the unit-test contract."""
    strategy = build_strategy("carry", json.dumps({"carry_lookback": 21, "carry_threshold": 0.0, "allow_short": True}))
    panel_no_carry = {
        symbol: df.drop(columns=["annualized_carry"]) for symbol, df in _panel().items()
    }
    with pytest.raises(ValueError, match="annualized_carry"):
        strategy.generate_target_weights(panel_no_carry)


if __name__ == "__main__":
    test_carry_walk_forward_book_runs_end_to_end()
    test_carry_book_diagnostic_is_present()
    test_carry_multiindex_alias_runs_end_to_end_and_matches_explicit()
    test_carry_multiindex_alias_verdict_flips_with_injected_drift()
    test_carry_explicit_column_verdict_flips_with_injected_drift()
    test_carry_strategy_raises_without_annualized_carry()
    print("OK")
