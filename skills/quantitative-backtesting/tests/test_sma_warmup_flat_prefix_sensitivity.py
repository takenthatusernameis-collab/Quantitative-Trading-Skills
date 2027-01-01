#!/usr/bin/env python3
"""Regression guard for the SMA genuine-flat prefix sensitivity.

The sensitivity must identify exactly the warm periods with genuine leading
flatness, drop their leading zero returns with a date-preserving split
(``W - k``), and classify each affected protocol with the pre-registered rule
in ``PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md``. It pins the
committed JSON against a fresh build, the affected-period set, the
classification, the bar-count identities, and the series-level tail/full
identities. It is a measurement guard, not a profitability claim.

The committed data has exactly three affected periods, all in the 2022-07-02
test window, each with 9 genuine-flat signal bars and 8 leading zero returns.
The pre-registered classification for the committed data is
``FLAT_PREFIX_NOT_MATERIAL`` for all three; this guard will fail if the
measurement, the affected set, or the rule changes without a matching
pre-registration update.
"""
import importlib.util
import json
import math
from pathlib import Path

import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
SENSITIVITY_SCRIPT = (
    SKILLS_DIR / "scripts" / "measure_sma_warmup_flat_prefix_sensitivity.py"
)
COMMITTED_JSON = (
    SKILLS_DIR / "WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json"
)
PREREGISTRATION = (
    SKILLS_DIR / "PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md"
)

MATERIAL_IMPROVE = 0.25
SIGN_FLIP_MIN_IMPROVE = 0.10

EXPECTED_AFFECTED = {
    "train18_test12_step12": (1, "2022-07-02", 8, 9, 0, 48),
    "train30_test12_step12": (0, "2022-07-02", 8, 9, 0, 48),
    "train12_test6_step6": (3, "2022-07-02", 8, 9, 0, 48),
}
UNAFFECTED_PROTOCOLS = {
    "train24_test12_step12",
    "train36_test12_step12",
    "train12_test12_step12",
}


