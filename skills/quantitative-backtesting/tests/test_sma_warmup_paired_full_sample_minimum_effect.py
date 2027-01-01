#!/usr/bin/env python3
"""Regression guard for the full-sample paired minimum-effect analysis.

The guard pins ``WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json`` to a fresh
computation from the committed full-sample paired bootstrap JSON, checks the
pre-registered method and reading rules, pins the per-protocol minimum
detectable differences and approximate power, and includes negative controls
for tampered analysis/input. It is a measurement guard, not a profitability or
production-readiness claim.
"""
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
ANALYSIS_SCRIPT = (
    SKILLS_DIR / "scripts" / "analyze_sma_warmup_paired_full_sample_minimum_effect.py"
)
PAIRED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
ANALYSIS_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
PREREGISTRATION = (
    SKILLS_DIR
    / "PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.md"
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
    "n_protocols": 6,
    "n_distinguishable_from_zero": 0,
    "n_inconclusive": 6,
    "n_insufficient_data": 0,
    "n_ci_spanning_economic_threshold": 6,
    "n_mde_95_50pct_power_below_economic_threshold": 0,
    "n_mde_95_80pct_power_below_economic_threshold": 0,
    "n_power_detect_0_005_at_least_0_80": 0,
}
# The committed full-sample paired input must remain unchanged: this pins its
# SHA-256 and byte count so a regeneration or edit cannot silently feed a
# different input into the minimum-effect analysis.
EXPECTED_PAIRED_SHA256 = "3da8bea9c63a10676eb793868aa2e5f5bca6514b50560134316036700a6241d7"
EXPECTED_PAIRED_BYTES = 34836
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ECONOMIC_THRESHOLD = 0.005
# Exact pin for the widest full-sample interval (largest SE).
EXACT_PROTOCOL = "train30_test12_step12"
EXACT = {
    "point_difference": -0.5206679569323371,
    "ci_lower": -1.2494602033739892,
    "ci_upper": 0.11203478790385625,
    "classification": "INCONCLUSIVE",
    "distinguishable_from_zero": False,
    "n_valid": 10000,
    "n_bootstrap": 10000,
    "standard_error": 0.3489066316057322,
    "bootstrap_mean_difference": -0.5162776606389334,
    "bias": 0.004390296293403706,
    "mde_95_50pct_power": 0.6838444319144195,
    "mde_95_80pct_power": 0.9774916616082062,
    "power_detect_0_005": 0.05002352468336746,
    "compatible_with_economic_threshold": True,
}


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_full_sample_minimum_effect", ANALYSIS_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def analysis_module():
    return _load_analysis()


@pytest.fixture(scope="module")
def fresh(analysis_module):
    return analysis_module.analyze(PAIRED_JSON)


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
    _assert_json_equal(committed, fresh, "committed full-sample minimum-effect analysis")


def test_cli_reproduces_committed_analysis(tmp_path):
    output = tmp_path / "analysis.json"
    subprocess.run(
        [
            sys.executable,
            str(ANALYSIS_SCRIPT),
            str(PAIRED_JSON),
            str(output),
        ],
        check=True,
    )
    committed = json.loads(ANALYSIS_JSON.read_text())
    _assert_json_equal(json.loads(output.read_text()), committed, "CLI output")


def test_metadata_and_method_are_pinned(fresh):
    assert fresh["measurement_only"] is True
    assert fresh["preregistration"] == PREREGISTRATION.name
    assert PREREGISTRATION.exists()
    assert fresh["source_measurement"] == PAIRED_JSON.name
    source_bytes = PAIRED_JSON.read_bytes()
    assert fresh["source_measurement_sha256"] == __import__("hashlib").sha256(
        source_bytes
    ).hexdigest()
    assert fresh["source_measurement_bytes"] == len(source_bytes)
    assert fresh["window"] == "full"
    assert fresh["primary_block_length"] == 12
    assert fresh["confidence"] == 0.95
    assert fresh["z_975"] == Z_975
    assert fresh["z_80"] == Z_80
    assert fresh["economic_threshold_sharpe"] == ECONOMIC_THRESHOLD
    assert fresh["method"]["no_bootstrap_rerun"] is True
    assert "not a family-wise" in fresh["method"]["multiplicity"]
    assert "not economic meaningfulness" in fresh["method"]["statistical_vs_economic"]
    assert len(fresh["notes"]) >= 4


