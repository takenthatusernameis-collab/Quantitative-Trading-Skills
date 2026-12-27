#!/usr/bin/env python3
"""Run the pre-registered 2026 total-return out-of-sample test of the fixed SMA rule.

Builds 2020-2026 panels from the committed raw price-only fixtures/snapshot and
the snapshotted dividend-adjusted total-return dataset, realizes the same
date-defined train/validation/test split, runs the fixed-rule primary test on
the total-return panel, cross-checks capacity on the raw-price panel (ADV is a
raw-dollar quantity), and reports the walk-forward layer as a separate
whole-sample secondary reading.

The rule, costs, thresholds, and split are frozen by
PREREGISTRATION_2026_OOS_TOTAL_RETURN.md. Nothing is re-fit or re-tuned on 2026.
The price-only 2026 record is read-only reference material and is not modified.
A completed test exits 0 whether or not the hypothesis is SUPPORTED; invalid
data, a mismatched snapshot/panel, or a split-boundary failure exits 1.
"""
import hashlib
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "quantitative-backtesting"
REAL = SKILL / "assets" / "example_data" / "real_market_data"
SNAPSHOT = REAL / "2026_oos"
TOTAL_RETURN = REAL / "2026_oos_total_return"
RESULTS = ROOT / "results" / "2026_oos_total_return"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import simple_momentum_hypothesis as smh  # noqa: E402

SYMBOLS = ("AAPL", "MSFT")
STRATEGY = "sma_crossover"
FAST_PERIOD = 10
SLOW_PERIOD = 30
COMMISSION = 0.0002
SLIPPAGE = 0.0001
IMPACT_COEFFICIENT = 0.1
INITIAL_CAPITAL = 100_000.0

TRAIN_START = pd.Timestamp("2020-01-02")
TRAIN_END = pd.Timestamp("2023-12-29")
VAL_START = pd.Timestamp("2024-01-02")
VAL_END = pd.Timestamp("2025-12-30")
TEST_START = pd.Timestamp("2026-01-02")
TEST_END = pd.Timestamp("2026-12-24")

EXPECTED_COMMITTED_SHA256 = {
    "AAPL": "c11738a7db02b564ba3df3be32780c9e1c128889c34f86fb7f8ee65c43bbcc9a",
    "MSFT": "ef74c20de6cb8bebe1d97ca91857b82f96e523ee0ac349a2d671f0a17d24b253",
}
EXPECTED_SNAPSHOT_SHA256 = {
    "AAPL": "552817a8bb13d3b5ddca31ed1e21f7f18d864dd9298c217c79cfe85d3bf1fbf5",
    "MSFT": "2fd0d1a4019f90110a3b7c5155612c2ce9c1d7c33ac359324c6f79700f769655",
}
EXPECTED_TOTAL_RETURN_SHA256 = {
    "AAPL": "b83034f5fb7232c024263d55e27fbb6bae14946c1cee2fdd1ad08583fc718688",
    "MSFT": "5aef0c0100d4e01b6d886349d058133f00119d8b4bac3afc6c2d25d4d9ad490c",
}
EXPECTED_TOTAL_RETURN_ROWS = 1754


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_price_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    required = {"date", "open", "high", "low", "close", "volume"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"{path}: missing columns {sorted(missing)}")
    df = df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date").reset_index(drop=True)
    if df["date"].duplicated().any():
        raise ValueError(f"{path}: duplicate dates")
    for col in required - {"date"}:
        df[col] = pd.to_numeric(df[col], errors="raise")
    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError(f"{path}: non-positive prices")
    return df


def _check_seam(panels: dict[str, pd.DataFrame]) -> None:
    for symbol, df in panels.items():
        pre = df[df["date"] <= VAL_END]
        post = df[df["date"] >= TEST_START]
        if pre.empty or post.empty:
            raise ValueError(f"{symbol}: missing pre-2026 or 2026 rows")
        last_pre = pre.iloc[-1]
        first_post = post.iloc[0]
        gap = float(first_post["close"] / last_pre["close"] - 1.0)
        if abs(gap) > 0.25:
            raise ValueError(
                f"{symbol}: implausible 2025-12-30 -> 2026-01-02 close jump "
                f"({gap:.2%}); price basis mismatch?"
            )
        if last_pre["date"] != VAL_END or first_post["date"] != TEST_START:
            raise ValueError(
                f"{symbol}: expected seam {VAL_END.date()}->{TEST_START.date()}, "
                f"got {last_pre['date'].date()}->{first_post['date'].date()}"
            )


