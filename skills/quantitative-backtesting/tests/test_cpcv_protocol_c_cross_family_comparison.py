#!/usr/bin/env python3
"""CPCV-based cross-family comparison for Protocol C families.

This test uses Combinatorially Purged Cross-Validation (CPCV) to achieve
greater statistical power than the walk-forward Protocol C test (which has
only n=3 OOS periods on the ~72-month panel with 12-month test windows).

CPCV with n_splits=5 provides 5 folds, each with a meaningful test window,
yielding more out-of-sample observations for comparison.

Constraints (from handoff):
  - Offline only; committed fixtures only (AAPL/MSFT/GOOGL)
  - No profitability/robustness/significance claim
  - Methodological comparison only: asserts non-vacuity and finite Sharpe
    per family, and records OOS Sharpe for traceability.
  - n=5 folds is still UNDERPOWERED for formal inference -- this is a
    regression guard and methodological scaffold, not a claim of
    cross-family superiority.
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

from walk_forward import cpcv_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")

COMMISSION = 0.0002
SLIPPAGE = 0.0001

# CPCV configuration for Protocol C families
# Using n_splits=5 gives 5 folds from the ~1500 bars of data
# test_size=0.2 means each fold uses ~20% of a group as test (about 60 bars per fold)
N_SPLITS = 5
TEST_SIZE = 0.2
PURGE_SIZE = 0.0  # No additional purge beyond group boundaries
EMBARGO_SIZE = 0.0  # No embargo

# Per-family grids with the standard 252-day lookback for momentum families
PARAM_GRIDS = {
    "sma_crossover": {"fast_period": [20], "slow_period": [50]},
    "time_series_momentum": {"lookback": [252]},
    "dual_momentum": {"lookback": [252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
    "multi_pair_zscore_mean_reversion": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
}

EXPECTED_N_FOLDS = N_SPLITS  # CPCV with 5 splits yields 5 folds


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
            result = cpcv_analysis(
                data=_build_panel(),
                strategy_factory=_factory(family),
                param_grid=grid,
                n_splits=N_SPLITS,
                test_size=TEST_SIZE,
                purge_size=PURGE_SIZE,
                embargo_size=EMBARGO_SIZE,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                apply_deflation=True,
                validate_pit=True,
            )
    return result


def test_cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe():
    """SMA crossover under CPCV must be non-vacuous with finite Sharpe."""
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("sma_crossover", PARAM_GRIDS["sma_crossover"])
    summary = result["summary"]

    # Non-vacuity: folds with position must be > 0
    fwp = summary.get("folds_with_position")
    n_folds = summary.get("n_folds")
    assert n_folds == EXPECTED_N_FOLDS, f"expected {EXPECTED_N_FOLDS} folds, got {n_folds}"
    assert fwp > 0, f"vacuous run: folds_with_position={fwp}, n_folds={n_folds}"

    # Finite OOS Sharpe
    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    # UNDERPOWERED label
    assert n_folds == 5, "n=5 folds is UNDERPOWERED -- no significance claim"


def test_cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe():
    """TSMOM (252-day lookback) under CPCV must be non-vacuous with finite Sharpe.

    CPCV's automatic warmup (based on max grid parameter = 252) should provide
    sufficient history for the 252-day signal to be defined on the first test bar.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("time_series_momentum", PARAM_GRIDS["time_series_momentum"])
    summary = result["summary"]

    fwp = summary.get("folds_with_position")
    n_folds = summary.get("n_folds")
    assert n_folds == EXPECTED_N_FOLDS, f"expected {EXPECTED_N_FOLDS} folds, got {n_folds}"
    assert fwp > 0, (
        f"CPCV TSMOM is vacuous: folds_with_position={fwp}, n_folds={n_folds}. "
        f"This indicates the automatic warmup is not working or lookback != 252."
    )

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n_folds == 5, "n=5 folds is UNDERPOWERED -- no significance claim"


