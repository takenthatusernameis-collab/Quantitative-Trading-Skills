#!/usr/bin/env python3
"""Regression guard for the pre-registered paired warm-minus-cold bootstrap.

The guard pins the committed ``WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json``
against a fresh in-memory build of
``scripts/measure_sma_warmup_paired_cold_warm.py``, checks its metadata and
pre-registered design, reconciles the full-sample point estimates and bar counts
with the source decomposition and with the cold/warm period pairing, enforces
the primary decision rule and the observed all-inconclusive result, and
includes negative controls. It is a measurement guard, not a profitability or
production-readiness claim.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import pandas as pd
import pytest
import numpy as np

SKILLS_DIR = Path(__file__).resolve().parent.parent
PAIRED_SCRIPT = SKILLS_DIR / "scripts" / "measure_sma_warmup_paired_cold_warm.py"
COMMITTED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
SOURCE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
PREREGISTRATION = SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md"

EXPECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train18_test12_step12",
    "train30_test12_step12",
    "train12_test12_step12",
    "train12_test6_step6",
}
EXPECTED_BLOCK_LENGTHS = {"1", "6", "12", "24"}
CLASSIFICATIONS = {
    "DISTINGUISHABLE_FROM_ZERO",
    "INCONCLUSIVE",
    "INSUFFICIENT_DATA",
}


def _load_paired():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_paired", PAIRED_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def paired():
    return _load_paired()


@pytest.fixture(scope="module")
def fresh(paired):
    return paired.build_output()


@pytest.fixture(scope="module")
def rebuild(paired):
    panel = paired.BASE._build_panel()
    rebuilt = {}
    for name, train_months, test_months, step_months in paired.BASE.PROTOCOLS:
        _, cold = paired.BASE._cell(
            panel, train_months, test_months, step_months, False
        )
        _, warm = paired.BASE._cell(
            panel, train_months, test_months, step_months, True
        )
        cold_periods = _nonempty(cold)
        warm_periods = _nonempty(warm)
        assert len(cold_periods) == len(warm_periods)
        pairs = []
        for cold_period, warm_period in zip(cold_periods, warm_periods):
            assert len(cold_period["test_returns"]) == len(
                warm_period["test_returns"]
            )
            assert cold_period["test_returns"].index.equals(
                warm_period["test_returns"].index
            )
            pairs.append((cold_period["test_returns"], warm_period["test_returns"]))
        decomposition = paired.BASE._decomposition(
            cold, warm, include_series=True
        )
        warm_pooled = pd.concat([pair[1] for pair in pairs]).sort_index()
        pd.testing.assert_series_equal(
            warm_pooled,
            decomposition["full_returns"].sort_index(),
            check_names=False,
            check_exact=True,
        )
        cold_pooled = pd.concat([pair[0] for pair in pairs]).sort_index()
        rebuilt[name] = (pairs, warm_pooled, cold_pooled)
    return rebuilt


def _assert_json_equal(actual, expected, label, rel_tol=0.0, abs_tol=0.0):
    if isinstance(expected, dict):
        assert isinstance(actual, dict), f"{label}: expected object"
        assert set(actual) == set(expected), f"{label}: keys differ"
        for key in expected:
            _assert_json_equal(
                actual[key], expected[key], f"{label}.{key}", rel_tol, abs_tol
            )
    elif isinstance(expected, list):
        assert isinstance(actual, list), f"{label}: expected array"
        assert len(actual) == len(expected), f"{label}: length differs"
        for index, (left, right) in enumerate(zip(expected, actual)):
            _assert_json_equal(left, right, f"{label}[{index}]", rel_tol, abs_tol)
    elif isinstance(expected, float) or isinstance(expected, int):
        assert math.isclose(
            float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol
        ), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def _classify_difference(lower, upper):
    if lower is None or upper is None:
        return "INSUFFICIENT_DATA"
    if lower > 0 or upper < 0:
        return "DISTINGUISHABLE_FROM_ZERO"
    return "INCONCLUSIVE"


def _nonempty(result):
    return [
        period
        for period in result["periods"]
        if period.get("test_returns") is not None and len(period["test_returns"]) > 0
    ]


def _series_hash(series: pd.Series) -> str:
    return hashlib.sha256(
        series.to_numpy(dtype=float).tobytes()
        + np.asarray(series.index.asi8, dtype="int64").tobytes()
    ).hexdigest()


def test_committed_json_matches_fresh_build(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    _assert_json_equal(committed, fresh, "committed paired bootstrap JSON")


def test_metadata_declares_paired_bootstrap_design(fresh):
    metadata = fresh["metadata"]
    assert metadata["measurement_only"] is True
    assert metadata["preregistration"] == (
        "PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md"
    )
    assert metadata["source_measurement"] == "WARMUP_SMA_CROSSOVER_PERIODS.json"
    assert metadata["companion_measurement"] == (
        "WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json"
    )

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
    assert "paired" in bootstrap["scheme"]
    assert "same" in metadata["pairing"].lower()

    rule = metadata["decision_rule"]
    assert rule["primary_block_length"] == 12
    assert rule["exclude_zero"] == "lower > 0 or upper < 0"
    assert set(rule["classifications"]) == CLASSIFICATIONS
    assert "cannot override" in rule["sensitivity_rule"]
    assert "No adjustment" in rule["multiplicity"]
    assert "does not flip panel_warmup" in " ".join(metadata["non_goals"])
    assert "does not attribute" in " ".join(metadata["non_goals"])
    assert "does not test the early-window difference" in " ".join(
        metadata["non_goals"]
    )


def test_preregistration_is_preregistered_and_complete():
    text = PREREGISTRATION.read_text()
    assert text.startswith("# Pre-registration")
    assert "PRE-REGISTERED" in text
    assert "This document contains no measured result values" in text
    assert "B = 10,000" in text
    assert "20270101" in text
    assert "12-bar" in text
    assert "paired" in text.lower()
    assert "same block indices" in text
    assert "DISTINGUISHABLE_FROM_ZERO" in text
    assert "INCONCLUSIVE" in text
    assert "INSUFFICIENT_DATA" in text
    assert "two-level" in text
    assert "within-period" in text
    assert "no multiplicity adjustment" in text
    assert "does not attribute" in text
    assert "does not assert either" in text
    assert "outcome in advance" in text
    assert "No result here may be described as profitable" in text
    assert "production-ready" in text


def test_protocols_and_full_samples_match_source_decomposition(fresh):
    source = json.loads(SOURCE_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert set(source["protocols"]) == EXPECTED_PROTOCOLS

    for name, protocol in fresh["protocols"].items():
        source_protocol = source["protocols"][name]
        assert protocol["train_months"] == source_protocol["train_months"]
        assert protocol["test_months"] == source_protocol["test_months"]
        assert protocol["step_months"] == source_protocol["step_months"]
        assert set(protocol) == {
            "train_months",
            "test_months",
            "step_months",
            "window",
            "warm_full_sha256",
            "cold_full_sha256",
            "full",
        }
        assert protocol["window"] == "full"
        entry = protocol["full"]
        assert entry["window"] == "full"
        leading_zeros = source_protocol["decomposition"]["leading_zero_bars_per_period"]
        assert entry["n_periods"] == len(leading_zeros)
        assert entry["n_bars"] == source_protocol["decomposition"]["full"]["n_bars"]
        assert entry["ann_factor"] == 252.0
        assert len(entry["periods"]) == entry["n_periods"]
        assert sum(row["n_bars"] for row in entry["periods"]) == entry["n_bars"]


def test_point_sharpes_and_difference_are_reconciled(fresh, rebuild, paired):
    source = json.loads(SOURCE_JSON.read_text())
    for name, protocol in fresh["protocols"].items():
        source_protocol = source["protocols"][name]
        pairs, warm_pooled, cold_pooled = rebuild[name]
        assert protocol["warm_full_sha256"] == _series_hash(warm_pooled)
        assert protocol["cold_full_sha256"] == _series_hash(cold_pooled)

        full = protocol["full"]
        assert math.isclose(
            full["point_sharpe_warm"],
            source_protocol["decomposition"]["full"]["sharpe"],
            rel_tol=1e-12,
            abs_tol=1e-12,
        ), f"{name}: warm point Sharpe differs from source decomposition"
        assert math.isclose(
            full["point_difference"],
            full["point_sharpe_warm"] - full["point_sharpe_cold"],
            rel_tol=0,
            abs_tol=1e-15,
        )
        assert len(full["periods"]) == len(pairs)
        for row, (cold_period, warm_period) in zip(full["periods"], pairs):
            assert row["n_bars"] == len(warm_period)
            assert row["test_start"] == str(warm_period.index[0].date())
            assert row["test_end"] == str(warm_period.index[-1].date())
            assert math.isclose(
                row["point_sharpe_warm"],
                paired._sharpe(
                    warm_period.to_numpy(dtype=float), full["ann_factor"]
                ),
                rel_tol=1e-12,
                abs_tol=1e-12,
            )
            assert math.isclose(
                row["point_sharpe_cold"],
                paired._sharpe(
                    cold_period.to_numpy(dtype=float), full["ann_factor"]
                ),
                rel_tol=1e-12,
                abs_tol=1e-12,
            )
            assert math.isclose(
                row["point_difference"],
                row["point_sharpe_warm"] - row["point_sharpe_cold"],
                rel_tol=0,
                abs_tol=1e-15,
            )


def test_primary_interval_and_classification_rule(fresh):
    for name, protocol in fresh["protocols"].items():
        full = protocol["full"]
        primary = full["primary"]
        assert primary["block_length"] == 12
        assert primary["lower"] == full["block_lengths"]["12"]["lower"]
        assert primary["upper"] == full["block_lengths"]["12"]["upper"]
        assert primary["classification"] == full["block_lengths"]["12"][
            "classification"
        ]
        assert full["block_lengths"]["12"]["n_valid"] == 10_000
        assert full["block_lengths"]["12"]["n_bootstrap"] == 10_000
        assert math.isfinite(primary["lower"])
        assert math.isfinite(primary["upper"])
        assert primary["lower"] < primary["upper"]
        assert primary["classification"] == _classify_difference(
            primary["lower"], primary["upper"]
        )
        assert primary["classification"] in CLASSIFICATIONS
        assert full["block_lengths"]["12"]["marginal_sharpes"]["warm"][
            "lower"
        ] <= full["block_lengths"]["12"]["marginal_sharpes"]["warm"]["upper"]
        assert full["block_lengths"]["12"]["marginal_sharpes"]["cold"][
            "lower"
        ] <= full["block_lengths"]["12"]["marginal_sharpes"]["cold"]["upper"]


def test_sensitivity_block_lengths_are_reported_and_do_not_override_primary(fresh):
    for name, protocol in fresh["protocols"].items():
        full = protocol["full"]
        assert set(full["block_lengths"]) == EXPECTED_BLOCK_LENGTHS
        for block, result in full["block_lengths"].items():
            assert result["n_valid"] == 10_000
            assert result["n_bootstrap"] == 10_000
            assert math.isfinite(result["lower"])
            assert math.isfinite(result["upper"])
            assert result["lower"] < result["upper"]
            assert result["classification"] == _classify_difference(
                result["lower"], result["upper"]
            )
            assert result["classification"] in CLASSIFICATIONS
            assert result["marginal_sharpes"]["warm"]["lower"] is not None
        assert full["primary"]["classification"] == full["block_lengths"][
            "12"
        ]["classification"]
        assert full["primary"]["lower"] == full["block_lengths"]["12"]["lower"]
        assert full["primary"]["upper"] == full["block_lengths"]["12"]["upper"]


def test_preregistered_result_has_no_distinguishable_difference(fresh):
    protocol_count = 0
    for name, protocol in fresh["protocols"].items():
        protocol_count += 1
        primary = protocol["full"]["primary"]
        assert primary["classification"] == "INCONCLUSIVE"
        assert primary["lower"] < 0 < primary["upper"]
        for result in protocol["full"]["block_lengths"].values():
            assert result["classification"] == "INCONCLUSIVE"
            assert result["lower"] < 0 < result["upper"]
    assert protocol_count == 6


def test_guard_detects_tampered_committed_artifact(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())

    tampered = json.loads(json.dumps(committed))
    tampered["protocols"]["train24_test12_step12"]["full"]["primary"][
        "upper"
    ] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered paired JSON")

    tampered_difference = json.loads(json.dumps(committed))
    tampered_difference["protocols"]["train24_test12_step12"]["full"][
        "point_difference"
    ] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_difference, fresh, "tampered paired difference"
        )

    tampered_hash = json.loads(json.dumps(committed))
    tampered_hash["protocols"]["train24_test12_step12"][
        "warm_full_sha256"
    ] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered_hash, fresh, "tampered paired hash")

    tampered_metadata = json.loads(json.dumps(committed))
    tampered_metadata["metadata"]["source_measurement_sha256"] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_metadata, fresh, "tampered paired metadata"
        )