def _verify_committed_fixtures() -> None:
    for symbol, expected in EXPECTED_COMMITTED_SHA256.items():
        path = REAL / f"{symbol}.csv"
        if not path.exists():
            raise FileNotFoundError(f"missing committed fixture: {path}")
        if _sha256(path) != expected:
            raise ValueError(
                f"committed {symbol} fixture hash mismatch; the pre-registered "
                f"2020-2025 baseline changed"
            )


def _verify_snapshot_hashes() -> None:
    prov = json.loads((SNAPSHOT / "PROVENANCE_2026_OOS.json").read_text())
    for symbol, meta in prov["files"].items():
        path = SNAPSHOT / meta["file"]
        if not path.exists():
            raise FileNotFoundError(f"missing 2026 snapshot: {path}")
        if _sha256(path) != meta["sha256"]:
            raise ValueError(f"2026 snapshot checksum mismatch for {symbol}: {path}")


def _verify_total_return_dataset() -> None:
    prov_path = TOTAL_RETURN / "PROVENANCE_2026_OOS_TOTAL_RETURN.json"
    if not prov_path.exists():
        raise FileNotFoundError(f"missing total-return provenance: {prov_path}")
    prov = json.loads(prov_path.read_text())
    for symbol, meta in prov["files"].items():
        path = TOTAL_RETURN / meta["file"]
        if not path.exists():
            raise FileNotFoundError(f"missing total-return file: {path}")
        if _sha256(path) != meta["sha256"]:
            raise ValueError(
                f"total-return checksum mismatch for {symbol}: {path}"
            )
        if meta["rows"] != EXPECTED_TOTAL_RETURN_ROWS:
            raise ValueError(
                f"{symbol}: total-return row count {meta['rows']} != "
                f"{EXPECTED_TOTAL_RETURN_ROWS}"
            )
        df = _load_price_csv(path)
        if "raw_close" not in df.columns:
            raise ValueError(f"{symbol}: total-return file missing raw_close")
        if len(df) != EXPECTED_TOTAL_RETURN_ROWS:
            raise ValueError(f"{symbol}: unexpected total-return row count")
        if df["date"].min() != TRAIN_START or df["date"].max() != TEST_END:
            raise ValueError(
                f"{symbol}: total-return range {df['date'].min().date()}"
                f"..{df['date'].max().date()}, expected "
                f"{TRAIN_START.date()}..{TEST_END.date()}"
            )
        if (df["close"] <= 0).any() or (df["raw_close"] <= 0).any():
            raise ValueError(f"{symbol}: non-positive total-return/raw close")
        if (df["low"] > df["high"] + 1e-12).any():
            raise ValueError(f"{symbol}: adjusted OHLC inconsistency (low > high)")
        if (df["low"] > df["close"] + 1e-12).any() or (
            df["high"] < df["close"] - 1e-12
        ).any():
            raise ValueError(f"{symbol}: adjusted OHLC inconsistency with close")
        ratio = df["close"] / df["raw_close"]
        if (ratio <= 0).any() or (ratio > 1 + 1e-12).any():
            raise ValueError(f"{symbol}: total-return/raw close ratio outside (0, 1]")
        # The dividend adjustment factor is cumulative for dividends *after* each
        # date, so it steps up at ex-dates and is otherwise flat; it must not
        # decrease over time (apart from floating-point noise).
        deltas = ratio.diff().dropna()
        if (deltas < -1e-6).any():
            raise ValueError(
                f"{symbol}: total-return adjustment factor decreased over time; "
                "not a valid cumulative dividend adjustment"
            )


