#!/usr/bin/env python3
"""Regression guard for the pre-registered 2025 held-out SMA evaluation.

Pins the committed 2025 record's split, fixed rule, criteria, and metrics; proves
the verdict is the conjunction of C1-C4 and that C3 (deflated alpha ratio > 0.5)
is the binding failure; pins the 2020-2025 fixture hashes and the unchanged 2026
primary / top-2 held-out baselines; and proves the checks reject mutated records,
split boundaries, fixture hashes, integrity pins, and nondeterministic fields.

It does not re-run the backtest and executes no engine; it reads the committed
artifacts and the pure verification helpers. The gated reproduction test
(``test_2025_heldout_sma_reproduction.py``) re-runs the analysis only under
``QUANT_ALLOW_HELDOUT=1``.

Run with: python3 -m pytest tests/test_2025_heldout_sma_guard.py -q
"""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2025_heldout_sma as r  # noqa: E402

RECORD_PATH = r.RESULTS / r.RECORD_NAME
SUMMARY_PATH = r.RESULTS / r.SUMMARY_NAME

TOP_LEVEL_KEYS = {
    "schema_version",
    "kind",
    "preregistration",
    "status",
    "hypothesis",
    "method",
    "data",
    "primary_2025_heldout",
    "integrity",
    "interpretation",
    "limitations",
}

METHOD_KEYS = {
    "strategy",
    "fast_period",
    "slow_period",
    "commission",
    "slippage",
    "impact_coefficient",
    "initial_capital",
    "benchmarks",
    "primary_criteria",
    "include_walk_forward_in_primary_verdict",
    "parameter_search",
    "n_trials",
    "gate",
}

DATA_KEYS = {
    "instruments",
    "price_basis",
    "committed_2020_2025_sha256",
    "panel_rows",
    "panel_range",
    "uses_2026_data",
    "uses_network",
    "split",
}

FORBIDDEN_KEY_FRAGMENTS = (
    "elapsed",
    "timestamp",
    "generated_at",
    "created_at",
    "wall_clock",
)

EXPECTED_METRIC_FACTS = {
    "sharpe_ratio": 0.2026190391091518,
    "total_return": 0.04064942019758555,
    "benchmark_total_return": 0.11953272808369286,
    "alpha": 0.004322632483409334,
    "capacity": 58073701.96943283,
}

EXPECTED_METRIC_KEYS = {
    "sharpe_ratio",
    "total_return",
    "benchmark_total_return",
    "alpha",
    "deflated_alpha",
    "capacity",
    "test_resolution",
    "train_val_test_split",
}

EXPECTED_DA_FACTS = {
    "deflated_alpha_ratio": 0.453974025901309,
    "p_value": 0.546025974098691,
    "n_benchmarks": 2,
    "n_observations": 248,
}

EXPECTED_RESOLUTION_FACTS = {
    "n_test_observations": 248,
    "n_benchmarks": 2,
    "target_p_value": 0.1,
    "min_detectable_alpha": 0.25582406246348305,
}

EXPECTED_SPLIT = {
    "train": ("2020-01-02", "2023-12-29", 1006),
    "validation": ("2024-01-02", "2024-12-31", 252),
    "test": ("2025-01-02", "2025-12-30", 249),
}

EXPECTED_ENGINE_SPLIT = {
    "train_start": "2020-01-02 00:00:00",
    "train_end": "2023-12-29 00:00:00",
    "val_start": "2024-01-02 00:00:00",
    "val_end": "2024-12-31 00:00:00",
    "test_start": "2025-01-02 00:00:00",
    "test_end": "2025-12-30 00:00:00",
    "train_size": 1006,
    "val_size": 252,
    "test_size": 249,
}


def _load_record():
    assert RECORD_PATH.is_file(), f"missing 2025 held-out record: {RECORD_PATH}"
    return json.loads(RECORD_PATH.read_text())


def _load_summary():
    assert SUMMARY_PATH.is_file(), f"missing 2025 held-out summary: {SUMMARY_PATH}"
    return SUMMARY_PATH.read_text()


