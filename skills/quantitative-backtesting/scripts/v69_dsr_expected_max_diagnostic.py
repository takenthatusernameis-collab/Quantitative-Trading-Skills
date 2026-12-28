#!/usr/bin/env python3
"""V69: corrected expected-max estimator diagnostic for the Deflated Sharpe Ratio.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_V69.md (authored before any
measurement). Simulates i.i.d. normal null return series, selects the best of N
trials, and evaluates three expected-max variants against the repository DSR:

  C1: exact E[M_N]/sqrt(T) in place of sqrt(2 ln N / T), repo z formula kept.
  C2: exact E[M_N]/sqrt(T), standardized by sd[M_N] / sqrt(T).
  C3: exact max-of-N p-value, 1 - Phi(SR_annualized)^N.

This is a methodology diagnostic. It produces no strategy and no profitability
verdict. See the pre-registration section 6 for limitations.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from scipy.integrate import quad
from scipy.stats import norm

MASTER_SEED = 20261228
ALPHA = 0.10
ANNUAL_VOL = 0.10
ANN_FACTOR = 252.0
PERIOD_SD = ANNUAL_VOL / math.sqrt(ANN_FACTOR)
WILSON_Z = 1.959963984540054
INTEGRATION_WINDOW = 20.0

# Fixed cell order: T outer (ascending), N inner (ascending).
# (t_observations, n_trials, m_replications)
CELLS: List[Tuple[int, int, int]] = [
    (250, 5, 2000),
    (250, 20, 2000),
    (250, 100, 2000),
    (250, 1000, 500),
    (500, 5, 2000),
    (500, 20, 2000),
    (500, 100, 2000),
    (500, 1000, 500),
    (1000, 5, 2000),
    (1000, 20, 2000),
    (1000, 100, 2000),
    (1000, 1000, 500),
    (2500, 5, 2000),
    (2500, 20, 2000),
    (2500, 100, 2000),
    (2500, 1000, 500),
]

VARIANTS = ("C1", "C2", "C3")
EXPLORATORY_N = {1000}
T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}


def wilson_interval(k: int, n: int, z: float = WILSON_Z) -> Tuple[float, float]:
    """Wilson score interval for a binomial proportion (no continuity correction)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def expected_max_normal_moments(n: int) -> Tuple[float, float]:
    """Exact E[M_N] and sd[M_N] for the max of N i.i.d. standard normals.

    Density of M_N: f(x) = N * Phi(x)^(N-1) * phi(x). Integrated deterministically
    over a fixed window that contains the mass for all locked N.
    """

    def pdf(x: float) -> float:
        return n * float(norm.cdf(x) ** (n - 1)) * float(norm.pdf(x))

    mean, _ = quad(
        lambda x: x * pdf(x),
        -INTEGRATION_WINDOW,
        INTEGRATION_WINDOW,
        epsabs=1e-13,
        epsrel=1e-12,
        limit=200,
    )
    second_moment, _ = quad(
        lambda x: x * x * pdf(x),
        -INTEGRATION_WINDOW,
        INTEGRATION_WINDOW,
        epsabs=1e-13,
        epsrel=1e-12,
        limit=200,
    )
    variance = second_moment - mean * mean
    sd = math.sqrt(variance) if variance > 0.0 else 0.0
    return (mean, sd)