def _build_panels(tmp: Path) -> tuple[dict[str, pd.DataFrame], dict[str, pd.DataFrame]]:
    raw_panels: dict[str, pd.DataFrame] = {}
    adjusted_panels: dict[str, pd.DataFrame] = {}
    for symbol in SYMBOLS:
        committed = _load_price_csv(REAL / f"{symbol}.csv")
        snap = _load_price_csv(SNAPSHOT / f"{symbol}_2026.csv")
        if committed["date"].max() != VAL_END:
            raise ValueError(
                f"{symbol}: committed fixture ends {committed['date'].max().date()}, "
                f"expected {VAL_END.date()}"
            )
        if snap["date"].min() != TEST_START:
            raise ValueError(
                f"{symbol}: 2026 snapshot starts {snap['date'].min().date()}, "
                f"expected {TEST_START.date()}"
            )
        if set(committed["date"]) & set(snap["date"]):
            raise ValueError(f"{symbol}: 2020-2025 and 2026 date ranges overlap")
        raw = pd.concat([committed, snap], ignore_index=True).sort_values("date")
        raw = raw.reset_index(drop=True)
        if raw["date"].duplicated().any():
            raise ValueError(f"{symbol}: duplicate dates after concatenation")
        if raw["date"].min() != TRAIN_START or raw["date"].max() != TEST_END:
            raise ValueError(
                f"{symbol}: raw range {raw['date'].min().date()}"
                f"..{raw['date'].max().date()}, expected "
                f"{TRAIN_START.date()}..{TEST_END.date()}"
            )
        _check_seam({symbol: raw})

        adjusted = _load_price_csv(TOTAL_RETURN / f"{symbol}.csv")
        if not raw["date"].equals(adjusted["date"]):
            raise ValueError(
                f"{symbol}: total-return and raw panels do not share a date index"
            )
        if not (adjusted["raw_close"] == raw["close"]).all():
            raise ValueError(
                f"{symbol}: total-return raw_close does not match the raw panel"
            )
        if not adjusted["date"].equals(raw["date"]):
            raise ValueError(f"{symbol}: adjusted/raw date mismatch")

        raw_path = tmp / f"{symbol}_raw_2020_2026.csv"
        adjusted_path = tmp / f"{symbol}_total_return_2020_2026.csv"
        raw.to_csv(raw_path, index=False)
        adjusted.to_csv(adjusted_path, index=False)
        raw_panels[symbol] = raw
        adjusted_panels[symbol] = adjusted

    if not raw_panels["AAPL"]["date"].equals(raw_panels["MSFT"]["date"]):
        raise ValueError("AAPL/MSFT raw panels do not share a common trading index")
    if not adjusted_panels["AAPL"]["date"].equals(
        adjusted_panels["MSFT"]["date"]
    ):
        raise ValueError("AAPL/MSFT total-return panels do not share a common index")
    if not raw_panels["AAPL"]["date"].equals(
        adjusted_panels["AAPL"]["date"]
    ):
        raise ValueError("raw and total-return AAPL panels do not share a date index")
    return raw_panels, adjusted_panels


def _split_bounds(n: int, train_frac: float, val_frac: float) -> tuple[int, int]:
    train_end = int(n * train_frac)
    val_end = train_end + int(n * val_frac)
    return train_end, val_end


def _fractions_for_boundaries(
    n: int, train_end: int, val_end: int
) -> tuple[float, float, float]:
    """Find row fractions that realize the exact date boundaries."""
    target_train, target_val_end = train_end, val_end
    n_val = target_val_end - target_train
    for offset in (0.5, 0.25, 0.75, 0.1, 0.9):
        for dt in (-1, 0, 1):
            for dv in (-1, 0, 1):
                train_frac = (target_train + dt + offset) / n
                val_frac = (n_val + dv + offset) / n
                if train_frac <= 0 or val_frac <= 0:
                    continue
                test_frac = 1.0 - train_frac - val_frac
                if test_frac <= 0:
                    continue
                if _split_bounds(n, train_frac, val_frac) == (
                    target_train,
                    target_val_end,
                ):
                    return train_frac, val_frac, test_frac
    raise RuntimeError(
        f"could not realize split boundaries {target_train}/{target_val_end} of {n}"
    )


