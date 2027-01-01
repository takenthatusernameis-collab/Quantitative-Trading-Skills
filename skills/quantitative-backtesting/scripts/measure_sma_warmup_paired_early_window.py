#!/usr/bin/env python3
"""Pre-registered early-window warm-minus-cold difference and its degeneracy.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each protocol it rebuilds the cold and warm early-window return slices from
the committed walk-forward cells, where the early window is the first ``W_i``
bars of each test period and ``W_i`` is the committed count of leading exact
zeros in that period's cold returns. It then computes

    D_early = Sharpe(warm early) - Sharpe(cold early)

with the full-sample warm annualization factor (252) and a 2% annual cash rate,
and runs a two-level within-period paired circular moving-block bootstrap for
that difference. The early cold slice is exactly zero by construction, so the
paired bootstrap is expected to be degenerate; the script reports that rather
than substituting a warm-only interval for the paired decision. A warm-only
companion bootstrap reports the uncertainty of the early warm Sharpe under the
deterministic cold leg, explicitly labeled descriptive and non-paired.

The pre-registered method, decision rule, and limitations are documented in
``PREREGISTRATION_SMA_WARMUP_PAIRED_EARLY_WINDOW.md``; this script only
measures. Periods keep their original order and are not resampled; blocks never
cross period boundaries.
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
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_EARLY_WINDOW_BOOTSTRAP.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_PAIRED_EARLY_WINDOW.md"
COMPANION_JSON = "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"

N_BOOTSTRAP = 10_000
SEED = 20270101
CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
BLOCK_LENGTHS = (1, 6, 12, 24)
RISK_FREE = 0.02
ANN_FACTOR = 252.0
WINDOW = "early"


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


def _early_slices(cold_result, warm_result, source_protocol):
    """Return (cold_early, warm_early, W_i) pairs in period order."""
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm early period counts differ")
    leading_zeros = source_protocol["decomposition"][
        "leading_zero_bars_per_period"
    ]
    if len(cold_periods) != len(leading_zeros):
        raise ValueError("Source leading-zero count length differs")
    pairs = []
    for index, (cold_period, warm_period, source_w) in enumerate(
        zip(cold_periods, warm_periods, leading_zeros)
    ):
        cold_returns = cold_period["test_returns"]
        warm_returns = warm_period["test_returns"]
        if len(cold_returns) != len(warm_returns):
            raise ValueError(f"Period {index}: cold/warm test windows differ in length")
        if not cold_returns.index.equals(warm_returns.index):
            raise ValueError(f"Period {index}: cold/warm test dates differ")
        w = BASE._leading_zeros(cold_returns)
        if w != int(source_w):
            raise ValueError(f"Period {index}: leading zeros {w} != source {source_w}")
        if w <= 0:
            raise ValueError(f"Period {index}: empty early window")
        pairs.append((cold_returns.iloc[:w], warm_returns.iloc[:w], w))
    return pairs


def _pooled_early(pairs, column: int) -> pd.Series:
    return pd.concat([pair[column] for pair in pairs]).sort_index()


def _sharpe(values, ann_factor: float):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return None
    excess = values - RISK_FREE / ann_factor
    # A constant excess series is degenerate. np.std of a constant array can be
    # a denormal nonzero value after mean subtraction, so test constancy
    # explicitly instead of relying on std == 0.
    if np.all(excess == excess[0]):
        return 0.0
    std = excess.std(ddof=1)
    if not np.isfinite(std) or std == 0.0:
        return 0.0
    return float(excess.mean() / std * math.sqrt(ann_factor))


def _constant_rows(excess_2d: np.ndarray) -> np.ndarray:
    first = excess_2d[:, :1]
    return np.all(excess_2d == first, axis=1)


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


def _block_indices(pairs, block: int):
    """Draw one shared index matrix per period for a block length."""
    rng = np.random.default_rng(SEED)
    return [_mbb_indices(len(pair[0]), block, N_BOOTSTRAP, rng) for pair in pairs]


def _paired_early(pairs, block: int, point_difference: float):
    """Paired bootstrap for D_early; degenerate cold leg yields INSUFFICIENT_DATA."""
    index_matrices = _block_indices(pairs, block)
    warm_parts = []
    cold_parts = []
    for (cold_early, warm_early, _), indices in zip(pairs, index_matrices):
        cold_array = cold_early.to_numpy(dtype=float)
        warm_array = warm_early.to_numpy(dtype=float)
        warm_parts.append(warm_array[indices])
        cold_parts.append(cold_array[indices])
    warm_pooled = np.concatenate(warm_parts, axis=1)
    cold_pooled = np.concatenate(cold_parts, axis=1)

    excess_warm = warm_pooled - RISK_FREE / ANN_FACTOR
    excess_cold = cold_pooled - RISK_FREE / ANN_FACTOR
    constant_warm = _constant_rows(excess_warm)
    constant_cold = _constant_rows(excess_cold)
    std_warm = excess_warm.std(axis=1, ddof=1)
    std_cold = excess_cold.std(axis=1, ddof=1)
    valid = (
        ~constant_warm
        & ~constant_cold
        & np.isfinite(std_warm)
        & (std_warm > 0)
        & np.isfinite(std_cold)
        & (std_cold > 0)
    )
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
        }

    warm_sharpes = np.full(N_BOOTSTRAP, np.nan)
    cold_sharpes = np.full(N_BOOTSTRAP, np.nan)
    warm_sharpes[valid] = (
        excess_warm.mean(axis=1)[valid] / std_warm[valid] * math.sqrt(ANN_FACTOR)
    )
    cold_sharpes[valid] = (
        excess_cold.mean(axis=1)[valid] / std_cold[valid] * math.sqrt(ANN_FACTOR)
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
    }


def _warm_only_early(pairs, block: int, point_warm: float):
    """Descriptive warm-only bootstrap; shares the paired warm indices."""
    index_matrices = _block_indices(pairs, block)
    warm_parts = []
    for (cold_early, warm_early, _), indices in zip(pairs, index_matrices):
        warm_parts.append(warm_early.to_numpy(dtype=float)[indices])
    warm_pooled = np.concatenate(warm_parts, axis=1)
    excess_warm = warm_pooled - RISK_FREE / ANN_FACTOR
    constant_warm = _constant_rows(excess_warm)
    std_warm = excess_warm.std(axis=1, ddof=1)
    valid = ~constant_warm & np.isfinite(std_warm) & (std_warm > 0)
    n_valid = int(valid.sum())
    if n_valid < N_BOOTSTRAP / 2:
        return {
            "lower": None,
            "upper": None,
            "classification": "INSUFFICIENT_DATA",
            "n_valid": n_valid,
            "n_bootstrap": N_BOOTSTRAP,
            "bootstrap_mean_sharpe": None,
            "standard_error": None,
            "bias": None,
        }
    warm_sharpes = np.full(N_BOOTSTRAP, np.nan)
    warm_sharpes[valid] = (
        excess_warm.mean(axis=1)[valid] / std_warm[valid] * math.sqrt(ANN_FACTOR)
    )
    lower, upper = np.percentile(
        warm_sharpes[valid], [(1 - CONFIDENCE) / 2 * 100, (1 + CONFIDENCE) / 2 * 100]
    )
    return {
        "lower": float(lower),
        "upper": float(upper),
        "classification": _classify_difference(lower, upper),
        "n_valid": n_valid,
        "n_bootstrap": N_BOOTSTRAP,
        "bootstrap_mean_sharpe": float(warm_sharpes[valid].mean()),
        "standard_error": float(warm_sharpes[valid].std(ddof=1)),
        "bias": float(warm_sharpes[valid].mean() - point_warm),
    }


def _block_results(pairs, point_difference: float, point_warm: float) -> dict:
    paired = {
        str(block): _paired_early(pairs, block, point_difference)
        for block in BLOCK_LENGTHS
    }
    warm_only = {
        str(block): _warm_only_early(pairs, block, point_warm)
        for block in BLOCK_LENGTHS
    }
    primary_paired = paired[str(PRIMARY_BLOCK)]
    primary_warm = warm_only[str(PRIMARY_BLOCK)]
    return {
        "paired": {
            "primary_block_length": PRIMARY_BLOCK,
            "block_lengths": paired,
            "primary": {
                "block_length": PRIMARY_BLOCK,
                "lower": primary_paired["lower"],
                "upper": primary_paired["upper"],
                "classification": primary_paired["classification"],
                "n_valid": primary_paired["n_valid"],
                "n_bootstrap": N_BOOTSTRAP,
            },
        },
        "warm_only": {
            "primary_block_length": PRIMARY_BLOCK,
            "block_lengths": warm_only,
            "primary": {
                "block_length": PRIMARY_BLOCK,
                "lower": primary_warm["lower"],
                "upper": primary_warm["upper"],
                "classification": primary_warm["classification"],
                "n_valid": primary_warm["n_valid"],
                "n_bootstrap": N_BOOTSTRAP,
            },
        },
    }


def _early_entry(panel, name, train_months, test_months, step_months) -> dict:
    _, cold_result = BASE._cell(panel, train_months, test_months, step_months, False)
    _, warm_result = BASE._cell(panel, train_months, test_months, step_months, True)
    decomposition = BASE._decomposition(cold_result, warm_result, include_series=True)
    source_protocol = json.loads(BASE_JSON.read_text())["protocols"][name]
    pairs = _early_slices(cold_result, warm_result, source_protocol)
    warm_early = _pooled_early(pairs, 1)
    cold_early = _pooled_early(pairs, 0)
    pd.testing.assert_series_equal(
        warm_early.sort_index(),
        decomposition["early_returns"].sort_index(),
        check_names=False,
        check_exact=True,
    )
    point_warm = _sharpe(warm_early.to_numpy(dtype=float), ANN_FACTOR)
    point_cold = _sharpe(cold_early.to_numpy(dtype=float), ANN_FACTOR)
    point_difference = point_warm - point_cold
    if not math.isclose(
        point_warm,
        source_protocol["decomposition"]["early"]["sharpe"],
        rel_tol=0,
        abs_tol=1e-12,
    ):
        raise ValueError(f"{name}: early warm Sharpe differs from source decomposition")
    cold_all_zero = bool(np.all(cold_early.to_numpy(dtype=float) == 0.0))
    cold_degenerate = bool(np.std(cold_early.to_numpy(dtype=float), ddof=1) == 0.0)
    if not cold_all_zero:
        raise ValueError(f"{name}: early cold leg is not exactly zero")

    periods = []
    for index, (cold_early_slice, warm_early_slice, w) in enumerate(pairs):
        warm_sharpe = _sharpe(warm_early_slice.to_numpy(dtype=float), ANN_FACTOR)
        cold_sharpe = _sharpe(cold_early_slice.to_numpy(dtype=float), ANN_FACTOR)
        periods.append(
            {
                "period_index": index,
                "test_start": str(warm_early_slice.index[0].date()),
                "test_end": str(warm_early_slice.index[-1].date()),
                "n_bars": int(w),
                "point_sharpe_warm": warm_sharpe,
                "point_sharpe_cold": cold_sharpe,
                "point_difference": warm_sharpe - cold_sharpe,
            }
        )

    blocks = _block_results(pairs, point_difference, point_warm)
    return {
        "train_months": train_months,
        "test_months": test_months,
        "step_months": step_months,
        "window": WINDOW,
        "early_bars": int(sum(pair[2] for pair in pairs)),
        "n_periods": len(pairs),
        "early": {
            "ann_factor": float(ANN_FACTOR),
            "n_bars": int(len(warm_early)),
            "cold_early_all_zero": cold_all_zero,
            "cold_early_degenerate": cold_degenerate,
            "point_sharpe_warm": point_warm,
            "point_sharpe_cold": point_cold,
            "point_difference": point_difference,
            "periods": periods,
            **blocks,
        },
    }


def build_output() -> dict:
    panel = BASE._build_panel()
    source = json.loads(BASE_JSON.read_text())
    protocols = {}
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        protocols[name] = _early_entry(
            panel, name, train_months, test_months, step_months
        )

    source_bytes = BASE_JSON.read_bytes()
    return {
        "metadata": {
            "description": (
                "Pre-registered early-window warm-minus-cold Sharpe difference "
                "and its paired bootstrap degeneracy, across the six "
                "SMA-crossover walk-forward protocols."
            ),
            "measurement_only": True,
            "preregistration": PREREGISTRATION,
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "source_measurement_sha256": hashlib.sha256(source_bytes).hexdigest(),
            "source_measurement_bytes": len(source_bytes),
            "companion_measurement": COMPANION_JSON,
            "statistic": (
                "Early-window warm Sharpe minus early-window cold Sharpe, both "
                "annualized with a 2% annual cash rate and the same fixed ann "
                "252 taken from the original warm pooled full-sample index."
            ),
            "window_definition": (
                "Per test period, the first W bars where W is the committed "
                "count of leading exact zeros in that period's cold test "
                "returns; the cold early slice is exactly zero by construction."
            ),
            "pairing": (
                "Cold and warm early slices are aligned period by period by "
                "index and date and concatenated in original period order; "
                "periods are not resampled and blocks never cross period "
                "boundaries."
            ),
            "bootstrap": {
                "paired_scheme": (
                    "two_level_within_period_paired_circular_moving_block; "
                    "periods are not resampled and blocks never cross period "
                    "boundaries"
                ),
                "warm_only_scheme": (
                    "two_level_within_period_warm_only_circular_moving_block; "
                    "shares the paired warm indices and is descriptive, not "
                    "paired, and cannot override the paired decision"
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
            "degenerate_rule": {
                "paired": (
                    "If fewer than half of the paired bootstrap differences have "
                    "finite positive excess variance for both legs, report "
                    "INSUFFICIENT_DATA with n_valid and do not substitute "
                    "another block length or method."
                ),
                "early_cold_leg": (
                    "The early cold leg is a run of exact zeros by construction, "
                    "so its excess variance is zero in every draw and the paired "
                    "scheme is structurally INSUFFICIENT_DATA whenever W_i > 0 "
                    "for every period."
                ),
                "warm_only": (
                    "The warm-only companion requires only a positive warm "
                    "excess variance; it is descriptive and cannot override the "
                    "paired decision."
                ),
            },
            "decision_rule": {
                "primary_block_length": PRIMARY_BLOCK,
                "paired_decision": (
                    "Apply the degenerate rule first; then DISTINGUISHABLE_FROM_ZERO "
                    "if the 12-bar paired interval excludes 0, INCONCLUSIVE if "
                    "it includes 0, and INSUFFICIENT_DATA if degenerate."
                ),
                "exclude_zero": "lower > 0 or upper < 0",
                "classifications": {
                    "DISTINGUISHABLE_FROM_ZERO": "paired interval excludes 0",
                    "INCONCLUSIVE": "paired interval includes 0",
                    "INSUFFICIENT_DATA": (
                        "degenerate sample, degenerate leg, or fewer than half "
                        "finite paired differences"
                    ),
                },
                "sensitivity_rule": (
                    "1/6/24-bar paired intervals are sensitivity only and "
                    "cannot override the primary 12-bar paired decision."
                ),
                "warm_only_rule": (
                    "The warm-only interval is descriptive and cannot override "
                    "the paired decision; it quantifies the early warm Sharpe "
                    "under the deterministic cold leg."
                ),
                "multiplicity": (
                    "No adjustment; the six protocols share data/parameters and "
                    "overlap, so these are descriptive per-protocol intervals, "
                    "not a family-wise test."
                ),
            },
            "non_goals": [
                "does not flip panel_warmup or change any default, threshold, pin, fixture, grid, or verdict",
                "does not test the full-sample difference or either Sharpe alone in the paired sense",
                "does not attribute the early-window difference to warmup versus the cold-start artifact beyond defining the early window by the committed cold leading-zero count",
                "does not decompose the difference into exposure, signal, or cost components",
                "does not redo parameter/model selection or represent selection uncertainty",
                "does not establish profitability, robustness, family-wise significance, or production readiness",
                "the warm-only companion is descriptive and is not a paired stochastic comparison",
            ],
        },
        "protocols": protocols,
    }


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(
        f"{'protocol':28s} {'n':>5s} {'warm':>9s} {'cold':>9s} {'diff':>9s} "
        f"{'paired primary':>34s} {'warm-only 95% CI (L=12)':>28s}"
    )
    for name, protocol in out["protocols"].items():
        early = protocol["early"]
        paired = early["paired"]["primary"]
        warm = early["warm_only"]["primary"]
        paired_ci = (
            f"{paired['classification']} (n_valid={paired['n_valid']})"
            if paired["lower"] is None
            else f"[{paired['lower']:.4f}, {paired['upper']:.4f}]"
        )
        warm_ci = (
            f"[{warm['lower']:.4f}, {warm['upper']:.4f}]"
            if warm["lower"] is not None
            else "None"
        )
        print(
            f"{name:28s} {early['n_bars']:5d} {early['point_sharpe_warm']:9.4f} "
            f"{early['point_sharpe_cold']:9.4f} "
            f"{early['point_difference']:9.4f} {paired_ci:>34s} {warm_ci:>28s}"
        )
    print(f"\nWrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()