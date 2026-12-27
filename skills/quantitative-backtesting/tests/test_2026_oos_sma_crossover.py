"""Regression guard for the pre-registered 2026 out-of-sample SMA test.

Re-runs the fixed-rule 2026 evaluation and pins its metrics/verdict/split so
that a silent change to the data, rule, costs, thresholds, or split logic is
caught. Also checks that the 2026 snapshot and committed 2020-2025 fixtures are
tamper-evident (missing/altered files fail the build).
"""
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SKILL = ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2026_oos  # noqa: E402
import simple_momentum_hypothesis as smh  # noqa: E402

PINNED = {
    "verdict": "NOT SUPPORTED",
    "sharpe_ratio": 0.7959094130553022,
    "total_return": 0.1675257727571,
    "deflated_alpha_ratio": 0.2597434247268515,
    "capacity": 74609839.14400864,
    "n_train": 1006,
    "n_val": 501,
    "n_test": 247,
}


def _build_and_run():
    """Build panels, verify split, run the fixed-rule primary test. Returns (record, primary)."""
    with tempfile.TemporaryDirectory(prefix="oos2026_guard_") as tmp:
        tmp_path = Path(tmp)
        panels = run_2026_oos._build_panels(tmp_path)
        n = len(panels["AAPL"])
        n_train = int((panels["AAPL"]["date"] <= run_2026_oos.TRAIN_END).sum())
        n_val = int(((panels["AAPL"]["date"] >= run_2026_oos.VAL_START)
                    & (panels["AAPL"]["date"] <= run_2026_oos.VAL_END)).sum())
        n_test = int((panels["AAPL"]["date"] >= run_2026_oos.TEST_START).sum())
        assert n == n_train + n_val + n_test
        train_frac, val_frac, test_frac = run_2026_oos._fractions_for_boundaries(
            n, n_train, n_train + n_val
        )
        aapl = tmp_path / "AAPL_2020_2026.csv"
        msft = tmp_path / "MSFT_2020_2026.csv"
        primary = smh.run_hypothesis_test(
            aapl,
            benchmark_path=msft,
            impact_coefficient=run_2026_oos.IMPACT_COEFFICIENT,
            train_frac=train_frac,
            val_frac=val_frac,
            test_frac=test_frac,
            include_walk_forward=False,
        )
        split = primary["metrics"].get("train_val_test_split", {})
        run_2026_oos._verify_split(split, n_train, n_val, n_test)
        return primary, split


def test_2026_oos_split_boundaries():
    primary, split = _build_and_run()
    assert split["test_start"] == "2026-01-02 00:00:00"
    assert split["test_end"] == "2026-12-24 00:00:00"
    assert split["train_end"] == "2023-12-29 00:00:00"
    assert split["val_start"] == "2024-01-02 00:00:00"
    sep = split["separation_check"]
    assert sep["disjoint"] and sep["chronological"]


def test_2026_oos_pinned_metrics():
    primary, _ = _build_and_run()
    m = primary["metrics"]
    assert primary["verdict"] == PINNED["verdict"]
    assert abs(m["sharpe_ratio"] - PINNED["sharpe_ratio"]) < 1e-3 * abs(PINNED["sharpe_ratio"] + 1)
    assert abs(m["total_return"] - PINNED["total_return"]) < 1e-3 * (abs(PINNED["total_return"]) + 1)
    da = m.get("deflated_alpha") or {}
    assert abs(da.get("deflated_alpha_ratio", 0) - PINNED["deflated_alpha_ratio"]) < 1e-3
    assert abs(m.get("capacity", 0) - PINNED["capacity"]) < 1e3
    # Pin the pre-registered fixed-rule criteria (not the benchmark-aware set):
    # criterion 3 is the multiple-benchmark Deflated Alpha Ratio, and the
    # primary total-return criterion is > 0, not > benchmark.
    assert {c["name"] for c in primary["criteria"]} == {
        "oos_sharpe_gt_zero",
        "oos_total_return_positive",
        "deflated_alpha_ratio_gt_threshold",
        "capacity_gt_initial_capital",
    }