def test_cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe():
    """Dual momentum (252-day lookback) under CPCV must be non-vacuous with finite Sharpe."""
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("dual_momentum", PARAM_GRIDS["dual_momentum"])
    summary = result["summary"]

    fwp = summary.get("folds_with_position")
    n_folds = summary.get("n_folds")
    assert n_folds == EXPECTED_N_FOLDS, f"expected {EXPECTED_N_FOLDS} folds, got {n_folds}"
    assert fwp > 0, (
        f"CPCV dual_momentum is vacuous: folds_with_position={fwp}, n_folds={n_folds}. "
        f"This indicates the automatic warmup is not working or lookback != 252."
    )

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n_folds == 5, "n=5 folds is UNDERPOWERED -- no significance claim"


def test_cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe():
    """Z-score mean reversion under CPCV must be non-vacuous with finite Sharpe.

    This family does not depend on the 252-day lookback, so it serves as a
    control: it should be non-vacuous.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    result = _run_one("multi_pair_zscore_mean_reversion", PARAM_GRIDS["multi_pair_zscore_mean_reversion"])
    summary = result["summary"]

    fwp = summary.get("folds_with_position")
    n_folds = summary.get("n_folds")
    assert n_folds == EXPECTED_N_FOLDS, f"expected {EXPECTED_N_FOLDS} folds, got {n_folds}"
    assert fwp > 0, f"vacuous run: folds_with_position={fwp}, n_folds={n_folds}"

    sharpe = summary.get("oos_sharpe")
    assert sharpe is not None and np.isfinite(sharpe), f"oos_sharpe must be finite, got {sharpe}"

    assert n_folds == 5, "n=5 folds is UNDERPOWERED -- no significance claim"


def test_cpcv_protocol_c_all_families_non_vacuous_summary():
    """Summary test: all four families non-vacuous under CPCV Protocol C.

    This is the single regression-guard assertion: if any family regresses to
    vacuous (fwp == 0), the test fails. It also records the OOS Sharpe for
    traceability without making any significance/profitability claim.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    results = {}
    for family, grid in PARAM_GRIDS.items():
        result = _run_one(family, grid)
        summary = result["summary"]
        fwp = summary.get("folds_with_position")
        n_folds = summary.get("n_folds")
        sharpe = summary.get("oos_sharpe")

        assert n_folds == EXPECTED_N_FOLDS, f"{family}: expected {EXPECTED_N_FOLDS} folds, got {n_folds}"
        assert fwp > 0, f"{family}: vacuous (fwp={fwp}, n_folds={n_folds})"
        assert sharpe is not None and np.isfinite(sharpe), f"{family}: oos_sharpe not finite ({sharpe})"

        dsr = summary.get("deflated_sharpe")
        dsr_val = float(dsr["deflated_sharpe_ratio"]) if isinstance(dsr, dict) else None
        assert dsr is None or (isinstance(dsr, dict) and np.isfinite(dsr_val)), f"{family}: deflated_sharpe not finite ({dsr})"
        results[family] = {
            "n_folds": n_folds,
            "folds_with_position": fwp,
            "oos_sharpe": float(sharpe),
            "deflated_sharpe_ratio": dsr_val,
            "n_trials": (dsr.get("n_trials") if isinstance(dsr, dict) else None),
        }

    # All families non-vacuous at n=5 folds (UNDERPOWERED)
    assert all(r["folds_with_position"] > 0 for r in results.values())

    # Record for traceability (not asserted against fixed values to allow
    # numerical drift from environment changes; non-vacuity and finiteness
    # are the invariants)
    print(f"CPCV Protocol C OOS Sharpe + Deflated Sharpe (n=5 folds, UNDERPOWERED): {json.dumps(results, indent=2)}")


TEST_REGISTRY = [
    ("cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe", test_cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe", test_cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe", test_cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe", test_cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_all_families_non_vacuous_summary", test_cpcv_protocol_c_all_families_non_vacuous_summary),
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
