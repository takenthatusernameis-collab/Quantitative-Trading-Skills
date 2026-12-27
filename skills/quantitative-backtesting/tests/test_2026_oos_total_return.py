"""Regression guard for the pre-registered 2026 total-return OOS test.

Re-runs the fixed-rule total-return evaluation and pins its metrics/verdict/split
so a silent change to the data, adjustment, rule, costs, thresholds, or split
logic is caught. It also cross-checks capacity on the raw-price basis, confirms
the total-return panel's raw_close matches the committed price-only panel, and
verifies that the price-only 2026 record and its pinned metrics are unchanged.
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2026_oos_total_return as rtr  # noqa: E402

PINNED = {
    "verdict": "NOT SUPPORTED",
    "sharpe_ratio": 0.8092810294836369,
    "total_return": 0.1704979482024811,
    "deflated_alpha_ratio": 0.25830879501770343,
    "capacity": 74609839.14400864,
    "n_train": 1006,
    "n_val": 501,
    "n_test": 247,
}
PRICE_ONLY_PINNED = {
    "verdict": "NOT SUPPORTED",
    "sharpe_ratio": 0.7959094130553022,
    "total_return": 0.1675257727571,
    "deflated_alpha_ratio": 0.2597434247268515,
    "capacity": 74609839.14400864,
}


def _build_and_run():
    """Build both panels, run the total-return and raw-price primaries."""
    with tempfile.TemporaryDirectory(prefix="oos2026_tr_guard_") as tmp:
        tmp_path = Path(tmp)
        raw_panels, adjusted_panels = rtr._build_panels(tmp_path)
        n = len(raw_panels["AAPL"])
        n_train = int((raw_panels["AAPL"]["date"] <= rtr.TRAIN_END).sum())
        n_val = int(
            (
                (raw_panels["AAPL"]["date"] >= rtr.VAL_START)
                & (raw_panels["AAPL"]["date"] <= rtr.VAL_END)
            ).sum()
        )
        n_test = int((raw_panels["AAPL"]["date"] >= rtr.TEST_START).sum())
        assert n == n_train + n_val + n_test
        train_frac, val_frac, test_frac = rtr._fractions_for_boundaries(
            n, n_train, n_train + n_val
        )
        tr = rtr._run_primary(
            tmp_path / "AAPL_total_return_2020_2026.csv",
            tmp_path / "MSFT_total_return_2020_2026.csv",
            train_frac,
            val_frac,
            test_frac,
        )
        raw = rtr._run_primary(
            tmp_path / "AAPL_raw_2020_2026.csv",
            tmp_path / "MSFT_raw_2020_2026.csv",
            train_frac,
            val_frac,
            test_frac,
        )
        rtr._verify_split(
            tr["metrics"]["train_val_test_split"], n_train, n_val, n_test
        )
        rtr._verify_split(
            raw["metrics"]["train_val_test_split"], n_train, n_val, n_test
        )
        return tr, raw, (n_train, n_val, n_test)


def test_total_return_oos_split_boundaries():
    tr, _, _ = _build_and_run()
    split = tr["metrics"]["train_val_test_split"]
    assert split["test_start"] == "2026-01-02 00:00:00"
    assert split["test_end"] == "2026-12-24 00:00:00"
    assert split["train_end"] == "2023-12-29 00:00:00"
    assert split["val_start"] == "2024-01-02 00:00:00"
    sep = split["separation_check"]
    assert sep["disjoint"] and sep["chronological"]


def test_total_return_oos_pinned_metrics():
    tr, _, _ = _build_and_run()
    m = tr["metrics"]
    assert tr["verdict"] == PINNED["verdict"]
    assert abs(m["sharpe_ratio"] - PINNED["sharpe_ratio"]) < 1e-9
    assert abs(m["total_return"] - PINNED["total_return"]) < 1e-9
    da = m.get("deflated_alpha") or {}
    assert abs(da.get("deflated_alpha_ratio", 0) - PINNED["deflated_alpha_ratio"]) < 1e-9
    assert abs(m.get("capacity", 0) - PINNED["capacity"]) < 1e-6
    criteria = rtr._capacity_criteria(
        tr["criteria"], tr["metrics"], tr["metrics"]["capacity"]
    )
    criteria = {c["name"]: c for c in criteria}
    assert set(criteria) == {
        "oos_sharpe_gt_zero",
        "oos_total_return_positive",
        "deflated_alpha_ratio_gt_threshold",
        "capacity_gt_initial_capital",
    }
    assert criteria["oos_sharpe_gt_zero"]["passed"] is True
    assert criteria["oos_total_return_positive"]["passed"] is True
    assert criteria["deflated_alpha_ratio_gt_threshold"]["passed"] is False
    assert criteria["capacity_gt_initial_capital"]["passed"] is True
    assert abs(criteria["deflated_alpha_ratio_gt_threshold"]["observed"]
               - PINNED["deflated_alpha_ratio"]) < 1e-9
    assert criteria["deflated_alpha_ratio_gt_threshold"]["threshold"] == 0.5
    assert criteria["capacity_gt_initial_capital"]["observed"] == PINNED["capacity"]
    assert criteria["capacity_gt_initial_capital"]["threshold"] == 100_000.0


def test_total_return_capacity_matches_raw_basis():
    tr, raw, _ = _build_and_run()
    tr_cap = tr["metrics"]["capacity"]
    raw_cap = raw["metrics"]["capacity"]
    assert tr_cap == pytest.approx(PINNED["capacity"], rel=0, abs=1e-6)
    assert raw_cap == pytest.approx(PINNED["capacity"], rel=0, abs=1e-6)
    assert tr_cap == raw_cap
    # The raw-price run must reproduce the committed price-only record's
    # non-capacity metrics and verdict exactly, proving the total-return runner
    # did not alter the price-only path.
    assert raw["verdict"] == PRICE_ONLY_PINNED["verdict"]
    assert abs(raw["metrics"]["sharpe_ratio"]
               - PRICE_ONLY_PINNED["sharpe_ratio"]) < 1e-12
    assert abs(raw["metrics"]["total_return"]
               - PRICE_ONLY_PINNED["total_return"]) < 1e-12
    assert abs((raw["metrics"].get("deflated_alpha") or {})
               .get("deflated_alpha_ratio", 0)
               - PRICE_ONLY_PINNED["deflated_alpha_ratio"]) < 1e-12


def test_total_return_record_consistent_and_price_only_unchanged():
    rec_path = ROOT / "results" / "2026_oos_total_return" / "2026_oos_total_return_record.json"
    assert rec_path.exists(), "missing total-return 2026 record"
    rec = json.loads(rec_path.read_text())
    primary = rec["primary_total_return_oos"]
    assert primary["verdict"] == PINNED["verdict"]
    assert primary["all_pass"] is False
    m = primary["metrics"]
    assert abs(m["sharpe_ratio"] - PINNED["sharpe_ratio"]) < 1e-9
    assert abs(m["total_return"] - PINNED["total_return"]) < 1e-9
    assert abs((m.get("deflated_alpha") or {})
               .get("deflated_alpha_ratio", 0)
               - PINNED["deflated_alpha_ratio"]) < 1e-9
    assert m["capacity"] == pytest.approx(PINNED["capacity"], rel=0, abs=1e-6)

    cross = rec["data"]["capacity_cross_check"]
    assert cross["identical"] is True
    assert cross["total_return_run_capacity"] == pytest.approx(
        PINNED["capacity"], rel=0, abs=1e-6
    )
    assert cross["raw_price_run_capacity"] == pytest.approx(
        PINNED["capacity"], rel=0, abs=1e-6
    )

    # The price-only record must be untouched and still pinned.
    po_path = ROOT / "results" / "2026_oos" / "2026_oos_record.json"
    assert po_path.exists()
    po = json.loads(po_path.read_text())["primary_2026_oos"]
    assert po["verdict"] == PRICE_ONLY_PINNED["verdict"]
    assert abs(po["metrics"]["sharpe_ratio"]
               - PRICE_ONLY_PINNED["sharpe_ratio"]) < 1e-12
    assert abs(po["metrics"]["total_return"]
               - PRICE_ONLY_PINNED["total_return"]) < 1e-12
    assert abs((po["metrics"].get("deflated_alpha") or {})
               .get("deflated_alpha_ratio", 0)
               - PRICE_ONLY_PINNED["deflated_alpha_ratio"]) < 1e-12
    assert po["metrics"]["capacity"] == pytest.approx(
        PRICE_ONLY_PINNED["capacity"], rel=0, abs=1e-6
    )


def test_total_return_dataset_matches_raw_panel():
    for symbol in rtr.SYMBOLS:
        adjusted = rtr._load_price_csv(
            rtr.TOTAL_RETURN / f"{symbol}.csv"
        )
        committed = rtr._load_price_csv(rtr.REAL / f"{symbol}.csv")
        snap = rtr._load_price_csv(rtr.SNAPSHOT / f"{symbol}_2026.csv")
        raw = pd.concat([committed, snap], ignore_index=True).sort_values("date")
        raw = raw.reset_index(drop=True)
        assert len(adjusted) == rtr.EXPECTED_TOTAL_RETURN_ROWS
        assert adjusted["date"].equals(raw["date"])
        assert (adjusted["raw_close"] == raw["close"]).all()
        assert (adjusted["close"] > 0).all()
        assert (adjusted["low"] <= adjusted["close"] + 1e-12).all()
        assert (adjusted["high"] >= adjusted["close"] - 1e-12).all()
        assert (adjusted["low"] <= adjusted["high"] + 1e-12).all()
        ratio = adjusted["close"] / adjusted["raw_close"]
        assert (ratio > 0).all() and (ratio <= 1 + 1e-12).all()
        assert (ratio.diff().dropna() >= -1e-6).all(), (
            f"{symbol}: adjustment factor decreased materially"
        )


def test_total_return_dataset_tampering_detected():
    saved = rtr.TOTAL_RETURN
    tmp = Path(tempfile.mkdtemp())
    try:
        bad = tmp / "total_return"
        shutil.copytree(saved, bad)
        target = bad / "AAPL.csv"
        target.write_bytes(target.read_bytes() + b"\n")
        rtr.TOTAL_RETURN = bad
        with pytest.raises((FileNotFoundError, ValueError)):
            rtr._verify_total_return_dataset()
    finally:
        rtr.TOTAL_RETURN = saved
        shutil.rmtree(tmp, ignore_errors=True)

    # Missing file also fails the hash/provenance check.
    tmp2 = Path(tempfile.mkdtemp())
    try:
        bad2 = tmp2 / "total_return"
        shutil.copytree(saved, bad2)
        (bad2 / "MSFT.csv").unlink()
        rtr.TOTAL_RETURN = bad2
        with pytest.raises((FileNotFoundError, ValueError)):
            rtr._verify_total_return_dataset()
    finally:
        rtr.TOTAL_RETURN = saved
        shutil.rmtree(tmp2, ignore_errors=True)


def test_dataset_and_provenance_hashes_pinned():
    prov = json.loads(
        (rtr.TOTAL_RETURN
         / "PROVENANCE_2026_OOS_TOTAL_RETURN.json").read_text()
    )
    for symbol, meta in prov["files"].items():
        path = rtr.TOTAL_RETURN / meta["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == meta["sha256"]
        assert meta["rows"] == rtr.EXPECTED_TOTAL_RETURN_ROWS
        assert meta["date_range"] == {
            "start": "2020-01-02",
            "end": "2026-12-24",
        }
        assert "raw_close" in meta["columns"]