def _iter_dicts(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from _iter_dicts(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from _iter_dicts(item)


def _assert_no_nondeterministic_keys(record):
    for obj in _iter_dicts(record):
        for key in obj:
            lowered = key.lower()
            assert not any(fragment in lowered for fragment in FORBIDDEN_KEY_FRAGMENTS), (
                f"nondeterministic key present: {key!r}"
            )


def _assert_record(record):
    assert set(record) == TOP_LEVEL_KEYS, (
        f"top-level keys {sorted(record)} != {sorted(TOP_LEVEL_KEYS)}"
    )
    assert record["schema_version"] == 1
    assert record["kind"] == "pre_registered_2025_heldout_record"
    assert record["preregistration"] == "PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md"
    assert record["status"] == "completed"

    method = record["method"]
    assert set(method) == METHOD_KEYS, f"method keys {sorted(method)} != {sorted(METHOD_KEYS)}"
    assert method["strategy"] == "sma_crossover"
    assert method["fast_period"] == 10
    assert method["slow_period"] == 30
    assert method["commission"] == 0.0002
    assert method["slippage"] == 0.0001
    assert method["impact_coefficient"] == 0.1
    assert method["initial_capital"] == 100_000.0
    assert method["benchmarks"] == ["AAPL", "MSFT"]
    assert method["primary_criteria"] == [name for name, _ in r.CRITERIA]
    assert method["include_walk_forward_in_primary_verdict"] is False
    assert method["parameter_search"] is None
    assert method["n_trials"] is None
    assert method["gate"] == "QUANT_ALLOW_HELDOUT=1 explicit diagnostic override"

    data = record["data"]
    assert set(data) == DATA_KEYS, f"data keys {sorted(data)} != {sorted(DATA_KEYS)}"
    assert data["instruments"] == ["AAPL", "MSFT"]
    assert data["price_basis"] == "split-adjusted close, price returns only (dividends excluded)"
    assert data["committed_2020_2025_sha256"] == {
        "AAPL": "c11738a7db02b564ba3df3be32780c9e1c128889c34f86fb7f8ee65c43bbcc9a",
        "MSFT": "ef74c20de6cb8bebe1d97ca91857b82f96e523ee0ac349a2d671f0a17d24b253",
    }
    assert data["panel_rows"] == 1507
    assert data["panel_range"] == ["2020-01-02", "2025-12-30"]
    assert data["uses_2026_data"] is False
    assert data["uses_network"] is False

    split = data["split"]
    assert set(split) == {"train", "validation", "test", "fractions", "engine_split"}
    for key, expected in EXPECTED_SPLIT.items():
        assert tuple(split[key]) == expected, f"{key} split {split[key]} != {expected}"
    assert split["fractions"] == {
        "train": 0.6678832116788321,
        "validation": 0.16755142667551426,
        "test": 0.1645653616456536,
    }
    engine = split["engine_split"]
    assert engine["train_start"] == EXPECTED_ENGINE_SPLIT["train_start"]
    assert engine["train_end"] == EXPECTED_ENGINE_SPLIT["train_end"]
    assert engine["val_start"] == EXPECTED_ENGINE_SPLIT["val_start"]
    assert engine["val_end"] == EXPECTED_ENGINE_SPLIT["val_end"]
    assert engine["test_start"] == EXPECTED_ENGINE_SPLIT["test_start"]
    assert engine["test_end"] == EXPECTED_ENGINE_SPLIT["test_end"]
    assert engine["train_size"] == 1006
    assert engine["val_size"] == 252
    assert engine["test_size"] == 249
    sep = engine["separation_check"]
    assert sep["disjoint"] is True
    assert sep["chronological"] is True
    assert sep["train_val_overlap"] == 0
    assert sep["val_test_overlap"] == 0
    assert sep["train_test_overlap"] == 0

    primary = record["primary_2025_heldout"]
    assert set(primary) == {"verdict", "all_pass", "criteria", "metrics"}
    assert primary["verdict"] == "NOT SUPPORTED"
    assert primary["all_pass"] is False
    assert [c["name"] for c in primary["criteria"]] == [name for name, _ in r.CRITERIA]
    for c in primary["criteria"]:
        assert set(c) == {"name", "description", "passed"}

    metrics = primary["metrics"]
    assert set(metrics) == EXPECTED_METRIC_KEYS, (
        f"metrics keys {sorted(metrics)} != {sorted(EXPECTED_METRIC_KEYS)}"
    )
    for key, value in EXPECTED_METRIC_FACTS.items():
        assert metrics[key] == value, f"{key} {metrics[key]!r} != {value!r}"
    da = metrics["deflated_alpha"]
    for key, value in EXPECTED_DA_FACTS.items():
        assert da[key] == value, f"deflated_alpha.{key} {da[key]!r} != {value!r}"
    resolution = metrics["test_resolution"]
    for key, value in EXPECTED_RESOLUTION_FACTS.items():
        assert resolution[key] == value, (
            f"test_resolution.{key} {resolution[key]!r} != {value!r}"
        )

    # C1/C2/C4 pass, C3 is the only failure, and the verdict is the conjunction.
    flags = {c["name"]: c["passed"] for c in primary["criteria"]}
    assert flags["oos_sharpe_gt_zero"] is True
    assert flags["oos_total_return_positive"] is True
    assert flags["deflated_alpha_ratio_gt_threshold"] is False
    assert flags["capacity_gt_initial_capital"] is True
    assert sum(flags.values()) == 3
    assert primary["verdict"] == (
        "SUPPORTED" if all(flags.values()) else "NOT SUPPORTED"
    )
    assert primary["all_pass"] == all(flags.values())

    # Recompute C1-C4 independently from the metrics and compare.
    local = r._compute_criteria(metrics)
    assert local["passed"] == flags
    assert local["values"]["oos_sharpe_gt_zero"] == metrics["sharpe_ratio"]
    assert local["values"]["oos_total_return_positive"] == metrics["total_return"]
    assert local["values"]["deflated_alpha_ratio_gt_threshold"] == da["deflated_alpha_ratio"]
    assert local["values"]["capacity_gt_initial_capital"] == metrics["capacity"]

    integrity = record["integrity"]
    assert integrity == {
        "primary_2026_record_sha256": r.PINNED_PRIMARY_2026_SHA256,
        "heldout_dual_momentum_sha256": r.PINNED_HELDOUT_DUAL_MOMENTUM_SHA256,
        "heldout_zscore_mean_reversion_sha256": r.PINNED_HELDOUT_ZSCORE_SHA256,
        "baseline_unchanged": True,
    }
    _assert_no_nondeterministic_keys(record)
    assert isinstance(record["interpretation"], str) and record["interpretation"]
    assert len(record["limitations"]) >= 4
    assert any("2025 lies inside the 2026 validation window" in x for x in record["limitations"])


def test_record_exists_with_expected_shape():
    _assert_record(_load_record())


def test_split_boundaries_and_sizes_are_pinned():
    record = _load_record()
    _assert_record(record)


def test_primary_verdict_is_the_conjunction_and_c3_is_binding():
    record = _load_record()
    primary = record["primary_2025_heldout"]
    flags = {c["name"]: c["passed"] for c in primary["criteria"]}
    assert flags == {
        "oos_sharpe_gt_zero": True,
        "oos_total_return_positive": True,
        "deflated_alpha_ratio_gt_threshold": False,
        "capacity_gt_initial_capital": True,
    }
    assert primary["verdict"] == "NOT SUPPORTED"
    assert primary["all_pass"] is False
    da = primary["metrics"]["deflated_alpha"]
    assert da["deflated_alpha_ratio"] < 0.5
    assert da["p_value"] > 0.10


def test_integrity_pins_match_actual_baseline_files():
    record = _load_record()
    integrity = record["integrity"]
    assert integrity["primary_2026_record_sha256"] == r._sha256(r.PRIMARY_2026_RECORD)
    assert integrity["heldout_dual_momentum_sha256"] == r._sha256(r.HELDOUT_DUAL_MOMENTUM)
    assert integrity["heldout_zscore_mean_reversion_sha256"] == r._sha256(r.HELDOUT_ZSCORE)
    assert integrity["baseline_unchanged"] is True
    # Pinned constants must equal the actual current files (no silent drift).
    assert r.PINNED_PRIMARY_2026_SHA256 == r._sha256(r.PRIMARY_2026_RECORD)
    assert r.PINNED_HELDOUT_DUAL_MOMENTUM_SHA256 == r._sha256(r.HELDOUT_DUAL_MOMENTUM)
    assert r.PINNED_HELDOUT_ZSCORE_SHA256 == r._sha256(r.HELDOUT_ZSCORE)


def test_committed_fixtures_match_pinned_hashes():
    record = _load_record()
    for symbol, expected in record["data"]["committed_2020_2025_sha256"].items():
        path = r.REAL / f"{symbol}.csv"
        assert path.is_file(), f"missing fixture: {path}"
        assert r._sha256(path) == expected


def test_summary_is_deterministic_render_of_the_record():
    record = _load_record()
    expected = r._summary(record)
    assert _load_summary() == expected
    assert "NOT SUPPORTED" in _load_summary()
    assert "0.453974025901309" in _load_summary()
    assert "Generated:" not in _load_summary()
    import re

    assert not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", _load_summary())


def test_verify_split_rejects_mutated_boundaries_and_sizes():
    record = _load_record()
    base = copy.deepcopy(record["data"]["split"]["engine_split"])

    mutated = copy.deepcopy(base)
    mutated["test_end"] = "2025-12-31 00:00:00"
    with pytest.raises(RuntimeError):
        r._verify_split(mutated)

    mutated = copy.deepcopy(base)
    mutated["val_end"] = "2025-01-01 00:00:00"
    with pytest.raises(RuntimeError):
        r._verify_split(mutated)

    mutated = copy.deepcopy(base)
    mutated["separation_check"]["test_size"] = 248
    with pytest.raises(RuntimeError):
        r._verify_split(mutated)

    mutated = copy.deepcopy(base)
    mutated["separation_check"]["disjoint"] = False
    with pytest.raises(RuntimeError):
        r._verify_split(mutated)

    mutated = copy.deepcopy(base)
    mutated["separation_check"]["chronological"] = False
    with pytest.raises(RuntimeError):
        r._verify_split(mutated)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda record: record["primary_2025_heldout"].update(verdict="SUPPORTED"),
        lambda record: record["primary_2025_heldout"].update(all_pass=True),
        lambda record: record["primary_2025_heldout"]["criteria"][2].__setitem__(
            "passed", True
        ),
        lambda record: record["primary_2025_heldout"]["metrics"]["deflated_alpha"].__setitem__(
            "deflated_alpha_ratio", 0.6
        ),
        lambda record: record["primary_2025_heldout"]["metrics"].__setitem__(
            "sharpe_ratio", 1.0
        ),
        lambda record: record["primary_2025_heldout"]["metrics"]["deflated_alpha"].__setitem__(
            "n_observations", 247
        ),
        lambda record: record["data"]["split"].__setitem__(
            "test", ["2025-01-02", "2025-12-30", 248]
        ),
        lambda record: record["data"]["split"]["engine_split"].__setitem__(
            "test_size", 248
        ),
        lambda record: record["data"]["committed_2020_2025_sha256"].__setitem__(
            "AAPL", "0" * 64
        ),
        lambda record: record["integrity"].__setitem__(
            "primary_2026_record_sha256", "0" * 64
        ),
        lambda record: record["primary_2025_heldout"]["metrics"].__setitem__(
            "generated_at", "2026-12-29T00:00:00Z"
        ),
        lambda record: record["primary_2025_heldout"]["metrics"].__setitem__(
            "elapsed_s", 0.0
        ),
    ],
)
def test_guard_rejects_mutated_record(mutate):
    record = copy.deepcopy(_load_record())
    mutate(record)
    with pytest.raises(AssertionError):
        _assert_record(record)


