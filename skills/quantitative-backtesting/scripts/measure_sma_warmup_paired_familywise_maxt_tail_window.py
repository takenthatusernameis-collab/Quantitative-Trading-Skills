#!/usr/bin/env python3
"""Pre-registered family-wise max-t bootstrap for the six tail-window differences.

This is a MEASUREMENT utility. It does NOT flip the ``panel_warmup`` default,
does NOT repin any published number, and does NOT change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

For each of the six SMA-crossover protocols it regenerates the paired L=12 (and
sensitivity L=1/6/24) warm-minus-cold tail-window bootstrap difference draws from
the committed walk-forward cells, where the tail window is the bars after the
first ``W_i`` leading exact zeros of each cold test period. It then applies a max-t
family-wise adjustment across the six protocols:

- centered max-t ``max_k |(D_b^(k) - D_k) / SE_k|`` gives simultaneous 95%
  intervals ``D_k +/- c * SE_k``;
- null max-t ``max_k |D_b^(k) - D_k| / SE_k`` gives single-step adjusted p-values
  ``p_k`` and a global p equal to ``min_k p_k``.

The per-protocol paired scheme is exactly the one in
``PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW.md``; the family-wise construction
and its independence limitation are documented in
``PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW.md``. Output is
written to ``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW_BOOTSTRAP.json`` next
to this script's parent skill directory.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

SKILLS_DIR = Path(__file__).resolve().parent.parent
BASE_SCRIPT = Path(__file__).resolve().parent / "measure_sma_crossover_warmup_periods.py"
BASE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
TAIL_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW_BOOTSTRAP.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW.md"
TAIL_SCRIPT = Path(__file__).resolve().parent / "measure_sma_warmup_paired_tail_window.py"
FAMILYWISE_SCRIPT = (
    Path(__file__).resolve().parent / "measure_sma_warmup_paired_familywise_maxt.py"
)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


TAIL = _load("measure_sma_warmup_paired_tail_window", TAIL_SCRIPT)
FAMILYWISE = _load("measure_sma_warmup_paired_familywise_maxt", FAMILYWISE_SCRIPT)
BASE = TAIL.BASE

N_BOOTSTRAP = TAIL.N_BOOTSTRAP
SEED = TAIL.SEED
CONFIDENCE = TAIL.CONFIDENCE
PRIMARY_BLOCK = TAIL.PRIMARY_BLOCK
BLOCK_LENGTHS = TAIL.BLOCK_LENGTHS
RISK_FREE = TAIL.RISK_FREE
ANN_FACTOR = TAIL.ANN_FACTOR
FAMILY_ALPHA = FAMILYWISE.FAMILY_ALPHA
PERCENTILE_LOW = (1 - CONFIDENCE) / 2 * 100
PERCENTILE_HIGH = (1 + CONFIDENCE) / 2 * 100


def _tail_pairs(panel, name, train_months, test_months, step_months):
    _, cold_result = BASE._cell(panel, train_months, test_months, step_months, False)
    _, warm_result = BASE._cell(panel, train_months, test_months, step_months, True)
    source_protocol = json.loads(BASE_JSON.read_text())["protocols"][name]
    pairs = TAIL._tail_slices(cold_result, warm_result, source_protocol)
    warm_tail = TAIL._pooled_tail(pairs, 1)
    cold_tail = TAIL._pooled_tail(pairs, 0)
    point_warm = TAIL._sharpe(warm_tail.to_numpy(dtype=float), ANN_FACTOR)
    point_cold = TAIL._sharpe(cold_tail.to_numpy(dtype=float), ANN_FACTOR)
    return {
        "pairs": pairs,
        "point_sharpe_warm": point_warm,
        "point_sharpe_cold": point_cold,
        "point_difference": point_warm - point_cold,
        "n_bars": int(len(warm_tail)),
        "n_periods": len(pairs),
    }


def _tail_draws(pairs, block: int):
    """Return per-draw warm-minus-cold tail differences and the finite-draw count.

    Mirrors ``measure_sma_warmup_paired_tail_window._paired_tail`` exactly: a
    fresh ``default_rng(SEED)`` per protocol/block-length call, the same block
    indices applied to cold and warm, periods kept in order, and leading zeros
    excluded by the tail slice definition. Invalid draws are NaN so the
    family-wise builder can detect partial validity.
    """
    rng = np.random.default_rng(SEED)
    warm_parts = []
    cold_parts = []
    for cold_tail, warm_tail, _ in pairs:
        indices = TAIL._mbb_indices(len(cold_tail), block, N_BOOTSTRAP, rng)
        warm_parts.append(warm_tail.to_numpy(dtype=float)[indices])
        cold_parts.append(cold_tail.to_numpy(dtype=float)[indices])
    warm_pooled = np.concatenate(warm_parts, axis=1)
    cold_pooled = np.concatenate(cold_parts, axis=1)

    excess_warm = warm_pooled - RISK_FREE / ANN_FACTOR
    excess_cold = cold_pooled - RISK_FREE / ANN_FACTOR
    constant_warm = TAIL._constant_rows(excess_warm)
    constant_cold = TAIL._constant_rows(excess_cold)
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

    warm_sharpes = np.full(N_BOOTSTRAP, np.nan)
    cold_sharpes = np.full(N_BOOTSTRAP, np.nan)
    warm_sharpes[valid] = (
        excess_warm.mean(axis=1)[valid] / std_warm[valid] * math.sqrt(ANN_FACTOR)
    )
    cold_sharpes[valid] = (
        excess_cold.mean(axis=1)[valid] / std_cold[valid] * math.sqrt(ANN_FACTOR)
    )
    differences = np.full(N_BOOTSTRAP, np.nan)
    differences[valid] = warm_sharpes[valid] - cold_sharpes[valid]
    return differences, int(valid.sum())


def _block_familywise_tail(block: int, draws: dict) -> dict:
    return FAMILYWISE._block_familywise(block, draws)


def build_output() -> dict:
    panel = BASE._build_panel()
    bases = {}
    for name, train_months, test_months, step_months in BASE.PROTOCOLS:
        bases[name] = _tail_pairs(panel, name, train_months, test_months, step_months)

    draws_by_block = {block: {} for block in BLOCK_LENGTHS}
    for block in BLOCK_LENGTHS:
        for name, base in bases.items():
            differences, n_valid = _tail_draws(base["pairs"], block)
            draws_by_block[block][name] = {
                "differences": differences,
                "n_valid": n_valid,
                "point_difference": base["point_difference"],
            }

    protocols = {}
    block_results = {}
    for block in BLOCK_LENGTHS:
        block_results[block] = _block_familywise_tail(block, draws_by_block[block])
        for name, result in block_results[block]["protocols"].items():
            protocols.setdefault(name, {}).setdefault("tail", {}).setdefault(
                "blocks", {}
            )[str(block)] = result

    public_protocols = {}
    for name, base in bases.items():
        protocol_meta = next(values for values in BASE.PROTOCOLS if values[0] == name)
        public_protocols[name] = {
            "train_months": protocol_meta[1],
            "test_months": protocol_meta[2],
            "step_months": protocol_meta[3],
            "window": "tail",
            "tail": {
                "window": "tail",
                "n_bars": int(base["n_bars"]),
                "n_periods": int(base["n_periods"]),
                "ann_factor": float(ANN_FACTOR),
                "point_sharpe_warm": float(base["point_sharpe_warm"]),
                "point_sharpe_cold": float(base["point_sharpe_cold"]),
                "point_difference": float(base["point_difference"]),
                "blocks": protocols[name]["tail"]["blocks"],
            },
        }

    primary = block_results[PRIMARY_BLOCK]["family_wise"]
    sensitivity = {
        str(block): block_results[block]["family_wise"]
        for block in BLOCK_LENGTHS
        if block != PRIMARY_BLOCK
    }

    source_bytes = BASE_JSON.read_bytes()
    tail_bytes = TAIL_JSON.read_bytes()
    return {
        "metadata": {
            "description": (
                "Pre-registered family-wise max-t bootstrap for the warm-minus-cold "
                "tail-window Sharpe difference across the six SMA-crossover "
                "protocols, with simultaneous intervals and single-step adjusted "
                "p-values."
            ),
            "measurement_only": True,
            "preregistration": PREREGISTRATION,
            "source_measurement": "WARMUP_SMA_CROSSOVER_PERIODS.json",
            "source_measurement_sha256": hashlib.sha256(source_bytes).hexdigest(),
            "source_measurement_bytes": len(source_bytes),
            "paired_measurement": "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json",
            "paired_measurement_sha256": hashlib.sha256(tail_bytes).hexdigest(),
            "paired_measurement_bytes": len(tail_bytes),
            "statistic": (
                "Tail-window warm Sharpe minus tail-window cold Sharpe, both "
                "annualized with a 2% annual cash rate and the same fixed ann "
                "252 taken from the original warm pooled full-sample index. The "
                "tail window is the bars after the first W_i leading exact zeros "
                "in each cold test period. Family-wise adjustment uses centered "
                "max-t simultaneous intervals and a null max-t global p equal to "
                "min_k p_k."
            ),
            "pairing": (
                "The same within-period circular block indices are applied to the "
                "cold and warm tail returns in every draw; periods keep their "
                "order and are not resampled; blocks never cross period boundaries. "
                "The tail samples exclude leading exact-zero bars by construction."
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
                "does not pool with or upgrade the full-sample or warm-only analyses",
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
        result = protocol["tail"]["blocks"][str(PRIMARY_BLOCK)]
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