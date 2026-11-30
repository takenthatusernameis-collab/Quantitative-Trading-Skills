#!/usr/bin/env python3
"""``capacity_book`` is regime-aware in book pricing mode.

The basket capacity (``summary["capacity"]``) was made regime-aware in
:func:`walk_forward.estimate_capacity` (see
``test_regime_aware_capacity_real_triple_aapl_msft_googl.py``). The *book*
capacity (``summary["capacity_book"]``, reported only under
``--panel-pricing book``) is produced by ``_window_book_capacity`` ->
``utils.book_capacity_estimate`` and historically took only a FLAT
``impact_coefficient``. That was a methodological inconsistency: the return
path charged regime-conditional impact while the headline book-capacity number
stayed blind to the regime mix the strategy actually traded through.

This test pins the fix for the book path specifically:

* Default (``regime_impact_coefficients=None``) leaves ``capacity_book``
  byte-identical to the committed flat value -- no regression in the common
  path and every published non-regime number is unchanged.
* An empty dict ``{}`` is also a no-op (byte-identical to ``None``).
* A dict mapping every regime label to a coefficient above the flat
  ``--impact-coefficient`` raises the ADV-weighted effective coefficient, so
  ``capacity_book`` is strictly (and materially) below the flat value. A
  stressed/illiquid regime mix therefore LOWERS the reported book capacity,
  consistent with the return path.

No profitability claim is made: capacity is an execution-side control, and the
committed fixtures are regression guards on committed data, NOT evidence about
real securities (see PROVENANCE.json).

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
from regime_detection import detect_combined_regime  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade
IMPACT_COEFFICIENT = 0.1

# Pre-registered narrow grid around the cross-sectional momentum settings.
# Matches test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py.
PARAM_GRID = {
    "lookback": [10, 20],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12

# Every regime label produced by detect_combined_regime (the causal detector the
# capacity paths use), mapped to a coefficient above the flat IMPACT_COEFFICIENT
# (0.1). Mapping every label guarantees the effective coefficient is uniformly
# higher, so the book-capacity drop is robust to the exact regime mix.
# NOTE: the capacity paths key off detect_combined_regime labels (no ``_vol``
# suffix); the ``*_vol`` names belong to the returns-path regime series. Using
# the wrong scheme here would silently no-op the capacity estimate.
STRESSED_IMPACT = 0.5
REGIME_LABELS = (
    "bull_low",
    "bull_high",
    "bear_low",
    "bear_high",
    "sideways_low",
    "sideways_high",
    "unknown",
)
REGIME_DICT = {label: STRESSED_IMPACT for label in REGIME_LABELS}

# Measured on the committed triple panel, book pricing, IMPACT_COEFFICIENT=0.1.
#   flat/empty : regime_impact_coefficients None / {} (default path, byte-identical).
#   regime     : the all-labels-0.5 dict above (effective coeff 0.5 -> book
#                capacity falls to exactly 0.1/0.5 = 20% of flat).
EXPECTED_FLAT_BOOK_CAPACITY = 70135726.87072335
EXPECTED_REGIME_BOOK_CAPACITY = 14027145.37414467
REL_TOL = 1e-6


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


def _run_walk_forward(regime_dict):
    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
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
                panel_pricing="book",
                apply_deflation=True,
                validate_pit=True,
                regime_impact_coefficients=regime_dict,
            )


def test_capacity_book_is_regime_aware_real_triple_panel_book_pricing():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists(), f"missing fixture {name}"

    panel = _build_panel()

    # The regime labels must actually occur in the committed data, otherwise the
    # regime dict would be a silent no-op and the test would prove nothing.
    regimes = detect_combined_regime(panel["AAPL"]["close"])
    present = set(regimes.unique())
    missing = [label for label in REGIME_LABELS if label not in present]
    assert not missing, f"regime labels absent from committed data: {missing}"

    flat_summary = _run_walk_forward(None)["summary"]
    empty_summary = _run_walk_forward({})["summary"]
    regime_summary = _run_walk_forward(REGIME_DICT)["summary"]

    # Book mode must actually report a book capacity (guards a silent-vacuous run
    # where the panel exposes no multi-asset book).
    for label, summary in (
        ("flat", flat_summary),
        ("empty", empty_summary),
        ("regime", regime_summary),
    ):
        cap = summary.get("capacity_book")
        assert cap is not None and float(cap) > 0, (
            f"{label} book-pricing run must report a positive capacity_book, "
            f"got {cap}"
        )
        assert summary.get("periods_with_position", 0) > 0, (
            f"silent-vacuous {label} panel run: periods_with_position="
            f"{summary.get('periods_with_position')}"
        )

    flat_book = float(flat_summary["capacity_book"])
    empty_book = float(empty_summary["capacity_book"])
    regime_book = float(regime_summary["capacity_book"])

    print(
        "REGIME-AWARE BOOK CAPACITY: "
        f"flat=${flat_book:,.0f} empty=${empty_book:,.0f} "
        f"regime=${regime_book:,.0f} "
        f"(regime/flat ratio={regime_book / flat_book:.4f})"
    )

    # 1. Default path is byte-identical: None leaves the published flat book
    #    capacity unchanged (no regression in the common path).
    assert abs(flat_book - EXPECTED_FLAT_BOOK_CAPACITY) <= REL_TOL * abs(
        EXPECTED_FLAT_BOOK_CAPACITY
    ), f"flat capacity_book drifted: {flat_book}"

    # 2. Empty dict is a no-op, byte-identical to None.
    assert empty_book == flat_book, (
        "empty regime dict must leave capacity_book byte-identical to no flag: "
        f"empty={empty_book} flat={flat_book}"
    )

    # 3. Regime-aware book capacity is reported and strictly below flat: a
    #    stressed regime with a higher impact coefficient lowers the capacity.
    assert regime_book < flat_book, (
        "regime-aware capacity_book must be below flat capacity_book when the "
        f"regime coefficient is higher: regime={regime_book} vs flat={flat_book}"
    )
    # Material drop, not a rounding artifact: every label mapped to 0.5 vs flat
    # 0.1 (5x) must at least halve the book capacity.
    assert regime_book <= 0.5 * flat_book, (
        "capacity_book drop is implausibly small for a 5x coefficient increase: "
        f"regime={regime_book} flat={flat_book}"
    )

    # 4. Pin the regime-aware number so a regression in the effective-coefficient
    #    aggregation on the book path is caught.
    assert abs(regime_book - EXPECTED_REGIME_BOOK_CAPACITY) <= REL_TOL * abs(
        EXPECTED_REGIME_BOOK_CAPACITY
    ), f"regime capacity_book drifted: {regime_book}"


if __name__ == "__main__":
    test_capacity_book_is_regime_aware_real_triple_panel_book_pricing()
    print("OK")