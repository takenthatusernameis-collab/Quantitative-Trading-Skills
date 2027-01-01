#!/usr/bin/env python3
"""Descriptive effect-size / power-curve sensitivity for the 12-bar full-sample design.

Measurement-only. This script consumes the committed
``WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json``, reads the committed 12-bar
paired standard error and point difference for each of the six walk-forward
protocols, and reports a descriptive normal-approximation power curve over a
fixed grid of true differences, plus the exact delta at which power first
reaches 0.50 and 0.80. It does NOT re-run the bootstrap, re-estimate any
interval, simulate power, change any default, threshold, pin, fixture, grid,
CLI default, or published verdict, and it does not convert statistical power
into profitability, robustness, or production readiness. The committed 12-bar
minimum-effect analysis is read only as a sibling fingerprint and cross-check.

The method and reading rules are fixed in
``PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.md``.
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
    / "WARMUP_SMA_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.json"
)
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_POWER_CURVE_"
    "SENSITIVITY.md"
)

CONFIDENCE = 0.95
PRIMARY_BLOCK = 12
ECONOMIC_THRESHOLD_SHARPE = 0.005
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
POWER_GRID_DELTAS = (
    0.001,
    0.0025,
    0.005,
    0.01,
    0.02,
    0.05,
    0.10,
    0.25,
    0.40,
    0.50,
    0.75,
    1.00,
)
ROOT_SEARCH_UPPER = 10.0
ROOT_TOLERANCE = 1e-15
ROOT_MAX_ITERATIONS = 200
ABS_TOL = 1e-12


def _phi(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _power(delta: float, standard_error: float) -> float:
    """Normal approximation to two-sided 95% power for a true delta."""
    return _phi(delta / standard_error - Z_975) + _phi(
        -delta / standard_error - Z_975
    )


def _delta_at_power(target: float, standard_error: float) -> float:
    """Unique delta >= 0 with power(delta) == target, by deterministic bisection.

    Power is strictly increasing for delta > 0, so the root is unique. The
    search bracket is fixed and the iteration count is fixed; no RNG is used.
    """
    if not 0.0 < target < 1.0:
        raise ValueError(f"target power must be in (0, 1), got {target!r}")
    if standard_error <= 0.0:
        raise ValueError("standard_error must be positive")
    lower = 0.0
    upper = ROOT_SEARCH_UPPER
    if _power(upper, standard_error) < target:
        raise ValueError(
            f"target power {target!r} is not reachable within the search "
            f"bracket for standard_error {standard_error!r}"
        )
    for _ in range(ROOT_MAX_ITERATIONS):
        middle = 0.5 * (lower + upper)
        if _power(middle, standard_error) < target:
            lower = middle
        else:
            upper = middle
        if upper - lower <= ROOT_TOLERANCE:
            break
    return 0.5 * (lower + upper)


def _fingerprint(path: Path) -> dict:
    data = path.read_bytes()
    return {
        "path": path.name,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def _cross_check_primary(committed: dict, primary: dict) -> None:
    if set(primary["protocols"]) != set(committed["protocols"]):
        raise ValueError(
            "12-bar sibling protocol set differs from the committed bootstrap"
        )
    for name, protocol in committed["protocols"].items():
        full = protocol["full"]
        block = full["block_lengths"][str(PRIMARY_BLOCK)]
        reference = primary["protocols"][name]
        comparisons = {
            "standard_error": (
                block["standard_error"],
                reference["standard_error"],
            ),
            "point_difference": (
                full["point_difference"],
                reference["point_difference"],
            ),
            "ci_lower": (block["lower"], reference["ci_lower"]),
            "ci_upper": (block["upper"], reference["ci_upper"]),
        }
        for field, (actual, expected) in comparisons.items():
            if not math.isclose(
                float(actual),
                float(expected),
                rel_tol=0.0,
                abs_tol=ABS_TOL,
            ):
                raise ValueError(
                    f"12-bar cross-check mismatch for {name}.{field}: "
                    f"{actual!r} != {expected!r}"
                )
        if block["classification"] != reference["classification"]:
            raise ValueError(
                f"12-bar cross-check mismatch for {name}.classification: "
                f"{block['classification']!r} != "
                f"{reference['classification']!r}"
            )
        if not math.isclose(
            _power(ECONOMIC_THRESHOLD_SHARPE, float(block["standard_error"])),
            float(reference["power_detect_0_005"]),
            rel_tol=0.0,
            abs_tol=ABS_TOL,
        ):
            raise ValueError(
                f"12-bar cross-check mismatch for {name}.power_detect_0_005"
            )


def _protocol_row(
    name: str, protocol: dict, primary: dict
) -> dict:
    full = protocol["full"]
    block = full["block_lengths"][str(PRIMARY_BLOCK)]
    reference = primary["protocols"][name]
    standard_error = float(block["standard_error"])
    point_difference = float(full["point_difference"])
    power_grid = [
        {"delta": delta, "power": _power(delta, standard_error)}
        for delta in POWER_GRID_DELTAS
    ]
    powers = [entry["power"] for entry in power_grid]
    monotone = all(
        powers[index] < powers[index + 1]
        for index in range(len(powers) - 1)
    )
    root_50 = _delta_at_power(0.50, standard_error)
    root_80 = _delta_at_power(0.80, standard_error)
    mde_50 = Z_975 * standard_error
    mde_80 = (Z_975 + Z_80) * standard_error
    power_005 = _power(ECONOMIC_THRESHOLD_SHARPE, standard_error)
    committed_power = float(reference["power_detect_0_005"])
    return {
        "train_months": int(protocol["train_months"]),
        "test_months": int(protocol["test_months"]),
        "step_months": int(protocol["step_months"]),
        "window": protocol["window"],
        "n_periods": int(full["n_periods"]),
        "n_bars": int(full["n_bars"]),
        "point_difference": point_difference,
        "standard_error": standard_error,
        "ci_lower": float(block["lower"]),
        "ci_upper": float(block["upper"]),
        "classification": block["classification"],
        "power_grid": power_grid,
        "power_at_0_005": power_005,
        "committed_power_detect_0_005": committed_power,
        "power_at_0_005_matches_committed": bool(
            math.isclose(power_005, committed_power, abs_tol=ABS_TOL)
        ),
        "delta_at_power_0_50": root_50,
        "delta_at_power_0_80": root_80,
        "mde_95_50pct_power": mde_50,
        "mde_95_80pct_power": mde_80,
        "delta_at_power_0_50_minus_committed_mde_50": root_50 - mde_50,
        "delta_at_power_0_80_minus_committed_mde_80": root_80 - mde_80,
        "power_monotone_on_grid": monotone,
        "power_at_0_80_threshold_curve": {
            "delta_at_power_0_50": root_50,
            "delta_at_power_0_80": root_80,
            "mde_95_50pct_power": mde_50,
            "mde_95_80pct_power": mde_80,
        },
    }


def _build_protocol_rows(
    committed: dict, primary: dict
) -> dict:
    return {
        name: _protocol_row(name, protocol, primary)
        for name, protocol in committed["protocols"].items()
    }


def _threshold_curve(
    rows: dict, key: str, committed_key: str
) -> list[dict]:
    return [
        {
            "protocol": name,
            "delta_at_power": rows[name][key],
            "committed_mde": float(rows[name][committed_key]),
            "difference": rows[name][key] - float(rows[name][committed_key]),
        }
        for name in sorted(rows)
    ]


def _summary(rows: dict) -> dict:
    roots_50 = [rows[name]["delta_at_power_0_50"] for name in rows]
    roots_80 = [rows[name]["delta_at_power_0_80"] for name in rows]
    return {
        "n_protocols": len(rows),
        "n_grid_deltas": len(POWER_GRID_DELTAS),
        "n_rows": len(rows) * len(POWER_GRID_DELTAS),
        "n_protocols_power_monotone_on_grid": sum(
            rows[name]["power_monotone_on_grid"] for name in rows
        ),
        "n_protocols_power_at_0_005_matches_committed": sum(
            rows[name]["power_at_0_005_matches_committed"] for name in rows
        ),
        "n_protocols_delta_at_power_0_50_below_economic_threshold": sum(
            rows[name]["delta_at_power_0_50"]
            < ECONOMIC_THRESHOLD_SHARPE
            for name in rows
        ),
        "n_protocols_delta_at_power_0_80_below_economic_threshold": sum(
            rows[name]["delta_at_power_0_80"]
            < ECONOMIC_THRESHOLD_SHARPE
            for name in rows
        ),
        "n_protocols_power_at_0_005_at_least_0_80": sum(
            rows[name]["power_at_0_005"] >= 0.80 for name in rows
        ),
        "min_delta_at_power_0_50": min(roots_50),
        "max_delta_at_power_0_50": max(roots_50),
        "min_delta_at_power_0_80": min(roots_80),
        "max_delta_at_power_0_80": max(roots_80),
        "max_abs_delta_at_power_0_50_minus_committed_mde_50": max(
            abs(rows[name]["delta_at_power_0_50_minus_committed_mde_50"])
            for name in rows
        ),
        "max_abs_delta_at_power_0_80_minus_committed_mde_80": max(
            abs(rows[name]["delta_at_power_0_80_minus_committed_mde_80"])
            for name in rows
        ),
        "no_pooling_or_multiplicity": True,
    }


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
    primary = json.loads(primary_path.read_text())
    source_fingerprint = _fingerprint(input_path)
    primary_fingerprint = _fingerprint(primary_path)

    _cross_check_primary(committed, primary)
    rows = _build_protocol_rows(committed, primary)

    for name, row in rows.items():
        if not row["power_at_0_005_matches_committed"]:
            raise ValueError(
                f"0.005 power does not match the committed 12-bar analysis "
                f"for {name}"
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
                "cross-check only, not an input to the power computation"
            ),
            **primary_fingerprint,
        },
        "window": "full",
        "primary_block_length": PRIMARY_BLOCK,
        "confidence": CONFIDENCE,
        "z_975": Z_975,
        "z_80": Z_80,
        "economic_threshold_sharpe": ECONOMIC_THRESHOLD_SHARPE,
        "power_grid_deltas": list(POWER_GRID_DELTAS),
        "method": {
            "power_formula": (
                "Phi(delta/se - z_975) + Phi(-delta/se - z_975), where Phi "
                "is the standard normal CDF; normal approximation, two-sided "
                "95%, descriptive and not a bootstrap power simulation"
            ),
            "no_bootstrap_rerun": True,
            "no_bootstrap_power_simulation": True,
            "multiplicity": (
                "none; the six protocols share data/parameters and overlap, "
                "so these are descriptive per-protocol results, not a "
                "family-wise test"
            ),
            "pooling": (
                "none; protocols are reported separately; no pooled, "
                "family-wise, or cross-protocol statistic is computed"
            ),
            "delta_at_power_0_50_definition": (
                "unique delta >= 0 solving power(delta) = 0.50, by "
                "deterministic bisection on [0, 10] to 1e-15; power is "
                "strictly increasing for delta > 0"
            ),
            "delta_at_power_0_80_definition": (
                "unique delta >= 0 solving power(delta) = 0.80, by the same "
                "deterministic bisection; power is strictly increasing for "
                "delta > 0"
            ),
            "mde_95_50pct_power_reference": (
                "z_975 * standard_error (the committed 11.8 MDE_95 50% "
                "definition); the exact 0.50 crossing is at or below this "
                "by less than 1e-4"
            ),
            "mde_95_80pct_power_reference": (
                "(z_975 + z_80) * standard_error (the committed 11.8 "
                "MDE_95 80% definition); the exact 0.80 crossing is at or "
                "below this by less than 1e-5"
            ),
            "root_solver": (
                "deterministic bisection with a fixed bracket and iteration "
                "cap; no RNG and no bootstrap draws"
            ),
            "monotonicity": (
                "power is strictly increasing in delta for delta > 0; each "
                "protocol's grid is checked for strict monotonicity"
            ),
            "grid_interpretation": (
                "the grid is a descriptive curve, not a test; no grid point "
                "is a verdict"
            ),
            "statistical_vs_economic": (
                "statistical power is not economic meaningfulness; "
                "profitability, robustness, and production readiness are "
                "not established"
            ),
        },
        "protocols": rows,
        "power_at_0_50_threshold_curve": _threshold_curve(
            rows, "delta_at_power_0_50", "mde_95_50pct_power"
        ),
        "power_at_0_80_threshold_curve": _threshold_curve(
            rows, "delta_at_power_0_80", "mde_95_80pct_power"
        ),
        "summary": _summary(rows),
        "notes": [
            "The committed percentile intervals are not symmetric; the normal "
            "approximations above are descriptive summaries of the committed "
            "12-bar standard errors, not replacements for the percentile "
            "intervals.",
            "The exact 0.50 and 0.80 crossings are at or below the committed "
            "MDE_95 50% and 80% half-widths by small amounts (< 1e-4 and "
            "< 1e-5 respectively); the MDE half-widths remain the committed "
            "reference values.",
            "The grid extends beyond the 0.005 economic threshold and across "
            "the committed MDE range so the curve is visible; every grid "
            "point is descriptive and no grid point is a verdict.",
            "Protocols are reported separately; no multiplicity adjustment "
            "and no pooling are applied, so no family-wise claim is made.",
            "Only the committed 12-bar block length is analyzed here; no "
            "other block length is re-estimated and no block-length "
            "sensitivity is inferred from this artifact.",
            "This artifact does not establish profitability, robustness, or "
            "production readiness, and it does not re-open or upgrade the "
            "tail-window or family-wise max-t results.",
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