def test_per_protocol_values_are_pinned_and_internally_consistent(fresh, analysis_module):
    paired = json.loads(PAIRED_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    for name, protocol in fresh["protocols"].items():
        source = paired["protocols"][name]["full"]
        primary = source["primary"]
        block = source["block_lengths"]["12"]

        assert protocol["point_difference"] == pytest.approx(
            source["point_difference"], abs=1e-15
        )
        assert protocol["ci_lower"] == pytest.approx(primary["lower"], abs=1e-15)
        assert protocol["ci_upper"] == pytest.approx(primary["upper"], abs=1e-15)
        assert protocol["standard_error"] == pytest.approx(
            block["standard_error"], abs=1e-15
        )
        assert protocol["bootstrap_mean_difference"] == pytest.approx(
            block["bootstrap_mean_difference"], abs=1e-15
        )
        assert protocol["bias"] == pytest.approx(block["bias"], abs=1e-15)
        assert protocol["classification"] == EXPECTED_CLASSIFICATION[name]
        assert protocol["distinguishable_from_zero"] == EXPECTED_DISTINGUISHABLE[name]
        assert protocol["n_valid"] == 10000
        assert protocol["n_bootstrap"] == 10000
        assert protocol["compatible_with_economic_threshold"] is True
        assert protocol["mde_95_50pct_power"] == pytest.approx(
            Z_975 * protocol["standard_error"], abs=1e-15
        )
        assert protocol["mde_95_80pct_power"] == pytest.approx(
            (Z_975 + Z_80) * protocol["standard_error"], abs=1e-15
        )
        assert protocol["mde_95_50pct_power"] > 0.40
        assert protocol["mde_95_80pct_power"] > 0.60
        assert protocol["power_detect_0_005"] < 0.06
        assert protocol["power_detect_0_005"] < 0.80
        assert protocol["mde_95_50pct_power"] > ECONOMIC_THRESHOLD
        assert protocol["mde_95_80pct_power"] > ECONOMIC_THRESHOLD
        assert protocol["economic_reading"].startswith(
            "inconclusive versus zero; CI spans the economic threshold"
        )

    exact = fresh["protocols"][EXACT_PROTOCOL]
    for key, expected in EXACT.items():
        if isinstance(expected, float):
            assert exact[key] == pytest.approx(expected, abs=1e-15)
        else:
            assert exact[key] == expected

    # The widest SE must correspond to the widest full-sample interval.
    widest = max(
        fresh["protocols"].items(),
        key=lambda item: item[1]["standard_error"],
    )[0]
    assert widest == EXACT_PROTOCOL
    widest_block = paired["protocols"][EXACT_PROTOCOL]["full"]["block_lengths"]["12"]
    assert fresh["protocols"][EXACT_PROTOCOL]["standard_error"] == pytest.approx(
        widest_block["standard_error"], abs=1e-15
    )


def test_paired_input_is_unchanged():
    import hashlib

    digest = hashlib.sha256(PAIRED_JSON.read_bytes()).hexdigest()
    assert digest == EXPECTED_PAIRED_SHA256
    assert PAIRED_JSON.stat().st_size == EXPECTED_PAIRED_BYTES


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY
    assert fresh["summary"]["n_inconclusive"] == 6
    assert fresh["summary"]["n_distinguishable_from_zero"] == 0
    assert fresh["summary"]["n_ci_spanning_economic_threshold"] == 6


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"][EXACT_PROTOCOL]["mde_95_50pct_power"] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered analysis")


def test_guard_detects_tampered_input(tmp_path, analysis_module):
    tampered_source = json.loads(PAIRED_JSON.read_text())
    block = tampered_source["protocols"][EXACT_PROTOCOL]["full"][
        "block_lengths"
    ]["12"]
    old_se = block["standard_error"]
    block["standard_error"] = old_se + 1e-9
    path = tmp_path / "tampered_full.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(path, input_name=PAIRED_JSON.name)
    assert recomputed["protocols"][EXACT_PROTOCOL]["standard_error"] == old_se + 1e-9
    assert recomputed["protocols"][EXACT_PROTOCOL][
        "mde_95_50pct_power"
    ] == pytest.approx(EXACT["mde_95_50pct_power"] + Z_975 * 1e-9, abs=1e-15)
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())


def test_analysis_does_not_rerun_bootstrap():
    source = ANALYSIS_SCRIPT.read_text()
    assert "measure_sma_warmup_paired_cold_warm" not in source
    assert "N_BOOTSTRAP" not in source
    assert "default_rng" not in source
    assert "np.random" not in source