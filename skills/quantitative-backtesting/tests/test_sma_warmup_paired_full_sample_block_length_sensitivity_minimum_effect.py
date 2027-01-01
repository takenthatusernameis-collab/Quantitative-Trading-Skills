#!/usr/bin/env python3
"""Regression guard for the full-sample block-length sensitivity (L=1/6/24) analysis.

The guard pins
``WARMUP_SMA_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_SENSITIVITY_MINIMUM_EFFECT.json``
to a fresh computation from the committed paired bootstrap JSON, checks the
pre-registered method and reading rules, pins the per-block summary counts, the
widest/narrowest standard-error protocols and exact values at each block
length, cross-checks the committed L=12 primary analysis against the sibling
12-bar JSON, and includes negative controls for tampered analysis values,
tampered sensitivity standard errors and lower bounds, and a tampered sibling
input. It pins all input and output hashes/bytes and asserts that no bootstrap
is re-run. It is a measurement guard, not a profitability or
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
    / "analyze_sma_warmup_paired_full_sample_block_length_sensitivity_minimum_effect.py"
)
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
RELATED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
ANALYSIS_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_SENSITIVITY_MINIMUM_EFFECT.json"
)
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_BLOCK_LENGTH_"
    "SENSITIVITY_MINIMUM_EFFECT.md"
)

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}
SENSITIVITY_BLOCKS = (1, 6, 24)
PRIMARY_BLOCK = 12
Z_975 = 1.9599639845400536
Z_80 = 0.8416212335729143
ECONOMIC_THRESHOLD = 0.005

EXPECTED_INPUT_SHA256 = (
    "3da8bea9c63a10676eb793868aa2e5f5bca6514b50560134316036700a6241d7"
)
EXPECTED_INPUT_BYTES = 34836
EXPECTED_RELATED_SHA256 = (
    "d0ab10f4a23e6486a63b6c08d18993dcd0a47e98b995dc0940a57c371aa36505"
)
EXPECTED_RELATED_BYTES = 7799
EXPECTED_ANALYSIS_SHA256 = (
    "0ad4ba2ba55b667cd88392849c1195242bf8bb110876a9fd6ab0e317d2c1dc97"
)
EXPECTED_ANALYSIS_BYTES = 29798

EXPECTED_WIDEST = {"1": "train12_test6_step6", "6": "train12_test6_step6",
                   "24": "train30_test12_step12"}
EXPECTED_NARROWEST = {"1": "train12_test12_step12",
                      "6": "train12_test12_step12",
                      "24": "train12_test12_step12"}

EXPECTED_EXACT = {
    "1": {
        "train12_test6_step6": {
            "standard_error": 0.35732581203855723,
            "point_difference": -0.38419433115141116,
            "ci_lower": -1.0943896768373327,
            "ci_upper": 0.3180098994174127,
            "mde_95_50pct_power": 0.7003457223421009,
            "mde_95_80pct_power": 1.0010787130574348,
            "power_detect_0_005": 0.05002242916805644,
        },
        "train12_test12_step12": {
            "standard_error": 0.24306519782039815,
            "point_difference": -0.013445744054955633,
            "ci_lower": -0.4916754468038845,
            "ci_upper": 0.4521281770028876,
            "mde_95_50pct_power": 0.4763990336230839,
            "mde_95_80pct_power": 0.6809678652513318,
            "power_detect_0_005": 0.05004847338003682,
        },
    },
    "6": {
        "train12_test6_step6": {
            "standard_error": 0.3329276638500244,
            "point_difference": -0.38419433115141116,
            "ci_lower": -1.059587271081585,
            "ci_upper": 0.25198073353701134,
            "mde_95_50pct_power": 0.6525262306031054,
            "mde_95_80pct_power": 0.9327252217431116,
            "power_detect_0_005": 0.050025837059349765,
        },
        "train12_test12_step12": {
            "standard_error": 0.22184122238761236,
            "point_difference": -0.013445744054955633,
            "ci_lower": -0.44957580350776616,
            "ci_upper": 0.4192567451737574,
            "mde_95_50pct_power": 0.43480080616606087,
            "mde_95_80pct_power": 0.6215070894092464,
            "power_detect_0_005": 0.0500581924911479,
        },
    },
    "24": {
        "train30_test12_step12": {
            "standard_error": 0.3329554527593028,
            "point_difference": -0.5206679569323371,
            "ci_lower": -1.2323417686342264,
            "ci_upper": 0.06257713348010255,
            "mde_95_50pct_power": 0.6525806958644607,
            "mde_95_80pct_power": 0.9328030747405732,
            "power_detect_0_005": 0.05002583274667016,
        },
        "train12_test12_step12": {
            "standard_error": 0.19990669565313338,
            "point_difference": -0.013445744054955633,
            "ci_lower": -0.41297720604001437,
            "ci_upper": 0.3835592623377237,
            "mde_95_50pct_power": 0.3918099237485511,
            "mde_95_80pct_power": 0.5600556435436264,
            "power_detect_0_005": 0.05007166388478346,
        },
    },
}

# train18_test12_step12 exact values at L=1 and L=24 (middle protocol check).
EXPECTED_MIDDLE = {
    "1": {
        "standard_error": 0.2690758523520066,
        "point_difference": -0.2006054467552384,
        "ci_lower": -0.743515159544794,
        "ci_upper": 0.31661606061155073,
        "mde_95_50pct_power": 0.52737897971935,
        "mde_95_80pct_power": 0.7538389305005292,
        "power_detect_0_005": 0.05003955460446846,
    },
    "24": {
        "standard_error": 0.25598773889510207,
        "point_difference": -0.2006054467552384,
        "ci_lower": -0.7245274499949227,
        "ci_upper": 0.2694366072401559,
        "mde_95_50pct_power": 0.5017267487182431,
        "mde_95_80pct_power": 0.71717146530668,
        "power_detect_0_005": 0.05004370280065651,
    },
}

EXPECTED_PRIMARY_TRAIN30 = {
    "bias": 0.004390296293403706,
    "bootstrap_mean_difference": -0.5162776606389334,
    "ci_lower": -1.2494602033739892,
    "ci_upper": 0.11203478790385625,
    "classification": "INCONCLUSIVE",
    "compatible_with_economic_threshold": True,
    "distinguishable_from_zero": False,
    "mde_95_50pct_power": 0.6838444319144195,
    "mde_95_80pct_power": 0.9774916616082062,
    "n_bars": 745,
    "n_bootstrap": 10000,
    "n_periods": 3,
    "n_valid": 10000,
    "point_difference": -0.5206679569323371,
    "power_detect_0_005": 0.05002352468336746,
    "standard_error": 0.3489066316057322,
}

EXPECTED_BLOCK_SUMMARY = {
    "n_protocols": 6,
    "n_rows": 6,
    "n_distinguishable_from_zero": 0,
    "n_inconclusive": 6,
    "n_insufficient_data": 0,
    "n_ci_spanning_economic_threshold": 6,
    "n_mde_95_50pct_power_below_economic_threshold": 0,
    "n_mde_95_80pct_power_below_economic_threshold": 0,
    "n_power_detect_0_005_at_least_0_80": 0,
}

EXPECTED_SUMMARY = {
    "n_protocols": 6,
    "n_protocols_per_block": 6,
    "n_block_lengths": 3,
    "n_block_lengths_inconclusive": 3,
    "n_block_lengths_with_distinguishable_protocols": 0,
    "n_ci_spanning_economic_threshold": 18,
    "n_distinguishable_from_zero": 0,
    "n_inconclusive": 18,
    "n_insufficient_data": 0,
    "n_mde_95_50pct_power_below_economic_threshold": 0,
    "n_mde_95_80pct_power_below_economic_threshold": 0,
    "n_power_detect_0_005_at_least_0_80": 0,
    "n_protocols_per_block": 6,
    "n_rows": 18,
}


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_full_sample_block_length_sensitivity_minimum_effect",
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
    elif isinstance(expected, bool):
        assert isinstance(actual, bool), f"{label}: expected bool"
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"
    elif isinstance(expected, (int, float)):
        assert math.isclose(
            float(actual), float(expected), rel_tol=0, abs_tol=1e-12
        ), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def test_committed_analysis_matches_fresh_computation(fresh):
    committed = json.loads(ANALYSIS_JSON.read_text())
    _assert_json_equal(
        committed, fresh, "committed block-length sensitivity analysis"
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
    assert fresh["preregistration"] == PREREGISTRATION
    assert (SKILLS_DIR / PREREGISTRATION).exists()
    assert fresh["source_measurement"] == INPUT_JSON.name
    input_bytes = INPUT_JSON.read_bytes()
    assert fresh["source_measurement_sha256"] == hashlib.sha256(
        input_bytes
    ).hexdigest()
    assert fresh["source_measurement_bytes"] == len(input_bytes)
    assert fresh["related_analysis"] == {
        "path": RELATED_JSON.name,
        "role": (
            "committed primary 12-bar full-sample minimum-effect analysis; "
            "cross-check only, not an input to the sensitivity computation"
        ),
        "sha256": EXPECTED_RELATED_SHA256,
        "bytes": EXPECTED_RELATED_BYTES,
    }
    assert fresh["window"] == "full"
    assert fresh["primary_block_length"] == PRIMARY_BLOCK
    assert fresh["sensitivity_block_lengths"] == list(SENSITIVITY_BLOCKS)
    assert fresh["confidence"] == 0.95
    assert fresh["z_975"] == Z_975
    assert fresh["z_80"] == Z_80
    assert fresh["economic_threshold_sharpe"] == ECONOMIC_THRESHOLD
    assert fresh["method"]["no_bootstrap_rerun"] is True
    assert "none" in fresh["method"]["multiplicity"]
    assert "not pooled across L" in fresh["method"]["block_length_treatment"]
    assert "not assumed monotone" in fresh["method"][
        "block_length_ordering"
    ]
    assert "cross-check only" in fresh["method"]["l12_cross_check"]
    assert "not economic meaningfulness" in fresh["method"][
        "statistical_vs_economic"
    ]
    assert "percentile" in fresh["method"]["interval_source"]
    assert set(fresh["by_block_length"]) == {
        str(block) for block in SENSITIVITY_BLOCKS
    }
    assert fresh["primary_block"]["role"] == "primary"
    assert fresh["primary_block"]["cross_check"] == {
        "sibling_path": RELATED_JSON.name,
        "matches_sibling": True,
    }
    for block in fresh["by_block_length"].values():
        assert len(block["protocols"]) == 6
    assert len(fresh["notes"]) >= 6


def test_primary_block_matches_committed_sibling(fresh):
    sibling = json.loads(RELATED_JSON.read_text())
    primary = fresh["primary_block"]
    assert primary["block_length"] == PRIMARY_BLOCK
    assert primary["n_protocols"] == 6
    assert primary["role"] == "primary"
    assert primary["cross_check"]["matches_sibling"] is True
    assert set(primary["protocols"]) == EXPECTED_PROTOCOLS
    _assert_json_equal(
        primary["protocols"], sibling["protocols"], "L=12 primary protocols"
    )
    for key, value in sibling["summary"].items():
        assert primary["summary"][key] == value, (
            f"L=12 primary summary mismatch for {key}: "
            f"{primary['summary'][key]!r} != {value!r}"
        )
    assert primary["summary"]["n_rows"] == 6


def test_per_block_entries_are_pinned(fresh):
    for block_length in SENSITIVITY_BLOCKS:
        key = str(block_length)
        block = fresh["by_block_length"][key]
        assert block["block_length"] == block_length
        assert block["n_protocols"] == 6
        assert block["summary"] == EXPECTED_BLOCK_SUMMARY
        assert set(block["protocols"]) == EXPECTED_PROTOCOLS


def test_per_protocol_values_are_pinned_and_internally_consistent(
    fresh, analysis_module
):
    for block_length in SENSITIVITY_BLOCKS:
        key = str(block_length)
        block = fresh["by_block_length"][key]
        for name in (EXPECTED_WIDEST[key], EXPECTED_NARROWEST[key]):
            protocol = block["protocols"][name]
            expected = EXPECTED_EXACT[key][name]
            for field, value in expected.items():
                assert protocol[field] == pytest.approx(value, abs=1e-15), (
                    f"L={key} {name}.{field}: {protocol[field]!r} != "
                    f"{value!r}"
                )
            assert protocol["n_periods"] == {
                "train12_test6_step6": 9,
                "train12_test12_step12": 4,
                "train30_test12_step12": 3,
            }[name]
            assert protocol["n_bars"] == {
                "train12_test6_step6": 1110,
                "train12_test12_step12": 997,
                "train30_test12_step12": 745,
            }[name]
            assert protocol["window"] == "full"
            assert protocol["classification"] == "INCONCLUSIVE"
            assert protocol["distinguishable_from_zero"] is False
            assert protocol["compatible_with_economic_threshold"] is True
            assert protocol["n_valid"] == 10000
            assert protocol["n_bootstrap"] == 10000
            assert protocol["standard_error"] == pytest.approx(
                expected["standard_error"], abs=1e-15
            )
            assert protocol["mde_95_50pct_power"] == pytest.approx(
                Z_975 * protocol["standard_error"], abs=1e-15
            )
            assert protocol["mde_95_80pct_power"] == pytest.approx(
                (Z_975 + Z_80) * protocol["standard_error"], abs=1e-15
            )
            assert protocol["power_detect_0_005"] == pytest.approx(
                analysis_module._power_detect(
                    ECONOMIC_THRESHOLD, protocol["standard_error"]
                ),
                abs=1e-15,
            )
            assert protocol["distinguishable_from_zero"] == (
                protocol["ci_lower"] > 0.0 or protocol["ci_upper"] < 0.0
            )
            assert protocol["compatible_with_economic_threshold"] == (
                protocol["ci_lower"] < ECONOMIC_THRESHOLD
                < protocol["ci_upper"]
            )
            assert protocol["mde_95_50pct_power"] > ECONOMIC_THRESHOLD
            assert protocol["mde_95_80pct_power"] > ECONOMIC_THRESHOLD
            assert protocol["power_detect_0_005"] == pytest.approx(
                0.05, abs=0.002
            )

    for block_length, expected in EXPECTED_MIDDLE.items():
        protocol = fresh["by_block_length"][block_length]["protocols"][
            "train18_test12_step12"
        ]
        for field, value in expected.items():
            assert protocol[field] == pytest.approx(value, abs=1e-15)


def test_primary_l12_values_are_pinned(fresh):
    primary = fresh["primary_block"]["protocols"]["train30_test12_step12"]
    for field, expected in EXPECTED_PRIMARY_TRAIN30.items():
        assert primary[field] == pytest.approx(expected, abs=1e-15)


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY
    assert fresh["summary"]["n_rows"] == 18
    assert fresh["summary"]["n_inconclusive"] == 18
    assert fresh["summary"]["n_distinguishable_from_zero"] == 0
    assert fresh["summary"]["n_ci_spanning_economic_threshold"] == 18
    assert (
        fresh["summary"][
            "n_mde_95_50pct_power_below_economic_threshold"
        ]
        == 0
    )
    assert (
        fresh["summary"][
            "n_mde_95_80pct_power_below_economic_threshold"
        ]
        == 0
    )
    assert fresh["summary"]["n_block_lengths_inconclusive"] == 3
    assert (
        fresh["summary"][
            "n_block_lengths_with_distinguishable_protocols"
        ]
        == 0
    )


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["by_block_length"]["24"]["protocols"][
        EXPECTED_WIDEST["24"]
    ]["mde_95_50pct_power"] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered analysis")


def test_guard_detects_tampered_sensitivity_standard_error(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["protocols"][EXPECTED_WIDEST["24"]]["full"][
        "block_lengths"
    ]["24"]
    old_se = float(block["standard_error"])
    tampered_se = old_se + 1e-9
    block["standard_error"] = tampered_se
    path = tmp_path / "tampered_sensitivity_se.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path, RELATED_JSON, input_name=INPUT_JSON.name
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["by_block_length"]["24"]["protocols"][
        EXPECTED_WIDEST["24"]
    ]["standard_error"] == tampered_se
    assert recomputed["by_block_length"]["24"]["protocols"][
        EXPECTED_WIDEST["24"]
    ]["mde_95_50pct_power"] == pytest.approx(
        Z_975 * tampered_se, abs=1e-15
    )
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered sensitivity standard error",
        )


def test_guard_detects_tampered_sensitivity_lower_bound(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["protocols"][EXPECTED_NARROWEST["1"]]["full"][
        "block_lengths"
    ]["1"]
    old_lower = float(block["lower"])
    block["lower"] = old_lower - 1e-9
    path = tmp_path / "tampered_sensitivity_lower.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path, RELATED_JSON, input_name=INPUT_JSON.name
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["by_block_length"]["1"]["protocols"][
        EXPECTED_NARROWEST["1"]
    ]["ci_lower"] == old_lower - 1e-9
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered sensitivity lower bound",
        )


def test_guard_detects_tampered_sibling_input(
    tmp_path, analysis_module
):
    tampered_sibling = json.loads(RELATED_JSON.read_text())
    block = tampered_sibling["protocols"]["train30_test12_step12"]
    block["standard_error"] += 1e-9
    path = tmp_path / "tampered_sibling.json"
    path.write_text(json.dumps(tampered_sibling))

    with pytest.raises(ValueError):
        analysis_module.analyze(INPUT_JSON, path)


def test_input_hashes_and_bytes_are_pinned():
    input_bytes = INPUT_JSON.read_bytes()
    assert hashlib.sha256(input_bytes).hexdigest() == EXPECTED_INPUT_SHA256
    assert len(input_bytes) == EXPECTED_INPUT_BYTES
    related_bytes = RELATED_JSON.read_bytes()
    assert hashlib.sha256(related_bytes).hexdigest() == (
        EXPECTED_RELATED_SHA256
    )
    assert len(related_bytes) == EXPECTED_RELATED_BYTES
    analysis_bytes = ANALYSIS_JSON.read_bytes()
    assert hashlib.sha256(analysis_bytes).hexdigest() == (
        EXPECTED_ANALYSIS_SHA256
    )
    assert len(analysis_bytes) == EXPECTED_ANALYSIS_BYTES


def test_analysis_does_not_rerun_bootstrap_or_modify_inputs(
    fresh, analysis_module
):
    assert fresh["method"]["no_bootstrap_rerun"] is True
    for block in list(fresh["by_block_length"].values()) + [
        fresh["primary_block"]
    ]:
        for protocol in block["protocols"].values():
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
    input_before = hashlib.sha256(INPUT_JSON.read_bytes()).hexdigest()
    related_before = hashlib.sha256(RELATED_JSON.read_bytes()).hexdigest()
    analysis_module.analyze(INPUT_JSON, RELATED_JSON)
    assert hashlib.sha256(INPUT_JSON.read_bytes()).hexdigest() == input_before
    assert hashlib.sha256(RELATED_JSON.read_bytes()).hexdigest() == (
        related_before
    )
    for block in list(fresh["by_block_length"].values()) + [
        fresh["primary_block"]
    ]:
        for protocol in block["protocols"].values():
            for value in protocol.values():
                assert not isinstance(value, list) or len(value) <= 100