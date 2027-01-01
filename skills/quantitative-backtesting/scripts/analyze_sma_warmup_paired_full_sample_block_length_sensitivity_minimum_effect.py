#!/usr/bin/env python3
"""Descriptive block-length sensitivity (L=1/6/24) minimum-effect / power analysis.

Measurement-only. This script consumes the committed
``WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`` and reports, per protocol and per
sensitivity block length, the committed percentile interval, the standard error,
a normal-approximation minimum detectable difference at 95% (50% and 80% power),
and the approximate power to detect a 0.005 Sharpe difference. It does NOT
re-run the bootstrap, re-estimate any interval, change any default, threshold,
pin, fixture, grid, CLI default, or published verdict, and it does not convert
statistical distinguishability into profitability, robustness, or production
readiness. The committed 12-bar analysis is read only as a sibling
fingerprint and cross-check.

The method and reading rules are fixed in
``PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_SENSITIVITY_MINIMUM_EFFECT.md``.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
PRIMARY_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
OUTPUT_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_SENSITIVITY_MINIMUM_EFFECT.json"
)
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_"
    "SENSITIVITY_MINIMUM_EFFECT.md"
)

CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
SENSITIVITY_BLOCKS = (1, 6, 24)
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ABS_TOL = 1e-12


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _power_detect(delta: float, se: float) -> float:
    """Normal approximation to two-sided 95% power for a true delta."""
    return _phi(delta / se - Z_975) + _phi(-delta / se - Z_975)


def _economic_reading(lower: float, upper: float, threshold: float) -> str:
    distinguishable = lower > 0.0 or upper < 0.0
    spans = lower < threshold < upper
    below = upper <= threshold
    above = lower >= threshold
    if distinguishable and spans:
        return (
            "statistically distinguishable from zero; CI spans the economic "
            "threshold, so trivial and meaningful effects are both compatible"
        )
    if distinguishable and above:
        return (
            "statistically distinguishable from zero and at or above the "
            "economic threshold"
        )
    if distinguishable and below:
        return (
            "statistically distinguishable from zero but CI is at or below the "
            "economic threshold"
        )
    if spans:
        return (
            "inconclusive versus zero; CI spans the economic threshold, so "
            "trivial and meaningful effects are both compatible"
        )
    if below:
        return (
            "inconclusive versus zero; entire CI is at or below the economic "
            "threshold, so an effect of at least the threshold is not supported"
        )
    return (
        "inconclusive versus zero; CI is at or above the economic threshold"
    )


def _protocol_row(
    protocol: dict, full: dict, block: dict
) -> dict:
    point_difference = float(full["point_difference"])
    lower = float(block["lower"])
    upper = float(block["upper"])
    classification = block["classification"]
    se = float(block["standard_error"])
    return {
        "train_months": protocol["train_months"],
        "test_months": protocol["test_months"],
        "step_months": protocol["step_months"],
        "window": protocol["window"],
        "n_periods": int(full["n_periods"]),
        "n_bars": int(full["n_bars"]),
        "point_difference": point_difference,
        "ci_lower": lower,
        "ci_upper": upper,
        "classification": classification,
        "distinguishable_from_zero": lower > 0.0 or upper < 0.0,
        "n_valid": int(block["n_valid"]),
        "n_bootstrap": int(block["n_bootstrap"]),
        "standard_error": se,
        "bootstrap_mean_difference": float(block["bootstrap_mean_difference"]),
        "bias": float(block["bias"]),
        "mde_95_50pct_power": Z_975 * se,
        "mde_95_80pct_power": (Z_975 + Z_80) * se,
        "power_detect_0_005": _power_detect(
            ECONOMIC_THRESHOLD_SHARPE, se
        ),
        "compatible_with_economic_threshold": (
            lower < ECONOMIC_THRESHOLD_SHARPE < upper
        ),
        "economic_reading": _economic_reading(
            lower, upper, ECONOMIC_THRESHOLD_SHARPE
        ),
    }


def _summary(rows: list[dict], n_protocols: int) -> dict:
    classifications = [row["classification"] for row in rows]
    return {
        "n_protocols": n_protocols,
        "n_rows": len(rows),
        "n_distinguishable_from_zero": sum(
            c == "DISTINGUISHABLE_FROM_ZERO" for c in classifications
        ),
        "n_inconclusive": sum(c == "INCONCLUSIVE" for c in classifications),
        "n_insufficient_data": sum(
            c == "INSUFFICIENT_DATA" for c in classifications
        ),
        "n_ci_spanning_economic_threshold": sum(
            row["compatible_with_economic_threshold"] for row in rows
        ),
        "n_mde_95_50pct_power_below_economic_threshold": sum(
            row["mde_95_50pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for row in rows
        ),
        "n_mde_95_80pct_power_below_economic_threshold": sum(
            row["mde_95_80pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for row in rows
        ),
        "n_power_detect_0_005_at_least_0_80": sum(
            row["power_detect_0_005"] >= 0.80 for row in rows
        ),
    }


def _fingerprint(path: Path) -> dict:
    data = path.read_bytes()
    return {
        "path": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def _build_block(
    committed: dict, block_length: int
) -> dict:
    key = str(block_length)
    protocols = {}
    for name, protocol in committed["protocols"].items():
        full = protocol["full"]
        block = full["block_lengths"][key]
        protocols[name] = _protocol_row(protocol, full, block)
    rows = list(protocols.values())
    return {
        "block_length": block_length,
        "n_protocols": len(protocols),
        "summary": _summary(rows, len(protocols)),
        "protocols": protocols,
    }


def _cross_check_l12(
    primary_block: dict, sibling: dict
) -> None:
    sibling_protocols = sibling["protocols"]
    if set(sibling_protocols) != set(primary_block["protocols"]):
        raise ValueError(
            "L=12 cross-check protocol set differs from the sibling analysis"
        )
    for name, row in primary_block["protocols"].items():
        reference = sibling_protocols[name]
        for field in (
            "point_difference",
            "standard_error",
            "ci_lower",
            "ci_upper",
            "mde_95_50pct_power",
            "mde_95_80pct_power",
            "power_detect_0_005",
        ):
            if not math.isclose(
                float(row[field]), float(reference[field]), abs_tol=ABS_TOL
            ):
                raise ValueError(
                    f"L=12 cross-check mismatch for {name}.{field}: "
                    f"{row[field]!r} != {reference[field]!r}"
                )
        if row["classification"] != reference["classification"]:
            raise ValueError(
                f"L=12 cross-check mismatch for {name}.classification: "
                f"{row['classification']!r} != {reference['classification']!r}"
            )
        for field in (
            "distinguishable_from_zero",
            "compatible_with_economic_threshold",
        ):
            if bool(row[field]) is not bool(reference[field]):
                raise ValueError(
                    f"L=12 cross-check mismatch for {name}.{field}: "
                    f"{row[field]!r} != {reference[field]!r}"
                )


def analyze(
    input_path: Path = INPUT_JSON,
    primary_path: Path = PRIMARY_JSON,
    input_name: str | None = None,
    primary_name: str | None = None,
) -> dict:
    input_path = Path(input_path)
    primary_path = Path(primary_path)
    if input_name is None:
        input_name = input_path.name
    if primary_name is None:
        primary_name = primary_path.name

    committed = json.loads(input_path.read_text())
    source_fingerprint = _fingerprint(input_path)
    sibling = json.loads(primary_path.read_text())
    sibling_fingerprint = _fingerprint(primary_path)

    by_block: dict[str, dict] = {}
    for block_length in SENSITIVITY_BLOCKS:
        by_block[str(block_length)] = _build_block(committed, block_length)

    primary_block = _build_block(committed, PRIMARY_BLOCK)
    _cross_check_l12(primary_block, sibling)
    primary_block["role"] = "primary"
    primary_block["cross_check"] = {
        "sibling_path": primary_name,
        "matches_sibling": True,
    }

    all_rows = [
        row
        for block in by_block.values()
        for row in block["protocols"].values()
    ]
    summary = _summary(all_rows, len(committed["protocols"]))
    summary["n_block_lengths"] = len(SENSITIVITY_BLOCKS)
    summary["n_protocols_per_block"] = len(committed["protocols"])
    summary["n_block_lengths_inconclusive"] = sum(
        block["summary"]["n_inconclusive"] == block["n_protocols"]
        for block in by_block.values()
    )
    summary["n_block_lengths_with_distinguishable_protocols"] = sum(
        block["summary"]["n_distinguishable_from_zero"] > 0
        for block in by_block.values()
    )

    return {
        "measurement_only": True,
        "preregistration": PREREGISTRATION,
        "source_measurement": input_name,
        "source_measurement_sha256": source_fingerprint["sha256"],
        "source_measurement_bytes": source_fingerprint["bytes"],
        "related_analysis": {
            "path": primary_name,
            "role": (
                "committed primary 12-bar full-sample minimum-effect analysis; "
                "cross-check only, not an input to the sensitivity computation"
            ),
            **sibling_fingerprint,
        },
        "window": "full",
        "primary_block_length": PRIMARY_BLOCK,
        "sensitivity_block_lengths": list(SENSITIVITY_BLOCKS),
        "confidence": CONFIDENCE,
        "z_975": Z_975,
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "method": {
            "mde_95_50pct_power": (
                "z_975 * committed paired bootstrap standard error for the "
                "given block length; normal approximation, two-sided 95%, "
                "50% power (interval half-width)"
            ),
            "mde_95_80pct_power": (
                "(z_975 + z_80) * committed paired bootstrap standard error "
                "for the given block length; normal approximation, two-sided "
                "95%, 80% power"
            ),
            "power_detect_0_005": (
                "normal approximation Phi(delta/se - z_975) + "
                "Phi(-delta/se - z_975) with delta=0.005; descriptive, not a "
                "bootstrap power simulation"
            ),
            "interval_source": (
                "committed percentile block bounds for the given block length; "
                "not symmetric and not replaced by normal intervals"
            ),
            "no_bootstrap_rerun": True,
            "multiplicity": (
                "none; the six protocols share data/parameters and overlap, so "
                "these are descriptive per-protocol intervals, not a family-wise "
                "test"
            ),
            "block_length_treatment": (
                "sensitivity block lengths are reported separately; results are "
                "not pooled across L, averaged, or used to upgrade the L=12 "
                "primary analysis"
            ),
            "block_length_ordering": (
                "not assumed monotone: each L is reported separately and no "
                "L-ordering or pooled statistic is asserted"
            ),
            "l12_cross_check": (
                "the L=12 rows must equal the committed 12-bar sibling analysis "
                "within 1e-12; the sibling is a fingerprint and cross-check only"
            ),
            "statistical_vs_economic": (
                "statistical distinguishability from zero is not economic "
                "meaningfulness; profitability, robustness, and production "
                "readiness are not established"
            ),
        },
        "by_block_length": by_block,
        "primary_block": primary_block,
        "summary": summary,
        "notes": [
            "The committed percentile intervals are not symmetric; the normal "
            "approximations above are descriptive summaries of the committed "
            "standard errors, not replacements for the percentile intervals.",
            "An interval entirely below the 0.005 threshold is inconclusive "
            "versus zero but is inconsistent, at the stated 95% level, with an "
            "effect of at least 0.005 Sharpe under the same approximation.",
            "Sensitivity block lengths are reported separately; results are not "
            "pooled across L, averaged, or used to upgrade the L=12 primary "
            "analysis.",
            "No multiplicity adjustment is applied; the protocols overlap and "
            "share data, so no family-wise claim is made.",
            "Block-length ordering is not assumed monotone; each L is reported "
            "separately and no L-ordering or pooled statistic is asserted.",
            "This artifact does not establish profitability, robustness, or "
            "production readiness.",
        ],
    }


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    input_path = Path(args[0]) if len(args) > 0 else INPUT_JSON
    primary_path = Path(args[1]) if len(args) > 1 else PRIMARY_JSON
    output_path = Path(args[2]) if len(args) > 2 else OUTPUT_JSON
    output_path.write_text(
        json.dumps(
            analyze(input_path, primary_path),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()