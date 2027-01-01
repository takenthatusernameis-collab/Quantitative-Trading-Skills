#!/usr/bin/env python3
"""Descriptive family-wise max-t minimum-effect / power analysis.

Measurement-only. This script consumes the committed
``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json`` and reports, per protocol,
the committed 12-bar simultaneous interval, standard error, single-step
adjusted p-value, and a normal-approximation minimum detectable difference and
approximate power to detect a 0.005 Sharpe difference under the committed
single-step max-t critical value. It does NOT re-run the bootstrap, re-estimate
any interval, change any default, threshold, pin, fixture, grid, CLI default,
or published verdict, and it does not convert statistical distinguishability
into profitability, robustness, or production readiness.

The method and reading rules are fixed in
``PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MINIMUM_EFFECT.md``.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
RELATED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MINIMUM_EFFECT.md"
)

CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_80 = 0.8416212335729143
ABS_TOL = 1e-12


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _power_sim(delta: float, critical: float, se: float) -> float:
    """Normal approximation to single-step max-t simultaneous power."""
    return _phi((delta - critical * se) / se) + _phi(
        (-delta - critical * se) / se
    )


def _economic_reading(
    lower: float, upper: float, threshold: float
) -> str:
    distinguishable = lower > 0.0 or upper < 0.0
    spans = lower < threshold < upper
    below = upper <= threshold
    above = lower >= threshold
    if distinguishable and spans:
        return (
            "statistically distinguishable from zero; simultaneous CI spans "
            "the economic threshold, so trivial and meaningful effects are "
            "both compatible"
        )
    if distinguishable and above:
        return (
            "statistically distinguishable from zero and simultaneous CI is "
            "at or above the economic threshold"
        )
    if distinguishable and below:
        return (
            "statistically distinguishable from zero but simultaneous CI is "
            "at or below the economic threshold"
        )
    if spans:
        return (
            "inconclusive versus zero; simultaneous CI spans the economic "
            "threshold, so trivial and meaningful effects are both compatible"
        )
    if below:
        return (
            "inconclusive versus zero; simultaneous CI is entirely at or below "
            "the economic threshold, so an effect of at least the threshold "
            "is not supported"
        )
    return (
        "inconclusive versus zero; simultaneous CI is at or above the economic "
        "threshold"
    )


def _file_fingerprint(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def analyze(
    input_path: Path = INPUT_JSON,
    related_path: Path = RELATED_JSON,
    input_name: str | None = None,
    related_name: str | None = None,
) -> dict:
    input_path = Path(input_path)
    related_path = Path(related_path)
    if input_name is None:
        input_name = input_path.name
    if related_name is None:
        related_name = related_path.name
    committed = json.loads(input_path.read_text())
    source_sha256, source_bytes = _file_fingerprint(input_path)
    related_sha256, related_bytes = _file_fingerprint(related_path)

    family = committed["family_wise"]["primary"]
    critical = float(family["simultaneous_critical_value"])

    protocols = {}
    for name, protocol in committed["protocols"].items():
        block = protocol["full"]["blocks"][str(PRIMARY_BLOCK)]
        point_difference = float(block["point_difference"])
        se = float(block["standard_error"])
        lower = float(block["simultaneous_ci"]["lower"])
        upper = float(block["simultaneous_ci"]["upper"])
        classification = block["classification"]
        adjusted_p = float(block["adjusted_p"])

        assert family["per_protocol_standard_errors"][name] == se
        assert family["per_protocol_point_differences"][name] == point_difference
        assert family["per_protocol_adjusted_p"][name] == adjusted_p
        if not math.isclose(
            lower,
            point_difference - critical * se,
            rel_tol=0,
            abs_tol=ABS_TOL,
        ):
            raise ValueError(
                f"{name}: committed simultaneous lower bound is inconsistent"
            )
        if not math.isclose(
            upper,
            point_difference + critical * se,
            rel_tol=0,
            abs_tol=ABS_TOL,
        ):
            raise ValueError(
                f"{name}: committed simultaneous upper bound is inconsistent"
            )

        mde_50 = critical * se
        mde_80 = (critical + Z_80) * se
        power = _power_sim(ECONOMIC_THRESHOLD_SHARPE, critical, se)
        protocols[name] = {
            "train_months": protocol["train_months"],
            "test_months": protocol["test_months"],
            "step_months": protocol["step_months"],
            "window": protocol["window"],
            "n_periods": protocol["full"]["n_periods"],
            "n_bars": protocol["full"]["n_bars"],
            "point_difference": point_difference,
            "standard_error": se,
            "adjusted_p": adjusted_p,
            "ci_lower": lower,
            "ci_upper": upper,
            "classification": classification,
            "distinguishable_from_zero": bool(
                block["simultaneous_excludes_zero"]
            ),
            "n_valid": int(block["n_valid"]),
            "n_bootstrap": int(block["n_bootstrap"]),
            "simultaneous_critical_value": critical,
            "mde_sim_95_50pct_power": mde_50,
            "mde_sim_95_80pct_power": mde_80,
            "power_sim_0_005": power,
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
            p["distinguishable_from_zero"] for p in protocols.values()
        ),
        "n_inconclusive": sum(c == "INCONCLUSIVE" for c in classifications),
        "n_insufficient_data": sum(
            c == "INSUFFICIENT_DATA" for c in classifications
        ),
        "n_ci_spanning_economic_threshold": sum(
            p["compatible_with_economic_threshold"]
            for p in protocols.values()
        ),
        "n_mde_sim_95_50pct_power_below_economic_threshold": sum(
            p["mde_sim_95_50pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in protocols.values()
        ),
        "n_mde_sim_95_80pct_power_below_economic_threshold": sum(
            p["mde_sim_95_80pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in protocols.values()
        ),
        "n_power_sim_0_005_at_least_0_80": sum(
            p["power_sim_0_005"] >= 0.80 for p in protocols.values()
        ),
        "n_simultaneous_intervals_excluding_zero": sum(
            p["distinguishable_from_zero"] for p in protocols.values()
        ),
    }

    return {
        "measurement_only": True,
        "preregistration": PREREGISTRATION,
        "source_measurement": input_name,
        "source_measurement_sha256": source_sha256,
        "source_measurement_bytes": source_bytes,
        "related_analysis": {
            "path": related_name,
            "sha256": related_sha256,
            "bytes": related_bytes,
            "role": (
                "sibling per-protocol descriptive analysis; not an input to "
                "this computation"
            ),
        },
        "window": "full",
        "primary_block_length": PRIMARY_BLOCK,
        "confidence": CONFIDENCE,
        "simultaneous_critical_value": critical,
        "global_adjusted_p": float(family["global_adjusted_p"]),
        "global_null_max_t_observed": float(
            family["global_null_max_t_observed"]
        ),
        "family_wise_classification": family["family_wise_classification"],
        "distinguishable_protocols": list(
            family["distinguishable_protocols"]
        ),
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "method": {
            "mde_sim_95_50pct_power": (
                "committed single-step max-t simultaneous critical value c "
                "times the committed 12-bar paired bootstrap standard error; "
                "normal approximation to the simultaneous interval half-width, "
                "descriptive, not a bootstrap power simulation"
            ),
            "mde_sim_95_80pct_power": (
                "(c + z_80) times the committed 12-bar paired bootstrap "
                "standard error; normal approximation to the simultaneous "
                "interval, descriptive, not a bootstrap power simulation"
            ),
            "power_sim_0_005": (
                "Phi((0.005 - c*se)/se) + Phi((-0.005 - c*se)/se) with "
                "delta=0.005; normal approximation to single-step max-t "
                "simultaneous power, descriptive, not a bootstrap power "
                "simulation"
            ),
            "no_bootstrap_rerun": True,
            "multiplicity": (
                "descriptive single-step max-t simultaneous intervals using "
                "the committed critical value c; the six per-protocol "
                "bootstrap streams are independent and aligned by draw index, "
                "so cross-protocol dependence is not modeled; this is not a "
                "bootstrap power simulation and not a family-wise significance "
                "claim"
            ),
            "statistical_vs_economic": (
                "statistical distinguishability from zero is not economic "
                "meaningfulness; profitability, robustness, and production "
                "readiness are not established"
            ),
            "relationship_to_per_protocol_analysis": (
                "the sibling per-protocol full-sample minimum-effect analysis "
                "uses z_975 in place of c and is reported per protocol; this "
                "analysis does not pool, average, or select between them"
            ),
        },
        "protocols": protocols,
        "summary": summary,
        "notes": [
            "The committed simultaneous intervals are symmetric point +/- c*se; "
            "they are not replaced by normal intervals.",
            "An interval entirely below the 0.005 threshold is inconclusive "
            "versus zero but is inconsistent, at the stated single-step max-t "
            "level, with an effect of at least 0.005 Sharpe under the same "
            "approximation.",
            "No multiplicity pooling or averaging with the per-protocol "
            "full-sample minimum-effect analysis; that analysis uses z_975 and "
            "is per protocol.",
            "The power expressions are descriptive normal approximations, not "
            "a bootstrap power simulation.",
            "This artifact does not establish profitability, robustness, or "
            "production readiness.",
        ],
    }


def main(argv: list[str] | None = None) -> None:
    args = list(sys.argv[1:] if argv is None else argv)
    input_path = Path(args[0]) if len(args) > 0 else INPUT_JSON
    related_path = Path(args[1]) if len(args) > 1 else RELATED_JSON
    output_path = Path(args[2]) if len(args) > 2 else OUTPUT_JSON
    output_path.write_text(
        json.dumps(
            analyze(input_path, related_path),
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()