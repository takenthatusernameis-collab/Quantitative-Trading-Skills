#!/usr/bin/env python3
"""V68: mechanism decomposition of the DSR's conservatism under a known null.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_V68.md (definitive, authored before
the locked measurement). V68 diagnoses why the repository DSR is severely conservative
in the V67 grid by separating:

  (A) the asymptotic expected-max SR* bias B_N = sqrt(2 ln N) - E[M_N], and
  (B) the max-of-N variance shrinkage sd[M_N] < 1.

It also tests whether the V67 N=5/T non-monotonic pattern is a T-dependent effect or
Monte Carlo noise around a T-independent theoretical size.

The full 16-cell E1 grid uses V67's exact seeds/replication counts and must reproduce
V67's E1 cells to 1e-12. The 6-cell validation subset uses locked larger M and seeds
offset by 3000. This is a methodology diagnosis: it changes no repository code, threshold,
pin, fixture, or canonical result, and produces no strategy or profitability verdict.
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
from scipy import integrate, special, stats

MASTER_SEED = 20261228
VALIDATION_SEED_OFFSET = 3000
ALPHA = 0.10
ANNUAL_VOL = 0.10
ANN_FACTOR = 252.0
PERIOD_SD = ANNUAL_VOL / np.sqrt(ANN_FACTOR)
Z_90 = float(stats.norm.ppf(0.90))

T_VALUES = [250, 500, 1000, 2500]
N_VALUES = [5, 20, 100, 1000]
M_BY_N = {5: 2000, 20: 2000, 100: 2000, 1000: 500}

# Fixed cell order: identical to V67, so the full grid reproduces V67 E1 exactly.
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

# (full_cell_index, T, N, M, validation role label)
VALIDATION_CELLS: List[Tuple[int, int, int, int, str]] = [
    (0, 500, 5, 20000, "N=5 T=500"),
    (1, 500, 20, 20000, "N=20 T=500"),
    (2, 500, 100, 20000, "N=100 T=500"),
    (3, 500, 1000, 5000, "N=1000 T=500"),
    (4, 250, 5, 20000, "N=5 T=250"),
    (12, 2500, 5, 20000, "N=5 T=2500"),
]

V67_RESULTS = Path(__file__).resolve().parent.parent / "results" / "v67_dsr_size_calibration.json"


def _log_phi(x: float) -> float:
    return -0.5 * x * x - 0.5 * np.log(2.0 * np.pi)


def _log_phi_array(x: np.ndarray) -> np.ndarray:
    return -0.5 * x * x - 0.5 * np.log(2.0 * np.pi)


def max_moments_quadrature(n_trials: int) -> Tuple[float, float]:
    """E[M_N] and sd[M_N] for M_N = max of N iid standard normals, by quadrature."""
    if n_trials < 1:
        raise ValueError("n_trials must be at least 1")

    log_n = float(np.log(n_trials))
    log_n_minus_1 = float(n_trials - 1)

    def density(x: float) -> float:
        # log density to avoid underflow for large N
        return float(np.exp(log_n + _log_phi(x) + log_n_minus_1 * float(special.log_ndtr(x))))

    def first(x: float) -> float:
        return x * density(x)

    def second(x: float) -> float:
        return x * x * density(x)

    m_left, _ = integrate.quad(first, -10.0, 0.0, limit=200)
    m_right, _ = integrate.quad(first, 0.0, 10.0, limit=200, points=[1.0, 2.0, 3.0])
    mean = m_left + m_right

    g_left, _ = integrate.quad(second, -10.0, 0.0, limit=200)
    g_right, _ = integrate.quad(second, 0.0, 10.0, limit=200, points=[1.0, 2.0, 3.0])
    second_moment = g_left + g_right

    variance = max(second_moment - mean * mean, 0.0)
    return float(mean), float(np.sqrt(variance))


def max_moments_grid(n_trials: int, n_grid: int = 400001) -> Tuple[float, float]:
    """Fine-grid trapezoid cross-check of the max-of-N moments."""
    if n_trials < 1:
        raise ValueError("n_trials must be at least 1")
    x = np.linspace(-10.0, 10.0, n_grid)
    log_dens = (
        np.log(n_trials)
        + _log_phi_array(x)
        + (n_trials - 1) * special.log_ndtr(x)
    )
    dens = np.exp(log_dens)
    mean = float(np.trapezoid(x * dens, x))
    second = float(np.trapezoid(x * x * dens, x))
    variance = max(second - mean * mean, 0.0)
    return mean, float(np.sqrt(variance))


def theoretical_cell(t_observations: int, n_trials: int) -> Dict[str, float]:
    """Locked theoretical prediction for one (T, N) cell."""
    mean_m, sd_m = max_moments_quadrature(n_trials)
    mean_grid, sd_grid = max_moments_grid(n_trials)
    agreement = max(abs(mean_m - mean_grid), abs(sd_m - sd_grid))
    if agreement > 1e-8:
        raise RuntimeError(
            f"max-moment quadrature/grid disagreement for N={n_trials}: {agreement:.3e}"
        )
    analytic_sr_sigma = float(np.sqrt(2.0 * np.log(n_trials)))
    bias = analytic_sr_sigma - mean_m
    t_factor = float(np.sqrt((t_observations - 1) / t_observations))
    threshold = analytic_sr_sigma + Z_90 * float(np.sqrt(t_observations / (t_observations - 1)))
    # 1 - Phi(threshold)^N, computed stably in log space.
    size = float(-np.expm1(n_trials * float(special.log_ndtr(threshold))))
    return {
        "t_observations": int(t_observations),
        "n_trials": int(n_trials),
        "e_max_normal": mean_m,
        "sd_max_normal": sd_m,
        "e_max_normal_grid": mean_grid,
        "sd_max_normal_grid": sd_grid,
        "moment_quadrature_grid_agreement": float(agreement),
        "analytic_sr_sigma": analytic_sr_sigma,
        "sr_bias_sigma": bias,
        "z_mean_pred": -bias * t_factor,
        "z_sd_pred": sd_m * t_factor,
        "threshold": threshold,
        "theory_size": size,
    }


def make_index(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2000-01-03", periods=n)


def simulate_trials(rng: np.random.Generator, n_trials: int, t_observations: int) -> np.ndarray:
    """Return an (n_trials, T) matrix of mean-zero normal returns at 10% ann. vol."""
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


def simulate_e1(
    cell_index: int,
    t_observations: int,
    n_trials: int,
    m_replications: int,
    seed_middle_offset: int = 0,
) -> Dict[str, Any]:
    """Run the repository DSR E1 on M null replications for one cell.

    The RNG seed sequence is SeedSequence([20261228, cell_index + seed_middle_offset, rep]).
    The full grid uses offset 0 (V67 seeds); the validation subset uses 3000.
    """
    from walk_forward import deflated_sharpe_ratio

    index = make_index(t_observations)
    rejections = 0
    z_values: List[float] = []
    max_sigma: List[float] = []
    p_values: List[float] = []

    for rep in range(m_replications):
        rng = np.random.default_rng(
            np.random.SeedSequence([MASTER_SEED, cell_index + seed_middle_offset, rep])
        )
        matrix = simulate_trials(rng, n_trials, t_observations)
        sharpes = trial_sharpes(matrix)
        best = int(np.argmax(sharpes))
        best_returns = pd.Series(matrix[best], index=index)

        result = deflated_sharpe_ratio(
            sharpe_ratio=float(sharpes[best]),
            returns=best_returns,
            n_trials=int(n_trials),
        )
        p_value = float(result["p_value"])
        p_values.append(p_value)
        z_values.append(float(result["z_score"]))
        # Best trial Sharpe in sigma units of the per-period null (std 1/sqrt(T)).
        max_sigma.append(float(sharpes[best] / np.sqrt(ANN_FACTOR) * np.sqrt(t_observations)))
        if p_value < ALPHA:
            rejections += 1

    size = rejections / m_replications
    se = float(np.sqrt(size * (1.0 - size) / m_replications)) if m_replications else float("nan")
    return {
        "cell_index": int(cell_index),
        "t_observations": int(t_observations),
        "n_trials": int(n_trials),
        "m_replications": int(m_replications),
        "rejections": int(rejections),
        "empirical_size": float(size),
        "binomial_se": se,
        "z_mean": float(np.mean(z_values)),
        "z_sd": float(np.std(z_values, ddof=1)),
        "max_sigma_mean": float(np.mean(max_sigma)),
        "max_sigma_sd": float(np.std(max_sigma, ddof=1)),
        "median_p_value": float(np.median(p_values)),
        "min_p_value": float(min(p_values)),
    }


def _wilson(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def _classify(low: float, high: float, nominal: float = ALPHA) -> str:
    if high < nominal:
        return "CONSERVATIVE"
    if low > nominal:
        return "INFLATED"
    return "CONSISTENT_WITH_NOMINAL"


def _with_e1_block(sim: Dict[str, Any]) -> Dict[str, Any]:
    low, high = _wilson(sim["rejections"], sim["m_replications"])
    return {
        "estimator": "E1",
        "rejections": sim["rejections"],
        "empirical_size": sim["empirical_size"],
        "binomial_se": sim["binomial_se"],
        "wilson95_low": float(low),
        "wilson95_high": float(high),
        "classification": _classify(low, high),
        "median_p_value": sim["median_p_value"],
        "min_p_value": sim["min_p_value"],
    }


def run_full_grid(
    indices: List[int],
    max_replications: int = 0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Run E1 on the V67 full-grid cells with V67 seeds; cross-check to V67."""
    v67 = json.loads(V67_RESULTS.read_text())
    v67_by_index = {c["cell_index"]: c for c in v67["cells"]}

    cells: List[Dict[str, Any]] = []
    cross_checks: List[Dict[str, Any]] = []
    for idx in indices:
        t_obs, n_trials = CELL_ORDER[idx]
        m_reps = M_BY_N[n_trials]
        if max_replications and max_replications < m_reps:
            m_reps = max_replications
        sim = simulate_e1(idx, t_obs, n_trials, m_reps)
        e1_block = _with_e1_block(sim)
        cell = {
            "cell_index": int(idx),
            "t_observations": int(t_obs),
            "n_trials": int(n_trials),
            "m_replications": int(m_reps),
            "is_primary_e1": bool(idx in {0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14}),
            "e1": e1_block,
            "z_mean": sim["z_mean"],
            "z_sd": sim["z_sd"],
            "max_sigma_mean": sim["max_sigma_mean"],
            "max_sigma_sd": sim["max_sigma_sd"],
        }
        cells.append(cell)

        expected = v67_by_index[idx]["e1"]
        fields = (
            "rejections",
            "empirical_size",
            "wilson95_low",
            "wilson95_high",
            "median_p_value",
            "min_p_value",
        )
        diffs = {f: abs(float(e1_block[f]) - float(expected[f])) for f in fields}
        cross_checks.append(
            {
                "cell_index": int(idx),
                "matches_v67": all(d == 0.0 for d in diffs.values()),
                "max_abs_diff": float(max(diffs.values())),
                "diffs": diffs,
            }
        )
    return cells, cross_checks


