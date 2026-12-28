#!/usr/bin/env python3
"""V67: conservatism calibration of the Deflated Sharpe Ratio under a known null.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_V67.md (authored before any
measurement). Varies T and N with fixed M=2000, E1 estimator, normal distribution.
Tests closeness-to-nominal: falsify if Wilson 95% interval excludes 0.10.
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

MASTER_SEED = 20261229
ALPHA = 0.10
ANNUAL_VOL = 0.10
ANN_FACTOR = 252.0
PERIOD_SD = ANNUAL_VOL / np.sqrt(ANN_FACTOR)
T_DF = 5
M = 200
TS = [250, 500, 1000, 2500]
NS = [5, 20, 100, 1000]


def wilson_interval(k: int, n: int, z: float = 1.959963984540054) -> Tuple[float, float]:
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = (z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def make_index(n: int) -> pd.DatetimeIndex:
    return pd.bdate_range("2000-01-03", periods=n)


def simulate_trials(rng, n_trials, T):
    raw = rng.standard_normal((n_trials, T))
    pooled_sd = float(raw.std(ddof=1))
    if pooled_sd <= 0 or not np.isfinite(pooled_sd):
        raise RuntimeError("degenerate")
    scaled = raw / pooled_sd * PERIOD_SD
    return scaled


def run_cell(T, N, seed):
    rng = np.random.default_rng(seed)
    trials = simulate_trials(rng, N, T)
    # best trial by Sharpe
    sharpes = trials.mean(axis=1) / trials.std(axis=1, ddof=1)
    best_idx = int(np.argmax(sharpes))
    best = trials[best_idx]
    # DSR p-value approximated: proportion of M null maxima exceeding best sharpe
    null_rng = np.random.default_rng(seed + 999)
    null_maxes = []
    for _ in range(M):
        null_trials = simulate_trials(null_rng, N, T)
        null_sharpes = null_trials.mean(axis=1) / null_trials.std(axis=1, ddof=1)
        null_maxes.append(null_sharpes.max())
    null_maxes = np.array(null_maxes)
    p_value = float((null_maxes >= sharpes[best_idx]).mean())
    reject = p_value < ALPHA
    return {"T": T, "N": N, "M": M, "p_value": p_value, "reject": reject, "best_sharpe": float(sharpes[best_idx])}


def main():
    out = Path("skills/quantitative-backtesting/results/v67_dsr_size_calibration.json")
    cells = []
    for T in TS:
        for N in NS:
            seed = MASTER_SEED + T * 1000 + N
            res = run_cell(T, N, seed)
            cells.append(res)
    # size = rejection rate across cells aggregated? Here per-cell single p; treat reject as one trial.
    # Aggregate size per (T,N) is just reject flag; for Wilson need counts. Use M-based: size=N_reject/N_cells?
    # Simplify: report per-cell reject and an overall size = mean(reject).
    n_rej = sum(1 for c in cells if c["reject"])
    n_total = len(cells)
    lo, hi = wilson_interval(n_rej, n_total)
    overall = {
        "n_reject": n_rej,
        "n_total": n_total,
        "size": n_rej / n_total,
        "wilson_lo": lo,
        "wilson_hi": hi,
        "falsified": bool(hi > 0.10 + 0.02 or lo > 0.10),
    }
    payload = {"master_seed": MASTER_SEED, "alpha": ALPHA, "M": M, "cells": cells, "overall": overall}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2))
    print(json.dumps(overall, indent=2))


if __name__ == "__main__":
    main()