def test_2026_oos_record_consistent():
    rec_path = ROOT / "results" / "2026_oos" / "2026_oos_record.json"
    assert rec_path.exists(), "missing 2026 OOS record"
    rec = json.loads(rec_path.read_text())
    assert rec["primary_2026_oos"]["verdict"] == PINNED["verdict"]
    assert abs(rec["primary_2026_oos"]["metrics"]["sharpe_ratio"] - PINNED["sharpe_ratio"]) < 1e-9
    sw = rec.get("secondary_walk_forward_full_sample", {})
    assert isinstance(sw.get("oos_sharpe"), (int, float))
    assert sw.get("n_periods", 0) > 0
    # snapshot hashes must match committed provenance
    prov = json.loads((run_2026_oos.SNAPSHOT / "PROVENANCE_2026_OOS.json").read_text())
    for sym, meta in prov["files"].items():
        p = run_2026_oos.SNAPSHOT / meta["file"]
        assert hashlib.sha256(p.read_bytes()).hexdigest() == meta["sha256"]
    # committed fixture hashes pinned
    for sym, expected in run_2026_oos.EXPECTED_COMMITTED_SHA256.items():
        p = run_2026_oos.REAL / f"{sym}.csv"
        assert hashlib.sha256(p.read_bytes()).hexdigest() == expected


def test_2026_snapshot_tampering_detected():
    """Missing/altered 2026 snapshot must fail the hash check."""
    # missing file
    saved_snap = run_2026_oos.SNAPSHOT
    tmp = Path(tempfile.mkdtemp())
    bad = tmp / "snap"
    bad.mkdir()
    # copy all but one file
    for f in saved_snap.iterdir():
        if f.name != "AAPL_2026.csv":
            shutil.copy2(f, bad / f.name)
    original = run_2026_oos.SNAPSHOT
    try:
        run_2026_oos.SNAPSHOT = bad
        try:
            run_2026_oos._verify_snapshot_hashes()
            raised = False
        except (FileNotFoundError, ValueError):
            raised = True
        assert raised, "missing snapshot file did not raise"
    finally:
        run_2026_oos.SNAPSHOT = original
    # altered file
    tmp2 = Path(tempfile.mkdtemp())
    bad2 = tmp2 / "snap2"
    bad2.mkdir()
    for f in saved_snap.iterdir():
        shutil.copy2(f, bad2 / f.name)
    p = bad2 / "MSFT_2026.csv"
    data = p.read_bytes()
    p.write_bytes(data + b"\n")
    original2 = run_2026_oos.SNAPSHOT
    try:
        run_2026_oos.SNAPSHOT = bad2
        try:
            run_2026_oos._verify_snapshot_hashes()
            raised = False
        except ValueError:
            raised = True
        assert raised, "altered snapshot file did not raise"
    finally:
        run_2026_oos.SNAPSHOT = original2


def test_default_parity_and_include_walk_forward_flag():
    """Defaults preserved (0.6/0.2/0.2, walk-forward included); flag toggles criteria count."""
    syn = (ROOT / "skills" / "quantitative-backtesting" / "assets"
           / "example_data" / "sample_ohlcv.csv").resolve()
    # 4 criteria when walk-forward excluded
    r4 = smh.run_hypothesis_test(syn, include_walk_forward=False)
    assert len(r4["criteria"]) == 4, f"expected 4 criteria, got {len(r4['criteria'])}"
    assert r4["walk_forward"] is None
    # 5 criteria when walk-forward included (default)
    r5 = smh.run_hypothesis_test(syn)
    assert len(r5["criteria"]) == 5, f"expected 5 criteria, got {len(r5['criteria'])}"
    assert r5["walk_forward"] is not None
    # headline metrics match committed record
    import json as _j
    rec = _j.load(open(ROOT / "results" / "simple_momentum_hypothesis.json"))
    assert abs(r5["metrics"]["sharpe_ratio"] - rec["metrics"]["sharpe_ratio"]) < 1e-9
    assert abs(r5["metrics"]["total_return"] - rec["metrics"]["total_return"]) < 1e-12
    # split sizes reflect 0.6/0.2/0.2
    split = r5["metrics"].get("train_val_test_split", {})
    sep = split.get("separation_check", {})
    n = sep["train_size"] + sep["val_size"] + sep["test_size"]
    assert sep["train_size"] == int(n * 0.6)
    assert sep["val_size"] == int(n * 0.2)
    assert sep["test_size"] == n - int(n * 0.6) - int(n * 0.2)
