#!/usr/bin/env python3
"""Regression guard for the family-wise max-t minimum-effect / power analysis.

The guard pins ``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json`` to a
fresh computation from the committed family-wise max-t bootstrap JSON, checks
the pre-registered method and reading rules, pins the per-protocol simultaneous
intervals, adjusted p-values, minimum detectable differences, and approximate
power, and cross-checks the sibling per-protocol full-sample analysis without
pooling it. It includes negative controls for tampered analysis, family-wise
standard errors, critical value, and sibling input, and pins all input and
output hashes/bytes. It is a measurement guard, not a profitability or
production-readiness claim.
"""
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
ANALYSIS_SCRIPT = (
    SKILLS_DIR
    / "scripts"
    / "analyze_sma_warmup_paired_familywise_minimum_effect.py"
)
INPUT_JSON = (
    SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
)
RELATED_JSON = (
    SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
)
ANALYSIS_JSON = (
    SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
)
PREREGISTRATION = (
    SKILLS_DIR
    / "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MINIMUM_EFFECT.md"
)

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}
EXPECTED_CLASSIFICATION = {
    name: "INCONCLUSIVE" for name in EXPECTED_PROTOCOLS
}
EXPECTED_DISTINGUISHABLE = {name: False for name in EXPECTED_PROTOCOLS}
EXPECTED_SUMMARY = {
    "n_ci_spanning_economic_threshold": 6,
    "n_distinguishable_from_zero": 0,
    "n_inconclusive": 6,
    "n_insufficient_data": 0,
    "n_mde_sim_95_50pct_power_below_economic_threshold": 0,
    "n_mde_sim_95_80pct_power_below_economic_threshold": 0,
    "n_power_sim_0_005_at_least_0_80": 0,
    "n_protocols": 6,
    "n_simultaneous_intervals_excluding_zero": 0,
}
EXPECTED_RELATED_ANALYSIS = {
    "bytes": 7799,
    "path": "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json",
    "role": (
        "sibling per-protocol descriptive analysis; not an input to this "
        "computation"
    ),
    "sha256": (
        "d0ab10f4a23e6486a63b6c08d18993dcd0a47e98b995dc0940a57c371aa36505"
    ),
}
# The committed family-wise bootstrap input must remain unchanged: this pins
# its SHA-256 and byte count so a regeneration or edit cannot silently feed a
# different critical value or standard error into the analysis.
EXPECTED_INPUT_SHA256 = (
    "053b0e4eb60128a7add90e228699e40cff355a5bb5c15de68e2503798c84fa36"
)
EXPECTED_INPUT_BYTES = 33958
EXPECTED_ANALYSIS_SHA256 = (
    "7ec2d6051baa5b9a4bac0b3d340ef8b48aa4ec60ffdea3b8d2936cbffea3e23b"
)
EXPECTED_ANALYSIS_BYTES = 9117
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ECONOMIC_THRESHOLD = 0.005
EXACT_CRITICAL_VALUE = 2.7022011904205048
EXACT_GLOBAL_ADJUSTED_P = 0.5708429157084292
EXACT_GLOBAL_NULL_MAX_T_OBSERVED = 1.492284496101802

# Exact pin for the widest standard error and the narrowest standard error.
WIDEST_PROTOCOL = "train30_test12_step12"
NARROWEST_PROTOCOL = "train12_test12_step12"
WIDEST = {
    "train_months": 30,
    "test_months": 12,
    "step_months": 12,
    "window": "full",
    "n_periods": 3,
    "n_bars": 745,
    "point_difference": -0.5206679569323371,
    "standard_error": 0.3489066316057322,
    "adjusted_p": 0.5708429157084292,
    "ci_lower": -1.4634838722029553,
    "ci_upper": 0.422147958338281,
    "classification": "INCONCLUSIVE",
    "distinguishable_from_zero": False,
    "n_valid": 10000,
    "n_bootstrap": 10000,
    "simultaneous_critical_value": EXACT_CRITICAL_VALUE,
    "mde_sim_95_50pct_power": 0.9428159152706181,
    "mde_sim_95_80pct_power": 1.2364631449644048,
    "power_sim_0_005": 0.006893955823066289,
    "compatible_with_economic_threshold": True,
}
NARROWEST = {
    "train_months": 12,
    "test_months": 12,
    "step_months": 12,
    "window": "full",
    "n_periods": 4,
    "n_bars": 997,
    "point_difference": -0.013445744054955633,
    "standard_error": 0.2263599700770829,
    "adjusted_p": 1.0,
    "ci_lower": -0.6251159246607989,
    "ci_upper": 0.5982244365508875,
    "classification": "INCONCLUSIVE",
    "distinguishable_from_zero": False,
    "n_valid": 10000,
    "n_bootstrap": 10000,
    "simultaneous_critical_value": EXACT_CRITICAL_VALUE,
    "mde_sim_95_50pct_power": 0.6116701806058432,
    "mde_sim_95_80pct_power": 0.8021795378536457,
    "power_sim_0_005": 0.006901867035999598,
    "compatible_with_economic_threshold": True,
}


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_familywise_minimum_effect",
        ANALYSIS_SCRIPT,
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def analysis_module():
    return _load_analysis()


