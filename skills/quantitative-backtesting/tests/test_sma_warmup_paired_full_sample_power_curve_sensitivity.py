#!/usr/bin/env python3
"""Regression guard for the full-sample 12-bar power-curve sensitivity.

The guard pins
``WARMUP_SMA_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.json`` to a fresh
computation from the committed paired bootstrap JSON, checks the pre-registered
method, grid, root definitions, and reading rules, cross-checks the 0.005
column and the 12-bar standard errors against the committed minimum-effect
sibling, pins the summary counts, and includes negative controls for tampered
analysis values, tampered primary/ sibling standard errors, point differences,
and interval bounds. It pins all input, sibling, and output hashes/bytes and
asserts that no bootstrap is re-run and that no multiplicity adjustment or
pooling is applied. It is a measurement guard, not a profitability or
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
    / "analyze_sma_warmup_paired_full_sample_power_curve_sensitivity.py"
)
INPUT_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
RELATED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_FULL_SAMPLE_MINIMUM_EFFECT.json"
ANALYSIS_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FULL_SAMPLE_POWER_CURVE_SENSITIVITY.json"
)
PREREGISTRATION = (
    "PREREGISTRATION_SMA_WARMUP_PAIRED_FULL_SAMPLE_POWER_CURVE_"
    "SENSITIVITY.md"
)

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}
POWER_GRID_DELTAS = [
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
]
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
    "38d2a3e51c03759eb1a669b6acb45caa2a05161a234fdc5429dd3fe307afa9f2"
)
EXPECTED_ANALYSIS_BYTES = 20294

EXPECTED_PROTOCOL_VALUES = {
    "train12_test12_step12": {
        "standard_error": 0.2263599700770829,
        "point_difference": -0.013445744054955633,
        "ci_lower": -0.47027303762782746,
        "ci_upper": 0.41696375550965487,
        "classification": "INCONCLUSIVE",
        "n_periods": 4,
        "n_bars": 997,
        "power_at_0_005": 0.05005589224852569,
        "committed_power_detect_0_005": 0.05005589224852569,
        "delta_at_power_0_50": 0.44363224844446186,
        "mde_95_50pct_power": 0.44365738889264666,
        "delta_at_power_0_80": 0.634165969476894,
        "mde_95_80pct_power": 0.6341667461404491,
        "delta_at_power_0_50_minus_committed_mde_50": -2.5140448184801656e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -7.766635551353929e-07,
        "power_monotone_on_grid": True,
    },
    "train12_test6_step6": {
        "standard_error": 0.3360151035279731,
        "point_difference": -0.38419433115141116,
        "ci_lower": -1.0712250034287818,
        "ci_upper": 0.24544989657994612,
        "classification": "INCONCLUSIVE",
        "n_periods": 9,
        "n_bars": 1110,
        "power_at_0_005": 0.050025364431106556,
        "committed_power_detect_0_005": 0.050025364431106556,
        "delta_at_power_0_50": 0.6585401819882333,
        "mde_95_50pct_power": 0.6585775011763247,
        "delta_at_power_0_80": 0.9413737942054514,
        "mde_95_80pct_power": 0.941374947106668,
        "delta_at_power_0_50_minus_committed_mde_50": -3.731918809146695e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -1.1529012166056063e-06,
        "power_monotone_on_grid": True,
    },
    "train18_test12_step12": {
        "standard_error": 0.2684576214271109,
        "point_difference": -0.2006054467552384,
        "ci_lower": -0.7419400486286584,
        "ci_upper": 0.298642256508739,
        "classification": "INCONCLUSIVE",
        "n_periods": 4,
        "n_bars": 995,
        "power_at_0_005": 0.050039736999234086,
        "committed_power_detect_0_005": 0.050039736999234086,
        "delta_at_power_0_50": 0.5261374533898597,
        "mde_95_50pct_power": 0.5261672693724255,
        "delta_at_power_0_80": 0.7521059827751799,
        "mde_95_80pct_power": 0.752106903879961,
        "delta_at_power_0_50_minus_committed_mde_50": -2.9815982565795096e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -9.211047811152895e-07,
        "power_monotone_on_grid": True,
    },
    "train24_test12_step12": {
        "standard_error": 0.22953264669448245,
        "point_difference": -0.06233449281597923,
        "ci_lower": -0.5418296686192943,
        "ci_upper": 0.3619359167326171,
        "classification": "INCONCLUSIVE",
        "n_periods": 3,
        "n_bars": 747,
        "power_at_0_005": 0.0500543577535727,
        "committed_power_detect_0_005": 0.0500543577535727,
        "delta_at_power_0_50": 0.44985022797893875,
        "mde_95_50pct_power": 0.44987572079734217,
        "delta_at_power_0_80": 0.6430544825042841,
        "mde_95_80pct_power": 0.6430552700536084,
        "delta_at_power_0_50_minus_committed_mde_50": -2.549281840341644e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -7.875493243103548e-07,
        "power_monotone_on_grid": True,
    },
    "train30_test12_step12": {
        "standard_error": 0.3489066316057322,
        "point_difference": -0.5206679569323371,
        "ci_lower": -1.2494602033739892,
        "ci_upper": 0.11203478790385625,
        "classification": "INCONCLUSIVE",
        "n_periods": 3,
        "n_bars": 745,
        "power_at_0_005": 0.05002352468336746,
        "committed_power_detect_0_005": 0.05002352468336746,
        "delta_at_power_0_50": 0.6838056809413993,
        "mde_95_50pct_power": 0.6838444319144195,
        "delta_at_power_0_80": 0.9774904644748752,
        "mde_95_80pct_power": 0.9774916616082062,
        "delta_at_power_0_50_minus_committed_mde_50": -3.8750973020196255e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -1.1971333310212273e-06,
        "power_monotone_on_grid": True,
    },
    "train36_test12_step12": {
        "standard_error": 0.3052518270161915,
        "point_difference": -0.08679282081810558,
        "ci_lower": -0.7278015656427538,
        "ci_upper": 0.47279919411453664,
        "classification": "INCONCLUSIVE",
        "n_periods": 2,
        "n_bars": 498,
        "power_at_0_005": 0.05003073460296864,
        "committed_power_detect_0_005": 0.05003073460296864,
        "delta_at_power_0_50": 0.5982486846718447,
        "mde_95_50pct_power": 0.598282587166786,
        "delta_at_power_0_80": 0.8551879590211817,
        "mde_95_80pct_power": 0.8551890063705389,
        "delta_at_power_0_50_minus_committed_mde_50": -3.390249494128472e-05,
        "delta_at_power_0_80_minus_committed_mde_80": -1.047349357130578e-06,
        "power_monotone_on_grid": True,
    },
}

EXPECTED_SUMMARY = {
    "max_abs_delta_at_power_0_50_minus_committed_mde_50": 3.8750973020196255e-05,
    "max_abs_delta_at_power_0_80_minus_committed_mde_80": 1.1971333310212273e-06,
    "max_delta_at_power_0_50": 0.6838056809413993,
    "max_delta_at_power_0_80": 0.9774904644748752,
    "min_delta_at_power_0_50": 0.44363224844446186,
    "min_delta_at_power_0_80": 0.634165969476894,
    "n_grid_deltas": 12,
    "n_protocols": 6,
    "n_protocols_delta_at_power_0_50_below_economic_threshold": 0,
    "n_protocols_delta_at_power_0_80_below_economic_threshold": 0,
    "n_protocols_power_at_0_005_at_least_0_80": 0,
    "n_protocols_power_at_0_005_matches_committed": 6,
    "n_protocols_power_monotone_on_grid": 6,
    "n_rows": 72,
    "no_pooling_or_multiplicity": True,
}


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_full_sample_power_curve_sensitivity",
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
        committed, fresh, "committed power-curve sensitivity analysis"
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
    assert output.read_bytes() == ANALYSIS_JSON.read_bytes()
    _assert_json_equal(
        json.loads(output.read_text()),
        json.loads(ANALYSIS_JSON.read_text()),
        "CLI output",
    )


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
            "cross-check only, not an input to the power computation"
        ),
        "sha256": EXPECTED_RELATED_SHA256,
        "bytes": EXPECTED_RELATED_BYTES,
    }
    assert fresh["window"] == "full"
    assert fresh["primary_block_length"] == 12
    assert fresh["confidence"] == 0.95
    assert fresh["z_975"] == Z_975
    assert fresh["z_80"] == Z_80
    assert fresh["economic_threshold_sharpe"] == ECONOMIC_THRESHOLD
    assert fresh["power_grid_deltas"] == POWER_GRID_DELTAS
    method = fresh["method"]
    assert method["no_bootstrap_rerun"] is True
    assert method["no_bootstrap_power_simulation"] is True
    assert "none" in method["multiplicity"]
    assert "none" in method["pooling"]
    assert "deterministic bisection" in method["delta_at_power_0_50_definition"]
    assert "deterministic bisection" in method["delta_at_power_0_80_definition"]
    assert "z_975 * standard_error" in method["mde_95_50pct_power_reference"]
    assert "(z_975 + z_80) * standard_error" in method[
        "mde_95_80pct_power_reference"
    ]
    assert "strictly increasing" in method["monotonicity"]
    assert "descriptive curve" in method["grid_interpretation"]
    assert "not economic meaningfulness" in method["statistical_vs_economic"]
    assert "Phi(delta/se - z_975)" in method["power_formula"]
    assert len(fresh["notes"]) >= 6
    for curve in (
        fresh["power_at_0_50_threshold_curve"],
        fresh["power_at_0_80_threshold_curve"],
    ):
        assert len(curve) == 6
        for entry in curve:
            assert set(entry) == {
                "protocol",
                "delta_at_power",
                "committed_mde",
                "difference",
            }


def test_protocols_and_grid_are_pinned(fresh):
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert fresh["summary"]["n_protocols"] == 6
    assert fresh["summary"]["n_grid_deltas"] == 12
    assert fresh["summary"]["n_rows"] == 72
    for name, row in fresh["protocols"].items():
        assert len(row["power_grid"]) == 12
        assert [entry["delta"] for entry in row["power_grid"]] == (
            POWER_GRID_DELTAS
        )
        assert row["power_monotone_on_grid"] is True
        assert row["power_at_0_005_matches_committed"] is True
        assert row["power_at_0_80_threshold_curve"] == {
            "delta_at_power_0_50": row["delta_at_power_0_50"],
            "delta_at_power_0_80": row["delta_at_power_0_80"],
            "mde_95_50pct_power": row["mde_95_50pct_power"],
            "mde_95_80pct_power": row["mde_95_80pct_power"],
        }
    assert [entry["protocol"] for entry in fresh["power_at_0_50_threshold_curve"]] == sorted(
        EXPECTED_PROTOCOLS
    )
    assert [entry["protocol"] for entry in fresh["power_at_0_80_threshold_curve"]] == sorted(
        EXPECTED_PROTOCOLS
    )


def test_0_005_column_matches_committed_primary(fresh, analysis_module):
    primary = json.loads(RELATED_JSON.read_text())
    for name, expected in EXPECTED_PROTOCOL_VALUES.items():
        row = fresh["protocols"][name]
        reference = primary["protocols"][name]
        assert row["standard_error"] == pytest.approx(
            reference["standard_error"], abs=1e-15
        )
        assert row["point_difference"] == pytest.approx(
            reference["point_difference"], abs=1e-15
        )
        assert row["ci_lower"] == pytest.approx(
            reference["ci_lower"], abs=1e-15
        )
        assert row["ci_upper"] == pytest.approx(
            reference["ci_upper"], abs=1e-15
        )
        assert row["classification"] == reference["classification"]
        assert row["power_at_0_005"] == pytest.approx(
            reference["power_detect_0_005"], abs=1e-12
        )
        assert row["power_at_0_005"] == pytest.approx(
            analysis_module._power(
                ECONOMIC_THRESHOLD, row["standard_error"]
            ),
            abs=1e-15,
        )
        assert row["power_at_0_005_matches_committed"] is True
        assert row["power_at_0_005"] == pytest.approx(
            expected["power_at_0_005"], abs=1e-15
        )
        assert row["committed_power_detect_0_005"] == pytest.approx(
            expected["committed_power_detect_0_005"], abs=1e-15
        )


def test_threshold_roots_are_near_committed_mdes(fresh):
    for name, expected in EXPECTED_PROTOCOL_VALUES.items():
        row = fresh["protocols"][name]
        assert row["delta_at_power_0_50"] == pytest.approx(
            expected["delta_at_power_0_50"], abs=1e-15
        )
        assert row["mde_95_50pct_power"] == pytest.approx(
            expected["mde_95_50pct_power"], abs=1e-15
        )
        assert row["delta_at_power_0_80"] == pytest.approx(
            expected["delta_at_power_0_80"], abs=1e-15
        )
        assert row["mde_95_80pct_power"] == pytest.approx(
            expected["mde_95_80pct_power"], abs=1e-15
        )
        assert row["delta_at_power_0_50_minus_committed_mde_50"] == (
            pytest.approx(
                expected["delta_at_power_0_50_minus_committed_mde_50"],
                abs=1e-18,
            )
        )
        assert row["delta_at_power_0_80_minus_committed_mde_80"] == (
            pytest.approx(
                expected["delta_at_power_0_80_minus_committed_mde_80"],
                abs=1e-18,
            )
        )
        assert abs(
            row["delta_at_power_0_50"] - row["mde_95_50pct_power"]
        ) < 1e-4
        assert abs(
            row["delta_at_power_0_80"] - row["mde_95_80pct_power"]
        ) < 1e-5
        assert row["delta_at_power_0_50"] < row["mde_95_50pct_power"]
        assert row["delta_at_power_0_80"] < row["mde_95_80pct_power"]
        assert row["delta_at_power_0_50"] > ECONOMIC_THRESHOLD
        assert row["delta_at_power_0_80"] > ECONOMIC_THRESHOLD
        assert row["mde_95_50pct_power"] == pytest.approx(
            Z_975 * row["standard_error"], abs=1e-15
        )
        assert row["mde_95_80pct_power"] == pytest.approx(
            (Z_975 + Z_80) * row["standard_error"], abs=1e-15
        )


def analysis_module_power(standard_error, delta):
    return 0.5 * (
        1.0
        + math.erf(
            (delta / standard_error - Z_975) / math.sqrt(2.0)
        )
    ) + 0.5 * (
        1.0
        + math.erf(
            (-delta / standard_error - Z_975) / math.sqrt(2.0)
        )
    )


def test_power_is_strictly_monotone_on_grid(fresh):
    for name, row in fresh["protocols"].items():
        powers = [entry["power"] for entry in row["power_grid"]]
        assert all(
            powers[index] < powers[index + 1]
            for index in range(len(powers) - 1)
        )
        assert row["power_monotone_on_grid"] is True
        assert row["power_grid"][0]["delta"] == 0.001
        assert row["power_grid"][-1]["delta"] == 1.00
        assert row["power_grid"][2]["delta"] == 0.005
        assert row["power_grid"][2]["power"] == pytest.approx(
            row["power_at_0_005"], abs=1e-15
        )
        assert row["power_grid"][0]["power"] == pytest.approx(
            analysis_module_power(row["standard_error"], 0.001), abs=1e-15
        )
        assert row["power_grid"][-1]["power"] == pytest.approx(
            analysis_module_power(row["standard_error"], 1.00), abs=1e-15
        )
        assert row["power_grid"][0]["power"] < 0.051
        assert row["power_grid"][-1]["power"] > 0.80


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY
    assert fresh["summary"]["n_rows"] == 72
    assert fresh["summary"]["n_protocols_power_monotone_on_grid"] == 6
    assert fresh["summary"]["n_protocols_power_at_0_005_matches_committed"] == 6
    assert (
        fresh["summary"][
            "n_protocols_delta_at_power_0_50_below_economic_threshold"
        ]
        == 0
    )
    assert (
        fresh["summary"][
            "n_protocols_delta_at_power_0_80_below_economic_threshold"
        ]
        == 0
    )
    assert (
        fresh["summary"]["n_protocols_power_at_0_005_at_least_0_80"] == 0
    )
    assert fresh["summary"]["no_pooling_or_multiplicity"] is True


def test_guard_detects_tampered_analysis(fresh):
    tampered_power = json.loads(json.dumps(fresh))
    tampered_power["protocols"]["train12_test12_step12"]["power_grid"][3][
        "power"
    ] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_power, fresh, "tampered power-grid analysis"
        )

    tampered_root = json.loads(json.dumps(fresh))
    tampered_root["protocols"]["train30_test12_step12"][
        "delta_at_power_0_80"
    ] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_root, fresh, "tampered 0.80 root"
        )

    tampered_curve = json.loads(json.dumps(fresh))
    tampered_curve["power_at_0_80_threshold_curve"][0]["difference"] = 0.0
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_curve, fresh, "tampered threshold-curve difference"
        )


def test_guard_detects_tampered_source_primary_standard_error(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["protocols"]["train12_test12_step12"]["full"][
        "block_lengths"
    ]["12"]
    old_se = float(block["standard_error"])
    block["standard_error"] = old_se + 1e-9
    path = tmp_path / "tampered_primary_se.json"
    path.write_text(json.dumps(tampered_source))

    with pytest.raises(ValueError):
        analysis_module.analyze(path, RELATED_JSON)


def test_guard_detects_tampered_source_point_difference(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    tampered_source["protocols"]["train30_test12_step12"]["full"][
        "point_difference"
    ] += 1e-9
    path = tmp_path / "tampered_point_difference.json"
    path.write_text(json.dumps(tampered_source))

    with pytest.raises(ValueError):
        analysis_module.analyze(path, RELATED_JSON)


def test_guard_detects_tampered_source_interval_bound(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["protocols"]["train12_test6_step6"]["full"][
        "block_lengths"
    ]["12"]
    old_lower = float(block["lower"])
    block["lower"] = old_lower - 1e-9
    path = tmp_path / "tampered_primary_lower.json"
    path.write_text(json.dumps(tampered_source))

    with pytest.raises(ValueError):
        analysis_module.analyze(path, RELATED_JSON)


def test_guard_detects_tampered_sibling_standard_error(
    tmp_path, analysis_module
):
    tampered_sibling = json.loads(RELATED_JSON.read_text())
    tampered_sibling["protocols"]["train36_test12_step12"][
        "standard_error"
    ] += 1e-9
    path = tmp_path / "tampered_sibling_se.json"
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
    assert fresh["method"]["no_bootstrap_power_simulation"] is True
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
        for entry in protocol["power_grid"]:
            assert set(entry) == {"delta", "power"}
    source = ANALYSIS_SCRIPT.read_text()
    assert "default_rng" not in source
    assert "np.random" not in source
    assert "def bootstrap" not in source
    input_before = hashlib.sha256(INPUT_JSON.read_bytes()).hexdigest()
    related_before = hashlib.sha256(RELATED_JSON.read_bytes()).hexdigest()
    analysis_module.analyze(INPUT_JSON, RELATED_JSON)
    assert hashlib.sha256(INPUT_JSON.read_bytes()).hexdigest() == input_before
    assert hashlib.sha256(RELATED_JSON.read_bytes()).hexdigest() == (
        related_before
    )
    for protocol in fresh["protocols"].values():
        assert len(protocol["power_grid"]) == 12
        assert len(protocol["power_at_0_80_threshold_curve"]) == 4
    for curve in (
        fresh["power_at_0_50_threshold_curve"],
        fresh["power_at_0_80_threshold_curve"],
    ):
        assert len(curve) == 6
        for entry in curve:
            assert set(entry) == {
                "protocol",
                "delta_at_power",
                "committed_mde",
                "difference",
            }
            assert entry["difference"] == pytest.approx(
                entry["delta_at_power"] - entry["committed_mde"], abs=1e-18
            )