#!/usr/bin/env python3
"""Regression test pinning Protocol C (24/12/12, lookback=252, panel_warmup=True).

This test encodes the methodologically correct 12-month-horizon comparison as
an executable invariant so a regression to a vacuous/short-horizon protocol
fails the test.

Protocol C is the ONLY configuration that:
  - Uses the literature-standard 252-day (~12-month) momentum lookback
  - Uses a 12-month OOS test window (train=24, test=12, step=12)
  - Correctly prepends the training window before signal generation
    (panel_warmup=True) so the 252-day signal is defined on day 1 of the
    12-month test window.

Without panel_warmup=True, TSMOM and dual_momentum are VACUOUS (zero
positions) because pct_change(252) is undefined across a cold-start 12-month
test window. This structural cold-start dilution is not a strategy failure; it
is a protocol defect. Protocol C fixes it.

Constraints (from handoff):
  - Offline only; committed fixtures only (AAPL/MSFT/GOOGL)
  - No profitability/robustness/significance claim
  - panel_warmup default NOT flipped (remains False)
  - n=3 is UNDERPOWERED -- this test asserts finiteness and non-vacuity only
"""

import contextlib
import io
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002
SLIPPAGE = 0.0001

# Protocol C: 24/12/12 with standard 252-day lookback and panel_warmup=True
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PANEL_WARMUP = True

# Per-family grids with the standard 252-day lookback for momentum families
PARAM_GRIDS = {
    "sma_crossover": {"fast_period": [20], "slow_period": [50]},
    "time_series_momentum": {"lookback": [252]},
    "dual_momentum": {"lookback": [252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
    "multi_pair_zscore_mean_reversion": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
}

EXPECTED_N_PERIODS = 3  # UNDERPOWERED -- only 3 OOS periods on ~72-month panel


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _factory(family):
    def _inner(params):
        return build_strategy(family, json.dumps(params))
    return _inner


def _run_one(family, grid):
    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory(family),
                param_grid=grid,
                train_months=TRAIN_MONTHS,
                test_months=TEST_MONTHS,
                step_months=STEP_MONTHS,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=PANEL_WARMUP,
                apply_deflation=True,
                validate_pit=True,
            )
    return result


def test_protocol_c_sma_crossover_non_vacuous_finite_sharpe():
    """SMA crossover under Protocol C must be non-vacuous with finite Sharpe."""
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("sma_crossover", PARAM_GRIDS["sma_crossover"])
    summary = result["summary"]

    # Non-vacuity: all periods must have positions
    pwp = summary.get("periods_with_position")
    n = summary.get("n_periods")
    assert n == EXPECTED_N_PERIODS, f"expected {EXPECTED_N_PERIODS} periods, got {n}"
    assert pwp == n, f"vacuous run: periods_with_position={pwp}, n_periods={n}"

    # Finite OOS Sharpe
    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    # UNDERPOWERED label
    assert n == 3, "n=3 is UNDERPOWERED -- no significance claim"


def test_protocol_c_time_series_momentum_non_vacuous_finite_sharpe():
    """TSMOM (252-day lookback) under Protocol C must be non-vacuous with finite Sharpe.

    This is the critical assertion: with panel_warmup=False, this family is
    VACUOUS (pwp=0). With panel_warmup=True, it must have positions and a
    finite Sharpe, proving the warmup correctly prepends the training window
    before the 252-day signal calculation.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("time_series_momentum", PARAM_GRIDS["time_series_momentum"])
    summary = result["summary"]

    pwp = summary.get("periods_with_position")
    n = summary.get("n_periods")
    assert n == EXPECTED_N_PERIODS, f"expected {EXPECTED_N_PERIODS} periods, got {n}"
    assert pwp == n, (
        f"Protocol C TSMOM is vacuous: periods_with_position={pwp}, n_periods={n}. "
        f"This indicates panel_warmup=True is not working or lookback != 252."
    )

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n == 3, "n=3 is UNDERPOWERED -- no significance claim"


def test_protocol_c_dual_momentum_non_vacuous_finite_sharpe():
    """Dual momentum (252-day lookback) under Protocol C must be non-vacuous with finite Sharpe.

    Like TSMOM, dual momentum with a 252-day lookback is VACUOUS under
    panel_warmup=False. Protocol C must yield positions and finite Sharpe.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("dual_momentum", PARAM_GRIDS["dual_momentum"])
    summary = result["summary"]

    pwp = summary.get("periods_with_position")
    n = summary.get("n_periods")
    assert n == EXPECTED_N_PERIODS, f"expected {EXPECTED_N_PERIODS} periods, got {n}"
    assert pwp == n, (
        f"Protocol C dual_momentum is vacuous: periods_with_position={pwp}, n_periods={n}. "
        f"This indicates panel_warmup=True is not working or lookback != 252."
    )

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n == 3, "n=3 is UNDERPOWERED -- no significance claim"


def test_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe():
    """Z-score mean reversion under Protocol C must be non-vacuous with finite Sharpe.

    This family does not depend on the 252-day lookback, so it serves as a
    control: it should be non-vacuous under both panel_warmup settings.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("multi_pair_zscore_mean_reversion", PARAM_GRIDS["multi_pair_zscore_mean_reversion"])
    summary = result["summary"]

    pwp = summary.get("periods_with_position")
    n = summary.get("n_periods")
    assert n == EXPECTED_N_PERIODS, f"expected {EXPECTED_N_PERIODS} periods, got {n}"
    assert pwp == n, f"vacuous run: periods_with_position={pwp}, n_periods={n}"

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n == 3, "n=3 is UNDERPOWERED -- no significance claim"


def test_protocol_c_all_families_non_vacuous_summary():
    """Summary test: all four families non-vacuous under Protocol C.

    This is the single regression-guard assertion: if any family regresses to
    vacuous (pwp < n), the test fails. It also records the OOS Sharpe for
    traceability without making any significance/profitability claim.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    results = {}
    for family, grid in PARAM_GRIDS.items():
        result = _run_one(family, grid)
        summary = result["summary"]
        pwp = summary.get("periods_with_position")
        n = summary.get("n_periods")
        sharpe = summary.get("oos_sharpe")

        assert n == EXPECTED_N_PERIODS, f"{family}: expected {EXPECTED_N_PERIODS} periods, got {n}"
        assert pwp == n, f"{family}: vacuous (pwp={pwp}, n={n})"
        assert sharpe is not None and np.isfinite(sharpe), f"{family}: oos_sharpe not finite ({sharpe})"

        results[family] = {"n_periods": n, "periods_with_position": pwp, "oos_sharpe": float(sharpe)}

    # All families non-vacuous at n=3 (UNDERPOWERED)
    assert all(r["periods_with_position"] == 3 for r in results.values())

    # Record for traceability (not asserted against fixed values to allow
    # numerical drift from environment changes; non-vacuity and finiteness
    # are the invariants)
    print(f"Protocol C OOS Sharpe (n=3, UNDERPOWERED): {json.dumps(results, indent=2)}")


TEST_REGISTRY = [
    ("protocol_c_sma_crossover_non_vacuous_finite_sharpe", test_protocol_c_sma_crossover_non_vacuous_finite_sharpe),
    ("protocol_c_time_series_momentum_non_vacuous_finite_sharpe", test_protocol_c_time_series_momentum_non_vacuous_finite_sharpe),
    ("protocol_c_dual_momentum_non_vacuous_finite_sharpe", test_protocol_c_dual_momentum_non_vacuous_finite_sharpe),
    ("protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe", test_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe),
    ("protocol_c_all_families_non_vacuous_summary", test_protocol_c_all_families_non_vacuous_summary),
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