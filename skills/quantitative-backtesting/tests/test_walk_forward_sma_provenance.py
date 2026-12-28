#!/usr/bin/env python3
"""
Provenance regression guard for the committed SMA walk-forward artifact and its
input vintage under ``skills/quantitative-backtesting/``.

The committed artifact
``results/walk_forward_summary.json`` is the pooled 3-period SMA crossover
(fast 20 / slow 50, book pricing, panel warmup, train 24 / test 12 / step 12)
result over the committed input vintage ending 2025-01-02 (747 OOS
observations). Its ``config.data`` must point at a repo-committed fixture, not
at an ephemeral /tmp path, and that fixture must be the exact documented
prefix (``date < 2025-01-03``) of the full committed
``triple_panel.csv``. The test reruns the walk-forward CLI from the committed
fixture and compares every leaf of the regenerated summary and metrics to the
committed artifacts, so a silent fixture swap, truncation drift, or
reproduction break fails loudly.

This is a provenance/reproducibility lock only. It makes no claim about
strategy performance; the committed verdict remains NOT SUPPORTED and is not
evidence of profitability.

Run with: python3 skills/quantitative-backtesting/tests/test_walk_forward_sma_provenance.py
Requires: pytest, pandas.
"""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
SKILLS_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"
FIXTURE_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
FULL_PANEL = FIXTURE_DIR / "triple_panel.csv"
TRUNCATED_PANEL = FIXTURE_DIR / "triple_panel_pre20250103.csv"
WALK_FORWARD_SUMMARY = SKILLS_DIR / "results" / "walk_forward_summary.json"
METRICS = SKILLS_DIR / "results" / "metrics.json"
WALK_FORWARD_SCRIPT = SKILLS_DIR / "scripts" / "walk_forward.py"

RELATIVE_INPUT = (
    "skills/quantitative-backtesting/assets/example_data/real_market_data/"
    "triple_panel_pre20250103.csv"
)
TRUNCATION_CUTOFF = "2025-01-03"

EXPECTED_FULL_ROWS = 4521
EXPECTED_TRUNCATED_ROWS = 3777
EXPECTED_START = "2020-01-02"
EXPECTED_END = "2025-01-02"
EXPECTED_OBS = 747
EXPECTED_SHARPE = -0.026002775432157444
EXPECTED_TOTAL_RETURN = 0.011896416474446836
FIXTURE_SHA256 = "d4d87fa34b9d9ef8e9219e92b56e7a125dc9e265ecaea236786a61c8b73c5367"
FIXTURE_SIZE = 363577


def _load_json(path: Path):
    assert path.exists(), f"missing JSON artifact: {path}"
    return json.loads(path.read_text(encoding="utf-8"))


