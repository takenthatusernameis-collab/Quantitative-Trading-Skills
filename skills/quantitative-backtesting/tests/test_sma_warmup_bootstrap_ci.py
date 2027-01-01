#!/usr/bin/env python3
"""Regression guard for the pre-registered SMA-warmup block-bootstrap CIs.

The guard pins the committed ``WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json`` against a
fresh in-memory build of ``scripts/measure_sma_warmup_bootstrap_ci.py``, checks
its metadata and pre-registered design, reconciles every window's point Sharpe
and bar counts with the source measurement
``WARMUP_SMA_CROSSOVER_PERIODS.json``, and enforces the primary decision rule
and the all-inconclusive result. It is a measurement guard, not a
profitability or production-readiness claim.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
BOOTSTRAP_SCRIPT = SKILLS_DIR / "scripts" / "measure_sma_warmup_bootstrap_ci.py"
COMMITTED_JSON = SKILLS_DIR / "WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json"
SOURCE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
PREREGISTRATION = (
    SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_BOOTSTRAP_CI.md"
)

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}
EXPECTED_WINDOWS = {"early", "full"}
EXPECTED_BLOCK_LENGTHS = {"1", "6", "12", "24"}
CLASSIFICATIONS = {
    "DISTINGUISHABLE_FROM_FLAT",
    "INCONCLUSIVE",
    "INSUFFICIENT_DATA",
}


def _load_bootstrap():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_bootstrap", BOOTSTRAP_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def bootstrap():
    return _load_bootstrap()


@pytest.fixture(scope="module")
def fresh(bootstrap):
    return bootstrap.build_output()


def _assert_json_equal(actual, expected, label, rel_tol=0.0, abs_tol=0.0):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{label}: expected object"
        assert set(actual) == set(expected), f"{label}: keys differ"
        for key in expected:
            _assert_json_equal(
                actual[key],
                expected[key],
                f"{label}.{key}",
                rel_tol,
                abs_tol,
            )
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{label}: expected array"
        assert len(actual) == len(expected), f"{label}: length differs"
        for index, (left, right) in enumerate(zip(actual, expected)):
            _assert_json_equal(
                left, right, f"{label}[{index}]", rel_tol, abs_tol
            )
    elif isinstance(expected, float) or isinstance(expected, int):
        assert math.isclose(
            float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol
        ), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def _classify(lower, upper):
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_FLAT"
    return "INCONCLUSIVE"


def _windows(artifact):
    for name, protocol in artifact["protocols"].items():
        for window in EXPECTED_WINDOWS:
            yield name, protocol, protocol["windows"][window]


def test_committed_json_matches_fresh_build(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    _assert_json_equal(committed, fresh, "committed bootstrap JSON")


def test_metadata_declares_bootstrap_design(fresh):
    metadata = fresh["metadata"]
    assert metadata["measurement_only"] is True
    assert metadata["preregistration"] == "PREREGISTRATION_SMA_WARMUP_BOOTSTRAP_CI.md"
    assert metadata["source_measurement"] == "WARMUP_SMA_CROSSOVER_PERIODS.json"

    source_bytes = SOURCE_JSON.read_bytes()
    assert metadata["source_measurement_sha256"] == hashlib.sha256(
        source_bytes
    ).hexdigest()
    assert metadata["source_measurement_bytes"] == len(source_bytes)

    bootstrap = metadata["bootstrap"]
    assert bootstrap["n_bootstrap"] == 10_000
    assert bootstrap["seed"] == 20270101
    assert bootstrap["confidence"] == 0.95
    assert math.isclose(bootstrap["percentile"][0], 2.5, rel_tol=0, abs_tol=1e-12)
    assert bootstrap["percentile"][1] == 97.5
    assert bootstrap["primary_block_length"] == 12
    assert bootstrap["block_lengths"] == [1, 6, 12, 24]
    assert bootstrap["bias_correction"] is False
    assert bootstrap["studentization"] is False
    assert "PCG64" in bootstrap["rng"]

    rule = metadata["decision_rule"]
    assert rule["primary_block_length"] == 12
    assert rule["exclude_zero"] == "lower > 0 or upper < 0"
    assert set(rule["classifications"]) == CLASSIFICATIONS
    assert "cannot override" in rule["sensitivity_rule"]
    assert "No adjustment" in rule["multiplicity"]
    assert "does not flip panel_warmup" in " ".join(metadata["non_goals"])
    assert "does not test the cold-vs-warm difference" in " ".join(
        metadata["non_goals"]
    )


def test_preregistration_is_preregistered_and_complete():
    text = PREREGISTRATION.read_text()
    assert text.startswith("# Pre-registration")
    assert "PRE-REGISTERED" in text
    assert "B = 10,000" in text
    assert "20270101" in text
    assert "12-bar" in text
    assert "DISTINGUISHABLE_FROM_FLAT" in text
    assert "INCONCLUSIVE" in text
    assert "INSUFFICIENT_DATA" in text
    assert "two-level" in text
    assert "within-period" in text
    assert "no multiplicity adjustment" in text
    assert "No result here may be described as profitable" in text
    assert "production-ready" in text
    assert "does not assert either" in text
    assert "outcome in advance" in text


def test_protocols_and_windows_match_source_decomposition(fresh):
    source = json.loads(SOURCE_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert set(source["protocols"]) == EXPECTED_PROTOCOLS

    for name, protocol in fresh["protocols"].items():
        source_protocol = source["protocols"][name]
        assert protocol["train_months"] == source_protocol["train_months"]
        assert protocol["test_months"] == source_protocol["test_months"]
        assert protocol["step_months"] == source_protocol["step_months"]
        assert set(protocol["windows"]) == EXPECTED_WINDOWS

        leading_zeros = source_protocol["decomposition"][
            "leading_zero_bars_per_period"
        ]
        for window in EXPECTED_WINDOWS:
            entry = protocol["windows"][window]
            assert entry["window"] == window
            assert entry["n_periods"] == len(leading_zeros)
            assert entry["n_bars"] == source_protocol["decomposition"][window][
                "n_bars"
            ]
            assert entry["ann_factor"] == 252.0
            assert len(entry["periods"]) == entry["n_periods"]
            assert sum(row["n_bars"] for row in entry["periods"]) == entry["n_bars"]


def test_point_sharpes_and_per_period_bar_counts_match_source(fresh):
    source = json.loads(SOURCE_JSON.read_text())
    for name, protocol in fresh["protocols"].items():
        source_protocol = source["protocols"][name]
        leading_zeros = source_protocol["decomposition"][
            "leading_zero_bars_per_period"
        ]
        for window in EXPECTED_WINDOWS:
            entry = protocol["windows"][window]
            expected_sharpe = source_protocol["decomposition"][window]["sharpe"]
            assert math.isclose(
                entry["point_sharpe"],
                expected_sharpe,
                rel_tol=1e-12,
                abs_tol=1e-12,
            ), f"{name}/{window}: point Sharpe differs from source decomposition"
            if window == "early":
                assert [row["n_bars"] for row in entry["periods"]] == leading_zeros
            for row in entry["periods"]:
                assert row["n_bars"] >= 2
                assert math.isfinite(row["point_sharpe"])


def test_primary_interval_and_classification_rule(fresh):
    for name, protocol, entry in _windows(fresh):
        primary = entry["primary"]
        assert primary["block_length"] == 12
        assert primary["lower"] == entry["block_lengths"]["12"]["lower"]
        assert primary["upper"] == entry["block_lengths"]["12"]["upper"]
        assert primary["classification"] == entry["block_lengths"]["12"][
            "classification"
        ]
        assert entry["block_lengths"]["12"]["n_valid"] == 10_000
        assert entry["block_lengths"]["12"]["n_bootstrap"] == 10_000
        assert math.isfinite(primary["lower"])
        assert math.isfinite(primary["upper"])
        assert primary["lower"] < primary["upper"]
        assert primary["classification"] == _classify(
            primary["lower"], primary["upper"]
        )
        assert primary["classification"] in CLASSIFICATIONS


def test_sensitivity_block_lengths_are_reported_and_do_not_override_primary(fresh):
    for name, protocol, entry in _windows(fresh):
        assert set(entry["block_lengths"]) == EXPECTED_BLOCK_LENGTHS
        for block, result in entry["block_lengths"].items():
            assert result["n_valid"] == 10_000
            assert result["n_bootstrap"] == 10_000
            assert math.isfinite(result["lower"])
            assert math.isfinite(result["upper"])
            assert result["lower"] < result["upper"]
            assert result["classification"] == _classify(
                result["lower"], result["upper"]
            )
            assert result["classification"] in CLASSIFICATIONS
        assert entry["primary"]["classification"] == entry["block_lengths"][
            "12"
        ]["classification"]
        assert entry["primary"]["lower"] == entry["block_lengths"]["12"]["lower"]
        assert entry["primary"]["upper"] == entry["block_lengths"]["12"]["upper"]


def test_preregistered_result_is_all_inconclusive(fresh):
    window_count = 0
    for name, protocol, entry in _windows(fresh):
        window_count += 1
        primary = entry["primary"]
        assert primary["classification"] == "INCONCLUSIVE"
        assert primary["lower"] < 0 < primary["upper"]
        for result in entry["block_lengths"].values():
            assert result["classification"] == "INCONCLUSIVE"
            assert result["lower"] < 0 < result["upper"]
    assert window_count == 12


def test_guard_detects_tampered_committed_artifact(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    tampered = json.loads(json.dumps(committed))
    tampered["protocols"]["train24_test12_step12"]["windows"]["early"][
        "primary"
    ]["upper"] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered bootstrap JSON")

    tampered_metadata = json.loads(json.dumps(committed))
    tampered_metadata["metadata"]["source_measurement_sha256"] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered_metadata, fresh, "tampered bootstrap metadata")