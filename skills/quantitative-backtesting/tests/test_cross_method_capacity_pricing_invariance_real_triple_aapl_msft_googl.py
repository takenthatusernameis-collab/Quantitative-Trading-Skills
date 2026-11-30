#!/usr/bin/env python3
"""Cross-method capacity comparison: basket vs book, net-exposure vs book.

Runs the SAME market-neutral cross-sectional momentum strategy on the committed
three-asset panel (AAPL / MSFT / GOOGL) under both panel-pricing conventions
(``net-exposure`` and ``book``) and pins the relationship between the two
capacity estimators:

* ``summary["capacity"]`` is the *basket* rule from
  :func:`walk_forward.estimate_capacity` (equal-weight basket; the least
  liquid constituent binds). It is a pure liquidity property of the panel and
  the impact model -- it does NOT depend on how the portfolio return is priced.
  The test asserts it is IDENTICAL across the two pricing modes.
* ``summary["capacity_book"]`` is the *book* rule from
  :func:`utils.book_capacity_estimate` (the strategy's own per-period trade
  sizes). It is only reported in book mode (it needs ``generate_target_weights``)
  and is ``None`` under net-exposure.

For a cross-sectional book that only rotates when its constituent set changes,
the per-period trade sizes differ from the equal-weight ``1 / n_assets`` basket
assumption, so ``capacity_book`` differs from the basket ``capacity``. This test
quantifies that gap (ratio + direction) and pins both numbers so a regression in
either estimator is caught.

No profitability or capacity claim is made: capacity is an execution-side
control, and the committed fixtures are placeholders (see PROVENANCE.json).

Offline, committed fixtures only
(assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv). No live network.
"""
import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

import pandas as pd  # noqa: E402

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
IMPACT_COEFFICIENT = 0.1

