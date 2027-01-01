#!/usr/bin/env python3
"""Regression guard for the pre-registered early-window warm-minus-cold measurement.

The guard pins the committed ``WARMUP_SMA_PAIRED_EARLY_WINDOW_BOOTSTRAP.json``
against a fresh in-memory build of
``scripts/measure_sma_warmup_paired_early_window.py``, checks its metadata and
pre-registered design, reconciles the early slices and point estimates with the
source decomposition, enforces the structural degenerate paired decision and
the descriptive warm-only companion, and includes negative controls. It is a
measurement guard, not a profitability or production-readiness claim.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
EARLY_SCRIPT = SKILLS_DIR / "scripts" / "measure_sma_warmup_paired_early_window.py"
COMMITTED_JSON = SKILLS_DIR / "WARMUP_SMA_PAIRED_EARLY_WINDOW_BOOTSTRAP.json"
SOURCE_JSON = SKILLS_DIR / "WARMUP_SMA_CROSSOVER_PERIODS.json"
PREREGISTRATION = SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_PAIRED_EARLY_WINDOW.md"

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


def _load_early():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_paired_early", EARLY_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def early():
    return _load_early()


@pytest.fixture(scope="module")
def fresh(early):
    return early.build_output()


@pytest.fixture(scope="module")
def rebuild(early):
    panel = early.BASE._build_panel()
    rebuilt = {}
    for name, train_months, test_months, step_months in early.BASE.PROTOCOLS:
        _, cold = early.BASE._cell(panel, train_months, test_months, step_months, False)
        _, warm = early.BASE._cell(panel, train_months, test_months, step_months, True)
        decomposition = early.BASE._decomposition(cold, warm, include_series=True)
        source_protocol = json.loads(SOURCE_JSON.read_text())["protocols"][name]
        pairs = early._early_slices(cold, warm, source_protocol)
        warm_early = early._pooled_early(pairs, 1)
        cold_early = early._pooled_early(pairs, 0)
        pd.testing.assert_series_equal(
            warm_early.sort_index(),
            decomposition["early_returns"].sort_index(),
            check_names=False,
            check_exact=True,
        )
        rebuilt[name] = {
            "pairs": pairs,
            "warm_early": warm_early,
            "cold_early": cold_early,
            "decomposition": decomposition,
            "source_protocol": source_protocol,
        }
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


def test_committed_json_matches_fresh_build(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    _assert_json_equal(committed, fresh, "committed early-window bootstrap JSON")


def test_metadata_declares_early_window_design(fresh):
    metadata = fresh["metadata"]
    assert metadata["measurement_only"] is True
    assert metadata["preregistration"] == (
        "PREREGISTRATION_SMA_WARMUP_PAIRED_EARLY_WINDOW.md"
    )
    assert metadata["source_measurement"] == "WARMUP_SMA_CROSSOVER_PERIODS.json"
    assert metadata["companion_measurement"] == (
        "WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json"
    )

    source_bytes = SOURCE_JSON.read_bytes()
    assert metadata["source_measurement_sha256"] == hashlib.sha256(
        source_bytes
    ).hexdigest()
    assert metadata["source_measurement_bytes"] == len(source_bytes)

    assert "leading exact zeros" in metadata["window_definition"]
    assert "exactly zero by construction" in metadata["window_definition"]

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
    assert "paired" in bootstrap["paired_scheme"].lower()
    assert "warm_only" in bootstrap["warm_only_scheme"].lower()
    assert "not paired" in bootstrap["warm_only_scheme"].lower()

    degenerate = metadata["degenerate_rule"]
    assert "INSUFFICIENT_DATA" in degenerate["paired"]
    assert "exact zeros" in degenerate["early_cold_leg"]
    assert "cannot override" in degenerate["warm_only"]

    rule = metadata["decision_rule"]
    assert rule["primary_block_length"] == 12
    assert rule["exclude_zero"] == "lower > 0 or upper < 0"
    assert set(rule["classifications"]) == CLASSIFICATIONS
    assert "cannot override" in rule["sensitivity_rule"]
    assert "cannot override" in rule["warm_only_rule"]
    assert "No adjustment" in rule["multiplicity"]

    non_goals = " ".join(metadata["non_goals"])
    assert "does not flip panel_warmup" in non_goals
    assert "does not test the full-sample difference" in non_goals
    assert "not a paired stochastic comparison" in non_goals
    assert "does not establish profitability" in non_goals
    assert "production readiness" in non_goals


def test_preregistration_is_preregistered_and_complete():
    text = PREREGISTRATION.read_text()
    assert text.startswith("# Pre-registration")
    assert "PRE-REGISTERED" in text
    assert "This document contains no measured result values" in text
    assert "B = 10,000" in text
    assert "20270101" in text
    assert "12-bar" in text
    assert "leading exact zeros" in text
    assert "exact zeros" in text
    assert "degenerate" in text.lower()
    assert "INSUFFICIENT_DATA" in text
    assert "warm-only" in text.lower()
    assert "not paired" in text.lower()
    assert "cannot override" in text
    assert "does not assert either" in text
    assert "outcome in advance" in text
    assert "No result from this measurement may be described as profitable" in text
    assert "production-ready" in text


def test_early_slices_match_decomposition_and_are_degenerate(
    fresh, rebuild, early
):
    source = json.loads(SOURCE_JSON.read_text())
    assert set(fresh["protocols"]) == EXPECTED_PROTOCOLS
    assert set(source["protocols"]) == EXPECTED_PROTOCOLS

    for name, protocol in fresh["protocols"].items():
        source_protocol = source["protocols"][name]
        rebuilt = rebuild[name]
        entry = protocol["early"]
        leading_zeros = source_protocol["decomposition"][
            "leading_zero_bars_per_period"
        ]
        assert protocol["window"] == "early"
        assert protocol["n_periods"] == len(leading_zeros)
        assert protocol["early_bars"] == sum(leading_zeros)
        assert entry["n_bars"] == sum(leading_zeros)
        assert entry["ann_factor"] == 252.0
        assert entry["cold_early_all_zero"] is True
        assert entry["cold_early_degenerate"] is True
        assert entry["point_sharpe_cold"] == 0.0
        assert math.isclose(
            entry["point_sharpe_warm"],
            source_protocol["decomposition"]["early"]["sharpe"],
            rel_tol=0,
            abs_tol=1e-12,
        ), f"{name}: early warm Sharpe differs from source decomposition"
        assert math.isclose(
            entry["point_difference"],
            entry["point_sharpe_warm"] - entry["point_sharpe_cold"],
            rel_tol=0,
            abs_tol=1e-15,
        )
        assert math.isclose(
            entry["point_difference"], entry["point_sharpe_warm"], rel_tol=0, abs_tol=1e-15
        )

        pairs = rebuilt["pairs"]
        assert len(entry["periods"]) == len(pairs)
        for row, (cold_slice, warm_slice, w) in zip(entry["periods"], pairs):
            assert row["n_bars"] == w
            assert len(cold_slice) == w
            assert len(warm_slice) == w
            assert cold_slice.index.equals(warm_slice.index)
            assert np.all(cold_slice.to_numpy(dtype=float) == 0.0)
            assert row["test_start"] == str(warm_slice.index[0].date())
            assert row["test_end"] == str(warm_slice.index[-1].date())
            assert math.isclose(
                row["point_sharpe_warm"],
                early._sharpe(warm_slice.to_numpy(dtype=float), 252.0),
                rel_tol=1e-12,
                abs_tol=1e-12,
            )
            assert math.isclose(
                row["point_sharpe_cold"],
                0.0,
                rel_tol=0,
                abs_tol=1e-15,
            )
            assert math.isclose(
                row["point_difference"],
                row["point_sharpe_warm"] - row["point_sharpe_cold"],
                rel_tol=0,
                abs_tol=1e-15,
            )


def test_paired_bootstrap_is_structurally_insufficient(fresh):
    for name, protocol in fresh["protocols"].items():
        early = protocol["early"]
        paired = early["paired"]
        assert paired["primary_block_length"] == 12
        assert set(paired["block_lengths"]) == EXPECTED_BLOCK_LENGTHS
        for block, result in paired["block_lengths"].items():
            assert result["n_valid"] == 0
            assert result["n_bootstrap"] == 10_000
            assert result["lower"] is None
            assert result["upper"] is None
            assert result["classification"] == "INSUFFICIENT_DATA"
        primary = paired["primary"]
        assert primary["block_length"] == 12
        assert primary["lower"] is None
        assert primary["upper"] is None
        assert primary["classification"] == "INSUFFICIENT_DATA"
        assert primary["n_valid"] == 0
        assert primary["n_bootstrap"] == 10_000


def test_warm_only_companion_is_descriptive_and_consistent(fresh):
    for name, protocol in fresh["protocols"].items():
        early = protocol["early"]
        warm_only = early["warm_only"]
        assert warm_only["primary_block_length"] == 12
        assert set(warm_only["block_lengths"]) == EXPECTED_BLOCK_LENGTHS
        for block, result in warm_only["block_lengths"].items():
            assert result["n_valid"] == 10_000
            assert result["n_bootstrap"] == 10_000
            assert math.isfinite(result["lower"])
            assert math.isfinite(result["upper"])
            assert result["lower"] < result["upper"]
            assert result["classification"] == _classify_difference(
                result["lower"], result["upper"]
            )
            assert result["classification"] in CLASSIFICATIONS
        primary = warm_only["primary"]
        assert primary["block_length"] == 12
        assert primary["lower"] == warm_only["block_lengths"]["12"]["lower"]
        assert primary["upper"] == warm_only["block_lengths"]["12"]["upper"]
        assert primary["classification"] == _classify_difference(
            primary["lower"], primary["upper"]
        )
        # The warm-only interval is descriptive and never overrides the paired
        # structural INSUFFICIENT_DATA decision.
        assert early["paired"]["primary"]["classification"] == "INSUFFICIENT_DATA"


def test_every_warm_only_interval_includes_zero(fresh):
    for name, protocol in fresh["protocols"].items():
        primary = protocol["early"]["warm_only"]["primary"]
        assert primary["lower"] < 0 < primary["upper"]
        for result in protocol["early"]["warm_only"]["block_lengths"].values():
            assert result["lower"] < 0 < result["upper"]


def test_guard_detects_tampered_committed_artifact(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())

    tampered = json.loads(json.dumps(committed))
    tampered["protocols"]["train24_test12_step12"]["early"]["warm_only"][
        "primary"
    ]["upper"] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(tampered, fresh, "tampered warm-only bound")

    tampered_difference = json.loads(json.dumps(committed))
    tampered_difference["protocols"]["train24_test12_step12"]["early"][
        "point_difference"
    ] = 99.0
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_difference, fresh, "tampered early difference"
        )

    tampered_paired = json.loads(json.dumps(committed))
    tampered_paired["protocols"]["train24_test12_step12"]["early"]["paired"][
        "primary"
    ]["classification"] = "DISTINGUISHABLE_FROM_ZERO"
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_paired, fresh, "tampered paired classification"
        )

    tampered_hash = json.loads(json.dumps(committed))
    tampered_hash["metadata"]["source_measurement_sha256"] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_json_equal(
            tampered_hash, fresh, "tampered early metadata"
        )