def _flatten_leaves(obj, prefix=""):
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from _flatten_leaves(value, f"{prefix}/{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from _flatten_leaves(value, f"{prefix}/{index}")
    else:
        yield prefix, obj


def _assert_leaves_equal(actual, expected, context):
    actual_leaves = dict(_flatten_leaves(actual))
    expected_leaves = dict(_flatten_leaves(expected))
    assert set(actual_leaves) == set(expected_leaves), (
        f"{context}: key sets differ: "
        f"{sorted(set(actual_leaves) ^ set(expected_leaves))[:10]}"
    )
    diffs = []
    for key in sorted(actual_leaves):
        got, want = actual_leaves[key], expected_leaves[key]
        if isinstance(got, float) and isinstance(want, (int, float)) and not isinstance(got, bool):
            if not math.isclose(got, float(want), rel_tol=1e-12, abs_tol=0.0):
                diffs.append((key, got, want))
        elif got != want:
            diffs.append((key, got, want))
    assert not diffs, (
        f"{context}: {len(diffs)} leaf difference(s): {diffs[:10]}"
    )


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_truncated_fixture_is_exact_prefix_of_full_panel():
    assert FULL_PANEL.exists(), f"full fixture missing: {FULL_PANEL}"
    assert TRUNCATED_PANEL.exists(), f"truncated fixture missing: {TRUNCATED_PANEL}"

    full = pd.read_csv(FULL_PANEL)
    truncated = pd.read_csv(TRUNCATED_PANEL)
    expected = (
        full[pd.to_datetime(full["date"]) < TRUNCATION_CUTOFF]
        .reset_index(drop=True)
    )

    assert len(full) == EXPECTED_FULL_ROWS, len(full)
    assert len(truncated) == EXPECTED_TRUNCATED_ROWS, len(truncated)
    assert len(expected) == EXPECTED_TRUNCATED_ROWS, len(expected)
    assert list(truncated.columns) == list(expected.columns)
    pd.testing.assert_frame_equal(truncated, expected, check_dtype=True)

    assert truncated["date"].iloc[0] == EXPECTED_START
    assert truncated["date"].iloc[-1] == EXPECTED_END
    assert (pd.to_datetime(truncated["date"]) < pd.Timestamp(TRUNCATION_CUTOFF)).all()
    assert len(full) > len(truncated), "fixture must actually be truncated"


def test_truncated_fixture_identity_is_pinned():
    assert TRUNCATED_PANEL.stat().st_size == FIXTURE_SIZE, (
        f"size mismatch: {TRUNCATED_PANEL.stat().st_size} != {FIXTURE_SIZE}"
    )
    assert _sha256(TRUNCATED_PANEL) == FIXTURE_SHA256, (
        "fixture sha256 mismatch; re-pin deliberately, do not silently accept"
    )


def test_committed_walk_forward_records_the_committed_fixture():
    artifact = _load_json(WALK_FORWARD_SUMMARY)
    config = artifact["config"]
    summary = artifact["summary"]

    assert config["data"] == RELATIVE_INPUT, (
        "artifact must record the repo-committed fixture, not an ephemeral path"
    )
    assert config["strategy"] == "sma_crossover"
    assert config["symbol"] == "SPY"
    assert config["multi_symbol"] is True
    assert (config["train_months"], config["test_months"], config["step_months"]) == (
        24,
        12,
        12,
    )
    assert config["panel_pricing"] == "book"
    assert summary["panel_warmup"] is True
    assert config["param_grid"] == {"fast_period": [20], "slow_period": [50]}
    assert config["point_in_time_validation"]["passed"] is True

    assert summary["n_periods"] == 3
    assert summary["periods_with_position"] == 3
    assert summary["oos_sharpe"] == pytest.approx(
        EXPECTED_SHARPE, rel=1e-15, abs=1e-15
    )
    assert summary["total_oos_return"] == pytest.approx(
        EXPECTED_TOTAL_RETURN, rel=1e-15, abs=1e-15
    )
    assert summary["verdict"] == "NOT SUPPORTED"


def test_committed_walk_forward_reproduces_from_committed_fixture():
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "wf_out"
        command = [
            sys.executable,
            str(WALK_FORWARD_SCRIPT),
            "walk-forward",
            "--data",
            RELATIVE_INPUT,
            "--strategy",
            "sma_crossover",
            "--symbol",
            "SPY",
            "--multi-symbol",
            "--train-months",
            "24",
            "--test-months",
            "12",
            "--step-months",
            "12",
            "--param-grid",
            json.dumps({"fast_period": [20], "slow_period": [50]}),
            "--panel-pricing",
            "book",
            "--panel-warmup",
            "--output",
            str(output),
        ]
        proc = subprocess.run(
            command,
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc.returncode == 0, (
            f"walk-forward CLI failed ({proc.returncode})\n"
            f"stdout:\n{proc.stdout[-2000:]}\nstderr:\n{proc.stderr[-2000:]}"
        )

        fresh_summary = _load_json(output / "walk_forward_summary.json")
        fresh_metrics = _load_json(output / "metrics.json")
    committed_summary = _load_json(WALK_FORWARD_SUMMARY)
    committed_metrics = _load_json(METRICS)

    _assert_leaves_equal(fresh_summary, committed_summary, "walk_forward_summary")
    _assert_leaves_equal(fresh_metrics, committed_metrics, "metrics")
    assert fresh_summary["summary"]["n_periods"] == 3
    assert fresh_summary["summary"]["oos_sharpe"] == pytest.approx(
        EXPECTED_SHARPE, rel=1e-15, abs=1e-15
    )
    assert len(fresh_summary["summary"]["regime_analysis"]["regime_periods"]) > 0


# ---------------------------------------------------------------------------
# Standalone runner (mirrors repo convention: TEST_REGISTRY + main()).
# ---------------------------------------------------------------------------

TEST_REGISTRY = [
    ("test_truncated_fixture_is_exact_prefix_of_full_panel", test_truncated_fixture_is_exact_prefix_of_full_panel),
    ("test_truncated_fixture_identity_is_pinned", test_truncated_fixture_identity_is_pinned),
    ("test_committed_walk_forward_records_the_committed_fixture", test_committed_walk_forward_records_the_committed_fixture),
    ("test_committed_walk_forward_reproduces_from_committed_fixture", test_committed_walk_forward_reproduces_from_committed_fixture),
]


def main() -> int:
    failures = 0
    for name, fn in TEST_REGISTRY:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            traceback.print_exc()
    print(f"\n{len(TEST_REGISTRY) - failures}/{len(TEST_REGISTRY)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())