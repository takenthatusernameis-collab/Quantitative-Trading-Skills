#!/usr/bin/env python3
"""Regression guard for the tail-window family-wise max-t bootstrap.

The guard pins
``WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW_BOOTSTRAP.json`` to a fresh
in-memory build of
``scripts/measure_sma_warmup_paired_familywise_maxt_tail_window.py``, reconciles
the per-protocol point differences, standard errors, and unadjusted percentile
intervals with the committed tail-window artifact, pins the primary and sensitivity
max-t results, and includes negative controls for tampered analysis values and
input hashes. It is a measurement guard, not a profitability or
production-readiness claim.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
ANALYSIS_SCRIPT = (
    SKILLS_DIR
    / "scripts"
    / "measure_sma_warmup_paired_familywise_maxt_tail_window.py"
)
OUTPUT_JSON = (
    SKILLS_DIR
    / "WARMUP_SMA_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW_BOOTSTRAP.json"
)
TAIL_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json"
SOURCE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
PREREGISTRATION = (
    SKILLS_DIR
    / "PREREGISTRATION_SMA_WARMUP_PAIRED_FAMILYWISE_MAXT_TAIL_WINDOW.md"
)

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}

# (point_difference, standard_error, adjusted_p, simultaneous_lower,
#  simultaneous_upper, classification) at the primary 12-bar block length.
EXPECTED_PRIMARY_BLOCKS = {
    "train24_test12_step12": (
        0.0008062366051238001,
        0.0005981820899802186,
        0.6925307469253075,
        -0.0008817511433161613,
        0.0024942243535637613,
        "INCONCLUSIVE",
    ),
    "train36_test12_step12": (
        0.0010759039368604117,
        0.0007811764588976391,
        0.619038096190381,
        -0.0011284688019364544,
        0.003280276675657278,
        "INCONCLUSIVE",
    ),
    "train18_test12_step12": (
        0.0010826800264427394,
        0.0007115758913574505,
        0.417958204179582,
        -0.0009252894644799022,
        0.003090649517365381,
        "INCONCLUSIVE",
    ),
    "train30_test12_step12": (
        0.0005869090006563882,
        0.000415784002337891,
        0.5463453654634537,
        -0.0005863763813364117,
        0.001760194382649188,
        "INCONCLUSIVE",
    ),
    "train12_test12_step12": (
        0.0009828066750971476,
        0.0005816467123676528,
        0.32096790320967905,
        -0.0006585205074493038,
        0.002624133857643599,
        "INCONCLUSIVE",
    ),
    "train12_test6_step6": (
        0.002617789582566976,
        0.0011092672664026494,
        0.1040895910408959,
        -0.0005124103796135676,
        0.00574798954474752,
        "INCONCLUSIVE",
    ),
}

EXPECTED_PRIMARY_FAMILY_WISE = {
    "global_adjusted_p": 0.1040895910408959,
    "direct_global_p": 0.1040895910408959,
    "simultaneous_critical_value": 2.8218627349671763,
    "family_wise_classification": "INCONCLUSIVE",
    "distinguishable_protocols": [],
}

EXPECTED_SENSITIVITY = {
    "1": {
        "global_adjusted_p": 0.1424857514248575,
        "simultaneous_critical_value": 2.8714776995546427,
        "family_wise_classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
    },
    "6": {
        "global_adjusted_p": 0.1131886811318868,
        "simultaneous_critical_value": 2.775354352380785,
        "family_wise_classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
    },
    "24": {
        "global_adjusted_p": 0.05959404059594041,
        "simultaneous_critical_value": 2.713034119501358,
        "family_wise_classification": "INCONCLUSIVE",
        "distinguishable_protocols": [],
    },
}


def _load_analysis_module():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_paired_familywise_maxt_tail_window", ANALYSIS_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def analysis_module():
    return _load_analysis_module()


@pytest.fixture(scope="module")
def input_hashes():
    paths = (SOURCE_JSON, TAIL_JSON, OUTPUT_JSON)
    return {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in paths}


@pytest.fixture(scope="module")
def fresh(analysis_module, input_hashes):
    output = analysis_module.build_output()
    after = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (SOURCE_JSON, TAIL_JSON, OUTPUT_JSON)
    }
    assert after == input_hashes, "build_output modified a source/tail/output input"
    return output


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


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_committed_json_matches_fresh_build(fresh):
    committed = json.loads(OUTPUT_JSON.read_text())
    _assert_json_equal(committed, fresh, "committed tail family-wise max-t JSON")


def test_metadata_and_design_are_pinned(fresh):
    metadata = fresh["metadata"]
    assert metadata["measurement_only"] is True
    assert metadata["preregistration"] == PREREGISTRATION.name
    assert PREREGISTRATION.exists()
    assert metadata["source_measurement"] == SOURCE_JSON.name
    assert metadata["source_measurement_sha256"] == _sha256(SOURCE_JSON)
    assert metadata["source_measurement_bytes"] == SOURCE_JSON.stat().st_size
    assert metadata["paired_measurement"] == TAIL_JSON.name
    assert metadata["paired_measurement_sha256"] == _sha256(TAIL_JSON)
    assert metadata["paired_measurement_bytes"] == TAIL_JSON.stat().st_size

    bootstrap = metadata["bootstrap"]
    assert bootstrap["n_bootstrap"] == 10_000
    assert bootstrap["seed"] == 20270101
    assert bootstrap["confidence"] == 0.95
    assert bootstrap["primary_block_length"] == 12
    assert bootstrap["block_lengths"] == [1, 6, 12, 24]
    assert bootstrap["bias_correction"] is False
    assert bootstrap["studentization"] is True
    assert bootstrap["joint_alignment"] == "draw_index"
    assert bootstrap["cross_protocol_dependence_modeled"] is False
    assert "one default_rng(seed) stream per protocol/block-length" in bootstrap[
        "per_protocol_rng"
    ]

    family_wise = fresh["family_wise"]
    assert family_wise["primary_block_length"] == 12
    joint = family_wise["joint_construction"]
    assert joint["alignment"] == "draw_index"
    assert joint["per_protocol_streams"] == "independent"
    assert joint["cross_protocol_dependence_modeled"] is False
    assert "not a guaranteed exact family-wise coverage" in joint["limitation"]

    decision_rule = metadata["decision_rule"]
    assert decision_rule["primary_block_length"] == 12
    assert decision_rule["family_wise_test"] == "global_adjusted_p < 0.05"
    assert "sensitivity only" in decision_rule["sensitivity_rule"]

    non_goals = " ".join(metadata["non_goals"])
    assert "exact family-wise coverage" in non_goals
    assert "does not establish profitability" in non_goals
    assert "does not pool" in non_goals


def test_per_protocol_reconciles_with_tail_artifact(fresh):
    tail = json.loads(TAIL_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert set(tail["protocols"]) == EXPECTED_PROTOCOLS
    for name, protocol in fresh["protocols"].items():
        source = tail["protocols"][name]["tail"]
        block = protocol["tail"]["blocks"]["12"]
        paired_block = source["paired"]["block_lengths"]["12"]

        assert protocol["tail"]["window"] == "tail"
        assert protocol["tail"]["point_difference"] == pytest.approx(
            source["point_difference"], abs=1e-15
        )
        assert block["point_difference"] == pytest.approx(
            source["point_difference"], abs=1e-15
        )
        assert block["standard_error"] == pytest.approx(
            paired_block["standard_error"], abs=1e-15
        )
        assert block["n_valid"] == paired_block["n_valid"] == 10_000
        assert block["descriptive_percentile_ci"]["lower"] == pytest.approx(
            paired_block["lower"], abs=1e-15
        )
        assert block["descriptive_percentile_ci"]["upper"] == pytest.approx(
            paired_block["upper"], abs=1e-15
        )
        assert (
            block["descriptive_percentile_ci"]["classification"]
            == paired_block["classification"]
        )
        assert protocol["tail"]["n_bars"] == source["n_bars"]
        assert protocol["tail"]["n_periods"] == len(source["periods"])


def test_primary_familywise_result_is_pinned(fresh):
    primary = fresh["family_wise"]["primary"]
    for key, expected in EXPECTED_PRIMARY_FAMILY_WISE.items():
        assert primary[key] == expected

    assert primary["monte_carlo_resolution"] == pytest.approx(
        1 / 10_001, abs=1e-18
    )
    assert primary["global_adjusted_p"] == min(
        primary["per_protocol_adjusted_p"].values()
    )
    assert primary["direct_global_p"] == primary["global_adjusted_p"]

    assert set(primary["per_protocol_adjusted_p"]) == EXPECTED_PROTOCOLS
    assert set(primary["per_protocol_standard_errors"]) == EXPECTED_PROTOCOLS
    assert set(primary["per_protocol_point_differences"]) == EXPECTED_PROTOCOLS

    for name, expected in EXPECTED_PRIMARY_BLOCKS.items():
        block = fresh["protocols"][name]["tail"]["blocks"]["12"]
        assert block["point_difference"] == pytest.approx(
            expected[0], abs=1e-15
        )
        assert block["standard_error"] == pytest.approx(expected[1], abs=1e-15)
        assert block["adjusted_p"] == pytest.approx(expected[2], abs=1e-15)
        assert block["simultaneous_ci"]["lower"] == pytest.approx(
            expected[3], abs=1e-15
        )
        assert block["simultaneous_ci"]["upper"] == pytest.approx(
            expected[4], abs=1e-15
        )
        assert block["classification"] == expected[5]
        assert block["simultaneous_excludes_zero"] is False
        assert block["observed_null_max_t_contribution"] == pytest.approx(
            abs(expected[0]) / expected[1], abs=1e-15
        )
        assert block["adjusted_p"] >= 0.05
        assert block["simultaneous_ci"]["lower"] <= 0.0 <= block[
            "simultaneous_ci"
        ]["upper"]

    # The one unadjusted per-protocol distinguishable tail result does not
    # survive the family-wise adjustment: it is the minimum adjusted p but the
    # adjusted p is >= 0.05 and its simultaneous interval includes zero.
    assert primary["distinguishable_protocols"] == []
    assert primary["family_wise_classification"] == "INCONCLUSIVE"
    assert (
        primary["per_protocol_adjusted_p"]["train12_test6_step6"]
        == pytest.approx(0.1040895910408959, abs=1e-15)
    )
    assert (
        fresh["protocols"]["train12_test6_step6"]["tail"]["blocks"]["12"][
            "classification"
        ]
        == "INCONCLUSIVE"
    )


def test_sensitivity_blocks_are_pinned(fresh):
    sensitivity = fresh["family_wise"]["sensitivity"]
    assert set(sensitivity) == set(EXPECTED_SENSITIVITY)
    for block_length, expected in EXPECTED_SENSITIVITY.items():
        result = sensitivity[block_length]
        for key, value in expected.items():
            assert result[key] == value
        assert result["family_wise_classification"] == "INCONCLUSIVE"
        assert result["distinguishable_protocols"] == []


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["family_wise"]["primary"]["global_adjusted_p"] = 0.01
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered global p")

    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"]["train30_test12_step12"]["tail"]["blocks"]["12"][
        "adjusted_p"
    ] = 0.01
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered adjusted p")

    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"]["train12_test6_step6"]["tail"]["blocks"]["12"][
        "simultaneous_ci"
    ]["lower"] = 0.5
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered simultaneous CI")

    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"]["train12_test6_step6"]["tail"]["blocks"]["12"][
        "classification"
    ] = "FAMILY_WISE_DISTINGUISHABLE"
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered classification")


def test_guard_detects_tampered_input_hash(fresh):
    committed = json.loads(OUTPUT_JSON.read_text())
    tampered = json.loads(json.dumps(committed))
    tampered["metadata"]["paired_measurement_sha256"] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered tail hash")

    tampered = json.loads(json.dumps(committed))
    tampered["metadata"]["source_measurement_bytes"] += 1
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered source bytes")


def test_guard_does_not_modify_inputs(fresh, input_hashes):
    after = {
        path: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (SOURCE_JSON, TAIL_JSON, OUTPUT_JSON)
    }
    assert after == input_hashes