@pytest.fixture(scope="module")
def fresh(analysis_module):
    return analysis_module.analyze(INPUT_JSON, RELATED_JSON)


def _assert_json_equal(actual, expected, label):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{label}: expected object"
        assert set(actual) == set(expected), f"{label}: keys differ"
        for key in expected:
            _assert_json_equal(actual[key], expected[key], f"{label}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{label}: expected array"
        assert len(actual) == len(expected), f"{label}: length differs"
        for i, (left, right) in enumerate(zip(expected, actual)):
            _assert_json_equal(left, right, f"{label}[{i}]")
    elif isinstance(expected, float) or isinstance(expected, int):
        assert math.isclose(
            float(actual), float(expected), rel_tol=0, abs_tol=1e-12
        ), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def test_committed_analysis_matches_fresh_computation(fresh):
    committed = json.loads(ANALYSIS_JSON.read_text())
    _assert_json_equal(
        committed, fresh, "committed family-wise minimum-effect analysis"
    )


def test_cli_reproduces_committed_analysis(tmp_path):
    output = tmp_path / "analysis.json"
    subprocess.run(
        [
            sys.executable,
            str(ANALYSIS_SCRIPT),
            str(INPUT_JSON),
            str(RELATED_JSON),
            str(output),
        ],
        check=True,
    )
    committed = json.loads(ANALYSIS_JSON.read_text())
    _assert_json_equal(json.loads(output.read_text()), committed, "CLI output")


def test_metadata_method_and_inputs_are_pinned(fresh):
    assert fresh["measurement_only"] is True
    assert fresh["preregistration"] == PREREGISTRATION.name
    assert PREREGISTRATION.exists()
    assert fresh["source_measurement"] == INPUT_JSON.name
    input_bytes = INPUT_JSON.read_bytes()
    assert fresh["source_measurement_sha256"] == hashlib.sha256(
        input_bytes
    ).hexdigest()
    assert fresh["source_measurement_bytes"] == len(input_bytes)
    assert fresh["related_analysis"] == EXPECTED_RELATED_ANALYSIS
    related_bytes = RELATED_JSON.read_bytes()
    assert hashlib.sha256(related_bytes).hexdigest() == (
        EXPECTED_RELATED_ANALYSIS["sha256"]
    )
    assert len(related_bytes) == EXPECTED_RELATED_ANALYSIS["bytes"]
    assert fresh["window"] == "full"
    assert fresh["primary_block_length"] == 12
    assert fresh["confidence"] == 0.95
    assert fresh["simultaneous_critical_value"] == EXACT_CRITICAL_VALUE
    assert fresh["global_adjusted_p"] == EXACT_GLOBAL_ADJUSTED_P
    assert fresh["global_null_max_t_observed"] == (
        EXACT_GLOBAL_NULL_MAX_T_OBSERVED
    )
    assert fresh["family_wise_classification"] == "INCONCLUSIVE"
    assert fresh["distinguishable_protocols"] == []
    assert fresh["z_80"] == Z_80
    assert fresh["economic_threshold_sharpe"] == ECONOMIC_THRESHOLD
    assert fresh["method"]["no_bootstrap_rerun"] is True
    assert "single-step max-t" in fresh["method"]["multiplicity"]
    assert "not a family-wise significance claim" in fresh["method"][
        "multiplicity"
    ]
    assert "not economic meaningfulness" in fresh["method"][
        "statistical_vs_economic"
    ]
    assert "does not pool" in fresh["method"][
        "relationship_to_per_protocol_analysis"
    ]
    assert "Phi(" in fresh["method"]["power_sim_0_005"]
    assert "committed" in fresh["method"]["mde_sim_95_50pct_power"]
    assert len(fresh["protocols"]) == 6
    assert len(fresh["notes"]) >= 5


def test_per_protocol_values_are_pinned_and_internally_consistent(
    fresh, analysis_module
):
    familywise = json.loads(INPUT_JSON.read_text())
    primary = familywise["family_wise"]["primary"]
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert primary["block_length"] == 12
    assert primary["simultaneous_critical_value"] == EXACT_CRITICAL_VALUE
    assert primary["family_wise_classification"] == "INCONCLUSIVE"
    assert primary["distinguishable_protocols"] == []
    assert primary["global_adjusted_p"] == EXACT_GLOBAL_ADJUSTED_P
    assert primary["global_null_max_t_observed"] == (
        EXACT_GLOBAL_NULL_MAX_T_OBSERVED
    )

    for name, protocol in fresh["protocols"].items():
        source = familywise["protocols"][name]["full"]
        block = source["blocks"]["12"]
        se = float(block["standard_error"])
        point = float(block["point_difference"])
        lower = float(block["simultaneous_ci"]["lower"])
        upper = float(block["simultaneous_ci"]["upper"])

        assert protocol["train_months"] == familywise["protocols"][name][
            "train_months"
        ]
        assert protocol["test_months"] == familywise["protocols"][name][
            "test_months"
        ]
        assert protocol["step_months"] == familywise["protocols"][name][
            "step_months"
        ]
        assert protocol["window"] == familywise["protocols"][name]["window"]
        assert protocol["n_bars"] == source["n_bars"]
        assert protocol["n_periods"] == source["n_periods"]
        assert protocol["point_difference"] == pytest.approx(
            point, abs=1e-15
        )
        assert protocol["standard_error"] == pytest.approx(
            se, abs=1e-15
        )
        assert protocol["adjusted_p"] == pytest.approx(
            float(block["adjusted_p"]), abs=1e-15
        )
        assert protocol["adjusted_p"] == pytest.approx(
            float(primary["per_protocol_adjusted_p"][name]), abs=1e-15
        )
        assert protocol["ci_lower"] == pytest.approx(
            lower, abs=1e-15
        )
        assert protocol["ci_upper"] == pytest.approx(
            upper, abs=1e-15
        )
        assert protocol["ci_lower"] == pytest.approx(
            point - EXACT_CRITICAL_VALUE * se, abs=1e-12
        )
        assert protocol["ci_upper"] == pytest.approx(
            point + EXACT_CRITICAL_VALUE * se, abs=1e-12
        )
        assert protocol["classification"] == EXPECTED_CLASSIFICATION[name]
        assert protocol["classification"] == block["classification"]
        assert protocol["distinguishable_from_zero"] is False
        assert (
            protocol["distinguishable_from_zero"]
            == block["simultaneous_excludes_zero"]
        )
        assert protocol["distinguishable_from_zero"] == (
            lower > 0.0 or upper < 0.0
        )
        assert protocol["n_valid"] == 10000
        assert protocol["n_bootstrap"] == 10000
        assert protocol["n_valid"] == block["n_valid"]
        assert protocol["n_bootstrap"] == block["n_bootstrap"]
        assert protocol["simultaneous_critical_value"] == (
            EXACT_CRITICAL_VALUE
        )
        assert protocol["mde_sim_95_50pct_power"] == pytest.approx(
            EXACT_CRITICAL_VALUE * se, abs=1e-15
        )
        assert protocol["mde_sim_95_80pct_power"] == pytest.approx(
            (EXACT_CRITICAL_VALUE + Z_80) * se, abs=1e-15
        )
        assert protocol["power_sim_0_005"] == pytest.approx(
            analysis_module._power_sim(
                ECONOMIC_THRESHOLD,
                EXACT_CRITICAL_VALUE,
                se,
            ),
            abs=1e-15,
        )
        assert protocol["power_sim_0_005"] < 0.01
        assert protocol["mde_sim_95_50pct_power"] > ECONOMIC_THRESHOLD
        assert protocol["mde_sim_95_80pct_power"] > ECONOMIC_THRESHOLD
        assert protocol["compatible_with_economic_threshold"] is True
        assert protocol["economic_reading"].startswith(
            "inconclusive versus zero; simultaneous CI spans the economic "
            "threshold"
        )

    exact = fresh["protocols"][WIDEST_PROTOCOL]
    for key, expected in WIDEST.items():
        assert exact[key] == pytest.approx(expected, abs=1e-15)

    narrow = fresh["protocols"][NARROWEST_PROTOCOL]
    for key, expected in NARROWEST.items():
        assert narrow[key] == pytest.approx(expected, abs=1e-15)

    widest_se = max(
        fresh["protocols"].items(), key=lambda item: item[1]["standard_error"]
    )[0]
    narrowest_se = min(
        fresh["protocols"].items(), key=lambda item: item[1]["standard_error"]
    )[0]
    assert widest_se == WIDEST_PROTOCOL
    assert narrowest_se == NARROWEST_PROTOCOL


def test_family_values_are_per_protocol_and_not_pooled(fresh):
    assert set(fresh["summary"]) == set(EXPECTED_SUMMARY)
    assert not any("pooled" in key.lower() for key in fresh["summary"])
    assert not any("aggregate" in key.lower() for key in fresh["summary"])
    assert not any(key.startswith("pooled") for key in fresh)
    for name, protocol in fresh["protocols"].items():
        se = protocol["standard_error"]
        assert protocol["mde_sim_95_50pct_power"] == pytest.approx(
            EXACT_CRITICAL_VALUE * se, abs=1e-15
        )
        assert protocol["mde_sim_95_80pct_power"] == pytest.approx(
            (EXACT_CRITICAL_VALUE + Z_80) * se, abs=1e-15
        )
        assert protocol["mde_sim_95_50pct_power"] > ECONOMIC_THRESHOLD
        assert protocol["mde_sim_95_80pct_power"] > ECONOMIC_THRESHOLD


def test_simultaneous_intervals_and_classifications_come_from_familywise(
    fresh,
):
    familywise = json.loads(INPUT_JSON.read_text())
    primary = familywise["family_wise"]["primary"]
    for name, protocol in fresh["protocols"].items():
        block = familywise["protocols"][name]["full"]["blocks"]["12"]
        assert protocol["ci_lower"] == pytest.approx(
            block["simultaneous_ci"]["lower"], abs=1e-15
        )
        assert protocol["ci_upper"] == pytest.approx(
            block["simultaneous_ci"]["upper"], abs=1e-15
        )
        assert protocol["classification"] == block["classification"]
        assert protocol["distinguishable_from_zero"] is False
        assert protocol["n_valid"] == block["n_valid"]
        assert protocol["n_bootstrap"] == block["n_bootstrap"]
        assert protocol["compatible_with_economic_threshold"] is True
        assert protocol["economic_reading"].startswith(
            "inconclusive versus zero"
        )
    assert primary["family_wise_classification"] == "INCONCLUSIVE"
    assert primary["distinguishable_protocols"] == []


def test_related_input_is_pinned_and_cross_checked(
    fresh, analysis_module
):
    related = json.loads(RELATED_JSON.read_text())
    assert set(fresh["protocols"]) == set(related["protocols"])
    for name, protocol in fresh["protocols"].items():
        reference = related["protocols"][name]
        assert protocol["standard_error"] == pytest.approx(
            reference["standard_error"], abs=1e-15
        )
        assert protocol["point_difference"] == pytest.approx(
            reference["point_difference"], abs=1e-15
        )
        assert protocol["mde_sim_95_50pct_power"] > reference[
            "mde_95_50pct_power"
        ]
        assert protocol["mde_sim_95_80pct_power"] > reference[
            "mde_95_80pct_power"
        ]
        assert protocol["power_sim_0_005"] <= reference[
            "power_detect_0_005"
        ] + 1e-15
        assert reference["mde_95_50pct_power"] == pytest.approx(
            Z_975 * reference["standard_error"], abs=1e-15
        )
        assert reference["mde_95_80pct_power"] == pytest.approx(
            (Z_975 + Z_80) * reference["standard_error"], abs=1e-15
        )
        assert reference["power_detect_0_005"] == pytest.approx(
            analysis_module._power_sim(
                ECONOMIC_THRESHOLD,
                Z_975,
                reference["standard_error"],
            ),
            abs=1e-15,
        )


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY
    assert fresh["summary"]["n_inconclusive"] == 6
    assert fresh["summary"]["n_distinguishable_from_zero"] == 0
    assert fresh["summary"]["n_simultaneous_intervals_excluding_zero"] == 0
    assert fresh["summary"]["n_ci_spanning_economic_threshold"] == 6
    assert fresh["summary"]["n_mde_sim_95_50pct_power_below_economic_threshold"] == 0


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"][WIDEST_PROTOCOL][
        "mde_sim_95_50pct_power"
    ] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered analysis")


