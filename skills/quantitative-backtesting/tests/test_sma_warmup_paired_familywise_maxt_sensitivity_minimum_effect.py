#!/usr/bin/env python3
"""Regression guard for the family-wise max-t sensitivity (L=1/6/24) analysis.

The guard pins
``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_SENSITIVITY_MINIMUM_EFFECT.json`` to a fresh
computation from the committed family-wise max-t bootstrap JSON, checks the
pre-registered method and reading rules, pins the per-protocol simultaneous
intervals, adjusted p-values, minimum detectable differences, and approximate
power for L=1/6/24, cross-checks the committed 12-bar primary analysis, and
includes negative controls for tampered analysis, sensitivity critical values,
sensitivity standard errors, related inputs, and the primary cross-check. It
pins all input and output hashes/bytes and asserts that no bootstrap is re-run.
It is a measurement guard, not a profitability or production-readiness claim.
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
    / "analyze_sma_warmup_paired_familywise_maxt_sensitivity_minimum_effect.py"
)
INPUT_JSON = (
    SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_BOOTSTRAP.json"
)
RELATED_JSON = (
    SKILLS_DIR / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json"
)
ANALYSIS_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_SENSITIVITY_MINIMUM_EFFECT.json"
)
PREREGISTRATION = (
    SKILLS_DIR
    / "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_"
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
Z_80 = 0.8416212335729143
ECONOMIC_THRESHOLD = 0.005
EXACT_PRIMARY_CRITICAL_VALUE = 2.7022011904205048
EXACT_PRIMARY_GLOBAL_ADJUSTED_P = 0.5708429157084292

# Per-block critical values, global adjusted p-values, Monte Carlo resolution,
# and classification from the committed family-wise max-t bootstrap.
EXPECTED_BLOCKS = {
    "1": {
        "critical_value": 2.6437787303737723,
        "global_adjusted_p": 0.5225477452254774,
        "classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
        "resolution": 9.999000099990002e-05,
    },
    "6": {
        "critical_value": 2.65799558109647,
        "global_adjusted_p": 0.5046495350464953,
        "classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
        "resolution": 9.999000099990002e-05,
    },
    "24": {
        "critical_value": 2.7077967945067023,
        "global_adjusted_p": 0.5046495350464953,
        "classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
        "resolution": 9.999000099990002e-05,
    },
}

# Exact pins for the widest and narrowest standard errors at each block length.
EXPECTED_WIDEST = {
    "1": "train12_test6_step6",
    "6": "train12_test6_step6",
    "24": "train30_test12_step12",
}
EXPECTED_NARROWEST = {
    "1": "train12_test12_step12",
    "6": "train12_test12_step12",
    "24": "train12_test12_step12",
}
EXPECTED_EXACT = {
    "1": {
        "train12_test6_step6": {
            "train_months": 12,
            "test_months": 6,
            "step_months": 6,
            "window": "full",
            "n_periods": 9,
            "n_bars": 1110,
            "point_difference": -0.38419433115141116,
            "standard_error": 0.35732581203855723,
            "adjusted_p": 0.8578142185781422,
            "ci_lower": -1.3288847128324852,
            "ci_upper": 0.5604960505296628,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.944690381681074,
            "mde_sim_95_80pct_power": 1.2454233723964079,
            "power_sim_0_005": 0.008204892375881678,
        },
        "train30_test12_step12": {
            "train_months": 30,
            "test_months": 12,
            "step_months": 12,
            "window": "full",
            "n_periods": 3,
            "n_bars": 745,
            "point_difference": -0.5206679569323371,
            "standard_error": 0.3322302348125128,
            "adjusted_p": 0.5225477452254774,
            "ci_lower": -1.3990111853167426,
            "ci_upper": 0.35767527145206823,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.8783432283844054,
            "mde_sim_95_80pct_power": 1.1579552484375313,
            "power_sim_0_005": 0.008205875324590106,
        },
        "train12_test12_step12": {
            "train_months": 12,
            "test_months": 12,
            "step_months": 12,
            "window": "full",
            "n_periods": 4,
            "n_bars": 997,
            "point_difference": -0.013445744054955633,
            "standard_error": 0.24306519782039815,
            "adjusted_p": 1.0,
            "ci_lower": -0.6560563441466176,
            "ci_upper": 0.6291648560367065,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.642610600091662,
            "mde_sim_95_80pct_power": 0.84717943171991,
            "power_sim_0_005": 0.008212172787991967,
        },
    },
    "6": {
        "train12_test6_step6": {
            "train_months": 12,
            "test_months": 6,
            "step_months": 6,
            "window": "full",
            "n_periods": 9,
            "n_bars": 1110,
            "point_difference": -0.38419433115141116,
            "standard_error": 0.3329276638500244,
            "adjusted_p": 0.8148185181481852,
            "ci_lower": -1.2691145904895471,
            "ci_upper": 0.5007259281867249,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.884920259338136,
            "mde_sim_95_80pct_power": 1.165119250478142,
            "power_sim_0_005": 0.007867684434856923,
        },
        "train12_test12_step12": {
            "train_months": 12,
            "test_months": 12,
            "step_months": 12,
            "window": "full",
            "n_periods": 4,
            "n_bars": 997,
            "point_difference": -0.013445744054955633,
            "standard_error": 0.22184122238761236,
            "adjusted_p": 1.0,
            "ci_lower": -0.6030987328662687,
            "ci_upper": 0.5762072447563573,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.589652988811313,
            "mde_sim_95_80pct_power": 0.7763592720544985,
            "power_sim_0_005": 0.007876441705530923,
        },
    },
    "24": {
        "train30_test12_step12": {
            "train_months": 30,
            "test_months": 12,
            "step_months": 12,
            "window": "full",
            "n_periods": 3,
            "n_bars": 745,
            "point_difference": -0.5206679569323371,
            "standard_error": 0.3329554527593028,
            "adjusted_p": 0.5046495350464953,
            "ci_lower": -1.422243664627505,
            "ci_upper": 0.3809077507628307,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.9015757076951678,
            "mde_sim_95_80pct_power": 1.1817980865712805,
            "power_sim_0_005": 0.006779379110291972,
        },
        "train12_test12_step12": {
            "train_months": 12,
            "test_months": 12,
            "step_months": 12,
            "window": "full",
            "n_periods": 4,
            "n_bars": 997,
            "point_difference": -0.013445744054955633,
            "standard_error": 0.19990669565313338,
            "adjusted_p": 1.0,
            "ci_lower": -0.5547524537449371,
            "ci_upper": 0.5278609656350259,
            "classification": "INCONCLUSIVE",
            "distinguishable_from_zero": False,
            "compatible_with_economic_threshold": True,
            "mde_sim_95_50pct_power": 0.5413067096899815,
            "mde_sim_95_80pct_power": 0.7095524294850567,
            "power_sim_0_005": 0.006790436159423929,
        },
    },
}

EXPECTED_RELATED_ANALYSIS = {
    "bytes": 9117,
    "path": "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_MINIMUM_EFFECT.json",
    "role": (
        "committed primary 12-bar family-wise minimum-effect analysis; "
        "cross-check only, not an input to the sensitivity computation"
    ),
    "sha256": (
        "7ec2d6051baa5b9a4bac0b3d340ef8b48aa4ec60ffdea3b8d2936cbffea3e23b"
    ),
}
# The committed family-wise bootstrap input must remain unchanged.
EXPECTED_INPUT_SHA256 = (
    "053b0e4eb60128a7add90e228699e40cff355a5bb5c15de68e2503798c84fa36"
)
EXPECTED_INPUT_BYTES = 33958
EXPECTED_ANALYSIS_SHA256 = (
    "08c97a04fcbda232e737b33433fb9d89f3de46901470ee8968dd91cc9e457f1b"
)
EXPECTED_ANALYSIS_BYTES = 19706

EXPECTED_SUMMARY = {
    "n_block_lengths": 3,
    "n_protocols_per_block": 6,
    "n_rows": 18,
    "n_inconclusive": 18,
    "n_distinguishable_from_zero": 0,
    "n_ci_spanning_economic_threshold": 18,
    "n_mde_sim_95_50pct_power_below_economic_threshold": 0,
    "n_mde_sim_95_80pct_power_below_economic_threshold": 0,
    "n_power_sim_0_005_at_least_0_80": 0,
    "n_block_lengths_inconclusive": 3,
    "n_block_lengths_with_distinguishable_protocols": 0,
}


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_familywise_maxt_sensitivity_minimum_effect",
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
        committed, fresh, "committed sensitivity minimum-effect analysis"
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
    assert fresh["sensitivity_block_lengths"] == list(SENSITIVITY_BLOCKS)
    assert fresh["confidence"] == 0.95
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
    assert "does not pool" in fresh["method"]["relationship_to_primary_analysis"]
    assert "Phi(" in fresh["method"]["power_sim_0_005"]
    assert "committed" in fresh["method"]["mde_sim_95_50pct_power"]
    assert set(fresh["by_block_length"]) == {
        str(block) for block in SENSITIVITY_BLOCKS
    }
    for block in fresh["by_block_length"].values():
        assert len(block["protocols"]) == 6
    assert len(fresh["notes"]) >= 6


def test_per_block_entries_are_pinned(fresh):
    familywise = json.loads(INPUT_JSON.read_text())
    for block_length in SENSITIVITY_BLOCKS:
        key = str(block_length)
        block = fresh["by_block_length"][key]
        source = familywise["family_wise"]["sensitivity"][key]
        expected = EXPECTED_BLOCKS[key]
        assert block["block_length"] == block_length
        assert block["simultaneous_critical_value"] == pytest.approx(
            expected["critical_value"], abs=1e-15
        )
        assert block["global_adjusted_p"] == pytest.approx(
            expected["global_adjusted_p"], abs=1e-15
        )
        assert block["family_wise_classification"] == expected[
            "classification"
        ]
        assert block["distinguishable_protocols"] == expected[
            "distinguishable_protocols"
        ]
        assert block["monte_carlo_resolution"] == pytest.approx(
            expected["resolution"], abs=1e-18
        )
        assert block["n_protocols"] == 6
        assert block["n_inconclusive"] == 6
        assert block["n_distinguishable_from_zero"] == 0
        assert block["n_ci_spanning_economic_threshold"] == 6
        assert (
            block["n_mde_sim_95_50pct_power_below_economic_threshold"] == 0
        )
        assert (
            block["n_mde_sim_95_80pct_power_below_economic_threshold"] == 0
        )
        assert block["n_power_sim_0_005_at_least_0_80"] == 0
        assert source["family_wise_classification"] == expected[
            "classification"
        ]
        assert source["distinguishable_protocols"] == expected[
            "distinguishable_protocols"
        ]


def test_per_protocol_values_are_pinned_and_internally_consistent(
    fresh, analysis_module
):
    familywise = json.loads(INPUT_JSON.read_text())
    for block_length in SENSITIVITY_BLOCKS:
        key = str(block_length)
        block = familywise["family_wise"]["sensitivity"][key]
        c = float(block["simultaneous_critical_value"])
        se_map = block["per_protocol_standard_errors"]
        point_map = block["per_protocol_point_differences"]
        adjusted_p_map = block["per_protocol_adjusted_p"]
        assert set(fresh["by_block_length"][key]["protocols"]) == (
            EXPECTED_PROTOCOLS
        )
        for name, protocol in fresh["by_block_length"][key][
            "protocols"
        ].items():
            source_protocol = familywise["protocols"][name]["full"]
            se = float(se_map[name])
            point = float(point_map[name])
            lower = point - c * se
            upper = point + c * se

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
            assert protocol["n_bars"] == source_protocol["n_bars"]
            assert protocol["n_periods"] == source_protocol["n_periods"]
            assert protocol["point_difference"] == pytest.approx(
                point, abs=1e-15
            )
            assert protocol["standard_error"] == pytest.approx(
                se, abs=1e-15
            )
            assert protocol["simultaneous_critical_value"] == pytest.approx(
                c, abs=1e-15
            )
            assert protocol["adjusted_p"] == pytest.approx(
                float(adjusted_p_map[name]), abs=1e-15
            )
            assert protocol["ci_lower"] == pytest.approx(
                lower, abs=1e-12
            )
            assert protocol["ci_upper"] == pytest.approx(
                upper, abs=1e-12
            )
            assert protocol["classification"] == EXPECTED_BLOCKS[key][
                "classification"
            ]
            assert protocol["distinguishable_from_zero"] is False
            assert protocol["distinguishable_from_zero"] == (
                lower > 0.0 or upper < 0.0
            )
            assert (
                protocol["compatible_with_economic_threshold"] is True
            )
            assert protocol["mde_sim_95_50pct_power"] == pytest.approx(
                c * se, abs=1e-15
            )
            assert protocol["mde_sim_95_80pct_power"] == pytest.approx(
                (c + Z_80) * se, abs=1e-15
            )
            assert protocol["power_sim_0_005"] == pytest.approx(
                analysis_module._power_sim(
                    ECONOMIC_THRESHOLD, c, se
                ),
                abs=1e-15,
            )
            assert protocol["power_sim_0_005"] < 0.01
            assert protocol["mde_sim_95_50pct_power"] > ECONOMIC_THRESHOLD
            assert protocol["mde_sim_95_80pct_power"] > ECONOMIC_THRESHOLD
            assert protocol["n_periods"] == source_protocol["n_periods"]

        widest_name = EXPECTED_WIDEST[key]
        narrowest_name = EXPECTED_NARROWEST[key]
        exact = fresh["by_block_length"][key]["protocols"][widest_name]
        expected_exact = EXPECTED_EXACT[key][widest_name]
        for field, expected in expected_exact.items():
            assert exact[field] == pytest.approx(expected, abs=1e-15)
        narrow = fresh["by_block_length"][key]["protocols"][narrowest_name]
        expected_narrow = EXPECTED_EXACT[key][narrowest_name]
        for field, expected in expected_narrow.items():
            assert narrow[field] == pytest.approx(expected, abs=1e-15)

        widest_se = max(
            fresh["by_block_length"][key]["protocols"].items(),
            key=lambda item: item[1]["standard_error"],
        )[0]
        narrowest_se = min(
            fresh["by_block_length"][key]["protocols"].items(),
            key=lambda item: item[1]["standard_error"],
        )[0]
        assert widest_se == widest_name
        assert narrowest_se == narrowest_name


def test_primary_cross_check_matches_committed_sibling(fresh):
    familywise = json.loads(INPUT_JSON.read_text())
    related = json.loads(RELATED_JSON.read_text())
    primary = familywise["family_wise"]["primary"]
    assert primary["block_length"] == 12
    assert primary["simultaneous_critical_value"] == (
        EXACT_PRIMARY_CRITICAL_VALUE
    )
    assert primary["global_adjusted_p"] == (
        EXACT_PRIMARY_GLOBAL_ADJUSTED_P
    )
    assert primary["family_wise_classification"] == "INCONCLUSIVE"
    assert primary["distinguishable_protocols"] == []
    assert related["family_wise_classification"] == "INCONCLUSIVE"
    assert related["distinguishable_protocols"] == []
    assert related["primary_block_length"] == 12
    assert related["simultaneous_critical_value"] == (
        EXACT_PRIMARY_CRITICAL_VALUE
    )
    for name, reference in related["protocols"].items():
        assert reference["standard_error"] == pytest.approx(
            float(primary["per_protocol_standard_errors"][name]),
            abs=1e-15,
        )
        assert reference["point_difference"] == pytest.approx(
            float(primary["per_protocol_point_differences"][name]),
            abs=1e-15,
        )
        assert reference["classification"] == "INCONCLUSIVE"


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY
    assert fresh["summary"]["n_rows"] == 18
    assert fresh["summary"]["n_inconclusive"] == 18
    assert fresh["summary"]["n_distinguishable_from_zero"] == 0
    assert fresh["summary"]["n_ci_spanning_economic_threshold"] == 18
    assert (
        fresh["summary"][
            "n_mde_sim_95_50pct_power_below_economic_threshold"
        ]
        == 0
    )
    assert (
        fresh["summary"][
            "n_mde_sim_95_80pct_power_below_economic_threshold"
        ]
        == 0
    )


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["by_block_length"]["1"]["protocols"][EXPECTED_WIDEST["1"]][
        "mde_sim_95_50pct_power"
    ] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered analysis")


def test_guard_detects_tampered_sensitivity_critical_value(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    critical = tampered_source["family_wise"]["sensitivity"]["6"][
        "simultaneous_critical_value"
    ]
    new_critical = critical + 1e-9
    tampered_source["family_wise"]["sensitivity"]["6"][
        "simultaneous_critical_value"
    ] = new_critical
    path = tmp_path / "tampered_sensitivity.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path,
        RELATED_JSON,
        input_name=INPUT_JSON.name,
        related_name=RELATED_JSON.name,
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["by_block_length"]["6"][
        "simultaneous_critical_value"
    ] == new_critical
    assert recomputed["by_block_length"]["6"]["protocols"][
        EXPECTED_WIDEST["6"]
    ]["mde_sim_95_50pct_power"] == pytest.approx(
        new_critical
        * EXPECTED_EXACT["6"][EXPECTED_WIDEST["6"]]["standard_error"],
        abs=1e-15,
    )
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered sensitivity critical value",
        )


def test_guard_detects_tampered_sensitivity_standard_error(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    block = tampered_source["family_wise"]["sensitivity"]["24"]
    name = EXPECTED_WIDEST["24"]
    old_se = float(block["per_protocol_standard_errors"][name])
    tampered_se = old_se + 1e-9
    block["per_protocol_standard_errors"][name] = tampered_se
    path = tmp_path / "tampered_sensitivity_se.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(
        path,
        RELATED_JSON,
        input_name=INPUT_JSON.name,
        related_name=RELATED_JSON.name,
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())
    assert recomputed["by_block_length"]["24"]["protocols"][
        EXPECTED_WIDEST["24"]
    ]["standard_error"] == tampered_se
    assert recomputed["by_block_length"]["24"]["protocols"][
        EXPECTED_WIDEST["24"]
    ]["mde_sim_95_50pct_power"] == pytest.approx(
        EXPECTED_BLOCKS["24"]["critical_value"] * tampered_se, abs=1e-15
    )
    with pytest.raises(AssertionError):
        _assert_json_equal(
            recomputed,
            json.loads(ANALYSIS_JSON.read_text()),
            "tampered sensitivity standard error",
        )


def test_guard_detects_tampered_related_input(
    tmp_path, analysis_module
):
    tampered_related = json.loads(RELATED_JSON.read_text())
    block = tampered_related["protocols"]["train30_test12_step12"]
    old_se = block["standard_error"]
    block["standard_error"] = old_se + 1e-9
    path = tmp_path / "tampered_related.json"
    path.write_text(json.dumps(tampered_related))

    with pytest.raises(ValueError):
        analysis_module.analyze(
            INPUT_JSON,
            path,
            input_name=INPUT_JSON.name,
            related_name=RELATED_JSON.name,
        )


def test_guard_detects_tampered_primary_cross_check(
    tmp_path, analysis_module
):
    tampered_source = json.loads(INPUT_JSON.read_text())
    primary = tampered_source["family_wise"]["primary"]
    primary["per_protocol_standard_errors"][
        "train30_test12_step12"
    ] += 1e-9
    path = tmp_path / "tampered_primary.json"
    path.write_text(json.dumps(tampered_source))

    with pytest.raises(ValueError):
        analysis_module.analyze(
            path,
            RELATED_JSON,
            input_name=INPUT_JSON.name,
            related_name=RELATED_JSON.name,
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


def test_analysis_does_not_rerun_bootstrap_or_modify_inputs(
    fresh, analysis_module
):
    assert fresh["method"]["no_bootstrap_rerun"] is True
    for block in fresh["by_block_length"].values():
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
    assert hashlib.sha256(RELATED_JSON.read_bytes()).hexdigest() == related_before
    for protocol in fresh["by_block_length"]["1"]["protocols"].values():
        for value in protocol.values():
            assert not isinstance(value, list) or len(value) <= 100