def _verify_split(split: dict, n_train: int, n_val: int, n_test: int) -> None:
    sep = split.get("separation_check", {})
    if not sep.get("disjoint") or not sep.get("chronological"):
        raise RuntimeError(f"split separation check failed: {sep}")
    sizes = {k: sep.get(k) for k in ("train_size", "val_size", "test_size")}
    if sizes != {"train_size": n_train, "val_size": n_val, "test_size": n_test}:
        raise RuntimeError(
            f"split sizes {sizes} != "
            f"{{'train_size': {n_train}, 'val_size': {n_val}, 'test_size': {n_test}}}"
        )
    if pd.Timestamp(split["train_end"]) != TRAIN_END:
        raise RuntimeError(f"train_end {split['train_end']} != {TRAIN_END.date()}")
    if pd.Timestamp(split["val_start"]) != VAL_START:
        raise RuntimeError(f"val_start {split['val_start']} != {VAL_START.date()}")
    if pd.Timestamp(split["test_start"]) != TEST_START:
        raise RuntimeError(f"test_start {split['test_start']} != {TEST_START.date()}")
    if pd.Timestamp(split["test_end"]) != TEST_END:
        raise RuntimeError(f"test_end {split['test_end']} != {TEST_END.date()}")


def _run_primary(
    data_path: Path, benchmark_path: Path, train_frac: float, val_frac: float,
    test_frac: float,
) -> dict:
    with redirect_stdout(io.StringIO()):
        return smh.run_hypothesis_test(
            data_path,
            benchmark_path=benchmark_path,
            impact_coefficient=IMPACT_COEFFICIENT,
            train_frac=train_frac,
            val_frac=val_frac,
            test_frac=test_frac,
            include_walk_forward=False,
        )


def _capacity_criteria(
    criteria: list[dict], metrics: dict, capacity: float,
) -> list[dict]:
    """Attach pre-registered observed values/thresholds to each criterion.

    Capacity is taken from the raw-price-basis run (raw-dollar ADV); the other
    three come from the total-return run. Thresholds are the frozen values from
    the pre-registration (0, 0, 0.5, 100000), not re-fit after seeing results.
    """
    da_ratio = (metrics.get("deflated_alpha") or {}).get("deflated_alpha_ratio")
    observed = {
        "oos_sharpe_gt_zero": (metrics.get("sharpe_ratio"), 0.0),
        "oos_total_return_positive": (metrics.get("total_return"), 0.0),
        "deflated_alpha_ratio_gt_threshold": (da_ratio, 0.5),
        "capacity_gt_initial_capital": (capacity, INITIAL_CAPITAL),
    }
    updated = []
    for criterion in criteria:
        item = dict(criterion)
        if item["name"] in observed:
            value, threshold = observed[item["name"]]
            item["observed"] = value
            item["threshold"] = threshold
            item["passed"] = bool(value is not None and value > threshold)
        updated.append(item)
    return updated


def _record(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str))


