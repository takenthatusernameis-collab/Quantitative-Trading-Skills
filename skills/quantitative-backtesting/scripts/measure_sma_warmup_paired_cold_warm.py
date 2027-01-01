#!/usr/bin/env python3
"""Pre-registered paired block-bootstrap CI for the warm-minus-cold full-sample Sharpe difference.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each protocol it rebuilds the cold and warm full-sample return series from
the committed walk-forward cells and computes a two-level within-period circular
moving-block bootstrap for the difference

    D = Sharpe(warm full) - Sharpe(cold full)

using the same block indices for both series in every draw, so the pairing is
preserved. The pre-registered method, decision rule, and limitations are
documented in ``PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md``; this script
only measures.

Periods keep their original order and are not resampled; blocks never cross
period boundaries. The annualization factor is fixed from the original warm
pooled index so both sides of the paired difference use the same denominator.
Output is written to ``WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`` next to
this script's parent skill directory.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
BASE_SCRIPT = Path(__file__).resolve().parent / "measure_sma_crossover_warmup_periods.py"
BASE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md"

N_BOOTSTRAP = 10_000
SEED = 20270101
CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
BLOCK_LENGTHS = (1, 6, 12, 24)
RISK_FREE = 0.02
WINDOW = "full"


def _load_base():
    spec = importlib.util.spec_from_file_location("measure_sma_warmup_base", BASE_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BASE = _load_base()


def _nonempty_periods(result):
    return [
        period
        for period in result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]


def _period_pairs(cold_result, warm_result):
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")
    pairs = []
    for index, (cold_period, warm_period) in enumerate(zip(cold_periods, warm_periods)):
        cold_returns = cold_period["test_returns"]
        warm_returns = warm_period["test_returns"]
        if len(cold_returns) != len(warm_returns):
            raise ValueError(f"Period {index}: cold/warm test windows differ in length")
        if not cold_returns.index.equals(warm_returns.index):
            raise ValueError(f"Period {index}: cold/warm test dates differ")
        pairs.append((cold_returns, warm_returns))
    return pairs


def _pooled(pairs, mode: str) -> pd.Series:
    column = 0 if mode == "cold" else 1
    return pd.concat([pair[column] for pair in pairs]).sort_index()


def _sharpe(values, ann_factor: float):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return None
    excess = values - RISK_FREE / ann_factor
    std = excess.std(ddof=1)
    if std == 0 or not np.isfinite(std):
        return 0.0
    return float(excess.mean() / std * math.sqrt(ann_factor))


def _classify_difference(lower, upper) -> str:
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_ZERO"
    return "INCONCLUSIVE"


def _mbb_indices(n_obs: int, block: int, n_boot: int, rng) -> np.ndarray:
    """Circular block indices for one period, shape (n_boot, n_obs)."""
    block = min(block, n_obs)
    n_blocks = int(math.ceil(n_obs / block))
    starts = rng.integers(0, n_obs, size=(n_boot, n_blocks), dtype=np.int64)
    offsets = np.arange(block, dtype=np.int64)
    idx = (starts[:, :, None] + offsets[None, None, :]) % n_obs
    return idx.reshape(n_boot, n_blocks * block)[:, :n_obs]


def _paired_bootstrap(pairs, block: int, ann_factor: float, point_difference: float):
    """Return per-draw warm/cold Sharpes and their paired difference."""
    rng = np.random.default_rng(SEED)
    warm_parts = []
    cold_parts = []
    for cold_values, warm_values in pairs:
        cold_array = cold_values.to_numpy(dtype=float)
        warm_array = warm_values.to_numpy(dtype=float)
        indices = _mbb_indices(len(cold_array), block, N_BOOTSTRAP, rng)
        warm_parts.append(warm_array[indices])
        cold_parts.append(cold_array[indices])
    warm_pooled = np.concatenate(warm_parts, axis=1)
    cold_pooled = np.concatenate(cold_parts, axis=1)

    excess_warm = warm_pooled - RISK_FREE / ann_factor
    excess_cold = cold_pooled - RISK_FREE / ann_factor
    std_warm = excess_warm.std(axis=1, ddof=1)
    std_cold = excess_cold.std(axis=1, ddof=1)
    valid = np.isfinite(std_warm) & (std_warm > 0) & np.isfinite(std_cold) & (std_cold > 0)
    n_valid = int(valid.sum())
    if n_valid < N_BOOTSTRAP / 2:
        return {
            "lower": None,
            "upper": None,
            "classification": "INSUFFICIENT_DATA",
            "n_valid": n_valid,
            "n_bootstrap": N_BOOTSTRAP,
            "bootstrap_mean_difference": None,
            "standard_error": None,
            "bias": None,
            "marginal_sharpes": {
                "warm": {"lower": None, "upper": None, "classification": "INSUFFICIENT_DATA"},
                "cold": {"lower": None, "upper": None, "classification": "INSUFFICIENT_DATA"},
            },
        }

    warm_sharpes = np.full(N_BOOTSTRAP, np.nan)
    cold_sharpes = np.full(N_BOOTSTRAP, np.nan)
    warm_sharpes[valid] = (
        excess_warm.mean(axis=1)[valid] / std_warm[valid] * math.sqrt(ann_factor)
    )
    cold_sharpes[valid] = (
        excess_cold.mean(axis=1)[valid] / std_cold[valid] * math.sqrt(ann_factor)
    )
    differences = warm_sharpes[valid] - cold_sharpes[valid]
    lower, upper = np.percentile(
        differences, [(1 - CONFIDENCE) / 2 * 100, (1 + CONFIDENCE) / 2 * 100]
    )
    return {
        "lower": float(lower),
        "upper": float(upper),
        "classification": _classify_difference(lower, upper),
        "n_valid": n_valid,
        "n_bootstrap": N_BOOTSTRAP,
        "bootstrap_mean_difference": float(differences.mean()),
        "standard_error": float(differences.std(ddof=1)),
        "bias": float(differences.mean() - point_difference),
        "marginal_sharpes": {
            "warm": {
                "lower": float(np.percentile(warm_sharpes[valid], 2.5)),
                "upper": float(np.percentile(warm_sharpes[valid], 97.5)),
                "classification": _classify_difference(
                    float(np.percentile(warm_sharpes[valid], 2.5)),
                    float(np.percentile(warm_sharpes[valid], 97.5)),
                ),
            },
            "cold": {
                "lower": float(np.percentile(cold_sharpes[valid], 2.5)),
                "upper": float(np.percentile(cold_sharpes[valid], 97.5)),
                "classification": _classify_difference(
                    float(np.percentile(cold_sharpes[valid], 2.5)),
                    float(np.percentile(cold_sharpes[valid], 97.5)),
                ),
            },
        },
    }


_POINT_DIFFERENCE = [0.0]


def _window_entry(pairs, warm_values: pd.Series, cold_values: pd.Series, ann_factor: float) -> dict:
    point_warm = _sharpe(warm_values.to_numpy(dtype=float), ann_factor)
    point_cold = _sharpe(cold_values.to_numpy(dtype=float), ann_factor)
    point_difference = point_warm - point_cold
    _POINT_DIFFERENCE[0] = point_difference

    periods = []
    for index, (cold_period, warm_period) in enumerate(pairs):
        cold_sharpe = _sharpe(cold_period.to_numpy(dtype=float), ann_factor)
        warm_sharpe = _sharpe(warm_period.to_numpy(dtype=float), ann_factor)
        periods.append(
            {
                "period_index": index,
                "test_start": str(warm_period.index[0].date()),
                "test_end": str(warm_period.index[-1].date()),
                "n_bars": int(len(warm_period)),
                "point_sharpe_warm": warm_sharpe,
                "point_sharpe_cold": cold_sharpe,
                "point_difference": warm_sharpe - cold_sharpe,
            }
        )

    block_results = {}
    for block in BLOCK_LENGTHS:
        block_results[str(block)] = _paired_bootstrap(
            pairs, block, ann_factor, point_difference
        )
    primary = block_results[str(PRIMARY_BLOCK)]
    return {
        "window": WINDOW,
        "n_bars": int(len(warm_values)),
        "n_periods": len(pairs),
        "ann_factor": float(ann_factor),
        "point_sharpe_warm": point_warm,
        "point_sharpe_cold": point_cold,
        "point_difference": point_difference,
        "periods": periods,
        "block_lengths": block_results,
        "primary": {
            "block_length": PRIMARY_BLOCK,
            "lower": primary["lower"],
            "upper": primary["upper"],
            "classification": primary["classification"],
        },
    }


def _protocol_entry(panel, name, train_months, test_months, step_months) -> dict:
    _, cold_result = BASE._cell(panel, train_months, test_months, step_months, False)
    _, warm_result = BASE._cell(panel, train_months, test_months, step_months, True)
    decomposition = BASE._decomposition(cold_result, warm_result, include_series=True)
    pairs = _period_pairs(cold_result, warm_result)
    warm_pooled = pd.concat([pair[1] for pair in pairs]).sort_index()
    try:
        pd.testing.assert_series_equal(
            warm_pooled.sort_index(),
            decomposition["full_returns"].sort_index(),
            check_names=False,
            check_exact=True,
        )
    except AssertionError as exc:
        raise ValueError(
            f"{name}: rebuilt warm full series differs from decomposition: {exc}"
        )
    ann_factor = BASE._annualization_factor(warm_pooled.index)
    cold_pooled = pd.concat([pair[0] for pair in pairs]).sort_index()
    entry = {
        "train_months": train_months,
        "test_months": test_months,
        "step_months": step_months,
        "window": WINDOW,
        "warm_full_sha256": hashlib.sha256(
            warm_pooled.to_numpy(dtype=float).tobytes()
            + np.asarray(warm_pooled.index.asi8, dtype="int64").tobytes()
        ).hexdigest(),
        "cold_full_sha256": hashlib.sha256(
            cold_pooled.to_numpy(dtype=float).tobytes()
            + np.asarray(cold_pooled.index.asi8, dtype="int64").tobytes()
        ).hexdigest(),
        "full": _window_entry(pairs, warm_pooled, cold_pooled, ann_factor),
    }
    return entry


def build_output() -> dict:
    panel = BASE._build_panel()
    protocols = {}
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        protocols[name] = _protocol_entry(
            panel, name, train_months, test_months, step_months
        )

    source_bytes = BASE_JSON.read_bytes()
    return {
        "metadata": {
            "description": (
                "Pre-registered paired two-level within-period circular moving-block "
                "bootstrap confidence interval for the warm-minus-cold full-sample "
                "Sharpe difference across the six SMA-crossover protocols."
            ),
            "measurement_only": True,
            "preregistration": PREREGISTRATION,
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "source_measurement_sha256": hashlib.sha256(source_bytes).hexdigest(),
            "source_measurement_bytes": len(source_bytes),
            "companion_measurement": "WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json",
            "statistic": (
                "Full-sample warm Sharpe minus full-sample cold Sharpe, both "
                "annualized with a 2% annual cash rate and the same fixed ann "
                "taken from the original warm pooled full-sample DatetimeIndex."
            ),
            "pairing": (
                "The same within-period circular block indices are applied to the "
                "cold and warm returns in every draw; periods keep their order "
                "and are not resampled; blocks never cross period boundaries. "
                "The full samples include leading exact-zero bars."
            ),
            "bootstrap": {
                "scheme": (
                    "two_level_within_period_paired_circular_moving_block; "
                    "periods are not resampled and blocks never cross period boundaries"
                ),
                "n_bootstrap": N_BOOTSTRAP,
                "seed": SEED,
                "confidence": CONFIDENCE,
                "percentile": [
                    (1 - CONFIDENCE) / 2 * 100,
                    (1 + CONFIDENCE) / 2 * 100,
                ],
                "primary_block_length": PRIMARY_BLOCK,
                "block_lengths": list(BLOCK_LENGTHS),
                "bias_correction": False,
                "studentization": False,
                "rng": "numpy.random.default_rng(seed), PCG64",
            },
            "decision_rule": {
                "primary_block_length": PRIMARY_BLOCK,
                "exclude_zero": "lower > 0 or upper < 0",
                "classifications": {
                    "DISTINGUISHABLE_FROM_ZERO": "primary interval excludes 0",
                    "INCONCLUSIVE": "primary interval includes 0",
                    "INSUFFICIENT_DATA": "degenerate sample or fewer than half finite bootstrap differences",
                },
                "sensitivity_rule": (
                    "1/6/24-bar intervals are sensitivity only and cannot "
                    "override the primary 12-bar decision"
                ),
                "multiplicity": (
                    "No adjustment; the six protocols share data/parameters and "
                    "overlap, so these are descriptive per-protocol intervals, "
                    "not a family-wise test"
                ),
            },
            "non_goals": [
                "does not flip panel_warmup or change any default, threshold, pin, fixture, grid, or verdict",
                "does not test the early-window difference or either Sharpe alone",
                "does not attribute the difference to warmup versus the cold-start artifact, exposure differences, or the walk-forward-selected parameter path",
                "does not redo parameter/model selection or represent selection uncertainty",
                "does not establish profitability, robustness, family-wise significance, or production readiness",
            ],
        },
        "protocols": protocols,
    }


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(
        f"{'protocol':28s} {'n':>5s} {'warm':>9s} {'cold':>9s} {'diff':>9s} "
        f"{'95% CI diff (L=12)':>26s} {'classification':>30s}"
    )
    for name, protocol in out["protocols"].items():
        full = protocol["full"]
        primary = full["primary"]
        ci = (
            f"[{primary['lower']:.4f}, {primary['upper']:.4f}]"
            if primary["lower"] is not None
            else "None"
        )
        print(
            f"{name:28s} {full['n_bars']:5d} {full['point_sharpe_warm']:9.4f} "
            f"{full['point_sharpe_cold']:9.4f} {full['point_difference']:9.4f} "
            f"{ci:>26s} {primary['classification']:>30s}"
        )
    print(f"\nWrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()