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
from utils import romano_wolf_stepdown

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


def test_cpcv_protocol_c_romano_wolf_stepdown_across_families():
    """Romano-Wolf stepdown across the 4 Protocol C families on pooled OOS returns.

    Pools each family's out-of-sample returns across its 5 CPCV folds into a
    per-period performance matrix (one column per family), aligned on the
    shared fold date grid, and runs the Romano-Wolf stepdown to control the
    family-wise error rate across families.

    This is a measurement scaffold only: n=5 folds is UNDERPOWERED, so the
    test asserts finiteness and structural validity of the stepdown artifact,
    not any rejection or superiority claim.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    family_oos = {}
    for family, grid in PARAM_GRIDS.items():
        result = _run_one(family, grid)
        oos = result.get("oos_returns")
        assert oos is not None and len(oos) > 0, f"{family}: no pooled OOS returns"
        family_oos[family] = oos

    # Align families on the union of the shared fold date grid. Rows where any
    # family lacks a finite observation are dropped listwise by
    # romano_wolf_stepdown, so no arbitrary fill is introduced.
    frame = pd.concat(family_oos, axis=1)
    frame.columns = [str(c) for c in frame.columns]
    frame = frame.apply(pd.to_numeric, errors="coerce")
    matrix = frame.to_numpy(dtype=float)
    assert matrix.ndim == 2 and matrix.shape[1] == len(PARAM_GRIDS), (
        f"expected (T, 4) family matrix, got {matrix.shape}"
    )

    stepdown = romano_wolf_stepdown(matrix, seed=42, n_bootstrap=200, alpha=0.05)

    assert isinstance(stepdown, dict), f"stepdown artifact missing: {stepdown}"
    assert stepdown.get("n_strategies") == 4, f"expected 4 strategies, got {stepdown.get('n_strategies')}"
    n_obs = stepdown.get("n_observations")
    assert isinstance(n_obs, int) and n_obs >= 2, f"need >= 2 aligned observations, got {n_obs}"
    p_values = stepdown.get("p_values")
    assert p_values is not None and len(p_values) == 4, f"expected 4 p-values, got {p_values}"
    assert all(np.isfinite(p) for p in p_values), f"non-finite stepdown p-values: {p_values}"
    adj_p = stepdown.get("adjusted_p_values")
    assert adj_p is not None and len(adj_p) == 4 and all(np.isfinite(p) for p in adj_p)
    rejected = stepdown.get("rejected")
    assert rejected is not None and len(rejected) == 4, f"expected 4 rejection flags, got {rejected}"

    # No significance claim: n=5 folds is UNDERPOWERED. Record only.
    print(
        "CPCV Protocol C Romano-Wolf stepdown (n=5 folds, UNDERPOWERED): "
        f"n_observations={n_obs}, n_rejected={stepdown.get('n_rejected')}, "
        f"p_values={[round(float(p), 6) for p in p_values]}, "
        f"adjusted_p={[round(float(p), 6) for p in adj_p]}"
    )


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


def test_cpcv_protocol_c_power_adequacy_falsifiability():
    """Power adequacy / falsifiability assessment for cross-family comparison.

    Records per-family `test_resolution` and `minimum_detectable_sharpe` from
    the CPCV analysis summary. Compares the minimum detectable Sharpe (MDE) to
    the observed OOS Sharpe to document the power gap.

    All families at n=5 folds are expected to have MDE >> observed Sharpe,
    meaning the test is provably unfalsifiable at this sample size. This is a
    durable methodological finding about the measurement's limitations, not a
    performance claim. No significance/rejection assertion is made.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    power_results = {}
    for family, grid in PARAM_GRIDS.items():
        result = _run_one(family, grid)
        summary = result["summary"]

        # Extract test_resolution block (always present when apply_deflation=True)
        tr = summary.get("test_resolution")
        assert isinstance(tr, dict), f"{family}: test_resolution missing or not a dict"

        # Extract key resolution fields
        n_obs = tr.get("n_test_observations")
        n_trials = tr.get("n_parameter_trials")
        mde_sharpe = tr.get("min_detectable_sharpe")
        observed_sharpe = tr.get("observed_annualized_sharpe")
        sharpe_status = tr.get("sharpe_status")
        realized_vol = tr.get("realized_annualized_volatility")
        plausible_max = tr.get("plausible_max_annualized_sharpe")
        beyond_plausible = tr.get("sharpe_beyond_plausible_bound")

        # Assert structural validity only (finiteness, presence)
        assert n_obs is not None and isinstance(n_obs, int) and n_obs >= 2, \
            f"{family}: n_test_observations invalid ({n_obs})"
        assert n_trials is not None and isinstance(n_trials, int) and n_trials >= 1, \
            f"{family}: n_parameter_trials invalid ({n_trials})"
        assert mde_sharpe is not None and np.isfinite(mde_sharpe), \
            f"{family}: min_detectable_sharpe not finite ({mde_sharpe})"
        assert observed_sharpe is not None and np.isfinite(observed_sharpe), \
            f"{family}: observed_annualized_sharpe not finite ({observed_sharpe})"
        assert sharpe_status in ("resolvable", "not_resolvable", "not_applicable"), \
            f"{family}: unexpected sharpe_status ({sharpe_status})"
        assert realized_vol is None or np.isfinite(realized_vol), \
            f"{family}: realized_annualized_volatility not finite ({realized_vol})"
        assert plausible_max is not None and np.isfinite(plausible_max), \
            f"{family}: plausible_max_annualized_sharpe not finite ({plausible_max})"
        assert isinstance(beyond_plausible, bool), \
            f"{family}: sharpe_beyond_plausible_bound not bool ({beyond_plausible})"

        # Power gap: MDE - observed Sharpe (positive means unfalsifiable)
        power_gap = float(mde_sharpe) - float(observed_sharpe)

        power_results[family] = {
            "n_test_observations": n_obs,
            "n_parameter_trials": n_trials,
            "minimum_detectable_sharpe": float(mde_sharpe),
            "observed_oos_sharpe": float(observed_sharpe),
            "power_gap": float(power_gap),
            "sharpe_status": sharpe_status,
            "realized_annualized_volatility": float(realized_vol) if realized_vol is not None else None,
            "plausible_max_annualized_sharpe": float(plausible_max),
            "min_detectable_beyond_plausible_bound": beyond_plausible,
        }

    # All families should have MDE >> observed Sharpe at n=5 folds (UNDERPOWERED)
    # This is recorded as a methodological finding, not asserted as failure.
    for family, res in power_results.items():
        assert res["power_gap"] > 0, \
            f"{family}: expected positive power gap (MDE > observed), got {res['power_gap']:.4f}"

    # Record for traceability
    print(
        "CPCV Protocol C Power Adequacy / Falsifiability (n=5 folds, UNDERPOWERED): "
        f"{json.dumps(power_results, indent=2)}"
    )


