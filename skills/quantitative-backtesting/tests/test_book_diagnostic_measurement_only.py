#!/usr/bin/env python3
"""Unit guard for ``compute_book_diagnostic`` (the panel book diagnostic).

The panel path prices a multi-asset portfolio as ``net_exposure x mean(asset
returns)``: one scalar per period. A strategy that holds a long/short book
cannot be represented that way, so the diagnostic *measures* the gap between
the framework's net-exposure pricing and the true book return
``sum_i w_i r_i``. It changes nothing: no return, cost, impact or capacity
number is touched.

This test pins the invariant on a deterministic synthetic 3-asset panel:

* no usable book (``None`` weights, single-asset path, mismatched universe)
  yields ``None``;
* a market-neutral book (gross > 0, net = 0) priced under net-exposure
  convention shows a non-zero return gap (the gap net-exposure pricing hides);
* a book that exactly matches the net-exposure convention (equal-weight × net
  exposure) shows a return gap of ~0 (measurement agrees, nothing invented).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from utils import build_market_model, compute_book_diagnostic  # noqa: E402

N_BARS = 11


def _panel() -> dict:
    rng = np.random.default_rng(7)
    idx = pd.bdate_range("2021-01-01", periods=N_BARS)
    data = {}
    for symbol, drift in (("A", 0.001), ("B", -0.001), ("C", 0.0)):
        close = pd.Series(
            100.0 * np.exp(np.cumsum(rng.normal(drift, 0.02, N_BARS))), index=idx
        )
        data[symbol] = pd.DataFrame(
            {
                "open": close,
                "high": close * 1.01,
                "low": close * 0.99,
                "close": close,
                "volume": 1_000_000.0,
            },
            index=idx,
        )
    return data


def _framework_returns(index: pd.Index) -> pd.Series:
    return pd.Series(0.0, index=index)


def _run_diagnostic(weights, market, positions, pricing_mode="net-exposure"):
    ret_index = market["close"].index[1:]
    return compute_book_diagnostic(
        weights,
        market,
        positions.reindex(ret_index),
        _framework_returns(ret_index),
        lag=1,
        pricing_mode=pricing_mode,
        impact_coefficient=0.0,
    )


def test_returns_none_when_no_book():
    market = build_market_model(_panel())
    positions = pd.Series(1.0, index=market["close"].index)
    assert compute_book_diagnostic(None, market, positions, _framework_returns(market["close"].index[1:])) is None


def test_returns_none_for_single_asset():
    single = next(iter(_panel().values()))
    market = build_market_model(single)
    assert market["is_panel"] is False
    weights = pd.DataFrame({"X": 0.5}, index=market["close"].index)
    positions = pd.Series(1.0, index=market["close"].index)
    assert compute_book_diagnostic(weights, market, positions, _framework_returns(market["close"].index[1:])) is None


def test_returns_none_for_mismatched_universe():
    market = build_market_model(_panel())
    weights = pd.DataFrame({"ZZZ": 0.5}, index=market["close"].index)
    positions = pd.Series(1.0, index=market["close"].index)
    assert compute_book_diagnostic(weights, market, positions, _framework_returns(market["close"].index[1:])) is None


def test_market_neutral_book_shows_nonzero_return_gap_under_net_exposure():
    """A long/short book has real P&L that net-exposure pricing reports as 0."""
    panel = _panel()
    market = build_market_model(panel)
    index = market["close"].index[1:]
    # Long A / short B, equal weight, constant: gross 1.0, net 0, no turnover.
    weights = pd.DataFrame(
        {"A": 0.5, "B": -0.5, "C": 0.0}, index=market["close"].index
    )
    # Framework is flat (net exposure 0 everywhere).
    positions = pd.Series(0.0, index=market["close"].index)

    diag = _run_diagnostic(weights, market, positions)
    assert diag is not None
    assert diag["n_periods_with_book"] == len(index)
    assert abs(diag["gross_book"] - 1.0) < 1e-12
    assert abs(diag["net_exposure"]) < 1e-12
    assert abs(diag["framework_net_exposure"]) < 1e-12
    # Net-exposure pricing charges nothing (flat framework); the book still
    # earns/loses a real return, so the gap is non-zero.
    assert diag["return_gap_bps"] != 0
    assert diag["book_total_return"] != 0
    assert abs(diag["framework_total_return"]) < 1e-12


def test_convention_matching_book_shows_approx_zero_return_gap():
    """A book built as net exposure x equal weights matches net-exposure pricing."""
    panel = _panel()
    market = build_market_model(panel)
    index = market["close"].index[1:]
    # Fully invested (net = 1), split equally across the 3 assets every bar.
    weights = pd.DataFrame(
        {"A": 1.0 / 3.0, "B": 1.0 / 3.0, "C": 1.0 / 3.0},
        index=market["close"].index,
    )
    positions = pd.Series(1.0, index=market["close"].index)

    diag = _run_diagnostic(weights, market, positions)
    assert diag is not None
    assert abs(diag["gross_book"] - 1.0) < 1e-12
    assert abs(diag["net_exposure"] - 1.0) < 1e-12
    assert abs(diag["framework_net_exposure"] - 1.0) < 1e-12
    # Convention agreement: framework net-exposure pricing == true book return.
    assert abs(diag["return_gap_bps"]) < 1e-6, diag["return_gap_bps"]
    assert abs(diag["framework_total_return"] - diag["book_total_return"]) < 1e-9


def test_book_turnover_is_measured_separately_from_framework_turnover():
    """Book rotation in place is charged nothing under net-exposure convention."""
    panel = _panel()
    market = build_market_model(panel)
    index = market["close"].index[1:]
    # Rotate 100% of the book between A and B while net exposure stays 1.0.
    w_a = pd.Series([0.0, 1.0] * (N_BARS // 2) + [0.0], index=market["close"].index)
    w_b = 1.0 - w_a
    weights = pd.DataFrame({"A": w_a, "B": w_b, "C": 0.0}, index=market["close"].index)
    positions = pd.Series(1.0, index=market["close"].index)

    diag = _run_diagnostic(weights, market, positions)
    assert diag is not None
    assert abs(diag["net_exposure"] - 1.0) < 1e-12
    assert abs(diag["framework_net_exposure"] - 1.0) < 1e-12
    # The book turns over every rebalance; the framework's net exposure never
    # changes, so framework turnover is 0 while book turnover is positive.
    assert diag["gross_turnover"] > 0
    assert abs(diag["framework_turnover"]) < 1e-12


@pytest.mark.parametrize("mode", ["net-exposure", "book"])
def test_cost_basis_matches_pricing_mode(mode):
    panel = _panel()
    market = build_market_model(panel)
    weights = pd.DataFrame(
        {"A": 0.5, "B": -0.5, "C": 0.0}, index=market["close"].index
    )
    positions = pd.Series(0.0, index=market["close"].index)
    diag = _run_diagnostic(weights, market, positions, pricing_mode=mode)
    assert diag is not None
    assert diag["cost_basis"] == mode


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