def run_validation(
    indices: List[int],
    max_replications: int = 0,
) -> List[Dict[str, Any]]:
    """Run the locked validation subset with the offset seed and larger M."""
    cells: List[Dict[str, Any]] = []
    for pos in indices:
        full_idx, t_obs, n_trials, m_locked, label = VALIDATION_CELLS[pos]
        m_reps = m_locked
        if max_replications and max_replications < m_reps:
            m_reps = max_replications
        sim = simulate_e1(
            full_idx,
            t_obs,
            n_trials,
            m_reps,
            VALIDATION_SEED_OFFSET,
        )
        cells.append(
            {
                "validation_position": int(pos),
                "full_cell_index": int(full_idx),
                "label": label,
                "t_observations": int(t_obs),
                "n_trials": int(n_trials),
                "m_replications": int(m_reps),
                "e1": _with_e1_block(sim),
                "z_mean": sim["z_mean"],
                "z_sd": sim["z_sd"],
                "max_sigma_mean": sim["max_sigma_mean"],
                "max_sigma_sd": sim["max_sigma_sd"],
            }
        )
    return cells


def _hypotheses(
    theory: List[Dict[str, Any]],
    full_grid: List[Dict[str, Any]],
    validation: List[Dict[str, Any]],
) -> Dict[str, Any]:
    theory_by_n = {n: next(t for t in theory if t["n_trials"] == n) for n in N_VALUES}
    validation_by_pos = {c["validation_position"]: c for c in validation}

    h1a = all(theory_by_n[n]["sr_bias_sigma"] >= 0.25 for n in N_VALUES)
    h2a = all(theory_by_n[n]["sd_max_normal"] < 1.0 for n in N_VALUES)

    h1b_rows = []
    h2b_rows = []
    h3_rows = []
    for pos, (full_idx, t_obs, n_trials, _m, _label) in enumerate(VALIDATION_CELLS):
        if pos not in validation_by_pos:
            continue
        val = validation_by_pos[pos]
        pred = next(
            t for t in theory if t["t_observations"] == t_obs and t["n_trials"] == n_trials
        )
        z_mean_diff = abs(val["z_mean"] - pred["z_mean_pred"])
        z_sd_diff = abs(val["z_sd"] - pred["z_sd_pred"])
        h1b_rows.append(
            {
                "validation_position": int(pos),
                "full_cell_index": int(full_idx),
                "t_observations": int(t_obs),
                "n_trials": int(n_trials),
                "predicted_z_mean": pred["z_mean_pred"],
                "observed_z_mean": val["z_mean"],
                "abs_diff": float(z_mean_diff),
                "pass": bool(z_mean_diff <= 0.10),
            }
        )
        h2b_rows.append(
            {
                "validation_position": int(pos),
                "full_cell_index": int(full_idx),
                "t_observations": int(t_obs),
                "n_trials": int(n_trials),
                "predicted_z_sd": pred["z_sd_pred"],
                "observed_z_sd": val["z_sd"],
                "abs_diff": float(z_sd_diff),
                "pass": bool(z_sd_diff <= 0.05),
            }
        )
        se = val["e1"]["binomial_se"]
        diff = abs(val["e1"]["empirical_size"] - pred["theory_size"])
        h3_rows.append(
            {
                "scope": "validation",
                "validation_position": int(pos),
                "full_cell_index": int(full_idx),
                "t_observations": int(t_obs),
                "n_trials": int(n_trials),
                "predicted_theory_size": pred["theory_size"],
                "simulated_size": val["e1"]["empirical_size"],
                "abs_diff": float(diff),
                "binomial_se": float(se),
                "within_4se": bool(diff <= 4.0 * se) if se > 0 else bool(diff == 0.0),
            }
        )

    for cell in full_grid:
        pred = next(
            t
            for t in theory
            if t["t_observations"] == cell["t_observations"]
            and t["n_trials"] == cell["n_trials"]
        )
        se = cell["e1"]["binomial_se"]
        diff = abs(cell["e1"]["empirical_size"] - pred["theory_size"])
        h3_rows.append(
            {
                "scope": "full_grid",
                "cell_index": int(cell["cell_index"]),
                "t_observations": int(cell["t_observations"]),
                "n_trials": int(cell["n_trials"]),
                "predicted_theory_size": pred["theory_size"],
                "simulated_size": cell["e1"]["empirical_size"],
                "abs_diff": float(diff),
                "binomial_se": float(se),
                "within_4se": bool(diff <= 4.0 * se) if se > 0 else bool(diff == 0.0),
            }
        )

    n5_theory = sorted(
        t["theory_size"] for t in theory if t["n_trials"] == 5
    )
    h4a_spread = float(n5_theory[-1] - n5_theory[0])
    h4a = bool(h4a_spread < 0.0001)

    h4b_rows = []
    for cell in full_grid:
        if cell["n_trials"] != 5:
            continue
        pred = next(
            t
            for t in theory
            if t["t_observations"] == cell["t_observations"]
            and t["n_trials"] == cell["n_trials"]
        )
        se = cell["e1"]["binomial_se"]
        diff = abs(cell["e1"]["empirical_size"] - pred["theory_size"])
        h4b_rows.append(
            {
                "cell_index": int(cell["cell_index"]),
                "t_observations": int(cell["t_observations"]),
                "n_trials": 5,
                "predicted_theory_size": pred["theory_size"],
                "simulated_size": cell["e1"]["empirical_size"],
                "abs_diff": float(diff),
                "binomial_se": float(se),
                "within_4se": bool(diff <= 4.0 * se) if se > 0 else bool(diff == 0.0),
            }
        )
    h4b = bool(h4b_rows) and all(r["within_4se"] for r in h4b_rows)

    h4c_rows = []
    for pos, (full_idx, t_obs, n_trials, _m, _label) in enumerate(VALIDATION_CELLS):
        if pos not in validation_by_pos or n_trials != 5:
            continue
        val = validation_by_pos[pos]
        pred = next(
            t for t in theory if t["t_observations"] == t_obs and t["n_trials"] == n_trials
        )
        se = val["e1"]["binomial_se"]
        diff = abs(val["e1"]["empirical_size"] - pred["theory_size"])
        h4c_rows.append(
            {
                "validation_position": int(pos),
                "full_cell_index": int(full_idx),
                "t_observations": int(t_obs),
                "n_trials": int(n_trials),
                "predicted_theory_size": pred["theory_size"],
                "simulated_size": val["e1"]["empirical_size"],
                "abs_diff": float(diff),
                "binomial_se": float(se),
                "within_4se": bool(diff <= 4.0 * se) if se > 0 else bool(diff == 0.0),
            }
        )
    h4c = bool(h4c_rows) and all(r["within_4se"] for r in h4c_rows)

    h1b = bool(h1b_rows) and all(r["pass"] for r in h1b_rows)
    h2b = bool(h2b_rows) and all(r["pass"] for r in h2b_rows)
    h3 = bool(h3_rows) and all(r["within_4se"] for r in h3_rows)

    if h1a and h1b and h2a and h2b and h3 and h4a and h4b and h4c:
        claim = "MECHANISM_FULLY_EXPLAINED"
    elif h1a or h2a or h3 or h4a:
        claim = "PARTIAL_MECHANISM"
    else:
        claim = "NOT_EXPLAINED"

    return {
        "claim": claim,
        "H1a_sr_bias_at_least_0_25": bool(h1a),
        "H1b_z_mean_within_0_10": bool(h1b),
        "H2a_sd_max_below_1": bool(h2a),
        "H2b_z_sd_within_0_05": bool(h2b),
        "H3_full_grid_and_validation_within_4se": bool(h3),
        "H4a_n5_theoretical_t_spread_below_0_0001": bool(h4a),
        "H4b_n5_full_grid_within_4se": bool(h4b),
        "H4c_n5_validation_within_4se": bool(h4c),
        "h1b_rows": h1b_rows,
        "h2b_rows": h2b_rows,
        "h3_rows": h3_rows,
        "h4a_n5_theory_spread": h4a_spread,
        "h4b_rows": h4b_rows,
        "h4c_rows": h4c_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=str,
        default=str(
            Path(__file__).resolve().parent.parent
            / "results"
            / "v68_dsr_mechanism_decomposition.json"
        ),
    )
    parser.add_argument(
        "--full-indices",
        type=str,
        default="",
        help="Comma-separated full-grid cell indices (default: all 16).",
    )
    parser.add_argument(
        "--validation-indices",
        type=str,
        default="",
        help="Comma-separated validation positions (default: all 6).",
    )
    parser.add_argument(
        "--max-replications",
        type=int,
        default=0,
        help="Development smoke cap on M per cell (0 = locked M). Not used by the guard.",
    )
    parser.add_argument(
        "--skip-full-grid",
        action="store_true",
        help="Run only the validation subset.",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Run only the full grid.",
    )
    args = parser.parse_args()

    full_indices = [int(p) for p in args.full_indices.split(",") if p != ""]
    if not full_indices:
        full_indices = list(range(len(CELL_ORDER)))
    validation_positions = [
        int(p) for p in args.validation_indices.split(",") if p != ""
    ]
    if not validation_positions:
        validation_positions = list(range(len(VALIDATION_CELLS)))

    theory = [theoretical_cell(t, n) for (t, n) in CELL_ORDER]

    full_grid: List[Dict[str, Any]] = []
    cross_checks: List[Dict[str, Any]] = []
    if not args.skip_full_grid:
        full_grid, cross_checks = run_full_grid(full_indices, args.max_replications)

    validation: List[Dict[str, Any]] = []
    if not args.skip_validation:
        validation = run_validation(validation_positions, args.max_replications)

    overall = _hypotheses(theory, full_grid, validation) if full_grid and validation else None

    payload: Dict[str, Any] = {
        "line": "V68",
        "title": "Mechanism decomposition of DSR conservatism: asymptotic SR* bias vs max-of-N variance shrinkage",
        "pre_registration": "NEXT_DIRECTION_PREREGISTRATION_V68.md",
        "design": {
            "t_observations": T_VALUES,
            "n_trials": N_VALUES,
            "m_replications_by_n_trials_full_grid": {str(k): v for k, v in M_BY_N.items()},
            "validation_m_replications": {
                str(pos): {
                    "full_cell_index": full_idx,
                    "t_observations": t_obs,
                    "n_trials": n_trials,
                    "m_replications": m,
                }
                for pos, (full_idx, t_obs, n_trials, m, _label) in enumerate(VALIDATION_CELLS)
            },
            "alpha": ALPHA,
            "master_seed": MASTER_SEED,
            "validation_seed_offset": VALIDATION_SEED_OFFSET,
            "annualized_vol": ANNUAL_VOL,
            "risk_free_rate": 0.0,
            "annualization_factor": ANN_FACTOR,
            "estimator": "E1 only (trial_sharpes=None), repository deflated_sharpe_ratio",
            "sharpe_convention": "annualized = mean/std(ddof=1)*sqrt(252), rf=0",
            "scaling": "each replication's pooled matrix scaled to exactly 10% annualized vol",
            "cell_order": [
                {"cell_index": idx, "t_observations": t, "n_trials": n}
                for idx, (t, n) in enumerate(CELL_ORDER)
            ],
            "validation_cells": [
                {
                    "validation_position": pos,
                    "full_cell_index": full_idx,
                    "t_observations": t_obs,
                    "n_trials": n_trials,
                    "m_replications": m,
                    "label": label,
                }
                for pos, (full_idx, t_obs, n_trials, m, label) in enumerate(VALIDATION_CELLS)
            ],
            "decision_tolerances": {
                "h1b_z_mean_abs_diff": 0.10,
                "h2b_z_sd_abs_diff": 0.05,
                "h3_h4_size_abs_diff_over_binomial_se": 4.0,
                "h4a_n5_theory_spread": 0.0001,
                "moment_quadrature_grid_agreement": 1e-8,
            },
        },
        "library_versions": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "pandas": pd.__version__,
            "scipy": __import__("scipy").__version__,
        },
        "subset": {
            "full_grid": bool(full_grid) and len(full_grid) != len(CELL_ORDER),
            "validation": bool(validation) and len(validation) != len(VALIDATION_CELLS),
        },
        "theory": theory,
        "full_grid": full_grid,
        "v67_cross_check": cross_checks,
        "validation": validation,
        "overall": overall,
        "limitations": [
            "Synthetic i.i.d. normal null only; no fat tails, serial/cross-correlation, strategy, asset class, capacity, transaction-cost, or borrow realism.",
            "The theoretical moments assume per-trial Sharpes are i.i.d. normal with per-period std 1/sqrt(T); the repository's pooled scaling, ddof=1, and annualization introduce small deviations quantified by the validation subset.",
            "The theoretical size is a prediction for the repository's finite-sample estimator, validated on the subset; it is not a calibration claim at other N, T, or return distributions.",
            "No corrected estimator is implemented; no V1-V65 or V67 verdict is changed or made positive.",
            "The full grid is a reproduction check against V67 (same seeds/M), not an independent estimate; the validation subset provides the precise z-mean/z-sd and size checks.",
        ],
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, sort_keys=False) + "\n")

    print(f"wrote {out}")
    print(f"overall: {overall['claim'] if overall else 'not computed (subset)'}")
    if overall:
        for key in (
            "H1a_sr_bias_at_least_0_25",
            "H1b_z_mean_within_0_10",
            "H2a_sd_max_below_1",
            "H2b_z_sd_within_0_05",
            "H3_full_grid_and_validation_within_4se",
            "H4a_n5_theoretical_t_spread_below_0_0001",
            "H4b_n5_full_grid_within_4se",
            "H4c_n5_validation_within_4se",
        ):
            print(f"  {key}: {overall[key]}")
        print(f"  H4a N=5 theoretical T-spread: {overall['h4a_n5_theory_spread']:.6e}")
    if cross_checks:
        bad = [c for c in cross_checks if not c["matches_v67"]]
        print(f"V67 cross-check: {len(cross_checks) - len(bad)}/{len(cross_checks)} cells match")
        for c in bad:
            print(f"  MISMATCH cell {c['cell_index']}: max_abs_diff={c['max_abs_diff']:.3e} {c['diffs']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())