def _resimultaneous_ci(source, name, critical_value):
    block = source["protocols"][name]["full"]["blocks"]["12"]
    point = float(block["point_difference"])
    se = float(block["standard_error"])
    block["simultaneous_ci"]["lower"] = point - critical_value * se
    block["simultaneous_ci"]["upper"] = point + critical_value * se


def test_guard_detects_tampered_familywise_critical_value(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    critical = tampered_source["family_wise"]["primary"][
        "simultaneous_critical_value"
    ]
    new_critical = critical + 1e-9
    tampered_source["family_wise"]["primary"][
        "simultaneous_critical_value"
    ] = new_critical
    for name in tampered_source["protocols"]:
        _resimultaneous_ci(tampered_source, name, new_critical)
    path = tmp_path / "tampered_familywise.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path,
        RELATED_JSON,
        input_name=INPUT_JSON.name,
        related_name=RELATED_JSON.name,
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["simultaneous_critical_value"] == new_critical
    assert recomputed["protocols"][WIDEST_PROTOCOL][
        "mde_sim_95_50pct_power"
    ] == pytest.approx(new_critical * WIDEST["standard_error"], abs=1e-15)
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered family-wise critical value",
        )


def test_guard_detects_tampered_familywise_standard_error(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["protocols"][WIDEST_PROTOCOL]["full"]["blocks"][
        "12"
    ]
    old_se = block["standard_error"]
    tampered_se = old_se + 1e-9
    block["standard_error"] = tampered_se
    tampered_source["family_wise"]["primary"][
        "per_protocol_standard_errors"
    ][WIDEST_PROTOCOL] = tampered_se
    _resimultaneous_ci(
        tampered_source, WIDEST_PROTOCOL, EXACT_CRITICAL_VALUE
    )
    path = tmp_path / "tampered_familywise_se.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path,
        RELATED_JSON,
        input_name=INPUT_JSON.name,
        related_name=RELATED_JSON.name,
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["protocols"][WIDEST_PROTOCOL][
        "standard_error"
    ] == tampered_se
    assert recomputed["protocols"][WIDEST_PROTOCOL][
        "mde_sim_95_50pct_power"
    ] == pytest.approx(EXACT_CRITICAL_VALUE * tampered_se, abs=1e-15)
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered family-wise standard error",
        )


