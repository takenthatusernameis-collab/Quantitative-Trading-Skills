#!/usr/bin/env python3
"""Descriptive family-wise max-t sensitivity (L=1/6/24) minimum-effect / power analysis.

Measurement-only: consumes the committed family-wise max-t bootstrap JSON and the
committed 12-bar analysis JSON for a cross-check. It does not re-run the
bootstrap and does not recompute the primary 12-bar intervals.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
RELATED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
OUTPUT_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_SENSITIVITY_MINIMUM_EFFECT.json"
)
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_"
    "SENSITIVITY_MINIMUM_EFFECT.md"
)

CONFIDENCE = 0.95
SENSITIVITY_BLOCKS = (1, 6, 24)
PRIMARY_BLOCK = 12
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_80 = 0.8416212335729143
ABS_TOL = 1e-12


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _power_sim(delta: float, critical: float, se: float) -> float:
    return _phi((delta - critical * se) / se) + _phi(
        (-delta - critical * se) / se
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _protocol_meta(input_data: dict, name: str) -> dict:
    protocol = input_data["protocols"][name]
    full = protocol["full"]
    return {
        "train_months": protocol.get("train_months"),
        "test_months": protocol.get("test_months"),
        "step_months": protocol.get("step_months"),
        "window": protocol.get("window", full.get("window", "full")),
        "n_periods": full.get("n_periods"),
        "n_bars": full.get("n_bars"),
    }


def _build_block_length(input_data: dict, block_length: int) -> dict:
    entry = input_data["family_wise"]["sensitivity"][str(block_length)]
    c = float(entry["simultaneous_critical_value"])
    se_map = entry["per_protocol_standard_errors"]
    point_map = entry["per_protocol_point_differences"]
    adjusted_p_map = entry["per_protocol_adjusted_p"]
    protocols = {}
    for name, protocol in input_data["protocols"].items():
        se = float(se_map[name])
        point = float(point_map[name])
        lower = point - c * se
        upper = point + c * se
        protocols[name] = {
            **_protocol_meta(input_data, name),
            "point_difference": point,
            "standard_error": se,
            "simultaneous_critical_value": c,
            "adjusted_p": float(adjusted_p_map[name]),
            "ci_lower": lower,
            "ci_upper": upper,
            "classification": entry["family_wise_classification"],
            "distinguishable_from_zero": lower > 0.0 or upper < 0.0,
            "compatible_with_economic_threshold": lower
            < ECONOMIC_THRESHOLD_SHARPE
            < upper,
            "mde_sim_95_50pct_power": c * se,
            "mde_sim_95_80pct_power": (c + Z_80) * se,
            "power_sim_0_005": _power_sim(
                ECONOMIC_THRESHOLD_SHARPE, c, se
            ),
        }

    protocol_names = list(protocols)
    return {
        "block_length": block_length,
        "simultaneous_critical_value": c,
        "global_adjusted_p": float(entry["global_adjusted_p"]),
        "global_null_max_t_observed": float(
            entry["global_null_max_t_observed"]
        ),
        "family_wise_classification": entry["family_wise_classification"],
        "distinguishable_protocols": list(
            entry["distinguishable_protocols"]
        ),
        "monte_carlo_resolution": float(entry["monte_carlo_resolution"]),
        "n_protocols": len(protocol_names),
        "n_inconclusive": sum(
            p["classification"] == "INCONCLUSIVE" for p in protocols.values()
        ),
        "n_distinguishable_from_zero": sum(
            p["distinguishable_from_zero"] for p in protocols.values()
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
        "protocols": protocols,
    }


def _check_primary_cross_check(input_data: dict, related: dict) -> None:
    """Fail loudly if the committed L=12 primary and sibling analysis diverge."""
    primary = input_data["family_wise"]["primary"]
    c = float(primary["simultaneous_critical_value"])
    se_map = primary["per_protocol_standard_errors"]
    point_map = primary["per_protocol_point_differences"]
    sibling_protocols = related["protocols"]
    if set(se_map) != set(sibling_protocols):
        raise ValueError("protocol sets differ between bootstrap and sibling")
    if related["family_wise_classification"] != primary["family_wise_classification"]:
        raise ValueError("family-wise classification mismatch with sibling")
    for name in se_map:
        sibling = sibling_protocols[name]
        if abs(float(se_map[name]) - float(sibling["standard_error"])) > ABS_TOL:
            raise ValueError(f"standard error mismatch for {name}")
        if abs(float(point_map[name]) - float(sibling["point_difference"])) > ABS_TOL:
            raise ValueError(f"point difference mismatch for {name}")
        if abs(c - float(sibling["simultaneous_critical_value"])) > ABS_TOL:
            raise ValueError(f"critical value mismatch for {name}")
        if sibling["classification"] != primary["family_wise_classification"]:
            raise ValueError(f"classification mismatch for {name}")


def analyze(
    input_path: Path = INPUT_JSON,
    related_path: Path = RELATED_JSON,
    input_name: str | None = None,
    related_name: str | None = None,
):
    input_path = Path(input_path)
    related_path = Path(related_path)
    if input_name is None:
        input_name = input_path.name
    if related_name is None:
        related_name = related_path.name

    input_data = json.loads(input_path.read_text())
    related = json.loads(related_path.read_text())
    source_sha256 = _sha256(input_path)
    source_bytes = input_path.stat().st_size
    related_sha256 = _sha256(related_path)
    related_bytes = related_path.stat().st_size

    _check_primary_cross_check(input_data, related)

    by_block = {
        str(block_length): _build_block_length(input_data, block_length)
        for block_length in SENSITIVITY_BLOCKS
    }

    all_rows = [
        protocol
        for block in by_block.values()
        for protocol in block["protocols"].values()
    ]
    summary = {
        "n_block_lengths": len(SENSITIVITY_BLOCKS),
        "n_protocols_per_block": len(input_data["protocols"]),
        "n_rows": len(all_rows),
        "n_inconclusive": sum(
            p["classification"] == "INCONCLUSIVE" for p in all_rows
        ),
        "n_distinguishable_from_zero": sum(
            p["distinguishable_from_zero"] for p in all_rows
        ),
        "n_ci_spanning_economic_threshold": sum(
            p["compatible_with_economic_threshold"] for p in all_rows
        ),
        "n_mde_sim_95_50pct_power_below_economic_threshold": sum(
            p["mde_sim_95_50pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in all_rows
        ),
        "n_mde_sim_95_80pct_power_below_economic_threshold": sum(
            p["mde_sim_95_80pct_power"] < ECONOMIC_THRESHOLD_SHARPE
            for p in all_rows
        ),
        "n_power_sim_0_005_at_least_0_80": sum(
            p["power_sim_0_005"] >= 0.80 for p in all_rows
        ),
        "n_block_lengths_inconclusive": sum(
            block["family_wise_classification"] == "INCONCLUSIVE"
            for block in by_block.values()
        ),
        "n_block_lengths_with_distinguishable_protocols": sum(
            len(block["distinguishable_protocols"]) > 0
            for block in by_block.values()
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
                "committed primary 12-bar family-wise minimum-effect analysis; "
                "cross-check only, not an input to the sensitivity computation"
            ),
        },
        "window": "full",
        "primary_block_length": PRIMARY_BLOCK,
        "sensitivity_block_lengths": list(SENSITIVITY_BLOCKS),
        "confidence": CONFIDENCE,
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "method": {
            "mde_sim_95_50pct_power": (
                "c_L * committed paired bootstrap standard error for block "
                "length L; descriptive normal approximation to the single-step "
                "max-t simultaneous interval half-width, not a bootstrap power "
                "simulation"
            ),
            "mde_sim_95_80pct_power": (
                "(c_L + z_80) * committed paired bootstrap standard error for "
                "block length L; descriptive normal approximation, not a "
                "bootstrap power simulation"
            ),
            "power_sim_0_005": (
                "Phi((0.005 - c_L*se_L)/se_L) + Phi((-0.005 - c_L*se_L)/se_L) "
                "with delta=0.005; descriptive normal approximation, not a "
                "bootstrap power simulation"
            ),
            "no_bootstrap_rerun": True,
            "multiplicity": (
                "descriptive single-step max-t simultaneous intervals using "
                "the committed per-L critical values; the six per-protocol "
                "bootstrap streams are independent and aligned by draw index, "
                "so cross-protocol dependence is not modeled; not a family-wise "
                "significance claim"
            ),
            "relationship_to_primary_analysis": (
                "the committed primary 12-bar analysis uses z_975-free "
                "critical value c_12 and is reported separately; this analysis "
                "covers L=1/6/24 only and does not pool, average, or replace it"
            ),
            "statistical_vs_economic": (
                "statistical distinguishability from zero is not economic "
                "meaningfulness; profitability, robustness, and production "
                "readiness are not established"
            ),
        },
        "by_block_length": by_block,
        "summary": summary,
        "notes": [
            "Descriptive approximations to single-step max-t simultaneous intervals.",
            "Not a bootstrap power simulation and not a family-wise significance claim.",
            "Sensitivity block lengths are not pooled or averaged across L.",
            "Cross-protocol dependence is not modeled; bootstrap streams are independent and aligned by draw index.",
            "The committed L=12 primary result is cross-checked but not recomputed or replaced.",
            "This artifact does not establish profitability, robustness, or production readiness.",
        ],
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    input_path = Path(args[0]) if len(args) > 0 else INPUT_JSON
    related_path = Path(args[1]) if len(args) > 1 else RELATED_JSON
    output_path = Path(args[2]) if len(args) > 2 else OUTPUT_JSON
    output_path.write_text(
        json.dumps(analyze(input_path, related_path), indent=2, sort_keys=True)
        + "\n"
    )


if __name__ == "__main__":
    main()