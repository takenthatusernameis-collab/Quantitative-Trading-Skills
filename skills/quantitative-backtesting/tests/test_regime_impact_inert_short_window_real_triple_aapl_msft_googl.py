#!/usr/bin/env python3
"""The regime-aware impact/capacity feature is INERT at 6-month test windows.

Background
----------
``detect_combined_regime`` (regime_detection.py) builds its label from a
trend regime (200-day long MA) and a volatility regime (63-day window). On a
window shorter than the 200-day trend MA the trend leg is ``unknown`` for
every bar, so the combined label is ``unknown`` everywhere.

The published capacity/impact artifacts in
``results_capacity_impact_cost/*_regimeimpact/`` were produced with
``--train-months 12 --test-months 6`` -- i.e. ~125-trading-day test windows.
On those windows ``detect_combined_regime`` returns all-``unknown``, which is
NOT a key in any realistic ``--regime-impact-coefficients`` dict, so the
``.fillna(base)`` fallback leaves the effective coefficient at the flat base.
The regime dict therefore changes NOTHING for:

  * the book capacity (``summary["capacity_book"]``), and
  * the strategy returns (``summary["total_oos_return\"]``),

while the BASKET capacity (``summary["capacity"]["impact_capacity"]``), which
detects regimes on the FULL series, does respond.

This contradicts the "capacity_book is now regime-aware (fixed; verified)"
claim in ``results_capacity_impact_cost/comparison.md`` (Finding 2) and the
note in ``HANDOFF_SESSION_191.md``. The existing
``test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py`` uses
``TEST_MONTHS=12`` (~250-day windows, longer than the 200-day MA) and so it
binds there -- it does not exercise the 6-month configuration the artifacts
actually use.

This test pins the TRUE behaviour at the artifact configuration so the gap is
not silently re-asserted. It makes NO profitability claim; capacity is an
execution-side control and the committed fixtures are regression guards on
committed data, not evidence about real securities (see PROVENANCE.json).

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

from walk_forward import walk_forward_analysis, _effective_impact_coefficient  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from regime_detection import detect_combined_regime  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
IMPACT_COEFFICIENT = 1.0

# Artifact-matching configuration: 6-month test windows (~125 trading days).
TRAIN_MONTHS = 12
TEST_MONTHS = 6
STEP_MONTHS = 6

# Narrow grid to keep the integration run fast; capacity_book flatness does not
# depend on the grid, only on the window length vs the 200-day trend MA.
PARAM_GRID = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}

# Non-``_vol`` labels (the scheme detect_combined_regime actually emits) mapped
# far above the flat coefficient. If the detector produced these labels on the
# window, the effective coefficient would rise and capacity_book would fall.
REGIME_DICT = {"bull_low": 1000.0, "bear_high": 1000.0}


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


def _run(regime_dict, test_months=TEST_MONTHS):
    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            return walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory,
                param_grid=PARAM_GRID,
                train_months=TRAIN_MONTHS,
                test_months=test_months,
                step_months=STEP_MONTHS,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                impact_coefficient=IMPACT_COEFFICIENT,
                panel_pricing="book",
                apply_deflation=True,
                validate_pit=True,
                regime_impact_coefficients=regime_dict,
            )


# ---------------------------------------------------------------------------
# Fast root-cause pins (no walk-forward; sub-second).
# ---------------------------------------------------------------------------
def test_short_6m_window_regimes_are_all_unknown():
    """A ~125-row (6-month) window cannot produce a non-``unknown`` label."""
    df = pd.read_csv(SRC / "AAPL.csv")
    df["date"] = pd.to_datetime(df["date"])
    close = df.set_index("date")["close"].sort_index()

    for n in (120, 125, 127):
        regimes = detect_combined_regime(close.iloc[:n])
        assert set(regimes.unique()) == {"unknown"}, (
            f"{n}-row window produced non-unknown regimes: "
            f"{sorted(regimes.unique())} -- the 200-day trend MA needs >200 bars"
        )

    # Control: the full series does produce real labels.
    full = set(detect_combined_regime(close).unique())
    assert "bull_low" in full and "bear_high" in full, (
        f"full series should expose bull_low/bear_high, got {sorted(full)}"
    )


def test_effective_impact_coefficient_ignores_dict_on_short_window():
    """On a 6-month window the regime dict is a silent no-op (returns base)."""
    df = pd.read_csv(SRC / "AAPL.csv")
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date").sort_index()
    short_close = df[["close"]].iloc[:125]
    short_vol = df[["volume"]].iloc[:125]

    eff = _effective_impact_coefficient(
        short_close, short_vol, 20, IMPACT_COEFFICIENT, REGIME_DICT
    )
    assert eff == IMPACT_COEFFICIENT, (
        "short-window effective coefficient should fall back to the flat base "
        f"({IMPACT_COEFFICIENT}); got {eff} (all-unknown regimes -> fillna(base))"
    )


def test_effective_impact_coefficient_binds_on_full_series():
    """Control: on the full series the same dict DOES raise the coefficient."""
    panel = _build_panel()
    close = pd.concat({k: v["close"] for k, v in panel.items()}, axis=1)
    vol = pd.concat({k: v["volume"] for k, v in panel.items()}, axis=1)

    eff = _effective_impact_coefficient(
        close, vol, 20, IMPACT_COEFFICIENT, REGIME_DICT
    )
    assert eff > IMPACT_COEFFICIENT, (
        "full-series effective coefficient must rise above base when the dict "
        f"maps occurring labels; got {eff}"
    )


# ---------------------------------------------------------------------------
# Integration pin at the artifact configuration (6-month windows).
# ---------------------------------------------------------------------------
def test_capacity_book_flat_at_6m_while_basket_capacity_binds():
    """At the published 6-month config the regime dict moves basket capacity
    but leaves ``capacity_book`` and ``total_oos_return`` unchanged."""
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists(), f"missing fixture {name}"

    flat = _run(None)["summary"]
    regime = _run(REGIME_DICT)["summary"]

    flat_book = float(flat["capacity_book"])
    regime_book = float(regime["capacity_book"])
    flat_ret = float(flat["total_oos_return"])
    regime_ret = float(regime["total_oos_return"])

    print(
        "6M WINDOW REGIME INERTNESS: "
        f"capacity_book flat=${flat_book:,.0f} regime=${regime_book:,.0f} | "
        f"return flat={flat_ret:.10f} regime={regime_ret:.10f} | "
        f"basket impact_capacity flat={flat['capacity']['impact_capacity']:,.0f} "
        f"regime={regime['capacity']['impact_capacity']:,.0f}"
    )

    # Book capacity is regime-aware ONLY when the window is long enough for the
    # detector to emit real labels. At 6 months it is all-unknown, so the dict
    # cannot bind and capacity_book is byte-identical to flat.
    assert regime_book == flat_book, (
        "capacity_book moved at the 6-month config -- either the detector now "
        "emits real labels on short windows (fix landed: update this test and "
        f"comparison.md) or the window length changed: regime={regime_book} "
        f"flat={flat_book}"
    )

    # Returns likewise do not respond at this window length.
    assert regime_ret == flat_ret, (
        "total_oos_return moved at the 6-month config -- the returns path now "
        "binds the regime dict on short windows (fix landed: update this test "
        f"and comparison.md): regime={regime_ret} flat={flat_ret}"
    )

    # The BASKET capacity is computed on the full series and DOES respond. This
    # is the control that proves the dict was parsed and is not a global no-op.
    flat_basket = float(flat["capacity"]["impact_capacity"])
    regime_basket = float(regime["capacity"]["impact_capacity"])
    assert regime_basket < flat_basket, (
        "basket impact_capacity should fall when the regime dict raises the "
        f"effective coefficient (full-series detection): regime={regime_basket} "
        f"flat={flat_basket}"
    )