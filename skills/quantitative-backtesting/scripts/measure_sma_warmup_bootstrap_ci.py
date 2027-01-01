#!/usr/bin/env python3
"""Pre-registered block-bootstrap CIs for the SMA-crossover warmup decomposition.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each protocol it re-runs the committed cold and warm walk-forward cells,
rebuilds the early and full warm return series from the source decomposition,
and computes two-level within-period circular moving-block-bootstrap percentile
intervals for the pooled early-window and full-sample warm Sharpes. The
pre-registered method, decision rule, and limitations are documented in
``PREREGISTRATION_SMA_WARMUP_BOOTSTRAP_CI.md``; this script only measures.

The bootstrap resamples within each test period and never crosses a period
boundary. Periods keep their original order and are not resampled. The
annualization factor is fixed from the original pooled index so the bootstrap
uses the same denominator as the point estimate. The primary block length is
12 bars; 1/6/24 are sensitivity only and cannot override the primary decision.

Offline, committed fixtures only. Output is written to
``WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`` next to this script's parent skill
directory.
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
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_BOOTSTRAP_CI.md"

N_BOOTSTRAP = 10_000
SEED = 20270101
CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
BLOCK_LENGTHS = (1, 6, 12, 24)
RISK_FREE = 0.02
WINDOWS = ("early", "full")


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


def _segments(cold_result, warm_result, window: str) -> list:
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")
    segments = []
    for index, (cold_period, warm_period) in enumerate(zip(cold_periods, warm_periods)):
        cold_returns = cold_period["test_returns"]
        warm_returns = warm_period["test_returns"]
        if len(cold_returns) != len(warm_returns):
            raise ValueError(f"Period {index}: cold/warm test windows differ in length")
        if window not in WINDOWS:
            raise ValueError(f"Unknown window: {window}")
        leading_zero_bars = BASE._leading_zeros(cold_returns)
        if leading_zero_bars > len(warm_returns):
            raise ValueError(f"Period {index}: cold leading zeros exceed warm length")
        if window == "early":
            segments.append(warm_returns.iloc[:leading_zero_bars])
        else:
            segments.append(warm_returns)
    return segments


def _tail_segments(cold_result, warm_result) -> list:
    cold_periods = _nonempty_periods(cold_result)
    warm_periods = _nonempty_periods(warm_result)
    if len(cold_periods) != len(warm_periods):
        raise ValueError("Cold and warm period counts differ")
    segments = []
    for cold_period, warm_period in zip(cold_periods, warm_periods):
        leading_zero_bars = BASE._leading_zeros(cold_period["test_returns"])
        segments.append(warm_period["test_returns"].iloc[leading_zero_bars:])
    return segments


def _sharpe(values, ann_factor: float):
    values = np.asarray(values, dtype=float)
    if len(values) < 2:
        return None
    excess = values - RISK_FREE / ann_factor
    std = excess.std(ddof=1)
    if std == 0 or not np.isfinite(std):
        return 0.0
    return float(excess.mean() / std * math.sqrt(ann_factor))


def _classify_ci(lower, upper) -> str:
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_FLAT"
    return "INCONCLUSIVE"


def _mbb_indices(n_obs: int, block: int, n_boot: int, rng) -> np.ndarray:
    """Circular block indices for one period, shape (n_boot, n_obs)."""
    block = min(block, n_obs)
    n_blocks = int(math.ceil(n_obs / block))
    starts = rng.integers(0, n_obs, size=(n_boot, n_blocks), dtype=np.int64)
    offsets = np.arange(block, dtype=np.int64)
    idx = (starts[:, :, None] + offsets[None, None, :]) % n_obs
    return idx.reshape(n_boot, n_blocks * block)[:, :n_obs]


def _bootstrap_window(segments, block: int, ann_factor: float, point):
    rng = np.random.default_rng(SEED)
    matrices = []
    for segment in segments:
        values = segment.to_numpy(dtype=float)
        matrices.append(values[_mbb_indices(len(values), block, N_BOOTSTRAP, rng)])
    pooled = np.concatenate(matrices, axis=1)
    excess = pooled - RISK_FREE / ann_factor
    means = excess.mean(axis=1)
    stds = excess.std(axis=1, ddof=1)
    valid = np.isfinite(stds) & (stds > 0)
    n_valid = int(valid.sum())
    if point is None or n_valid < N_BOOTSTRAP / 2:
        return {
            "lower": None,
            "upper": None,
            "classification": "INSUFFICIENT_DATA",
            "n_valid": n_valid,
            "n_bootstrap": N_BOOTSTRAP,
            "bootstrap_mean": None,
            "standard_error": None,
            "bias": None,
        }
    sharpes = np.full(N_BOOTSTRAP, np.nan)
    sharpes[valid] = means[valid] / stds[valid] * math.sqrt(ann_factor)
    finite = sharpes[valid]
    lower, upper = np.percentile(
        finite, [(1 - CONFIDENCE) / 2 * 100, (1 + CONFIDENCE) / 2 * 100]
    )
    return {
        "lower": float(lower),
        "upper": float(upper),
        "classification": _classify_ci(lower, upper),
        "n_valid": n_valid,
        "n_bootstrap": N_BOOTSTRAP,
        "bootstrap_mean": float(finite.mean()),
        "standard_error": float(finite.std(ddof=1)),
        "bias": float(finite.mean() - point),
    }


def _period_rows(segments, ann_factor: float) -> list:
    rows = []
    for index, segment in enumerate(segments):
        rows.append(
            {
                "period_index": index,
                "test_start": str(segment.index[0].date()),
                "test_end": str(segment.index[-1].date()),
                "n_bars": int(len(segment)),
                "point_sharpe": _sharpe(segment.to_numpy(dtype=float), ann_factor),
            }
        )
    return rows


def _window_entry(pooled: pd.Series, segments: list, ann_factor: float, window: str) -> dict:
    point = _sharpe(pooled.to_numpy(dtype=float), ann_factor)
    block_results = {}
    for block in BLOCK_LENGTHS:
        block_results[str(block)] = _bootstrap_window(
            segments, block, ann_factor, point
        )
    primary = block_results[str(PRIMARY_BLOCK)]
    return {
        "window": window,
        "n_bars": int(len(pooled)),
        "n_periods": len(segments),
        "ann_factor": float(ann_factor),
        "point_sharpe": point,
        "periods": _period_rows(segments, ann_factor),
        "block_lengths": block_results,
        "primary": {
            "block_length": PRIMARY_BLOCK,
            "lower": primary["lower"],
            "upper": primary["upper"],
            "classification": primary["classification"],
        },
    }


def _protocol_entry(
    panel,
    name: str,
    train_months: int,
    test_months: int,
    step_months: int,
    include_details: bool = False,
) -> dict:
    _, cold_result = BASE._cell(panel, train_months, test_months, step_months, False)
    _, warm_result = BASE._cell(panel, train_months, test_months, step_months, True)
    decomposition = BASE._decomposition(
        cold_result, warm_result, include_series=True
    )
    segments_by_window = {
        window: _segments(cold_result, warm_result, window) for window in WINDOWS
    }
    details = {
        "early_segments": segments_by_window["early"],
        "full_segments": segments_by_window["full"],
        "tail_segments": _tail_segments(cold_result, warm_result),
    }
    windows = {}
    for window in WINDOWS:
        segments = segments_by_window[window]
        pooled = pd.concat(segments).sort_index()
        expected = decomposition[f"{window}_returns"]
        try:
            pd.testing.assert_series_equal(
                pooled.sort_index(),
                expected.sort_index(),
                check_names=False,
                check_exact=True,
            )
        except AssertionError as exc:
            raise ValueError(
                f"{name}/{window}: rebuilt series differs from decomposition: {exc}"
            )
        ann_factor = BASE._annualization_factor(pooled.index)
        windows[window] = _window_entry(pooled, segments, ann_factor, window)
    entry = {
        "train_months": train_months,
        "test_months": test_months,
        "step_months": step_months,
        "windows": windows,
    }
    if include_details:
        entry["_details"] = details
    return entry


def build_output(include_details: bool = False) -> dict:
    panel = BASE._build_panel()
    protocols = {}
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        protocols[name] = _protocol_entry(
            panel,
            name,
            train_months,
            test_months,
            step_months,
            include_details=include_details,
        )

    source_bytes = BASE_JSON.read_bytes()
    return {
        "metadata": {
            "description": (
                "Pre-registered two-level within-period circular moving-block "
                "bootstrap confidence intervals for the SMA-crossover warmup "
                "early-window and full-sample warm Sharpes."
            ),
            "measurement_only": True,
            "preregistration": PREREGISTRATION,
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "source_measurement_sha256": hashlib.sha256(source_bytes).hexdigest(),
            "source_measurement_bytes": len(source_bytes),
            "statistic": (
                "Annualized Sharpe with 2% annual cash rate: "
                "mean(r - 0.02/ann) / std(r - 0.02/ann, ddof=1) * sqrt(ann), "
                "with ann fixed from the original pooled DatetimeIndex."
            ),
            "bootstrap": {
                "scheme": (
                    "two_level_within_period_circular_moving_block; periods are "
                    "not resampled and blocks never cross period boundaries"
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
                    "DISTINGUISHABLE_FROM_FLAT": "primary interval excludes 0",
                    "INCONCLUSIVE": "primary interval includes 0",
                    "INSUFFICIENT_DATA": "degenerate sample or fewer than half finite bootstrap Sharpes",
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
                "does not redo parameter/model selection or represent selection uncertainty",
                "does not establish profitability, robustness, family-wise significance, or production readiness",
                "does not test the cold-vs-warm difference",
            ],
        },
        "protocols": protocols,
    }


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    print(
        f"{'protocol':28s} {'window':6s} {'n':>5s} {'point':>9s} "
        f"{'95% CI (L=12)':>24s} {'classification':>30s}"
    )
    for name, protocol in out["protocols"].items():
        for window in WINDOWS:
            entry = protocol["windows"][window]
            primary = entry["primary"]
            ci = (
                f"[{primary['lower']:.4f}, {primary['upper']:.4f}]"
                if primary["lower"] is not None
                else "None"
            )
            print(
                f"{name:28s} {window:6s} {entry['n_bars']:5d} "
                f"{entry['point_sharpe']:9.4f} {ci:>24s} {primary['classification']:>30s}"
            )
    print(f"\nWrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()