#!/usr/bin/env python3
"""Regression guard for the descriptive tail-window minimum-effect analysis.

The guard pins ``WARMUP_SMA_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.json`` to a fresh
computation from the committed tail-window bootstrap JSON, checks the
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
    SKILLS_DIR / "scripts" / "analyze_sma_warmup_paired_tail_minimum_effect.py"
)
TAIL_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json"
ANALYSIS_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.json"
PREREGISTRATION = (
    SKILLS_DIR
    / "PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW_MINIMUM_EFFECT.md"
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
    "train24_test12_step12": "INCONCLUSIVE",
    "train36_test12_step12": "INCONCLUSIVE",
    "train18_test12_step12": "INCONCLUSIVE",
    "train30_test12_step12": "INCONCLUSIVE",
    "train12_test12_step12": "INCONCLUSIVE",
    "train12_test6_step6": "DISTINGUISHABLE_FROM_ZERO",
}
EXPECTED_SPANS_THRESHOLD = {
    "train24_test12_step12": False,
    "train36_test12_step12": False,
    "train18_test12_step12": False,
    "train30_test12_step12": False,
    "train12_test12_step12": False,
    "train12_test6_step6": True,
}
EXPECTED_MDE_95_50 = {
    "train24_test12_step12": 0.0011724153525581261,
    "train36_test12_step12": 0.0015310777250099063,
    "train18_test12_step12": 0.001394663119327589,
    "train30_test12_step12": 0.0008149216699301838,
    "train12_test12_step12": 0.0011400066079667274,
    "train12_test6_step6": 0.00217412389137839,
}
EXPECTED_MDE_95_80 = {
    "train24_test12_step12": 0.0016758581010285019,
    "train36_test12_step12": 0.0021885324199854583,
    "train18_test12_step12": 0.0019935404987925925,
    "train30_test12_step12": 0.001164854314877683,
    "train12_test12_step12": 0.0016295328315332213,
    "train12_test6_step6": 0.0031077067764902423,
}
EXPECTED_POWER = {
    "train24_test12_step12": 0.9999999999216447,
    "train36_test12_step12": 0.9999955153826028,
    "train18_test12_step12": 0.9999997976072779,
    "train30_test12_step12": 1.0,
    "train12_test12_step12": 0.9999999999839193,
    "train12_test6_step6": 0.9945753561474899,
}
EXPECTED_READINGS = {
    "train24_test12_step12": (
        "inconclusive versus zero; entire CI is at or below the economic "
        "threshold, so an effect of at least the threshold is not supported"
    ),
    "train36_test12_step12": (
        "inconclusive versus zero; entire CI is at or below the economic "
        "threshold, so an effect of at least the threshold is not supported"
    ),
    "train18_test12_step12": (
        "inconclusive versus zero; entire CI is at or below the economic "
        "threshold, so an effect of at least the threshold is not supported"
    ),
    "train30_test12_step12": (
        "inconclusive versus zero; entire CI is at or below the economic "
        "threshold, so an effect of at least the threshold is not supported"
    ),
    "train12_test12_step12": (
        "inconclusive versus zero; entire CI is at or below the economic "
        "threshold, so an effect of at least the threshold is not supported"
    ),
    "train12_test6_step6": (
        "statistically distinguishable from zero; CI spans the economic "
        "threshold, so trivial and meaningful effects are both compatible"
    ),
}
EXPECTED_SUMMARY = {
    "n_protocols": 6,
    "n_distinguishable_from_zero": 1,
    "n_inconclusive": 5,
    "n_insufficient_data": 0,
    "n_ci_spanning_economic_threshold": 1,
    "n_mde_95_50pct_power_below_economic_threshold": 6,
    "n_mde_95_80pct_power_below_economic_threshold": 6,
    "n_power_detect_0_005_at_least_0_80": 6,
}
Z_975 = 1.9599639845400536


def _load_analysis():
    spec = importlib.util.spec_from_file_location(
        "analyze_sma_warmup_paired_tail_minimum_effect", ANALYSIS_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def analysis_module():
    return _load_analysis()


@pytest.fixture(scope="module")
def fresh(analysis_module):
    return analysis_module.analyze(TAIL_JSON)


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
    _assert_json_equal(committed, fresh, "committed minimum-effect analysis")


def test_cli_reproduces_committed_analysis(tmp_path):
    output = tmp_path / "analysis.json"
    subprocess.run(
        [
            sys.executable,
            str(ANALYSIS_SCRIPT),
            str(TAIL_JSON),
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
    assert fresh["source_measurement"] == TAIL_JSON.name
    source_bytes = TAIL_JSON.read_bytes()
    assert fresh["source_measurement_sha256"] == __import__("hashlib").sha256(
        source_bytes
    ).hexdigest()
    assert fresh["source_measurement_bytes"] == len(source_bytes)
    assert fresh["window"] == "tail"
    assert fresh["primary_block_length"] == 12
    assert fresh["confidence"] == 0.95
    assert fresh["z_975"] == Z_975
    assert fresh["z_80"] == 0.8416212335729143
    assert fresh["economic_threshold_sharpe"] == 0.005
    assert fresh["method"]["no_bootstrap_rerun"] is True
    assert "not a family-wise" in fresh["method"]["multiplicity"]
    assert "not economic meaningfulness" in fresh["method"]["statistical_vs_economic"]
    assert len(fresh["notes"]) >= 4


def test_per_protocol_values_are_pinned(fresh, analysis_module):
    tail = json.loads(TAIL_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    for name, protocol in fresh["protocols"].items():
        source = tail["protocols"][name]
        primary = source["tail"]["paired"]["primary"]
        block = source["tail"]["paired"]["block_lengths"]["12"]

        assert protocol["point_difference"] == pytest.approx(
            source["tail"]["point_difference"], abs=1e-15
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
        assert protocol["distinguishable_from_zero"] == (
            primary["lower"] > 0.0 or primary["upper"] < 0.0
        )
        assert protocol["n_valid"] == 10000
        assert protocol["n_bootstrap"] == 10000
        assert protocol["compatible_with_economic_threshold"] is (
            EXPECTED_SPANS_THRESHOLD[name]
        )
        assert protocol["economic_reading"] == EXPECTED_READINGS[name]
        assert protocol["mde_95_50pct_power"] == pytest.approx(
            EXPECTED_MDE_95_50[name], abs=1e-15
        )
        assert protocol["mde_95_80pct_power"] == pytest.approx(
            EXPECTED_MDE_95_80[name], abs=1e-15
        )
        assert protocol["power_detect_0_005"] == pytest.approx(
            EXPECTED_POWER[name], abs=1e-15
        )
        assert protocol["mde_95_50pct_power"] < 0.005
        assert protocol["mde_95_80pct_power"] < 0.005
        assert protocol["power_detect_0_005"] >= 0.80


def test_summary_counts_are_pinned(fresh):
    assert fresh["summary"] == EXPECTED_SUMMARY


def test_guard_detects_tampered_analysis(fresh):
    tampered = json.loads(json.dumps(fresh))
    tampered["protocols"]["train12_test6_step6"][
        "mde_95_50pct_power"
    ] = 0.001
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered analysis")


def test_guard_detects_tampered_input(tmp_path, analysis_module):
    tampered_source = json.loads(TAIL_JSON.read_text())
    block = tampered_source["protocols"]["train12_test6_step6"]["tail"][
        "paired"
    ]["block_lengths"]["12"]
    old_se = block["standard_error"]
    block["standard_error"] = old_se + 1e-9
    path = tmp_path / "tampered_tail.json"
    path.write_text(json.dumps(tampered_source))

    recomputed = analysis_module.analyze(path, input_name=TAIL_JSON.name)
    assert recomputed["protocols"]["train12_test6_step6"]["standard_error"] == (
        old_se + 1e-9
    )
    assert recomputed["protocols"]["train12_test6_step6"][
        "mde_95_50pct_power"
    ] == pytest.approx(
        EXPECTED_MDE_95_50["train12_test6_step6"] + Z_975 * 1e-9, abs=1e-18
    )
    assert recomputed != json.loads(ANALYSIS_JSON.read_text())


def test_analysis_does_not_rerun_bootstrap():
    source = ANALYSIS_SCRIPT.read_text()
    assert "measure_sma_warmup_paired_tail_window" not in source
    assert "N_BOOTSTRAP" not in source
    assert "default_rng" not in source
    assert "np.random" not in source