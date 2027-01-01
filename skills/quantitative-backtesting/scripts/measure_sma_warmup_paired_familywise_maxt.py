#!/usr/bin/env python3
"""Pre-registered family-wise max-t bootstrap for the six paired warm-minus-cold differences.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each of the six SMA-crossover protocols it regenerates the paired L=12 (and
sensitivity L=1/6/24) warm-minus-cold full-sample bootstrap difference draws from
the committed walk-forward cells, then applies a max-t family-wise adjustment:

- centered max-t ``max_k |(D_b^(k) - D_k) / SE_k|`` gives simultaneous 95%
  intervals ``D_k +/- c * SE_k``;
- null max-t ``max_k |D_b^(k)| / SE_k`` gives single-step adjusted p-values
  ``p_k`` and a global p equal to ``min_k p_k``.

The per-protocol paired scheme is exactly the one in
``PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md``; the family-wise construction
and its independence limitation are documented in
``PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT.md``. Output is written to
``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`` next to this script's
parent skill directory.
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
PAIRED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT.md"

N_BOOTSTRAP = 10_000
SEED = 20270101
CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
BLOCK_LENGTHS = (1, 6, 12, 24)
RISK_FREE = 0.02
WINDOW = "full"
PERCENTILE_LOW = (1 - CONFIDENCE) / 2 * 100
PERCENTILE_HIGH = (1 + CONFIDENCE) / 2 * 100
FAMILY_ALPHA = 0.05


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


def _mbb_indices(n_obs: int, block: int, n_boot: int, rng) -> np.ndarray:
    """Circular block indices for one period, shape (n_boot, n_obs)."""
    block = min(block, n_obs)
    n_blocks = int(math.ceil(n_obs / block))
    starts = rng.integers(0, n_obs, size=(n_boot, n_blocks), dtype=np.int64)
    offsets = np.arange(block, dtype=np.int64)
    idx = (starts[:, :, None] + offsets[None, None, :]) % n_obs
    return idx.reshape(n_boot, n_blocks * block)[:, :n_obs]


def _paired_draws(pairs, block: int, ann_factor: float):
    """Return per-draw warm-minus-cold differences and the finite-draw count.

    The random stream and block construction mirror
    ``measure_sma_warmup_paired_cold_warm._paired_bootstrap`` exactly: a fresh
    ``default_rng(SEED)`` per protocol/block-length call, the same block indices
    applied to cold and warm, and periods kept in order. Differences for
    degenerate draws are NaN so the caller can detect partial validity.
    """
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

    warm_sharpes = np.full(N_BOOTSTRAP, np.nan)
    cold_sharpes = np.full(N_BOOTSTRAP, np.nan)
    warm_sharpes[valid] = (
        excess_warm.mean(axis=1)[valid] / std_warm[valid] * math.sqrt(ann_factor)
    )
    cold_sharpes[valid] = (
        excess_cold.mean(axis=1)[valid] / std_cold[valid] * math.sqrt(ann_factor)
    )
    differences = warm_sharpes - cold_sharpes
    return differences, int(valid.sum())


def _classify_difference(lower, upper) -> str:
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_ZERO"
    return "INCONCLUSIVE"


def _classify_family(adjusted_p: float, simultaneous_lower, simultaneous_upper) -> str:
    if (
        adjusted_p < FAMILY_ALPHA
        and simultaneous_lower is not None
        and simultaneous_upper is not None
        and (simultaneous_lower > 0 or simultaneous_upper < 0)
    ):
        return "FAMILY_WISE_DISTINGUISHABLE"
    return "INCONCLUSIVE"


def _protocol_base(panel, name, train_months, test_months, step_months) -> dict:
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
    point_warm = _sharpe(warm_pooled.to_numpy(dtype=float), ann_factor)
    point_cold = _sharpe(cold_pooled.to_numpy(dtype=float), ann_factor)
    return {
        "pairs": pairs,
        "warm_pooled": warm_pooled,
        "cold_pooled": cold_pooled,
        "decomposition": decomposition,
        "ann_factor": float(ann_factor),
        "point_sharpe_warm": point_warm,
        "point_sharpe_cold": point_cold,
        "point_difference": point_warm - point_cold,
        "warm_full_sha256": hashlib.sha256(
            warm_pooled.to_numpy(dtype=float).tobytes()
            + np.asarray(warm_pooled.index.asi8, dtype="int64").tobytes()
        ).hexdigest(),
        "cold_full_sha256": hashlib.sha256(
            cold_pooled.to_numpy(dtype=float).tobytes()
            + np.asarray(cold_pooled.index.asi8, dtype="int64").tobytes()
        ).hexdigest(),
    }


def _block_familywise(block: int, draws: dict) -> dict:
    """Compute the max-t adjustment for one block length across all protocols."""
    names = list(draws)
    point = {name: draws[name]["point_difference"] for name in names}
    se = {}
    valid_counts = {}
    for name in names:
        differences = draws[name]["differences"]
        valid = np.isfinite(differences)
        valid_counts[name] = int(valid.sum())
        if valid.all() and len(differences) > 1:
            se[name] = float(np.std(differences, ddof=1))
        else:
            se[name] = None

    any_degenerate = any(
        se[name] is None or not np.isfinite(se[name]) or se[name] <= 0
        or valid_counts[name] != N_BOOTSTRAP
        for name in names
    )

    if any_degenerate:
        per_protocol = {}
        for name in names:
            per_protocol[name] = {
                "n_valid": valid_counts[name],
                "n_bootstrap": N_BOOTSTRAP,
                "standard_error": se[name],
                "point_difference": point[name],
                "observed_null_max_t_contribution": (
                    None if se[name] is None else abs(point[name]) / se[name]
                ),
                "adjusted_p": None,
                "simultaneous_ci": None,
                "simultaneous_excludes_zero": False,
                "descriptive_percentile_ci": None,
                "classification": "INSUFFICIENT_DATA",
            }
        return {
            "protocols": per_protocol,
            "family_wise": {
                "block_length": block,
                "global_adjusted_p": None,
                "global_null_max_t_observed": None,
                "simultaneous_critical_value": None,
                "family_wise_classification": "INSUFFICIENT_DATA",
                "distinguishable_protocols": [],
                "per_protocol_adjusted_p": {name: None for name in names},
                "per_protocol_standard_errors": {name: se[name] for name in names},
                "per_protocol_point_differences": {name: point[name] for name in names},
                "monte_carlo_resolution": 1 / (N_BOOTSTRAP + 1),
                "direct_global_p": None,
                "note": (
                    "At least one protocol has a non-finite/zero standard error, "
                    "fewer than the full B finite draws, or an otherwise degenerate "
                    "sample; no family-wise p or interval is reported."
                ),
            },
        }

    centered = {
        name: (draws[name]["differences"] - point[name]) / se[name] for name in names
    }
    centered_matrix = np.column_stack([centered[name] for name in names])
    max_t = np.max(np.abs(centered_matrix), axis=1)
    critical_value = float(np.percentile(max_t, 95))

    null_t = {
        name: (draws[name]["differences"] - point[name]) / se[name]
        for name in names
    }
    null_matrix = np.column_stack([null_t[name] for name in names])
    null_max_t = np.max(np.abs(null_matrix), axis=1)
    observed_null_max_t = max(abs(point[name]) / se[name] for name in names)

    adjusted_p = {
        name: (1 + int(np.sum(null_max_t >= abs(point[name]) / se[name])))
        / (N_BOOTSTRAP + 1)
        for name in names
    }
    global_adjusted_p = min(adjusted_p.values())
    direct_global_p = (1 + int(np.sum(null_max_t >= observed_null_max_t))) / (
        N_BOOTSTRAP + 1
    )

    per_protocol = {}
    for name in names:
        differences = draws[name]["differences"]
        descriptive_lower, descriptive_upper = np.percentile(
            differences, [PERCENTILE_LOW, PERCENTILE_HIGH]
        )
        simultaneous_lower = point[name] - critical_value * se[name]
        simultaneous_upper = point[name] + critical_value * se[name]
        per_protocol[name] = {
            "n_valid": valid_counts[name],
            "n_bootstrap": N_BOOTSTRAP,
            "standard_error": se[name],
            "point_difference": point[name],
            "observed_null_max_t_contribution": abs(point[name]) / se[name],
            "adjusted_p": adjusted_p[name],
            "simultaneous_ci": {
                "lower": float(simultaneous_lower),
                "upper": float(simultaneous_upper),
            },
            "simultaneous_excludes_zero": bool(
                simultaneous_lower > 0 or simultaneous_upper < 0
            ),
            "descriptive_percentile_ci": {
                "lower": float(descriptive_lower),
                "upper": float(descriptive_upper),
                "classification": _classify_difference(
                    float(descriptive_lower), float(descriptive_upper)
                ),
            },
            "classification": _classify_family(
                adjusted_p[name], simultaneous_lower, simultaneous_upper
            ),
        }

    distinguishable = [
        name
        for name in names
        if per_protocol[name]["classification"] == "FAMILY_WISE_DISTINGUISHABLE"
    ]
    family_wise = {
        "block_length": block,
        "global_adjusted_p": global_adjusted_p,
        "global_null_max_t_observed": observed_null_max_t,
        "simultaneous_critical_value": critical_value,
        "family_wise_classification": (
            "FAMILY_WISE_DISTINGUISHABLE"
            if global_adjusted_p < FAMILY_ALPHA
            else "INCONCLUSIVE"
        ),
        "distinguishable_protocols": distinguishable,
        "per_protocol_adjusted_p": {name: adjusted_p[name] for name in names},
        "per_protocol_standard_errors": {name: se[name] for name in names},
        "per_protocol_point_differences": {name: point[name] for name in names},
        "monte_carlo_resolution": 1 / (N_BOOTSTRAP + 1),
        "direct_global_p": direct_global_p,
        "note": (
            "Global p is min_k p_k. The six per-protocol bootstrap streams are "
            "independent and aligned by draw index; cross-protocol dependence is "
            "not modeled, so this is a descriptive max-t multiplicity adjustment "
            "under the bootstrap approximation, not an exact family-wise coverage "
            "guarantee."
        ),
    }
    return {"protocols": per_protocol, "family_wise": family_wise}


def build_output() -> dict:
    panel = BASE._build_panel()
    bases = {}
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        bases[name] = _protocol_base(
            panel, name, train_months, test_months, step_months
        )

    draws_by_block = {block: {} for block in BLOCK_LENGTHS}
    for block in BLOCK_LENGTHS:
        for name, base in bases.items():
            differences, n_valid = _paired_draws(
                base["pairs"], block, base["ann_factor"]
            )
            draws_by_block[block][name] = {
                "differences": differences,
                "n_valid": n_valid,
                "point_difference": base["point_difference"],
            }

    protocols = {}
    block_results = {}
    for block in BLOCK_LENGTHS:
        block_results[block] = _block_familywise(block, draws_by_block[block])
        for name, result in block_results[block]["protocols"].items():
            protocols.setdefault(name, {}).setdefault("full", {}).setdefault(
                "blocks", {}
            )[str(block)] = result

    public_protocols = {}
    for name, base in bases.items():
        protocol_meta = next(
            values for values in BASE.PROTOCOLS if values[0] == name
        )
        public_protocols[name] = {
            "train_months": protocol_meta[1],
            "test_months": protocol_meta[2],
            "step_months": protocol_meta[3],
            "window": WINDOW,
            "warm_full_sha256": base["warm_full_sha256"],
            "cold_full_sha256": base["cold_full_sha256"],
            "full": {
                "window": WINDOW,
                "n_bars": int(len(base["warm_pooled"])),
                "n_periods": len(base["pairs"]),
                "ann_factor": base["ann_factor"],
                "point_sharpe_warm": base["point_sharpe_warm"],
                "point_sharpe_cold": base["point_sharpe_cold"],
                "point_difference": base["point_difference"],
                "blocks": protocols[name]["full"]["blocks"],
            },
        }

    primary = block_results[PRIMARY_BLOCK]["family_wise"]
    sensitivity = {
        str(block): block_results[block]["family_wise"]
        for block in BLOCK_LENGTHS
        if block != PRIMARY_BLOCK
    }

    source_bytes = BASE_JSON.read_bytes()
    paired_bytes = PAIRED_JSON.read_bytes()
    return {
        "metadata": {
            "description": (
                "Pre-registered family-wise max-t bootstrap for the warm-minus-cold "
                "full-sample Sharpe difference across the six SMA-crossover "
                "protocols, with simultaneous intervals and single-step adjusted "
                "p-values."
            ),
            "measurement_only": True,
            "preregistration": PREREGISTRATION,
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "source_measurement_sha256": hashlib.sha256(source_bytes).hexdigest(),
            "source_measurement_bytes": len(source_bytes),
            "paired_measurement": "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json",
            "paired_measurement_sha256": hashlib.sha256(paired_bytes).hexdigest(),
            "paired_measurement_bytes": len(paired_bytes),
            "statistic": (
                "Full-sample warm Sharpe minus full-sample cold Sharpe, both "
                "annualized with a 2% annual cash rate and the same fixed ann "
                "taken from the original warm pooled full-sample DatetimeIndex. "
                "Family-wise adjustment uses centered max-t simultaneous intervals "
                "and a null max-t global p equal to min_k p_k."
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
                "percentile": [PERCENTILE_LOW, PERCENTILE_HIGH],
                "primary_block_length": PRIMARY_BLOCK,
                "block_lengths": list(BLOCK_LENGTHS),
                "bias_correction": False,
                "studentization": True,
                "studentization_scope": (
                    "The max-t family-wise statistic is studentized by each "
                    "protocol's bootstrap standard error; the descriptive "
                    "per-protocol percentile intervals remain unstudentized."
                ),
                "rng": "numpy.random.default_rng(seed), PCG64",
                "per_protocol_rng": (
                    "one default_rng(seed) stream per protocol/block-length "
                    "computation, in committed protocol order and block-length order"
                ),
                "joint_alignment": "draw_index",
                "cross_protocol_dependence_modeled": False,
            },
            "family_wise_statistic": {
                "per_protocol_standard_error": (
                    "sample standard deviation (ddof=1) of the paired "
                    "difference draws D_b^(k)"
                ),
                "centered_max_t": "max_k |(D_b^(k) - D_k) / SE_k|",
                "simultaneous_critical_value": (
                    "95th percentile of the centered max-t distribution"
                ),
                "simultaneous_interval": "D_k +/- c * SE_k",
                "null_max_t": (
                    "max_k |(D_b^(k) - D_k) / SE_k|; the same centered "
                    "distribution supplies the simultaneous critical value and "
                    "the adjusted p-values"
                ),
                "observed_null_max_t": "max_k |D_k| / SE_k",
                "monte_carlo_p": (
                    "(1 + #{b : T_b^0 >= T_obs}) / (B + 1), where T_b^0 is the "
                    "centered max-t; p_k uses the same centered null distribution "
                    "with |D_k| / SE_k"
                ),
                "global_adjusted_p": "min_k p_k",
                "per_protocol_adjusted_p": "single-step max-t adjusted p_k",
                "sensitivity_rule": (
                    "L=1/6/24 use the same construction and are sensitivity only; "
                    "they cannot override the primary L=12 decision"
                ),
            },
            "decision_rule": {
                "primary_block_length": PRIMARY_BLOCK,
                "family_wise_test": "global_adjusted_p < 0.05",
                "classifications": {
                    "FAMILY_WISE_DISTINGUISHABLE": (
                        "global_adjusted_p < 0.05 (primary) or "
                        "p_k < 0.05 with simultaneous interval excluding zero "
                        "(per protocol)"
                    ),
                    "INCONCLUSIVE": "global_adjusted_p >= 0.05 or per-protocol p_k >= 0.05",
                    "INSUFFICIENT_DATA": (
                        "zero/non-finite SE, fewer than the full B finite draws, "
                        "or another degenerate sample for any protocol"
                    ),
                },
                "sensitivity_rule": (
                    "1/6/24-bar results are sensitivity only and cannot override "
                    "the primary 12-bar family-wise decision"
                ),
                "multiplicity": (
                    "Max-t family-wise adjustment across the six protocols at the "
                    "primary block length; descriptive per-protocol percentile "
                    "intervals remain unadjusted and are reported for comparison"
                ),
            },
            "non_goals": [
                "does not flip panel_warmup or change any default, threshold, pin, fixture, grid, or verdict",
                "does not test the early-window difference or either Sharpe alone",
                "does not attribute the difference to warmup versus the cold-start artifact, exposure differences, or the walk-forward-selected parameter path",
                "does not redo parameter/model selection or represent selection uncertainty",
                "does not model cross-protocol dependence; the six per-protocol bootstrap streams are independent and aligned by draw index",
                "does not establish profitability, robustness, exact family-wise coverage, or production readiness",
            ],
        },
        "protocols": public_protocols,
        "family_wise": {
            "primary_block_length": PRIMARY_BLOCK,
            "primary": primary,
            "sensitivity": sensitivity,
            "joint_construction": {
                "alignment": "draw_index",
                "per_protocol_streams": "independent",
                "cross_protocol_dependence_modeled": False,
                "limitation": (
                    "The six protocols share data, parameters, and overlapping "
                    "test periods, but they are not resampled jointly from a "
                    "common panel. The max-t critical value and adjusted p-values "
                    "are a descriptive multiplicity adjustment under the "
                    "bootstrap approximation, not a guaranteed exact family-wise "
                    "coverage statement."
                ),
            },
        },
    }


def main() -> None:
    out = build_output()
    OUTPUT_JSON.write_text(json.dumps(out, indent=2, default=str))
    primary = out["family_wise"]["primary"]
    print(
        f"{'protocol':28s} {'diff':>9s} {'SE':>9s} {'adj p':>10s} "
        f"{'simul CI':>26s} {'classification':>32s}"
    )
    for name, protocol in out["protocols"].items():
        result = protocol["full"]["blocks"][str(PRIMARY_BLOCK)]
        ci = (
            f"[{result['simultaneous_ci']['lower']:.4f}, "
            f"{result['simultaneous_ci']['upper']:.4f}]"
            if result["simultaneous_ci"] is not None
            else "None"
        )
        print(
            f"{name:28s} {result['point_difference']:9.4f} "
            f"{result['standard_error']:9.4f} {result['adjusted_p']:10.6f} "
            f"{ci:>26s} {result['classification']:>32s}"
        )
    print(
        f"\nGlobal adjusted p (L=12): {primary['global_adjusted_p']:.6f} "
        f"({primary['family_wise_classification']})"
    )
    print(f"Distinguishable: {primary['distinguishable_protocols']}")
    print(f"\nWrote {OUTPUT_JSON}")


if __name__ == "__main__":
    main()