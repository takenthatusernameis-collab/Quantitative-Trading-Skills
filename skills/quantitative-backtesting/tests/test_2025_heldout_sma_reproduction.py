#!/usr/bin/env python3
"""Gated reproduction test for the pre-registered 2025 held-out SMA evaluation.

Skips unless QUANT_ALLOW_HELDOUT=1. When enabled, it re-runs the analysis into
temporary directories and asserts:
- the fresh record and summary are byte-identical to the committed artifacts;
- two consecutive fresh runs are byte-identical (determinism);
- the engine received only 2020-2025 panels (1507 rows, no 2026 dates) and the
  frozen rule/split fractions, never the 2026 snapshot or the raw committed
  fixtures;
- the committed baseline pins still hold.

Run with:
    QUANT_ALLOW_HELDOUT=1 python3 -m pytest \
      skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py -q
"""

import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2025_heldout_sma as r  # noqa: E402

GATE_REASON = (
    "2025 held-out reproduction is gated: set QUANT_ALLOW_HELDOUT=1 to run it"
)

pytestmark = pytest.mark.skipif(
    os.environ.get("QUANT_ALLOW_HELDOUT") != "1",
    reason=GATE_REASON,
)


def test_fresh_reproduction_matches_committed_artifacts():
    with tempfile.TemporaryDirectory(prefix="oos2025_repro_") as tmp:
        out = Path(tmp)
        r.analyze(out)
        fresh_record = (out / r.RECORD_NAME).read_bytes()
        fresh_summary = (out / r.SUMMARY_NAME).read_bytes()
        assert fresh_record == (r.RESULTS / r.RECORD_NAME).read_bytes()
        assert fresh_summary == (r.RESULTS / r.SUMMARY_NAME).read_bytes()


def test_two_fresh_runs_are_byte_identical():
    with tempfile.TemporaryDirectory(prefix="oos2025_repro_a_") as tmp_a, tempfile.TemporaryDirectory(
        prefix="oos2025_repro_b_"
    ) as tmp_b:
        r.analyze(tmp_a)
        r.analyze(tmp_b)
        for name in (r.RECORD_NAME, r.SUMMARY_NAME):
            assert (Path(tmp_a) / name).read_bytes() == (Path(tmp_b) / name).read_bytes()


def test_engine_received_only_2020_2025_panels_and_frozen_rule(monkeypatch):
    captured = {}
    original = r.smh.run_hypothesis_test

    def wrapper(*args, **kwargs):
        import pandas as pd

        data_path = Path(args[0])
        benchmark_path = Path(kwargs["benchmark_path"])
        captured["data_path"] = str(data_path)
        captured["benchmark_path"] = str(benchmark_path)
        captured["kwargs"] = dict(kwargs)
        df = pd.read_csv(data_path)
        bm = pd.read_csv(benchmark_path)
        captured["data_rows"] = int(len(df))
        captured["data_min"] = str(df["date"].min())
        captured["data_max"] = str(df["date"].max())
        captured["benchmark_rows"] = int(len(bm))
        captured["benchmark_max"] = str(bm["date"].max())
        captured["data_has_2026"] = bool((df["date"] >= "2026-01-01").any())
        captured["benchmark_has_2026"] = bool((bm["date"] >= "2026-01-01").any())
        captured["parent_real"] = str(data_path.parent).endswith("real_market_data")
        return original(*args, **kwargs)

    monkeypatch.setattr(r.smh, "run_hypothesis_test", wrapper)

    with tempfile.TemporaryDirectory(prefix="oos2025_paths_") as tmp:
        r.analyze(tmp)

    assert captured["data_path"].endswith("AAPL_2020_2025.csv")
    assert captured["benchmark_path"].endswith("MSFT_2020_2025.csv")
    assert not captured["parent_real"], "engine must not read raw committed fixtures"
    assert "2026_oos" not in captured["data_path"]
    assert "2026_oos" not in captured["benchmark_path"]
    assert captured["data_rows"] == 1507
    assert captured["benchmark_rows"] == 1507
    assert captured["data_min"] == "2020-01-02"
    assert captured["benchmark_max"] == "2025-12-30"
    assert captured["data_has_2026"] is False
    assert captured["benchmark_has_2026"] is False

    kwargs = captured["kwargs"]
    assert kwargs["impact_coefficient"] == 0.1
    assert kwargs["train_frac"] == pytest.approx((1006 + 0.5) / 1507, rel=0, abs=1e-15)
    assert kwargs["val_frac"] == pytest.approx((252 + 0.5) / 1507, rel=0, abs=1e-15)
    assert kwargs["test_frac"] == pytest.approx(1.0 - kwargs["train_frac"] - kwargs["val_frac"])
    assert kwargs["include_walk_forward"] is False


def test_committed_record_remains_not_supported_with_c3_binding():
    record = json.loads((r.RESULTS / r.RECORD_NAME).read_text())
    primary = record["primary_2025_heldout"]
    assert primary["verdict"] == "NOT SUPPORTED"
    assert primary["all_pass"] is False
    flags = {c["name"]: c["passed"] for c in primary["criteria"]}
    assert flags["deflated_alpha_ratio_gt_threshold"] is False
    assert flags["oos_sharpe_gt_zero"] is True
    assert flags["oos_total_return_positive"] is True
    assert flags["capacity_gt_initial_capital"] is True
    da = primary["metrics"]["deflated_alpha"]
    assert da["deflated_alpha_ratio"] < 0.5
    assert da["p_value"] > 0.10


def test_baseline_pins_still_hold():
    r._verify_pins()