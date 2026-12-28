#!/usr/bin/env python3
"""V66: empirical size calibration of the Deflated Sharpe Ratio under a known null.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_V66.md (authored before any
measurement). This script implements that locked design and does nothing else:
it simulates null return series, selects the best of N trials, evaluates the
DSR, and records the empirical false-positive rate at alpha = 0.10.

This is a methodology calibration. It produces no strategy and no profitability
verdict. See the pre-registration section 6 for limitations.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd

MASTER_SEED = 20261228
ALPHA = 0.10
T_OBS = 500
ANNUAL_VOL = 0.10
ANN_FACTOR = 252.0
PERIOD_SD = ANNUAL_VOL / np.sqrt(ANN_FACTOR)
T_DF = 5

# Cell order is fixed so cell indices (and therefore seeds) are stable.
# (distribution, estimator, N, M)
CELLS: List[Tuple[str, str, int, int]] = [
    ("normal", "E1", 5, 2000),
    ("normal", "E1", 20, 2000),
    ("normal", "E1", 100, 2000),
    ("normal", "E1", 1000, 500),
    ("normal", "E2", 5, 2000),
    ("normal", "E2", 20, 2000),
    ("normal", "E2", 100, 2000),
    ("normal", "E2", 1000, 500),
    ("t5", "E1", 20, 1000),
    ("t5", "E1", 100, 1000),
    ("t5", "E2", 20, 1000),
    ("t5", "E2", 100, 1000),
]

PRIMARY_CELLS = {("normal", "E1", 5), ("normal", "E1", 20), ("normal", "E1", 100)}
SIZE_MARGIN = 0.12  # pre-registered falsification ceiling on the Wilson upper bound


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (no continuity correction)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def make_index(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2000-01-03", periods=n)


def simulate_trials(
    rng: np.random.Generator, n_trials: int, distribution: str
) -> np.ndarray:
    """Return an (n_trials, T_OBS) matrix of mean-zero returns at exactly 10% ann. vol."""
    if distribution == "normal":
        raw = rng.standard_normal((n_trials, T_OBS))
    elif distribution == "t5":
        raw = rng.standard_t(T_DF, size=(n_trials, T_OBS))
    else:
        raise ValueError(f"unknown distribution: {distribution}")
    pooled_sd = float(raw.std(ddof=1))
    if pooled_sd <= 0 or not np.isfinite(pooled_sd):
        raise RuntimeError("degenerate simulated return matrix")
    return raw * (PERIOD_SD / pooled_sd)


def trial_sharpes(matrix: np.ndarray) -> np.ndarray:
    """Annualized Sharpe (rf=0, ddof=1) for each row."""
    means = matrix.mean(axis=1)
    stds = matrix.std(axis=1, ddof=1)
    return means / stds * np.sqrt(ANN_FACTOR)


def run_cell(
    distribution: str,
    estimator: str,
    n_trials: int,
    m_reps: int,
    cell_index: int,
) -> Dict[str, Any]:
    from walk_forward import deflated_sharpe_ratio

    index = make_index(T_OBS)
    rejections = 0
    p_values: List[float] = []

    for rep in range(m_reps):
        seed_seq = np.random.SeedSequence([MASTER_SEED, cell_index, rep])
        rng = np.random.default_rng(seed_seq)
        matrix = simulate_trials(rng, n_trials, distribution)
        sharpes = trial_sharpes(matrix)
        best = int(np.argmax(sharpes))
        best_returns = pd.Series(matrix[best], index=index)

        kwargs: Dict[str, Any] = {
            "sharpe_ratio": float(sharpes[best]),
            "returns": best_returns,
            "n_trials": int(n_trials),
        }
        if estimator == "E2":
            kwargs["trial_sharpes"] = [float(s) for s in sharpes]
        elif estimator != "E1":
            raise ValueError(f"unknown estimator: {estimator}")

        result = deflated_sharpe_ratio(**kwargs)
        p_value = float(result["p_value"])
        p_values.append(p_value)
        if p_value < ALPHA:
            rejections += 1

    rate = rejections / m_reps
    low, high = wilson_interval(rejections, m_reps)
    is_primary = (distribution, estimator, n_trials) in PRIMARY_CELLS
    if is_primary:
        classification = "SUPPORTED" if high <= SIZE_MARGIN else "FALSIFIED"
    else:
        classification = "EXPLORATORY"

    return {
        "distribution": distribution,
        "estimator": estimator,
        "n_trials": int(n_trials),
        "m_replications": int(m_reps),
        "rejections": int(rejections),
        "empirical_size": float(rate),
        "wilson95_low": float(low),
        "wilson95_high": float(high),
        "median_p_value": float(np.median(p_values)),
        "min_p_value": float(min(p_values)),
        "classification": classification,
        "is_primary": bool(is_primary),
        "falsification_ceiling": SIZE_MARGIN if is_primary else None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=str,
        default=str(
            Path(__file__).resolve().parent.parent
            / "results"
            / "v66_dsr_size_calibration.json"
        ),
    )
    parser.add_argument(
        "--primary-only",
        action="store_true",
        help="Run only the three primary cells (used by the guard test).",
    )
    args = parser.parse_args()

    cells = []
    for idx, cell in enumerate(CELLS):
        if args.primary_only and (cell[0], cell[1], cell[2]) not in PRIMARY_CELLS:
            continue
        cells.append((idx, cell))

    results = []
    for idx, (dist, est, n_trials, m_reps) in cells:
        results.append(run_cell(dist, est, n_trials, m_reps, idx))

    primary = [r for r in results if r["is_primary"]]
    primary_supported = all(r["classification"] == "SUPPORTED" for r in primary)
    overall = "SUPPORTED" if primary_supported else "FALSIFIED"

    payload = {
        "line": "V66",
        "title": "Empirical size calibration of the Deflated Sharpe Ratio under a known null",
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_V66.md",
        "design": {
            "t_observations": T_OBS,
            "annualized_vol": ANNUAL_VOL,
            "risk_free_rate": 0.0,
            "alpha": ALPHA,
            "master_seed": MASTER_SEED,
            "annualization_factor": ANN_FACTOR,
            "t_df": T_DF,
            "size_margin": SIZE_MARGIN,
            "estimator_E1": "iid-null expected-max approximation (trial_sharpes=None)",
            "estimator_E2": "cross-sectional dispersion (trial_sharpes = all N trial Sharpes)",
            "sharpe_convention": "annualized = mean/std(ddof=1)*sqrt(252), rf=0",
            "scaling": "each replication's pooled matrix scaled to exactly 10% annualized vol",
        },
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "primary_claim_overall": overall,
        "cells": results,
        "limitations": [
            "Synthetic null data only; no strategy, asset class, capacity, or cost realism.",
            "Only normal and t(5) nulls; no serial/cross-correlation structure.",
            "N=1000 uses M=500 and is exploratory.",
            "Supports size calibration only; it does not validate any backtest or make any verdict positive.",
        ],
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")

    print(f"wrote {out}")
    for r in results:
        print(
            f"{r['distribution']:>6} {r['estimator']} N={r['n_trials']:<5} "
            f"M={r['m_replications']:<5} rejections={r['rejections']:<5} "
            f"size={r['empirical_size']:.4f} "
            f"Wilson95=[{r['wilson95_low']:.4f}, {r['wilson95_high']:.4f}] "
            f"{r['classification']}"
        )
    print(f"primary_claim_overall: {overall}")
    return 0


if __name__ == "__main__":
    sys.exit(main())