def _load_sensitivity():
    spec = importlib.util.spec_from_file_location(
        "measure_sma_warmup_flat_prefix_sensitivity", SENSITIVITY_SCRIPT
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def sensitivity():
    return _load_sensitivity()


@pytest.fixture(scope="module")
def fresh(sensitivity):
    return sensitivity.build_output()


@pytest.fixture(scope="module")
def detailed(sensitivity):
    return sensitivity.build_output(include_series=True)


def _assert_close(actual, expected, label, rel_tol=1e-12, abs_tol=0.0):
    if isinstance(expected, dict):
        assert set(actual) == set(expected), f"{label}: keys differ"
        for key in expected:
            _assert_close(
                actual[key], expected[key], f"{label}.{key}", rel_tol, abs_tol
            )
    elif isinstance(expected, list):
        assert len(actual) == len(expected), f"{label}: length differs"
        for index, (left, right) in enumerate(zip(actual, expected)):
            _assert_close(
                left, right, f"{label}[{index}]", rel_tol, abs_tol
            )
    elif isinstance(expected, float) or isinstance(expected, int):
        assert math.isclose(
            float(actual), float(expected), rel_tol=rel_tol, abs_tol=abs_tol
        ), f"{label}: {actual!r} != {expected!r}"
    else:
        assert actual == expected, f"{label}: {actual!r} != {expected!r}"


def _expected_classification(original_early_sharpe, modified_early_sharpe):
    improvement = modified_early_sharpe - original_early_sharpe
    if improvement >= MATERIAL_IMPROVE:
        return "FLAT_PREFIX_MATERIAL"
    if (
        original_early_sharpe < 0
        and modified_early_sharpe >= 0
        and improvement >= SIGN_FLIP_MIN_IMPROVE
    ):
        return "FLAT_PREFIX_MATERIAL"
    return "FLAT_PREFIX_NOT_MATERIAL"


def test_committed_json_matches_fresh_measurement(fresh):
    committed = json.loads(COMMITTED_JSON.read_text())
    _assert_close(committed, fresh, "committed sensitivity JSON")


def test_preregistration_exists_and_declares_rule():
    text = PREREGISTRATION.read_text()
    assert "FLAT_PREFIX_MATERIAL" in text
    assert "FLAT_PREFIX_NOT_MATERIAL" in text
    assert "0.25" in text
    assert "0.10" in text
    assert "W - k" in text or "W-k" in text


def test_affected_period_set_is_exactly_the_2022_07_02_windows(fresh):
    protocols = fresh["protocols"]
    assert set(protocols) == {
        "train24_test12_step12",
        "train36_test12_step12",
        "train18_test12_step12",
        "train30_test12_step12",
        "train12_test12_step12",
        "train12_test6_step6",
    }
    for name, expected in EXPECTED_AFFECTED.items():
        period_index, start, k, genuine, forced, W = expected
        assert len(protocols[name]["affected_periods"]) == 1, name
        affected = protocols[name]["affected_periods"][0]
        assert affected["period_index"] == period_index, name
        assert affected["test_start"] == start, name
        assert affected["leading_zero_returns"] == k, name
        assert affected["signal_leading_zeros"] == k + 1, name
        assert affected["genuine_flat_bars"] == genuine, name
        assert affected["forced_sma_warmup_bars"] == forced, name
        assert affected["cold_leading_zero_bars"] == W, name
    for name in UNAFFECTED_PROTOCOLS:
        assert protocols[name]["affected_periods"] == [], name
        assert protocols[name]["classification"] == "INSUFFICIENT_DATA", name


def test_classification_matches_pre_registered_rule(fresh):
    for name, protocol in fresh["protocols"].items():
        if not protocol["affected_periods"]:
            assert protocol["classification"] == "INSUFFICIENT_DATA", name
            continue
        original_early = protocol["original_decomposition"]["early"]["sharpe"]
        modified_early = protocol["modified_decomposition"]["early"]["sharpe"]
        expected = _expected_classification(original_early, modified_early)
        assert protocol["classification"] == expected, name
        assert protocol["decision_reason"], name


def test_committed_classification_is_not_material(fresh):
    classified = {
        name: protocol["classification"]
        for name, protocol in fresh["protocols"].items()
        if protocol["affected_periods"]
    }
    assert classified == {
        "train18_test12_step12": "FLAT_PREFIX_NOT_MATERIAL",
        "train30_test12_step12": "FLAT_PREFIX_NOT_MATERIAL",
        "train12_test6_step6": "FLAT_PREFIX_NOT_MATERIAL",
    }


def test_modified_bars_and_tail_identities(fresh):
    for name, protocol in fresh["protocols"].items():
        original = protocol["original_decomposition"]
        modified = protocol["modified_decomposition"]
        dropped = sum(modified["dropped_prefix_bars_per_period"])
        assert original["full_bars"] - modified["full_bars"] == dropped, name
        assert original["early_bars"] - modified["early_bars"] == dropped, name
        assert modified["early_boundary_bars"] == original["early_bars"], name
        assert modified["tail_bars"] == original["tail_bars"], name
        assert modified["cold_tail"] == original["cold_tail"], name
        # Dropping zero-return leaves cumulative return unchanged.
        assert math.isclose(
            modified["full"]["total_return"],
            original["full"]["total_return"],
            rel_tol=0.0,
            abs_tol=1e-15,
        ), name
        assert math.isclose(
            modified["early"]["total_return"],
            original["early"]["total_return"],
            rel_tol=0.0,
            abs_tol=1e-15,
        ), name
        # The tail is date-preserving, so its metrics are identical.
        assert modified["tail"] == original["tail"], name


def test_series_level_full_equals_early_plus_tail_and_tail_is_preserved(detailed):
    for name, protocol in detailed["protocols"].items():
        original = protocol["series"]["original"]
        modified = protocol["series"]["modified"]
        expected_tail = pd.concat(
            [original["tail"], modified["tail"]], axis=0
        ).sort_index()
        # modified tail must equal the original tail exactly.
        pd.testing.assert_series_equal(
            modified["tail"].sort_index(),
            original["tail"].sort_index(),
            check_names=False,
            check_exact=True,
        )
        # modified full == modified early + modified tail.
        reconstructed = pd.concat(
            [modified["early"], modified["tail"]], axis=0
        ).sort_index()
        pd.testing.assert_series_equal(
            modified["full"].sort_index(),
            reconstructed,
            check_names=False,
            check_exact=True,
        )
        # modified full is the original full with the dropped zero-return prefix
        # removed; its cumulative return is therefore unchanged.
        assert math.isclose(
            float((1 + modified["full"]).prod() - 1),
            float((1 + original["full"]).prod() - 1),
            rel_tol=0.0,
            abs_tol=1e-15,
        ), name
        assert len(modified["tail"]) == len(original["tail"]), name
        assert len(modified["full"]) == len(original["full"]) - sum(
            protocol["modified_decomposition"]["dropped_prefix_bars_per_period"]
        ), name