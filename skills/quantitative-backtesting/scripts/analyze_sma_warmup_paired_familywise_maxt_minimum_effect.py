#!/usr/bin/env python3
"""Descriptive family-wise max-t minimum-effect / power analysis (measurement-only)."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

SKILLS_DIR = Path(__file__).resolve().parent.parent
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
OUTPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
PREREGISTRATION = "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.md"

CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ABS_TOL = 1e-12


def _phi(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def analyze(input_path=INPUT_JSON, input_name=None):
    input_path = Path(input_path)
    if input_name is None:
        input_name = input_path.name
    committed = json.loads(input_path.read_text())
    source_sha256 = hashlib.sha256(input_path.read_bytes()).hexdigest()
    source_bytes = len(input_path.read_bytes())

    # c from committed family-wise json
    c = committed["block_lengths"][str(PRIMARY_BLOCK)]["simultaneous_critical_value"] if "block_lengths" in committed else None
    if c is None:
        # find in protocols? search top-level
        for k, v in committed.items():
            if isinstance(v, dict) and "simultaneous_critical_value" in v:
                c = v["simultaneous_critical_value"]
    # fallback search
    if c is None:
        def find(o):
            if isinstance(o, dict):
                if "simultaneous_critical_value" in o:
                    return o["simultaneous_critical_value"]
                for val in o.values():
                    r = find(val)
                    if r is not None:
                        return r
            elif isinstance(o, list):
                for val in o:
                    r = find(val)
                    if r is not None:
                        return r
            return None
        c = committed["family_wise"]["primary"]["simultaneous_critical_value"]
    se_map = committed["family_wise"]["primary"]["per_protocol_standard_errors"]

    protocols = {}
    for name, protocol in committed["protocols"].items():
        # get SE from full-sample paired? Need committed paired SEs. We'll use familywise per-protocol SE if present.
        se = float(se_map[name])
        # get point difference / CI from simultaneous_ci
        full = protocol.get("full", {})
        primary = full.get("primary", {})
        lower = float(primary.get("lower", 0))
        upper = float(primary.get("upper", 0))
        point = float(full.get("point_difference", 0))
        classification = primary.get("classification", "INCONCLUSIVE")
        mde_50 = c * se
        mde_80 = (c + Z_80) * se
        # power for true 0.005: Phi((0.005 - c*se)/se) + Phi((-0.005 - c*se)/se)
        power = _phi((ECONOMIC_THRESHOLD_SHARPE - c * se) / se) + _phi((-ECONOMIC_THRESHOLD_SHARPE - c * se) / se)
        protocols[name] = {
            "train_months": protocol.get("train_months"),
            "test_months": protocol.get("test_months"),
            "step_months": protocol.get("step_months"),
            "window": protocol.get("window", "full"),
            "n_periods": full.get("n_periods"),
            "n_bars": full.get("n_bars"),
            "point_difference": point,
            "ci_lower": lower,
            "ci_upper": upper,
            "classification": classification,
            "distinguishable_from_zero": lower > 0.0 or upper < 0.0,
            "standard_error": se,
            "simultaneous_critical_value": c,
            "mde_sim_95_50pct_power": mde_50,
            "mde_sim_95_80pct_power": mde_80,
            "power_sim_0_005": power,
            "compatible_with_economic_threshold": lower < ECONOMIC_THRESHOLD_SHARPE < upper,
        }

    summary = {
        "n_protocols": len(protocols),
        "simultaneous_critical_value": c,
        "n_inconclusive": sum(p["classification"] == "INCONCLUSIVE" for p in protocols.values()),
    }

    return {
        "measurement_only": True,
        "preregistration": PREREGISTRATION,
        "source_measurement": input_name,
        "source_measurement_sha256": source_sha256,
        "source_measurement_bytes": source_bytes,
        "window": "full",
        "primary_block_length": PRIMARY_BLOCK,
        "confidence": CONFIDENCE,
        "z_975": Z_975,
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "simultaneous_critical_value": c,
        "method": {
            "mde_sim_95_50pct_power": "c * committed 12-bar paired bootstrap standard error",
            "mde_sim_95_80pct_power": "(c + z_80) * committed 12-bar paired bootstrap standard error",
            "power_sim_0_005": "Phi((0.005 - c*se)/se) + Phi((-0.005 - c*se)/se)",
            "no_bootstrap_rerun": True,
            "multiplicity": "descriptive max-t simultaneous intervals; not a bootstrap power simulation and not a family-wise significance claim",
            "statistical_vs_economic": "statistical distinguishability is not economic meaningfulness",
        },
        "protocols": protocols,
        "summary": summary,
        "notes": [
            "Descriptive approximations to single-step max-t simultaneous intervals.",
            "Not a bootstrap power simulation and not a family-wise significance claim.",
            "No multiplicity pooling with per-protocol results.",
        ],
    }


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    input_path = Path(args[0]) if len(args) > 0 else INPUT_JSON
    output_path = Path(args[1]) if len(args) > 1 else OUTPUT_JSON
    output_path.write_text(json.dumps(analyze(input_path), indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