def test_cpcv_protocol_c_joint_stepdown_and_power():
    """Joint Romano-Wolf stepdown + power adequacy artifact in a single CPCV pass.

    Runs each Protocol C family's CPCV analysis exactly once, reusing the
    cached result for both the Romano-Wolf stepdown (on pooled per-family OOS
    returns) and the per-family power adequacy recording (test_resolution /
    minimum_detectable_sharpe vs observed OOS Sharpe). Avoids duplicate CPCV
    runs while producing a single combined methodological traceability record.

    This is a measurement scaffold only: n=5 folds is UNDERPOWERED. The test
    asserts structural validity of both artifacts only — no rejection,
    superiority, or profitability claim. The joint unfalsifiability statement
    (positive power gaps for all families with no Romano-Wolf rejection) is
    recorded, not asserted against fixed values.
    """
    for name in SYMBOLS:
        assert (SRC / name).exists(), f"missing fixture {name}"

    family_results = {}
    family_oos = {}
    for family, grid in PARAM_GRIDS.items():
        result = _run_one(family, grid)
        family_results[family] = result
        oos = result.get("oos_returns")
        assert oos is not None and len(oos) > 0, f"{family}: no pooled OOS returns"
        family_oos[family] = oos

    # ---- Romano-Wolf stepdown on pooled per-family OOS returns ----
    frame = pd.concat(family_oos, axis=1)
    frame.columns = [str(c) for c in frame.columns]
    frame = frame.apply(pd.to_numeric, errors="coerce")
    matrix = frame.to_numpy(dtype=float)
    assert matrix.ndim == 2 and matrix.shape[1] == len(PARAM_GRIDS), (
        f"expected (T, 4) family matrix, got {matrix.shape}"
    )

    stepdown = romano_wolf_stepdown(matrix, seed=42, n_bootstrap=200, alpha=0.05)
    assert isinstance(stepdown, dict), f"stepdown artifact missing: {stepdown}"
    assert stepdown.get("n_strategies") == 4, (
        f"expected 4 strategies, got {stepdown.get('n_strategies')}"
    )
    n_obs = stepdown.get("n_observations")
    assert isinstance(n_obs, int) and n_obs >= 2, (
        f"need >= 2 aligned observations, got {n_obs}"
    )
    p_values = stepdown.get("p_values")
    assert p_values is not None and len(p_values) == 4, (
        f"expected 4 p-values, got {p_values}"
    )
    assert all(np.isfinite(p) for p in p_values), (
        f"non-finite stepdown p-values: {p_values}"
    )
    adj_p = stepdown.get("adjusted_p_values")
    assert adj_p is not None and len(adj_p) == 4 and all(
        np.isfinite(p) for p in adj_p
    ), f"non-finite stepdown adjusted p-values: {adj_p}"
    rejected = stepdown.get("rejected")
    assert rejected is not None and len(rejected) == 4, (
        f"expected 4 rejection flags, got {rejected}"
    )
    n_rejected = int(stepdown.get("n_rejected", 0))

    # ---- Power adequacy recording (reuse cached CPCV results) ----
    power_results = {}
    for family, result in family_results.items():
        summary = result["summary"]

        tr = summary.get("test_resolution")
        assert isinstance(tr, dict), f"{family}: test_resolution missing or not a dict"

        n_test_obs = tr.get("n_test_observations")
        n_trials = tr.get("n_parameter_trials")
        mde_sharpe = tr.get("min_detectable_sharpe")
        observed_sharpe = tr.get("observed_annualized_sharpe")
        sharpe_status = tr.get("sharpe_status")
        realized_vol = tr.get("realized_annualized_volatility")
        plausible_max = tr.get("plausible_max_annualized_sharpe")
        beyond_plausible = tr.get("sharpe_beyond_plausible_bound")

        assert n_test_obs is not None and isinstance(n_test_obs, int) and n_test_obs >= 2, (
            f"{family}: n_test_observations invalid ({n_test_obs})"
        )
        assert n_trials is not None and isinstance(n_trials, int) and n_trials >= 1, (
            f"{family}: n_parameter_trials invalid ({n_trials})"
        )
        assert mde_sharpe is not None and np.isfinite(mde_sharpe), (
            f"{family}: min_detectable_sharpe not finite ({mde_sharpe})"
        )
        assert observed_sharpe is not None and np.isfinite(observed_sharpe), (
            f"{family}: observed_annualized_sharpe not finite ({observed_sharpe})"
        )
        assert sharpe_status in ("resolvable", "not_resolvable", "not_applicable"), (
            f"{family}: unexpected sharpe_status ({sharpe_status})"
        )
        assert realized_vol is None or np.isfinite(realized_vol), (
            f"{family}: realized_annualized_volatility not finite ({realized_vol})"
        )
        assert plausible_max is not None and np.isfinite(plausible_max), (
            f"{family}: plausible_max_annualized_sharpe not finite ({plausible_max})"
        )
        assert isinstance(beyond_plausible, bool), (
            f"{family}: sharpe_beyond_plausible_bound not bool ({beyond_plausible})"
        )

        power_gap = float(mde_sharpe) - float(observed_sharpe)

        power_results[family] = {
            "n_test_observations": n_test_obs,
            "n_parameter_trials": n_trials,
            "minimum_detectable_sharpe": float(mde_sharpe),
            "observed_oos_sharpe": float(observed_sharpe),
            "power_gap": float(power_gap),
            "sharpe_status": sharpe_status,
            "realized_annualized_volatility": (
                float(realized_vol) if realized_vol is not None else None
            ),
            "plausible_max_annualized_sharpe": float(plausible_max),
            "min_detectable_beyond_plausible_bound": beyond_plausible,
        }

    # Joint unfalsifiability statement: recorded only, not asserted as failure.
    all_power_gaps_positive = all(
        res["power_gap"] > 0 for res in power_results.values()
    )
    joint_unfalsifiable = bool(all_power_gaps_positive and n_rejected == 0)

    joint_record = {
        "stepdown": {
            "n_observations": n_obs,
            "n_rejected": n_rejected,
            "p_values": [round(float(p), 6) for p in p_values],
            "adjusted_p": [round(float(p), 6) for p in adj_p],
            "rejected": [bool(r) for r in rejected],
        },
        "power": power_results,
        "joint_unfalsifiable_at_n5_folds": joint_unfalsifiable,
    }
    print(
        "CPCV Protocol C Joint Stepdown + Power Adequacy (n=5 folds, UNDERPOWERED): "
        f"{json.dumps(joint_record, indent=2)}"
    )


TEST_REGISTRY = [
    ("cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe", test_cpcv_protocol_c_sma_crossover_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe", test_cpcv_protocol_c_time_series_momentum_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe", test_cpcv_protocol_c_dual_momentum_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe", test_cpcv_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe),
    ("cpcv_protocol_c_romano_wolf_stepdown_across_families", test_cpcv_protocol_c_romano_wolf_stepdown_across_families),
    ("cpcv_protocol_c_all_families_non_vacuous_summary", test_cpcv_protocol_c_all_families_non_vacuous_summary),
    ("cpcv_protocol_c_power_adequacy_falsifiability", test_cpcv_protocol_c_power_adequacy_falsifiability),
    ("cpcv_protocol_c_joint_stepdown_and_power", test_cpcv_protocol_c_joint_stepdown_and_power),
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