@pytest.mark.parametrize(
    "metrics",
    [
        {
            "sharpe_ratio": 0.0,
            "total_return": 0.0,
            "deflated_alpha": {"deflated_alpha_ratio": 0.5},
            "capacity": 100_000.0,
        },
        {
            "sharpe_ratio": 1e-12,
            "total_return": 1e-12,
            "deflated_alpha": {"deflated_alpha_ratio": 0.5000001},
            "capacity": 100_000.01,
        },
        {
            "sharpe_ratio": None,
            "total_return": None,
            "deflated_alpha": None,
            "capacity": None,
        },
        {
            "sharpe_ratio": -1.0,
            "total_return": -0.01,
            "deflated_alpha": {"deflated_alpha_ratio": 0.9},
            "capacity": 1.0,
        },
    ],
)
def test_recompute_criteria_uses_strict_thresholds(metrics):
    local = r._compute_criteria(metrics)
    assert local["passed"]["oos_sharpe_gt_zero"] == (
        (metrics["sharpe_ratio"] or 0) > 0
    )
    assert local["passed"]["oos_total_return_positive"] == (
        (metrics["total_return"] or 0) > 0
    )
    da_ratio = (metrics["deflated_alpha"] or {}).get("deflated_alpha_ratio")
    assert local["passed"]["deflated_alpha_ratio_gt_threshold"] == (
        da_ratio is not None and float(da_ratio) > 0.5
    )
    capacity = metrics.get("capacity")
    assert local["passed"]["capacity_gt_initial_capital"] == (
        capacity is not None and float(capacity) > 100_000.0
    )


def test_verify_pins_rejects_mutated_baseline(monkeypatch, tmp_path):
    tampered = tmp_path / "tampered_2026_record.json"
    tampered.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(r, "PRIMARY_2026_RECORD", tampered)
    with pytest.raises(ValueError):
        r._verify_pins()


def test_verify_pins_rejects_missing_baseline(monkeypatch, tmp_path):
    monkeypatch.setattr(r, "PRIMARY_2026_RECORD", tmp_path / "missing.json")
    with pytest.raises(FileNotFoundError):
        r._verify_pins()


def test_cli_is_gated_without_override():
    env = os.environ.copy()
    env.pop("QUANT_ALLOW_HELDOUT", None)
    result = subprocess.run(
        [sys.executable, str(r.ROOT / "run_2025_heldout_sma.py")],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0
    assert "GATED" in result.stdout
    assert "QUANT_ALLOW_HELDOUT=1" in result.stdout