def main() -> int:
    _verify_committed_fixtures()
    _verify_snapshot_hashes()
    _verify_total_return_dataset()

    with tempfile.TemporaryDirectory(prefix="oos2026_tr_") as tmp:
        tmp_path = Path(tmp)
        raw_panels, adjusted_panels = _build_panels(tmp_path)
        n = len(raw_panels["AAPL"])
        n_train = int((raw_panels["AAPL"]["date"] <= TRAIN_END).sum())
        n_val = int(
            (
                (raw_panels["AAPL"]["date"] >= VAL_START)
                & (raw_panels["AAPL"]["date"] <= VAL_END)
            ).sum()
        )
        n_test = int((raw_panels["AAPL"]["date"] >= TEST_START).sum())
        if n != n_train + n_val + n_test:
            raise RuntimeError("panel year counts do not sum to total")
        train_frac, val_frac, test_frac = _fractions_for_boundaries(
            n, n_train, n_train + n_val
        )

        aapl_raw = tmp_path / "AAPL_raw_2020_2026.csv"
        msft_raw = tmp_path / "MSFT_raw_2020_2026.csv"
        aapl_tr = tmp_path / "AAPL_total_return_2020_2026.csv"
        msft_tr = tmp_path / "MSFT_total_return_2020_2026.csv"

        print("=" * 80)
        print("2026 TOTAL-RETURN OUT-OF-SAMPLE TEST — PRE-REGISTERED FIXED SMA RULE")
        print("=" * 80)
        print(f"Panel: AAPL total return vs MSFT total-return benchmark, "
              f"{TRAIN_START.date()}..{TEST_END.date()} ({n} rows)")
        print(f"Split: train {TRAIN_START.date()}..{TRAIN_END.date()} ({n_train}), "
              f"val {VAL_START.date()}..{VAL_END.date()} ({n_val}), "
              f"test {TEST_START.date()}..{TEST_END.date()} ({n_test})")
        print(f"Fractions: train={train_frac:.12f} val={val_frac:.12f} "
              f"test={test_frac:.12f}")
        print(f"Fixed rule: {STRATEGY} fast={FAST_PERIOD} slow={SLOW_PERIOD}; "
              f"costs={COMMISSION}+{SLIPPAGE}; impact={IMPACT_COEFFICIENT}")
        print(f"Price basis: total return (Yahoo adj_close); capacity cross-check: raw price")
        print("=" * 80)

        with redirect_stdout(io.StringIO()):
            total_return = _run_primary(
                aapl_tr, msft_tr, train_frac, val_frac, test_frac
            )
        _verify_split(
            total_return["metrics"]["train_val_test_split"], n_train, n_val, n_test
        )

        with redirect_stdout(io.StringIO()):
            raw = _run_primary(
                aapl_raw, msft_raw, train_frac, val_frac, test_frac
            )
        _verify_split(raw["metrics"]["train_val_test_split"], n_train, n_val, n_test)

        adjusted_capacity = total_return["metrics"].get("capacity")
        raw_capacity = raw["metrics"].get("capacity")
        if adjusted_capacity is None or raw_capacity is None:
            raise RuntimeError("capacity estimate missing from one of the runs")
        if not pd.isna(adjusted_capacity) and not pd.isna(raw_capacity):
            if float(adjusted_capacity) != float(raw_capacity):
                raise RuntimeError(
                    "total-return and raw-price capacity cross-check failed: "
                    f"{adjusted_capacity} != {raw_capacity}"
                )

        criteria = _capacity_criteria(
            total_return["criteria"], total_return["metrics"], float(raw_capacity)
        )
        all_pass = all(c["passed"] for c in criteria)
        verdict = "SUPPORTED" if all_pass else "NOT SUPPORTED"

        # The raw-price run must reproduce the committed price-only record
        # exactly on the non-capacity metrics; this proves the total-return
        # runner did not alter the price-only path.
        price_only_path = ROOT / "results" / "2026_oos" / "2026_oos_record.json"
        price_only = json.loads(price_only_path.read_text())
        pinned = price_only["primary_2026_oos"]["metrics"]
        for key in ("sharpe_ratio", "total_return"):
            if float(raw["metrics"][key]) != float(pinned[key]):
                raise RuntimeError(
                    f"raw-price run {key}={raw['metrics'][key]} != price-only "
                    f"record {pinned[key]}"
                )
        if raw["verdict"] != price_only["primary_2026_oos"]["verdict"]:
            raise RuntimeError(
                "raw-price run verdict != committed price-only verdict"
            )

        with redirect_stdout(io.StringIO()):
            wf = smh.run_walk_forward_robustness(aapl_tr, benchmark_path=msft_tr)

        generated = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record = {
            "schema_version": 1,
            "kind": "pre_registered_2026_oos_total_return_record",
            "preregistration": "PREREGISTRATION_2026_OOS_TOTAL_RETURN.md",
            "status": "completed",
            "hypothesis": smh.HYPOTHESIS,
            "method": {
                "strategy": STRATEGY,
                "fast_period": FAST_PERIOD,
                "slow_period": SLOW_PERIOD,
                "commission": COMMISSION,
                "slippage": SLIPPAGE,
                "impact_coefficient": IMPACT_COEFFICIENT,
                "initial_capital": INITIAL_CAPITAL,
                "benchmarks": ["AAPL", "MSFT"],
                "primary_criteria": [c["name"] for c in criteria],
                "include_walk_forward_in_primary_verdict": False,
                "price_basis": "total return for strategy/benchmark returns and "
                "signals; capacity from the raw-price panel (raw-dollar ADV)",
            },
            "data": {
                "instruments": list(SYMBOLS),
                "price_basis": (
                    "total return: Yahoo adj_close (splits and dividends) applied "
                    "to the committed split-adjusted price-only OHLCV; volume is "
                    "share count; raw_close retained for audit"
                ),
                "total_return_sha256": {
                    s: _sha256(TOTAL_RETURN / f"{s}.csv") for s in SYMBOLS
                },
                "committed_2020_2025_sha256": {
                    s: _sha256(REAL / f"{s}.csv") for s in SYMBOLS
                },
                "snapshot_2026_sha256": {
                    s: _sha256(SNAPSHOT / f"{s}_2026.csv") for s in SYMBOLS
                },
                "combined_panel_rows": n,
                "combined_panel_range": [str(TRAIN_START.date()), str(TEST_END.date())],
                "split": {
                    "train": [str(TRAIN_START.date()), str(TRAIN_END.date()), n_train],
                    "validation": [str(VAL_START.date()), str(VAL_END.date()), n_val],
                    "test": [str(TEST_START.date()), str(TEST_END.date()), n_test],
                    "fractions": {
                        "train": train_frac,
                        "validation": val_frac,
                        "test": test_frac,
                    },
                    "engine_split": total_return["metrics"]["train_val_test_split"],
                },
                "capacity_cross_check": {
                    "total_return_run_capacity": adjusted_capacity,
                    "raw_price_run_capacity": raw_capacity,
                    "identical": bool(
                        float(adjusted_capacity) == float(raw_capacity)
                    ),
                    "note": (
                        "ADV is a raw-dollar quantity; the raw-price run's capacity "
                        "is used for criterion 4. The two are identical because the "
                        "point-in-time capacity reads the final 20-day ADV window, "
                        "which is post-dividend with adjustment factor 1.0."
                    ),
                },
            },
            "primary_total_return_oos": {
                "verdict": verdict,
                "all_pass": all_pass,
                "criteria": criteria,
                "metrics": total_return["metrics"],
            },
            "raw_price_reference_run": {
                "verdict": raw["verdict"],
                "metrics": {
                    "sharpe_ratio": raw["metrics"]["sharpe_ratio"],
                    "total_return": raw["metrics"]["total_return"],
                    "deflated_alpha": raw["metrics"].get("deflated_alpha"),
                    "capacity": raw_capacity,
                },
                "note": (
                    "Same fixed rule/split on the raw price-only panel, included "
                    "to cross-check capacity and to confirm the price-only path "
                    "is unchanged. This is not the price-only study record."
                ),
            },
            "price_only_reference_record": {
                "path": "results/2026_oos/2026_oos_record.json",
                "verdict": price_only["primary_2026_oos"]["verdict"],
                "metrics": {
                    "sharpe_ratio": pinned["sharpe_ratio"],
                    "total_return": pinned["total_return"],
                    "deflated_alpha": pinned.get("deflated_alpha"),
                    "capacity": pinned.get("capacity"),
                },
                "note": "Read-only reference; this runner does not modify it.",
            },
            "secondary_walk_forward_total_return": {
                "oos_sharpe": wf.get("oos_sharpe"),
                "total_oos_return": wf.get("total_oos_return"),
                "n_periods": wf.get("n_periods"),
                "note": (
                    "Whole-sample rolling walk-forward with per-window parameter "
                    "selection on the total-return series; includes pre-2026 and "
                    "2026 data. Reported as a secondary robustness reading only; "
                    "it is not a pure 2026 OOS estimate and does not determine "
                    "the primary total-return verdict."
                ),
            },
            "interpretation": (
                "Primary total-return 2026 OOS verdict is the conjunction of the "
                "four fixed criteria on the 2026 test slice, with returns/signals "
                "on the total-return series and capacity on the raw-price basis. "
                "SUPPORTED means only that those criteria passed under the "
                "pre-registered total-return, single-pair, 2-benchmark, fixed-cost "
                "assumptions; it is not a profitability or production-ready claim. "
                "NOT SUPPORTED means at least one primary criterion failed. This "
                "is a separate specification from the price-only 2026 record, "
                "which remains NOT SUPPORTED and is not modified."
            ),
            "limitations": [
                "total returns include dividends; price-only returns exclude them",
                "single pair (AAPL vs MSFT), single ~1-year test window",
                "fixed costs/impact; no fill-latency or market-impact sweep in the primary run",
                "walk-forward is whole-sample with in-window selection (secondary only)",
                "Yahoo adj_close uses the dividend/split history available at fetch time",
                "capacity is point-in-time at the window end and is cross-checked on the raw price basis",
            ],
        }

        _record(RESULTS / "2026_oos_total_return_record.json", record)

        md = [
            "# 2026 Total-Return Out-of-Sample Result — Fixed SMA-Crossover Rule",
            "",
            f"Generated: {generated}",
            "Pre-registration: `PREREGISTRATION_2026_OOS_TOTAL_RETURN.md`",
            f"Primary total-return 2026 OOS verdict: **{verdict}**",
            "",
            "| Split | Dates | Rows |",
            "|---|---|---|",
            f"| Train | {TRAIN_START.date()}..{TRAIN_END.date()} | {n_train} |",
            f"| Validation | {VAL_START.date()}..{VAL_END.date()} | {n_val} |",
            f"| Test (2026 OOS) | {TEST_START.date()}..{TEST_END.date()} | {n_test} |",
            "",
            "## Primary criteria (2026 test slice, total-return basis)",
            "",
            "| Criterion | Passed | Observed |",
            "|---|---|---|",
        ]
        for c in criteria:
            observed = c.get("observed", "")
            md.append(
                f"| {c['name']} | {'PASS' if c['passed'] else 'FAIL'} | {observed} |"
            )
        m = total_return["metrics"]
        md += [
            "",
            f"Net test Sharpe (total return): {m.get('sharpe_ratio')}",
            f"Net test total return (total return): {m.get('total_return')}",
            f"Deflated alpha ratio: {(m.get('deflated_alpha') or {}).get('deflated_alpha_ratio')}",
            f"Capacity (raw-price basis): {raw_capacity}",
            f"Capacity cross-check (total-return run): {adjusted_capacity}",
            "",
            "## Secondary whole-sample walk-forward (not part of primary verdict)",
            "",
            f"OOS Sharpe: {wf.get('oos_sharpe')}; total OOS return: "
            f"{wf.get('total_oos_return')}; periods: {wf.get('n_periods')}",
            "",
            "This layer re-selects parameters per window across the full 2020-2026 "
            "total-return sample; it is a robustness reading only and is not a "
            "pure 2026 OOS estimate.",
            "",
            "## Price-only reference",
            "",
            f"Price-only 2026 verdict: {price_only['primary_2026_oos']['verdict']} "
            f"(Sharpe {pinned['sharpe_ratio']}, total return {pinned['total_return']}, "
            f"capacity {pinned.get('capacity')}). This record is not modified.",
            "",
            "## Limitations",
            "",
        ]
        md += [f"- {x}" for x in record["limitations"]]
        (RESULTS / "2026_oos_total_return_summary.md").write_text("\n".join(md) + "\n")

        print()
        print(f"Primary total-return 2026 OOS verdict: {verdict}")
        for c in criteria:
            print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['name']}")
        print(f"Record: {RESULTS / '2026_oos_total_return_record.json'}")
        print(f"Summary: {RESULTS / '2026_oos_total_return_summary.md'}")
        return 0


if __name__ == "__main__":
    sys.exit(main())