def test_guard_detects_tampered_related_input(
    tmp_path, analysis_module
):
    tampered_related = json.loads(RELATED_JSON.read_text())
    block = tampered_related["protocols"][WIDEST_PROTOCOL]
    old_se = block["standard_error"]
    block["standard_error"] = old_se + 1e-9
    path = tmp_path / "tampered_related.json"
    path.write_text(json.dumps(tampered_related))

    recomputed = analysis_module.analyze(
        INPUT_JSON,
        path,
        input_name=INPUT_JSON.name,
        related_name=RELATED_JSON.name,
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["related_analysis"]["sha256"] == hashlib.sha256(
        path.read_bytes()
    ).hexdigest()
    assert recomputed["protocols"][WIDEST_PROTOCOL][
        "standard_error"
    ] == pytest.approx(old_se, abs=1e-15)
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered related input",
        )


def test_input_hashes_and_bytes_are_pinned():
    input_bytes = INPUT_JSON.read_bytes()
    assert hashlib.sha256(input_bytes).hexdigest() == EXPECTED_INPUT_SHA256
    assert len(input_bytes) == EXPECTED_INPUT_BYTES
    related_bytes = RELATED_JSON.read_bytes()
    assert hashlib.sha256(related_bytes).hexdigest() == (
        EXPECTED_RELATED_ANALYSIS["sha256"]
    )
    assert len(related_bytes) == EXPECTED_RELATED_ANALYSIS["bytes"]
    analysis_bytes = ANALYSIS_JSON.read_bytes()
    assert hashlib.sha256(analysis_bytes).hexdigest() == (
        EXPECTED_ANALYSIS_SHA256
    )
    assert len(analysis_bytes) == EXPECTED_ANALYSIS_BYTES


def test_analysis_does_not_rerun_bootstrap(fresh, analysis_module):
    assert fresh["method"]["no_bootstrap_rerun"] is True
    for protocol in fresh["protocols"].values():
        assert not any(
            key in protocol
            for key in (
                "draws",
                "bootstrap_samples",
                "bootstrap_replicates",
                "bootstrap_draws",
            )
        )
    source = ANALYSIS_SCRIPT.read_text()
    assert "default_rng" not in source
    assert "np.random" not in source
    for protocol in fresh["protocols"].values():
        for value in protocol.values():
            assert not isinstance(value, list) or len(value) <= 100