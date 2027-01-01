#!/usr/bin/env python3
"""Descriptive minimum-effect / power analysis for the committed tail bootstrap.

Measurement-only. This script consumes the committed
``WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json`` and reports, per protocol, the
committed 12-bar paired interval, the standard error, a normal-approximation
minimum detectable difference at 95% (50% and 80% power), and the approximate
power to detect a 0.005 Sharpe difference. It does NOT re-run the bootstrap,
re-estimate any interval, change any default, threshold, pin, fixture, grid,
CLI default, or published verdict, and it does not convert statistical
distinguishability into profitability, robustness, or production readiness.

The method and reading rules are fixed in
``PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.md``.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.json"
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.md"
)

CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ABS_TOL = 1e-12


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _power_detect(delta: float, se: float) -> float:
    """Normal approximation to two-sided 95% power for a true delta."""
    return _phi(delta / se - Z_975) + _phi(-delta / se - Z_975)


def _economic_reading(
    lower: float, upper: float, threshold: float
) -> str:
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


def analyze(input_path: Path = INPUT_JSON, input_name: str | None = None) -> dict:
    input_path = Path(input_path)
    if input_name is None:
        input_name = input_path.name
    committed = json.loads(input_path.read_text())
    source_sha256 = hashlib.sha256(input_path.read_bytes()).hexdigest()
    source_bytes = len(input_path.read_bytes())

    protocols = {}
    for name, protocol in committed["protocols"].items():
        tail = protocol["tail"]
        primary = tail["paired"]["primary"]
        block = tail["paired"]["block_lengths"][str(PRIMARY_BLOCK)]
        point_difference = float(tail["point_difference"])
        lower = float(primary["lower"])
        upper = float(primary["upper"])
        classification = primary["classification"]
        se = float(block["standard_error"])
        mde_50 = Z_975 * se
        mde_80 = (Z_975 + Z_80) * se
        power = _power_detect(ECONOMIC_THRESHOLD_SHARPE, se)
        protocols[name] = {
            "train_months": protocol["train_months"],
            "test_months": protocol["test_months"],
            "step_months": protocol["step_months"],
            "window": protocol["window"],
            "n_periods": protocol["n_periods"],
            "tail_bars": protocol["tail_bars"],
            "point_difference": point_difference,
            "ci_lower": lower,
            "ci_upper": upper,
            "classification": classification,
            "distinguishable_from_zero": lower > 0.0 or upper < 0.0,
            "n_valid": int(primary["n_valid"]),
            "n_bootstrap": int(primary["n_bootstrap"]),
            "standard_error": se,
            "bootstrap_mean_difference": float(block["bootstrap_mean_difference"]),
            "bias": float(block["bias"]),
            "mde_95_50pct_power": mde_50,
            "mde_95_80pct_power": mde_80,
            "power_detect_0_005": power,
            "compatible_with_economic_threshold": (
                lower < ECONOMIC_THRESHOLD_SHARPE < upper
            ),
            "economic_reading": _economic_reading(
                lower, upper, ECONOMIC_THRESHOLD_SHARPE
            ),
        }

    classifications = [p["classification"] for p in protocols.values()]
    summary = {
        "n_protocols": len(protocols),
        "n_distinguishable_from_zero": sum(
            c == "DISTINGUISHABLE_FROM_ZERO" for c in classifications
        ),
        "n_inconclusive": sum(c == "INCONCLUSIVE" for c in classifications),
        "n_insufficient_data": sum(c == "INSUFFICIENT_DATA" for c in classifications),
        "n_ci_spanning_economic_threshold": sum(
            p["compatible_with_economic_threshold"] for p in protocols.values()
        ),
        "n_mde_95_50pct_power_below_economic_threshold": sum(
            p["mde_95_50pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in protocols.values()
        ),
        "n_mde_95_80pct_power_below_economic_threshold": sum(
            p["mde_95_80pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in protocols.values()
        ),
        "n_power_detect_0_005_at_least_0_80": sum(
            p["power_detect_0_005"] >= 0.80 for p in protocols.values()
        ),
    }

    return {
        "measurement_only": True,
        "preregistration": PREREGISTRATION,
        "source_measurement": input_name,
        "source_measurement_sha256": source_sha256,
        "source_measurement_bytes": source_bytes,
        "window": "tail",
        "primary_block_length": PRIMARY_BLOCK,
        "confidence": CONFIDENCE,
        "z_975": Z_975,
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "method": {
            "mde_95_50pct_power": (
                "z_975 * committed 12-bar paired bootstrap standard error; "
                "normal approximation, two-sided 95%, 50% power (interval half-width)"
            ),
            "mde_95_80pct_power": (
                "(z_975 + z_80) * committed 12-bar paired bootstrap standard "
                "error; normal approximation, two-sided 95%, 80% power"
            ),
            "power_detect_0_005": (
                "normal approximation Phi(delta/se - z_975) + "
                "Phi(-delta/se - z_975) with delta=0.005; descriptive, not a "
                "bootstrap power simulation"
            ),
            "no_bootstrap_rerun": True,
            "multiplicity": (
                "none; the six protocols share data/parameters and overlap, so "
                "these are descriptive per-protocol intervals, not a family-wise "
                "test"
            ),
            "statistical_vs_economic": (
                "statistical distinguishability from zero is not economic "
                "meaningfulness; profitability, robustness, and production "
                "readiness are not established"
            ),
        },
        "protocols": protocols,
        "summary": summary,
        "notes": [
            "The committed percentile intervals are not symmetric; the normal "
            "approximations above are descriptive summaries of the committed "
            "standard errors, not replacements for the percentile intervals.",
            "An interval entirely below the 0.005 threshold is inconclusive "
            "versus zero but is inconsistent, at the stated 95% level, with an "
            "effect of at least 0.005 Sharpe under the same approximation.",
            "No multiplicity adjustment is applied; the protocols overlap and "
            "share data, so no family-wise claim is made.",
            "This artifact does not establish profitability, robustness, or "
            "production readiness.",
        ],
    }


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    input_path = Path(args[0]) if len(args) > 0 else INPUT_JSON
    output_path = Path(args[1]) if len(args) > 1 else OUTPUT_JSON
    output_path.write_text(
        json.dumps(analyze(input_path), indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()