def make_index(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2000-01-03", periods=n)


def simulate_best_trial(
    rng: np.random.Generator, n_trials: int, t_obs: int
) -> Tuple[float, pd.Series]:
    """Draw N null series, scale to 10% ann. vol, return best annualized Sharpe + series."""
    raw = rng.standard_normal((n_trials, t_obs))
    pooled_sd = float(raw.std(ddof=1))
    if pooled_sd <= 0.0 or not np.isfinite(pooled_sd):
        raise RuntimeError("degenerate simulated return matrix")
    scaled = raw * (PERIOD_SD / pooled_sd)
    means = scaled.mean(axis=1)
    stds = scaled.std(axis=1, ddof=1)
    sharpes = means / stds * math.sqrt(ANN_FACTOR)
    best = int(np.argmax(sharpes))
    index = make_index(t_obs)
    return float(sharpes[best]), pd.Series(scaled[best], index=index)


def moments_of(returns: pd.Series) -> Tuple[float, float]:
    skew = float(returns.skew())
    kurt = float(returns.kurtosis()) + 3.0
    if not np.isfinite(skew):
        skew = 0.0
    if not np.isfinite(kurt):
        kurt = 3.0
    return (skew, kurt)


def is_constant_returns(returns: pd.Series) -> bool:
    return bool(float(returns.std()) <= 0.0)


def normal_cdf(z: float) -> float:
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def dsr_with_sr_star(
    sr_annualized: float,
    returns: pd.Series,
    t_obs: int,
    sr_star_per_period: float,
    sd_max_per_period: Optional[float],
) -> float:
    """DSR probability for a given expected-max benchmark (per-period units).

    Mirrors the repository z formula. When sd_max_per_period is given (C2) the
    distance is standardized by the max's own sampling dispersion instead of the
    skew/kurtosis denominator.
    """
    if is_constant_returns(returns):
        return 0.0
    sr = sr_annualized / math.sqrt(ANN_FACTOR)
    skew, kurt = moments_of(returns)
    if sd_max_per_period is not None and sd_max_per_period > 0.0:
        denom = sd_max_per_period
        z = (sr - sr_star_per_period) / denom
    else:
        variance_term = 1.0 - skew * sr + ((kurt - 1.0) / 4.0) * sr * sr
        if not np.isfinite(variance_term) or variance_term <= 0.0:
            variance_term = np.finfo(float).tiny
        denom = math.sqrt(variance_term)
        z = (sr - sr_star_per_period) * math.sqrt(t_obs - 1) / denom
    return float(min(max(normal_cdf(z), 0.0), 1.0))


def dsr_exact_max_p_value(sr_annualized: float, n_trials: int) -> float:
    """Exact max-of-N p-value: 1 - Phi(SR_annualized)^N; DSR = Phi(SR_annualized)^N."""
    return float(min(max(normal_cdf(sr_annualized) ** n_trials, 0.0), 1.0))


def classification(wilson_low: float, wilson_high: float, nominal: float = ALPHA) -> str:
    if wilson_high < nominal:
        return "CONSERVATIVE"
    if wilson_low > nominal:
        return "INFLATED"
    return "CONSISTENT_WITH_NOMINAL"


def run_cell(
    t_obs: int,
    n_trials: int,
    m_reps: int,
    cell_index: int,
    e_max: float,
    sd_max: float,
) -> Dict[str, Any]:
    index = make_index(t_obs)
    sr_star_per = e_max / math.sqrt(t_obs)
    sd_max_per = sd_max / math.sqrt(t_obs)

    counts: Dict[str, int] = {"C1": 0, "C2": 0, "C3": 0}
    p_min: Dict[str, float] = {"C1": 1.0, "C2": 1.0, "C3": 1.0}
    p_med_accum: Dict[str, List[float]] = {"C1": [], "C2": [], "C3": []}

    for rep in range(m_reps):
        seed_seq = np.random.SeedSequence([MASTER_SEED, cell_index, rep])
        rng = np.random.default_rng(seed_seq)
        sr_ann, best_returns = simulate_best_trial(rng, n_trials, t_obs)

        c1 = dsr_with_sr_star(sr_ann, best_returns, t_obs, sr_star_per, None)
        c2 = dsr_with_sr_star(sr_ann, best_returns, t_obs, sr_star_per, sd_max_per)
        c3 = dsr_exact_max_p_value(sr_ann, n_trials)

        for variant, dsr in (("C1", c1), ("C2", c2), ("C3", c3)):
            p_value = 1.0 - dsr
            p_min[variant] = min(p_min[variant], p_value)
            p_med_accum[variant].append(p_value)
            if p_value < ALPHA:
                counts[variant] += 1

    blocks: Dict[str, Dict[str, Any]] = {}
    for variant in VARIANTS:
        k = counts[variant]
        rate = k / m_reps
        low, high = wilson_interval(k, m_reps)
        blocks[variant] = {
            "variant": variant,
            "rejections": int(k),
            "empirical_size": float(rate),
            "wilson95_low": float(low),
            "wilson95_high": float(high),
            "median_p_value": float(np.median(p_med_accum[variant])),
            "min_p_value": float(p_min[variant]),
            "classification": classification(low, high),
        }
        if variant == "C1":
            blocks[variant]["expected_max_sharpe_annualized"] = float(e_max)
        elif variant == "C2":
            blocks[variant]["expected_max_sharpe_annualized"] = float(e_max)
            blocks[variant]["sd_max_sharpe_annualized"] = float(sd_max)
        else:
            blocks[variant]["formula"] = "1 - Phi(SR_annualized)^N"

    return {
        "cell_index": int(cell_index),
        "t_observations": int(t_obs),
        "n_trials": int(n_trials),
        "m_replications": int(m_reps),
        "is_primary": n_trials not in EXPLORATORY_N,
        "expected_max_sharpe": float(e_max),
        "sd_max_sharpe": float(sd_max),
        "blocks": blocks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=str,
        default=str(
            Path(__file__).resolve().parent.parent
            / "results"
            / "v69_dsr_expected_max_diagnostic.json"
        ),
    )
    parser.add_argument(
        "--indices",
        type=str,
        default=None,
        help="Comma-separated cell indices to run (dev subset; sets subset:true).",
    )
    parser.add_argument(
        "--max-replications",
        type=int,
        default=None,
        help="Cap replications per cell (dev only; not for the locked run).",
    )
    args = parser.parse_args()

    selected = list(range(len(CELLS)))
    if args.indices:
        selected = [int(x) for x in args.indices.split(",") if x.strip()]

    e_max_cache: Dict[int, Tuple[float, float]] = {}
    results = []
    for idx in selected:
        t_obs, n_trials, m_reps = CELLS[idx]
        if args.max_replications is not None:
            m_reps = args.max_replications
        if idx not in e_max_cache:
            e_max_cache[idx] = expected_max_normal_moments(n_trials)
        e_max, sd_max = e_max_cache[idx]
        results.append(run_cell(t_obs, n_trials, m_reps, idx, e_max, sd_max))

    def variant_summary(variant: str) -> Dict[str, Any]:
        sizes = [c["blocks"][variant]["empirical_size"] for c in results]
        highs = [c["blocks"][variant]["wilson95_high"] for c in results]
        lows = [c["blocks"][variant]["wilson95_low"] for c in results]
        classes = [c["blocks"][variant]["classification"] for c in results]
        return {
            "variant": variant,
            "n_cells": len(results),
            "n_conservative": sum(c == "CONSERVATIVE" for c in classes),
            "n_inflated": sum(c == "INFLATED" for c in classes),
            "n_consistent_with_nominal": sum(c == "CONSISTENT_WITH_NOMINAL" for c in classes),
            "max_empirical_size": float(max(sizes)),
            "max_wilson95_high": float(max(highs)),
            "min_wilson95_low": float(min(lows)),
            "any_inflated": any(c == "INFLATED" for c in classes),
            "classification_counts": {
                "CONSERVATIVE": sum(c == "CONSERVATIVE" for c in classes),
                "INFLATED": sum(c == "INFLATED" for c in classes),
                "CONSISTENT_WITH_NOMINAL": sum(c == "CONSISTENT_WITH_NOMINAL" for c in classes),
            },
        }

    payload = {
        "line": "V69",
        "title": "Corrected expected-max estimator diagnostic for the Deflated Sharpe Ratio",
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_V69.md",
        "design": {
            "t_observations": T_VALUES,
            "n_trials": N_VALUES,
            "m_replications_by_n_trials": {str(k): v for k, v in M_BY_N.items()},
            "alpha": ALPHA,
            "master_seed": MASTER_SEED,
            "annualized_vol": ANNUAL_VOL,
            "risk_free_rate": 0.0,
            "annualization_factor": ANN_FACTOR,
            "variants": list(VARIANTS),
            "exploratory_n_trials": sorted(EXPLORATORY_N),
            "expected_max_moments": "exact via numerical integration of N * Phi(x)^(N-1) * phi(x)",
            "c1": "exact E[M_N]/sqrt(T) with repo z formula",
            "c2": "exact E[M_N]/sqrt(T) standardized by sd[M_N]/sqrt(T)",
            "c3": "exact max-of-N p-value 1 - Phi(SR_annualized)^N",
            "cell_order": "T outer ascending (250, 500, 1000, 2500), N inner ascending (5, 20, 100, 1000)",
        },
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": __import__("scipy").__version__,
        },
        "subset": bool(args.indices),
        "overall": None,
        "cells": results,
        "summary": {variant: variant_summary(variant) for variant in VARIANTS},
        "limitations": [
            "Synthetic i.i.d. normal null data only; no strategy, asset class, capacity, or cost realism.",
            "Only the normal null and the three expected-max variants; serial correlation, cross-correlation, fat tails, and E2 are out of scope.",
            "N=1000 uses M=500 and has a wider interval; reported descriptively.",
            "Validates null behavior under these conditions only; does not validate any backtest or make any V1-V68 verdict positive.",
            "No estimator or documentation change follows from this line without a separate methodology review and explicit authorization.",
        ],
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")

    print(f"wrote {out}")
    for c in results:
        row = " | ".join(
            f"{c['blocks'][v]['variant']}: size={c['blocks'][v]['empirical_size']:.4f} "
            f"Wilson=[{c['blocks'][v]['wilson95_low']:.4f},{c['blocks'][v]['wilson95_high']:.4f}] "
            f"{c['blocks'][v]['classification']}"
            for v in VARIANTS
        )
        print(
            f"T={c['t_observations']:<5} N={c['n_trials']:<5} M={c['m_replications']:<5} "
            f"E[M_N]={c['expected_max_sharpe']:.6f}  {row}"
        )
    for variant in VARIANTS:
        s = payload["summary"][variant]
        print(
            f"summary {variant}: conservative={s['n_conservative']} "
            f"inflated={s['n_inflated']} consistent={s['n_consistent_with_nominal']} "
            f"max_size={s['max_empirical_size']:.4f} max_wilson_high={s['max_wilson95_high']:.4f} "
            f"any_inflated={s['any_inflated']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
