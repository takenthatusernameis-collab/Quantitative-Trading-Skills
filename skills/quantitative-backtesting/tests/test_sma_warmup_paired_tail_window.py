#!/usr/bin/env python3
"""Regression guard pinning committed tail-window bootstrap JSON to fresh build."""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
TAIL_SCRIPT = SKILLS_DIR / "scripts" / "measure_sma_warmup_paired_tail_window.py"
COMMITTED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_TAIL_WINDOW_BOOTSTRAP.json"
SOURCE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
PREREGISTRATION = SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW.md"


def _load():
    spec = importlib.util.spec_from_file_location("measure_sma_warmup_paired_tail", TAIL_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def fresh():
    m = _load()
    return m.build_output()


def _assert_json_equal(actual, expected, label):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{label}: expected object"
        assert set(actual) == set(expected), f"{label}: keys differ"
        for key in expected:
            _assert_json_equal(actual[key], expected[key], f"{label}.{key}")
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{label}: expected array"
        assert len(actual) == len(expected), f"{label}: length differs"
        for i, (l, r) in enumerate(zip(expected, actual)):
            _assert_json_equal(l, r, f"{label}[{i}]")
    elif isinstance(expected, float) or isinstance(expected, int):
        assert math.isclose(float(actual), float(expected), rel_tol=0, abs_tol=1e-12), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def test_committed_json_matches_fresh_build(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    _assert_json_equal(committed, fresh, "committed tail-window bootstrap JSON")


def test_metadata_declares_tail_window_design(fresh):
    metadata = fresh["metadata"]
    assert metadata["measurement_only"] is True
    assert metadata["preregistration"] == "PREREGISTRATION_SMA_WARMUP_PAIRED_TAIL_WINDOW.md"
    assert metadata["source_measurement"] == "WARMUP_SMA_CROSSOVER_PERIODS.json"
    source_bytes = SOURCE_JSON.read_bytes()
    assert metadata["source_measurement_sha256"] == hashlib.sha256(source_bytes).hexdigest()
    assert metadata["source_measurement_bytes"] == len(source_bytes)


def test_paired_bootstrap_matches_committed_verdicts(fresh):
    # Pinned per-protocol verdicts from the committed artifact. Note the
    # handoff summary claimed all six paired intervals excluded zero; the
    # committed/fresh builds show five INCONCLUSIVE (CI includes zero) and one
    # DISTINGUISHABLE_FROM_ZERO (train12_test6_step6).
    expected = {
        "train24_test12_step12": "INCONCLUSIVE",
        "train36_test12_step12": "INCONCLUSIVE",
        "train18_test12_step12": "INCONCLUSIVE",
        "train30_test12_step12": "INCONCLUSIVE",
        "train12_test12_step12": "INCONCLUSIVE",
        "train12_test6_step6": "DISTINGUISHABLE_FROM_ZERO",
    }
    for name, protocol in fresh["protocols"].items():
        paired = protocol["tail"]["paired"]["primary"]
        assert paired["classification"] == expected[name], name
        assert paired["lower"] is not None and paired["upper"] is not None
        assert paired["classification"] == _classify(paired["lower"], paired["upper"])


def _classify(lower, upper):
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_ZERO"
    return "INCONCLUSIVE"


def test_guard_detects_tampered_artifact(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    tampered = json.loads(json.dumps(committed))
    tampered["protocols"]["train12_test6_step6"]["tail"]["paired"]["primary"][
        "classification"
    ] = "INCONCLUSIVE"
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered paired classification")

    tampered_difference = json.loads(json.dumps(committed))
    tampered_difference["protocols"]["train12_test6_step6"]["tail"][
        "point_difference"
    ] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered_difference, fresh, "tampered point difference")
