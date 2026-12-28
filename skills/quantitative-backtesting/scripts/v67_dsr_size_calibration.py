#!/usr/bin/env python3
"""V67: conservatism calibration of the Deflated Sharpe Ratio under a known null.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_V67.md (definitive, authored before
the valid measurement). Varies T and N with E1 (primary) and E2 (exploratory), normal
i.i.d. null, and the repository's deflated_sharpe_ratio. Tests closeness-to-nominal:
falsify/claim based on whether the 95% Wilson interval lies below, contains, or above
0.10.

This is a methodology calibration. It produces no strategy and no profitability verdict.
See the pre-registration section 6 for limitations.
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
ANNUAL_VOL = 0.10
ANN_FACTOR = 252.0
PERIOD_SD = ANNUAL_VOL / np.sqrt(ANN_FACTOR)

T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}

# Fixed cell order: (T, N). Indices 0-3 reproduce V66's T=500 E1 cells 0-3.
CELL_ORDER: List[Tuple[int, int]] = [
    (500, 5),
    (500, 20),
    (500, 100),
    (500, 1000),
    (250, 5),
    (250, 20),
    (250, 100),
    (250, 1000),
    (1000, 5),
    (1000, 20),
    (1000, 100),
    (1000, 1000),
    (2500, 5),
    (2500, 20),
    (2500, 100),
    (2500, 1000),
]

PRIMARY_E1_INDICES = {0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14}


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (no continuity correction)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def classify(low: float, high: float, nominal: float = ALPHA) -> str:
    """Classify a Wilson interval relative to the nominal size."""
    if high < nominal:
        return "CONSERVATIVE"
    if low > nominal:
        return "INFLATED"
    return "CONSISTENT_WITH_NOMINAL"


def make_index(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2000-01-03", periods=n)


def simulate_trials(rng: np.random.Generator, n_trials: int, t_observations: int) -> np.ndarray:
    """Return an (n_trials, T) matrix of mean-zero normal returns at exactly 10% ann. vol."""
    raw = rng.standard_normal((n_trials, t_observations))
    pooled_sd = float(raw.std(ddof=1))
    if pooled_sd <= 0 or not np.isfinite(pooled_sd):
        raise RuntimeError("degenerate simulated return matrix")
    return raw * (PERIOD_SD / pooled_sd)


def trial_sharpes(matrix: np.ndarray) -> np.ndarray:
    """Annualized Sharpe (rf=0, ddof=1) for each row."""
    means = matrix.mean(axis=1)
    stds = matrix.std(axis=1, ddof=1)
    return means / stds * np.sqrt(ANN_FACTOR)


def _block(
    estimator: str,
    rejections: int,
    m_replications: int,
    p_values: List[float],
    exploratory: bool,
) -> Dict[str, Any]:
    low, high = wilson_interval(rejections, m_replications)
    classification = "EXPLORATORY" if exploratory else classify(low, high)
    return {
        "estimator": estimator,
        "rejections": int(rejections),
        "empirical_size": float(rejections / m_replications),
        "wilson95_low": float(low),
        "wilson95_high": float(high),
        "classification": classification,
        "median_p_value": float(np.median(p_values)),
        "min_p_value": float(min(p_values)),
    }


def run_cell(cell_index: int, t_observations: int, n_trials: int, m_replications: int) -> Dict[str, Any]:
    from walk_forward import deflated_sharpe_ratio

    index = make_index(t_observations)
    e1_rejections = 0
    e2_rejections = 0
    e1_p_values: List[float] = []
    e2_p_values: List[float] = []

    for rep in range(m_replications):
        seed_seq = np.random.SeedSequence([MASTER_SEED, cell_index, rep])
        rng = np.random.default_rng(seed_seq)
        matrix = simulate_trials(rng, n_trials, t_observations)
        sharpes = trial_sharpes(matrix)
        best = int(np.argmax(sharpes))
        best_returns = pd.Series(matrix[best], index=index)

        base_kwargs: Dict[str, Any] = {
            "sharpe_ratio": float(sharpes[best]),
            "returns": best_returns,
            "n_trials": int(n_trials),
        }
        e1 = deflated_sharpe_ratio(**base_kwargs)
        e2 = deflated_sharpe_ratio(**base_kwargs, trial_sharpes=[float(s) for s in sharpes])

        e1_p = float(e1["p_value"])
        e2_p = float(e2["p_value"])
        e1_p_values.append(e1_p)
        e2_p_values.append(e2_p)
        if e1_p < ALPHA:
            e1_rejections += 1
        if e2_p < ALPHA:
            e2_rejections += 1

    return {
        "cell_index": int(cell_index),
        "t_observations": int(t_observations),
        "n_trials": int(n_trials),
        "m_replications": int(m_replications),
        "is_primary_e1": bool(cell_index in PRIMARY_E1_INDICES),
        "e1": _block("E1", e1_rejections, m_replications, e1_p_values, exploratory=False),
        "e2": _block("E2", e2_rejections, m_replications, e2_p_values, exploratory=True),
    }


def _overall(cells: List[Dict[str, Any]]) -> Dict[str, Any]:
    primary = [c for c in cells if c["is_primary_e1"]]
    classifications = [c["e1"]["classification"] for c in primary]
    if any(c == "INFLATED" for c in classifications):
        claim = "ANY_INFLATION"
    elif all(c == "CONSERVATIVE" for c in classifications):
        claim = "UNIFORMLY_CONSERVATIVE"
    else:
        claim = "MIXED"

    all_e1 = [c["e1"] for c in cells]
    primary_e1 = [c["e1"] for c in primary]
    return {
        "claim": claim,
        "n_primary_e1_cells": len(primary),
        "n_conservative_primary": sum(c == "CONSERVATIVE" for c in classifications),
        "n_inflated_primary": sum(c == "INFLATED" for c in classifications),
        "n_consistent_primary": sum(c == "CONSISTENT_WITH_NOMINAL" for c in classifications),
        "max_e1_size_all_cells": float(max(c["empirical_size"] for c in all_e1)),
        "max_e1_size_primary_cells": float(max(c["empirical_size"] for c in primary_e1)),
        "max_e1_wilson_high_primary_cells": float(max(c["wilson95_high"] for c in primary_e1)),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=str,
        default=str(
            Path(__file__).resolve().parent.parent
            / "results"
            / "v67_dsr_size_calibration.json"
        ),
    )
    parser.add_argument(
        "--indices",
        type=str,
        default="",
        help="Comma-separated cell indices to run (development/guard subset). "
        "The locked full run omits this and runs all 16 cells.",
    )
    parser.add_argument(
        "--max-replications",
        type=int,
        default=0,
        help="Development smoke cap on M per cell (0 = locked M). Not used by the guard.",
    )
    args = parser.parse_args()

    indices = [int(part) for part in args.indices.split(",") if part != ""]
    if not indices:
        indices = list(range(len(CELL_ORDER)))

    cells: List[Dict[str, Any]] = []
    for idx in indices:
        t_obs, n_trials = CELL_ORDER[idx]
        m_reps = M_BY_N[n_trials]
        if args.max_replications and args.max_replications < m_reps:
            m_reps = args.max_replications
        cells.append(run_cell(idx, t_obs, n_trials, m_reps))

    full_run = len(indices) == len(CELL_ORDER)
    payload: Dict[str, Any] = {
        "line": "V67",
        "title": "Conservatism calibration of the Deflated Sharpe Ratio under a known null",
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_V67.md",
        "design": {
            "t_observations": T_VALUES,
            "n_trials": N_VALUES,
            "m_replications_by_n_trials": {str(k): v for k, v in M_BY_N.items()},
            "alpha": ALPHA,
            "master_seed": MASTER_SEED,
            "annualized_vol": ANNUAL_VOL,
            "risk_free_rate": 0.0,
            "annualization_factor": ANN_FACTOR,
            "estimator_E1": "iid-null expected-max approximation (trial_sharpes=None)",
            "estimator_E2": "cross-sectional dispersion (trial_sharpes = all N trial Sharpes)",
            "sharpe_convention": "annualized = mean/std(ddof=1)*sqrt(252), rf=0",
            "scaling": "each replication's pooled matrix scaled to exactly 10% annualized vol",
            "cell_order": [
                {"cell_index": idx, "t_observations": t, "n_trials": n} for idx, (t, n) in enumerate(CELL_ORDER)
            ],
            "primary_e1_indices": sorted(PRIMARY_E1_INDICES),
            "cross_check_with_V66": "cells 0-3 E1 reproduce V66 E1 cells at T=500, N=5/20/100/1000",
        },
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
        "subset": not full_run,
        "overall": _overall(cells) if full_run else None,
        "cells": cells,
        "limitations": [
            "Synthetic null data only; no strategy, asset class, capacity, or cost realism.",
            "Only the i.i.d. normal null and the E1/E2 estimator variants; no serial/cross-correlation.",
            "N=1000 E1 cells use M=500 and have wider intervals; they are exploratory.",
            "E2 is exploratory and never classified pass/fail.",
            "Supports conservatism calibration only; it does not validate any backtest or make any verdict positive.",
        ],
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")

    print(f"wrote {out}")
    for cell in cells:
        e1 = cell["e1"]
        e2 = cell["e2"]
        print(
            f"idx={cell['cell_index']:>2} T={cell['t_observations']:<5} N={cell['n_trials']:<5} "
            f"M={cell['m_replications']:<5} "
            f"E1 rej={e1['rejections']:<5} size={e1['empirical_size']:.4f} "
            f"Wilson=[{e1['wilson95_low']:.4f},{e1['wilson95_high']:.4f}] {e1['classification']:<26} "
            f"E2 size={e2['empirical_size']:.4f} Wilson=[{e2['wilson95_low']:.4f},{e2['wilson95_high']:.4f}]"
        )
    if full_run:
        print(f"overall: {payload['overall']['claim']}")
    else:
        print(f"subset run: {len(cells)} cells (overall not computed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())