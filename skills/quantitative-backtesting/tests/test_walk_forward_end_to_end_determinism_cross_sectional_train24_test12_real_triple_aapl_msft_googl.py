#!/usr/bin/env python3
"""End-to-end determinism guard for ``walk_forward_analysis``: cross-window,
cross-family slice.

Companion to ``test_walk_forward_end_to_end_determinism_real_triple_aapl_msft_googl.py``,
which pins determinism for a single slice (``time_series_momentum``,
train12/test12/step12). A guard that covers only one window and one family
leaves a gap: nondeterminism that triggers only for a different window length
or a different strategy family (e.g. grid-selection tie-breaks that depend on
the training-set size, or RNG consumption in the family bootstrap that differs
by family) would pass the existing guard while making a published OOS number
irreproducible.

This test closes that gap. It runs the identical configuration twice on the
committed fixtures (book pricing, deflation on, PIT validation on, seeded
family bootstrap / Romano-Wolf stepdown enabled) for a *second* window
(train24/test12/step12) and a *different* family
(``cross_sectional_momentum`` with asymmetric 0.4/0.2 quantiles so the book is
non-degenerate) and asserts:

* the canonical JSON of ``summary`` is byte-identical across the two runs;
* every period's ``test_returns`` vector is byte-identical;
* the concatenated ``oos_returns`` array is exactly equal (NaN-aware).

A separate non-vacuity test proves the fixture actually engages the paths that
matter (``periods_with_position > 0``, finite ``oos_sharpe``, and recorded
``family_reality_check`` / ``family_stepdown``), so a silent-vacuous run cannot
make the determinism comparison pass trivially.

No profitability or capacity claim is made: this is a reproducibility guard,
and the committed fixtures are placeholders (see PROVENANCE.json). Offline,
committed fixtures only; no live network. Direct ``python3`` runnable (pytest is
not required).
"""

import contextlib
import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Pre-registered narrow grid around the cross-sectional momentum settings
# (lookback=20, top_quantile=0.4, bottom_quantile=0.2). Asymmetric quantiles
# so the long and short books differ in size and the portfolio signal is
# non-zero by construction. Fixed before any result is inspected.
PARAM_GRID = {
    "lookback": [10, 20],
    "top_quantile": [0.4],
    "bottom_quantile": [0.2],
}

# Second window: longer training than the train12 slice pinned by the sibling
# test, so grid selection and the family bootstrap run over a different
# training-set size and OOS partitioning.
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

# Seeded family bootstrap so the end-to-end run consumes the RNG path that the
# component determinism test guards in isolation.
FAMILY_SEED = 12345
FAMILY_N_BOOTSTRAP = 200


def _build_panel() -> dict:
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _family_returns(index: pd.Index) -> pd.DataFrame:
    """A deterministic (T, K) family matrix on the panel dates.

    The engine reindexes this to the OOS dates (``_align_family_returns``), so
    building it on the full panel index is sufficient. Seeded independently of
    the engine's ``family_seed`` so the matrix itself is fixed input, not part
    of the randomness under test.
    """
    rng = np.random.default_rng(7)
    n = len(index)
    return pd.DataFrame(
        {
            "strong_momentum": rng.normal(0.004, 0.01, n),
            "flat_signal": rng.normal(0.0, 0.01, n),
            "negative_signal": rng.normal(-0.004, 0.01, n),
        },
        index=index,
    )


def _factory(params):
    return build_strategy("cross_sectional_momentum", json.dumps(params))


def _run(panel, family):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        return walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            apply_deflation=True,
            validate_pit=True,
            family_returns=family,
            family_stepdown=True,
            family_seed=FAMILY_SEED,
            family_n_bootstrap=FAMILY_N_BOOTSTRAP,
        )


def _canon(obj) -> str:
    """Canonical, order-independent serialization for exact comparison.

    ``sort_keys`` removes dict-ordering noise; ``default=str`` renders numpy /
    pandas scalars and any stray non-JSON types deterministically. NaN
    serializes to the stable token ``NaN`` so string equality still holds.
    """
    return json.dumps(obj, sort_keys=True, default=str)


def test_walk_forward_end_to_end_determinism_cross_sectional_train24_test12():
    """Two identical end-to-end runs (cross-sectional family, train24/test12)
    must be bit-identical.

    Exercises the full pipeline (grid search, per-period OOS returns, book
    capacity, deflation, and the seeded family bootstrap / stepdown) and
    asserts the summary, every per-period ``test_returns`` vector, and the
    concatenated ``oos_returns`` are exactly equal across runs.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    panel = _build_panel()
    family = _family_returns(panel["AAPL"].index)

    first = _run(panel, family)
    second = _run(panel, family)

    # 1. The full summary must serialize identically.
    assert _canon(first["summary"]) == _canon(second["summary"]), (
        "walk_forward_analysis summary is not deterministic across identical runs"
    )

    # 2. Every period's OOS test-return vector must be identical.
    first_periods = [_canon(p.get("test_returns")) for p in first["periods"]]
    second_periods = [_canon(p.get("test_returns")) for p in second["periods"]]
    assert first_periods == second_periods, (
        "per-period test_returns are not deterministic across identical runs"
    )

    # 3. The concatenated OOS return series must be exactly equal (NaN-aware).
    a = np.asarray(first["oos_returns"], dtype=float)
    b = np.asarray(second["oos_returns"], dtype=float)
    assert np.array_equal(a, b, equal_nan=True), (
        "oos_returns are not deterministic across identical runs"
    )


def test_walk_forward_determinism_cross_sectional_fixture_is_non_vacuous():
    """Guard against a silent-vacuous run making the determinism check trivial.

    The configuration must actually take positions, produce a finite OOS Sharpe,
    and record the seeded family diagnostics -- otherwise two empty runs could
    compare equal without exercising the paths this guard is meant to protect.
    """
    panel = _build_panel()
    family = _family_returns(panel["AAPL"].index)
    result = _run(panel, family)
    summary = result["summary"]

    assert summary.get("periods_with_position") and summary["periods_with_position"] > 0, (
        "silent-vacuous panel run: periods_with_position="
        f"{summary.get('periods_with_position')}"
    )
    assert len(result["periods"]) > 1, "need more than one OOS period"
    assert np.isfinite(summary["oos_sharpe"]), (
        f"oos_sharpe must be finite, got {summary.get('oos_sharpe')}"
    )

    # The seeded bootstrap path must have run and been recorded, so the RNG is
    # genuinely part of the end-to-end result being compared.
    rc = summary.get("family_reality_check")
    assert isinstance(rc, dict) and 0.0 <= rc.get("p_value", -1.0) <= 1.0, (
        f"family_reality_check must be recorded with a p-value in [0, 1], got {rc}"
    )
    assert summary.get("family_stepdown") is not None, (
        "family_stepdown must be recorded when family_stepdown=True"
    )


TEST_REGISTRY = [
    (
        "walk_forward_end_to_end_determinism_cross_sectional_train24_test12",
        test_walk_forward_end_to_end_determinism_cross_sectional_train24_test12,
    ),
    (
        "walk_forward_determinism_cross_sectional_fixture_is_non_vacuous",
        test_walk_forward_determinism_cross_sectional_fixture_is_non_vacuous,
    ),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"FAIL  {name}: {exc}")
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