# Pre-registered narrow grid around the cross-sectional momentum settings
# (lookback, top_quantile=0.4, bottom_quantile=0.2). Asymmetric quantiles so
# the long and short books differ in size and the portfolio signal is non-zero
# by construction. Fixed before any result is inspected; small enough to stay
# fast in CI. Matches
# test_cross_sectional_momentum_capacity_sensitivity_real_triple_aapl_msft_googl.py.
PARAM_GRID = {
    "lookback": [10, 20],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

# Measured on the committed triple panel at IMPACT_COEFFICIENT=0.1. The basket
# capacity is pricing-independent; the book capacity reflects the strategy's
# own (concentrated) rebalance pattern and is strictly below the basket here.
EXPECTED_BASKET_CAPACITY = 146092783.94110104
EXPECTED_BOOK_CAPACITY = 70135726.87072335
REL_TOL = 1e-6

# Regime-aware capacity trend comparison across four strategy families on the
# committed triple panel, all in book pricing so each strategy's own trade
# sizes drive book capacity. Basket capacity is a pure liquidity property of
# the panel + impact model and is identical across families; the per-family
# book capacities and their regime minima (capacity_trend.min_capacity) are
# strategy-dependent and expose the liquidity squeeze that a last-bar
# point-in-time reading hides. Values pinned below were measured on the
# committed fixtures; they are regression guards, not profitability claims.
CAPACITY_TREND_FAMILIES = {
    "time_series_momentum": {
        "params": {"lookback": 10, "allow_short": False},
        "expected_basket": 146092783.94110104,
        "expected_trend_min": 25878749.65106964,
        "expected_book": 46757151.247148894,
        "expected_book_trend_min": 12443708.668590546,
    },
    "cross_sectional_momentum": {
        "params": {"lookback": 10, "top_quantile": 0.4, "bottom_quantile": 0.2},
        "expected_basket": 146092783.94110104,
        "expected_trend_min": 25878749.65106964,
        "expected_book": 70135726.87072335,
        "expected_book_trend_min": 17794896.340466883,
    },
    "dual_momentum": {
        "params": {"lookback": 10, "top_quantile": 0.2, "risk_free_rate": 0.0},
        "expected_basket": 146092783.94110104,
        "expected_trend_min": 25878749.65106964,
        "expected_book": 30269863.33938675,
        "expected_book_trend_min": 12456162.651560973,
    },
    "zscore_mean_reversion": {
        "params": {"period": 20, "entry_z": 2.0, "exit_z": 0.5, "spread_method": "log_ratio", "hedge_ratio": 1.0, "hedge_lookback": 30},
        "expected_basket": 146092783.94110104,
        "expected_trend_min": 25878750.0,
        # Pairs-style mean reversion on a panel exposes no multi-asset book:
        # capacity_book and its trend are None (documented coverage gap, not a
        # defect). Regime trend on the basket side is still reported.
        "expected_book": None,
        "expected_book_trend_min": None,
    },
}


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[Path(name).stem] = df
    return panel


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _run_walk_forward(panel_pricing):
    return walk_forward_analysis(
        data=_build_panel(),
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=IMPACT_COEFFICIENT,
        panel_pricing=panel_pricing,
        apply_deflation=True,
        validate_pit=True,
    )


def _basket_capacity(summary):
    capacity = summary.get("capacity")
    if isinstance(capacity, dict):
        capacity = capacity.get("cost_adjusted_capacity")
    return capacity


def test_cross_method_capacity_pricing_invariance_and_book_gap_real_triple_panel():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists(), f"missing fixture {name}"

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            ne = _run_walk_forward("net-exposure")
            bk = _run_walk_forward("book")

    ne_summary = ne["summary"]
    bk_summary = bk["summary"]

    assert ne_summary.get("periods_with_position") and ne_summary["periods_with_position"] > 0, (
        "silent-vacuous panel run: net-exposure periods_with_position="
        f"{ne_summary.get('periods_with_position')}"
    )
    assert bk_summary.get("periods_with_position") and bk_summary["periods_with_position"] > 0, (
        "silent-vacuous panel run: book periods_with_position="
        f"{bk_summary.get('periods_with_position')}"
    )

    ne_capacity = _basket_capacity(ne_summary)
    bk_capacity = _basket_capacity(bk_summary)
    bk_capacity_book = bk_summary.get("capacity_book")

    print(
        "CROSS-METHOD CAPACITY COMPARISON: "
        f"net-exposure basket capacity=${ne_capacity:,.0f} "
        f"book basket capacity=${bk_capacity:,.0f} "
        f"book capacity_book=${bk_capacity_book:,.0f} "
        f"(book/basket ratio={bk_capacity_book / bk_capacity:.4f})"
    )

    # The reported pricing mode must match what was requested.
    assert ne_summary.get("panel_pricing") == "net-exposure"
    assert bk_summary.get("panel_pricing") == "book"

    # 1. Basket capacity is a liquidity property: identical across pricing modes.
    assert ne_capacity is not None and bk_capacity is not None, (
        "basket capacity must be reported under both pricing modes"
    )
    assert abs(ne_capacity - bk_capacity) <= REL_TOL * abs(bk_capacity), (
        "basket capacity must be pricing-independent: "
        f"net-exposure={ne_capacity} vs book={bk_capacity}"
    )

    # 2. The book-based capacity is only defined in book mode.
    assert ne_summary.get("capacity_book") is None, (
        "capacity_book must be None under net-exposure pricing, got "
        f"{ne_summary.get('capacity_book')}"
    )
    assert bk_capacity_book is not None and float(bk_capacity_book) > 0, (
        f"book mode must report a positive capacity_book, got {bk_capacity_book}"
    )

    # 3. Quantify the gap: the concentrated cross-sectional book trades a
    #    different amount per period than the equal-weight basket, so its
    #    book capacity is strictly below the basket capacity here.
    assert float(bk_capacity_book) < float(bk_capacity), (
        "book capacity must be below the basket capacity for this concentrated "
        f"book: capacity_book={bk_capacity_book} vs basket={bk_capacity}"
    )
    ratio = float(bk_capacity_book) / float(bk_capacity)
    print(f"  Book/basket capacity ratio = {ratio:.4f}")

    # 4. Pin both estimators so a regression in either is caught.
    assert abs(ne_capacity - EXPECTED_BASKET_CAPACITY) <= REL_TOL * abs(
        EXPECTED_BASKET_CAPACITY
    ), f"net-exposure basket capacity drifted: {ne_capacity}"
    assert abs(bk_capacity - EXPECTED_BASKET_CAPACITY) <= REL_TOL * abs(
        EXPECTED_BASKET_CAPACITY
    ), f"book basket capacity drifted: {bk_capacity}"
    assert abs(float(bk_capacity_book) - EXPECTED_BOOK_CAPACITY) <= REL_TOL * abs(
        EXPECTED_BOOK_CAPACITY
    ), f"book capacity_book drifted: {bk_capacity_book}"

    flat_warnings = [
        str(w.message)
        for w in caught
        if "flat (zero) portfolio signal" in str(w.message)
    ]
    assert flat_warnings == [], f"unexpected flat-signal warning: {flat_warnings}"


def _basket_capacity(summary):
    capacity = summary.get("capacity")
    if isinstance(capacity, dict):
        capacity = capacity.get("cost_adjusted_capacity")
    return capacity


def _trend_min(summary, key):
    trend = summary.get(key) or {}
    return trend.get("min_capacity")


def test_cross_method_capacity_regime_trends_real_triple_panel():
    """Regime-aware capacity trends across four strategy families.

    For each family on the committed AAPL/MSFT/GOOGL triple panel (book
    pricing, committed fixtures only) this asserts:

    * basket capacity is identical across families (a pure liquidity property
      of the panel + impact model, independent of how the portfolio is priced
      or which strategy rotates the book);
    * capacity_trend.min_capacity is reported for every family, exposing the
      worst liquidity point in-sample rather than only the last bar;
    * the regime minimum is strictly below the point-in-time basket capacity
      (regime-awareness: a liquidity squeeze somewhere in the sample binds);
    * where a multi-asset book exists, capacity_book_trend.min_capacity equals
      oos_min_capacity_book and is strictly below the point-in-time book
      capacity;
    * book capacities differ across strategies (strategy-dependence), so the
      cross-method comparison is meaningful rather than a constant.

    Mean reversion (zscore) exposes no multi-asset book on a panel, so its
    capacity_book and trend are None -- a documented coverage gap, not a
    defect. Its basket-side regime trend is still asserted.

    No profitability or capacity claim is made: capacity is an execution-side
    control, and the committed fixtures are placeholders (see PROVENANCE.json).
    """
    import contextlib
    import io
    import warnings

    rows = []
    flat_warnings = []
    for family, spec in CAPACITY_TREND_FAMILIES.items():
        params = spec["params"]

        def _factory(p, _ft=family, _p=params):
            return build_strategy(_ft, json.dumps(_p))

        buffer = io.StringIO()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            with contextlib.redirect_stdout(buffer):
                result = walk_forward_analysis(
                    data=_build_panel(),
                    strategy_factory=_factory,
                    param_grid={k: [v] for k, v in params.items()},
                    train_months=TRAIN_MONTHS,
                    test_months=TEST_MONTHS,
                    step_months=STEP_MONTHS,
                    commission=COMMISSION,
                    slippage=SLIPPAGE,
                    impact_coefficient=IMPACT_COEFFICIENT,
                    panel_pricing="book",
                    apply_deflation=True,
                    validate_pit=True,
                )
            flat_warnings.extend(
                str(w.message)
                for w in caught
                if "flat (zero) portfolio signal" in str(w.message)
            )

        summary = result["summary"]

        if spec.get("expected_book") is not None:
            assert summary.get("periods_with_position") and summary["periods_with_position"] > 0, (
                f"{family}: silent-vacuous panel run: periods_with_position="
                f"{summary.get('periods_with_position')}"
            )

        basket = _basket_capacity(summary)
        trend_min = _trend_min(summary, "capacity_trend")
        book_cap = summary.get("capacity_book")
        book_trend_min = _trend_min(summary, "capacity_book_trend")
        oos_min_book = summary.get("oos_min_capacity_book")

        rows.append(
            (family, basket, trend_min, book_cap, book_trend_min, oos_min_book)
        )

        exp = spec
        assert basket is not None, f"{family}: basket capacity missing"
        assert abs(basket - exp["expected_basket"]) <= REL_TOL * abs(
            exp["expected_basket"]
        ), f"{family}: basket capacity drifted: {basket}"

        assert trend_min is not None and trend_min > 0, (
            f"{family}: capacity_trend.min_capacity must be reported, got {trend_min}"
        )

        assert trend_min < basket, (
            f"{family}: regime min_capacity {trend_min} must be below basket "
            f"point capacity {basket}"
        )

        assert abs(basket - EXPECTED_BASKET_CAPACITY) <= REL_TOL * abs(
            EXPECTED_BASKET_CAPACITY
        ), f"{family}: basket capacity must be strategy-independent: {basket}"

        if exp["expected_book"] is not None:
            assert book_cap is not None and book_cap > 0, (
                f"{family}: book capacity must be positive, got {book_cap}"
            )
            assert book_cap < basket, (
                f"{family}: book capacity {book_cap} must be below basket {basket}"
            )
            assert book_trend_min is not None and book_trend_min > 0, (
                f"{family}: book trend min_capacity must be reported"
            )
            assert oos_min_book is not None and abs(
                book_trend_min - oos_min_book
            ) <= REL_TOL * abs(book_trend_min), (
                f"{family}: book trend min {book_trend_min} != oos_min_book {oos_min_book}"
            )
            assert book_trend_min < book_cap, (
                f"{family}: book regime min {book_trend_min} must be below PIT book "
                f"capacity {book_cap}"
            )
            assert abs(book_cap - exp["expected_book"]) <= REL_TOL * abs(
                exp["expected_book"]
            ), f"{family}: book capacity drifted: {book_cap}"
            assert abs(book_trend_min - exp["expected_book_trend_min"]) <= REL_TOL * abs(
                exp["expected_book_trend_min"]
            ), f"{family}: book trend min drifted: {book_trend_min}"
        else:
            assert book_cap is None, (
                f"{family}: pairs-style mean reversion expects no book, got {book_cap}"
            )
            assert book_trend_min is None, (
                f"{family}: pairs-style mean reversion expects no book trend, got {book_trend_min}"
            )
            assert oos_min_book is None, (
                f"{family}: pairs-style mean reversion expects no OOS book min, got {oos_min_book}"
            )

    flat_warnings = [
        str(w.message)
        for w in caught
        if "flat (zero) portfolio signal" in str(w.message)
    ]
    assert flat_warnings == [], f"unexpected flat-signal warning: {flat_warnings}"

    book_caps = [r[3] for r in rows if r[3] is not None]
    assert len(book_caps) >= 2, "need at least two strategies with a book"
    assert len(set(book_caps)) == len(book_caps), (
        f"book capacities must differ across families: {book_caps}"
    )

    print("\nCROSS-METHOD CAPACITY REGIME TRENDS (triple panel, book pricing):")
    print(f"{'family':<28} {'basket_cap':>16} {'trend_min':>16} {'book_cap':>16} {'book_trend_min':>16} {'oos_min_book':>16}")
    for family, basket, trend_min, book_cap, book_trend_min, oos_min_book in rows:
        print(
            f"{family:<28} {basket:>16,.0f} {trend_min:>16,.0f} "
            f"{str(book_cap):>16} {str(book_trend_min):>16} {str(oos_min_book):>16}"
        )


if __name__ == "__main__":
    test_cross_method_capacity_pricing_invariance_and_book_gap_real_triple_panel()
    print("OK")
    test_cross_method_capacity_regime_trends_real_triple_panel()
    print("OK regime trends")