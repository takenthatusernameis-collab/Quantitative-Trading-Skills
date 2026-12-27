#!/usr/bin/env python3
"""Run the pre-registered 2026 out-of-sample test of the fixed SMA-crossover rule.

Builds 2020-2026 panels from the committed 2020-2025 fixtures plus the
snapshotted 2026 data, realizes the date-defined train/validation/test split,
runs the fixed-rule primary test (criteria 1-4) on the 2026 test slice, and
reports the walk-forward layer as a separate whole-sample secondary reading.

The rule, costs, and thresholds are frozen by
PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md. Nothing is re-fit or re-tuned on
2026. A completed test exits 0 whether or not the hypothesis is SUPPORTED;
invalid data, a mismatched 2026 snapshot, or a split-boundary failure exits 1.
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
RESULTS = ROOT / "results" / "2026_oos"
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


def _build_panels(tmp: Path) -> dict[str, pd.DataFrame]:
    panels: dict[str, pd.DataFrame] = {}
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
        combined = pd.concat([committed, snap], ignore_index=True).sort_values("date")
        combined = combined.reset_index(drop=True)
        if combined["date"].duplicated().any():
            raise ValueError(f"{symbol}: duplicate dates after concatenation")
        if combined["date"].min() != TRAIN_START or combined["date"].max() != TEST_END:
            raise ValueError(
                f"{symbol}: combined range {combined['date'].min().date()}"
                f"..{combined['date'].max().date()}, expected "
                f"{TRAIN_START.date()}..{TEST_END.date()}"
            )
        _check_seam({symbol: combined})
        out = tmp / f"{symbol}_2020_2026.csv"
        combined.to_csv(out, index=False)
        panels[symbol] = combined
    if not panels["AAPL"]["date"].equals(panels["MSFT"]["date"]):
        raise ValueError("AAPL/MSFT do not share a common trading index")
    return panels


def _split_bounds(n: int, train_frac: float, val_frac: float) -> tuple[int, int]:
    train_end = int(n * train_frac)
    val_end = train_end + int(n * val_frac)
    return train_end, val_end


def _fractions_for_boundaries(n: int, train_end: int, val_end: int) -> tuple[float, float, float]:
    """Find row fractions that realize the exact date boundaries.

    The engine computes int(n*frac) and int(n*frac)+int(n*val_frac). Exact
    count ratios can truncate one row low under floating point, so we search
    small integer/offset perturbations and return the first fraction triple
    whose bounds match the target exactly. The sum stays 1 by construction.
    """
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
                if _split_bounds(n, train_frac, val_frac) == (target_train, target_val_end):
                    return train_frac, val_frac, test_frac
    raise RuntimeError(
        f"could not realize split boundaries {target_train}/{target_val_end} of {n}"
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


def _verify_snapshot_hashes() -> None:
    prov = json.loads((SNAPSHOT / "PROVENANCE_2026_OOS.json").read_text())
    for symbol, meta in prov["files"].items():
        path = SNAPSHOT / meta["file"]
        if not path.exists():
            raise FileNotFoundError(f"missing 2026 snapshot: {path}")
        if _sha256(path) != meta["sha256"]:
            raise ValueError(f"2026 snapshot checksum mismatch for {symbol}: {path}")


def _record(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, default=str))


def main() -> int:
    _verify_snapshot_hashes()
    _verify_committed_fixtures()

    with tempfile.TemporaryDirectory(prefix="oos2026_") as tmp:
        tmp_path = Path(tmp)
        panels = _build_panels(tmp_path)
        n = len(panels["AAPL"])
        n_train = int((panels["AAPL"]["date"] <= TRAIN_END).sum())
        n_val = int(((panels["AAPL"]["date"] >= VAL_START) & (panels["AAPL"]["date"] <= VAL_END)).sum())
        n_test = int((panels["AAPL"]["date"] >= TEST_START).sum())
        if n != n_train + n_val + n_test:
            raise RuntimeError("panel year counts do not sum to total")
        train_frac, val_frac, test_frac = _fractions_for_boundaries(n, n_train, n_train + n_val)

        aapl_path = tmp_path / "AAPL_2020_2026.csv"
        msft_path = tmp_path / "MSFT_2020_2026.csv"

        print("=" * 80)
        print("2026 OUT-OF-SAMPLE TEST — PRE-REGISTERED FIXED SMA RULE")
        print("=" * 80)
        print(f"Panel: AAPL strategy vs MSFT benchmark, {TRAIN_START.date()}..{TEST_END.date()} ({n} rows)")
        print(f"Split: train {TRAIN_START.date()}..{TRAIN_END.date()} ({n_train}), "
              f"val {VAL_START.date()}..{VAL_END.date()} ({n_val}), "
              f"test {TEST_START.date()}..{TEST_END.date()} ({n_test})")
        print(f"Fractions: train={train_frac:.12f} val={val_frac:.12f} test={test_frac:.12f}")
        print(f"Fixed rule: {STRATEGY} fast={FAST_PERIOD} slow={SLOW_PERIOD}; "
              f"costs={COMMISSION}+{SLIPPAGE}; impact={IMPACT_COEFFICIENT}")
        print("=" * 80)

        with redirect_stdout(io.StringIO()):
            primary = smh.run_hypothesis_test(
                aapl_path,
                benchmark_path=msft_path,
                impact_coefficient=IMPACT_COEFFICIENT,
                train_frac=train_frac,
                val_frac=val_frac,
                test_frac=test_frac,
                include_walk_forward=False,
            )

        split = primary["metrics"].get("train_val_test_split", {})
        _verify_split(split, n_train, n_val, n_test)

        with redirect_stdout(io.StringIO()):
            wf = smh.run_walk_forward_robustness(aapl_path, benchmark_path=msft_path)

        generated = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        record = {
            "schema_version": 1,
            "kind": "pre_registered_2026_oos_record",
            "preregistration": "PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md",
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
                "primary_criteria": [c["name"] for c in primary["criteria"]],
                "include_walk_forward_in_primary_verdict": False,
            },
            "data": {
                "instruments": list(SYMBOLS),
                "price_basis": "split-adjusted close, price returns only (dividends excluded)",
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
                    "engine_split": split,
                },
            },
            "primary_2026_oos": {
                "verdict": primary["verdict"],
                "all_pass": primary["all_pass"],
                "criteria": primary["criteria"],
                "metrics": primary["metrics"],
            },
            "secondary_walk_forward_full_sample": {
                "oos_sharpe": wf.get("oos_sharpe"),
                "total_oos_return": wf.get("total_oos_return"),
                "n_periods": wf.get("n_periods"),
                "note": (
                    "Whole-sample rolling walk-forward with per-window parameter "
                    "selection; includes pre-2026 and 2026 data. Reported as a "
                    "secondary robustness reading only; it is not a pure 2026 OOS "
                    "estimate and does not determine the primary 2026 verdict."
                ),
            },
            "interpretation": (
                "Primary 2026 OOS verdict is the conjunction of the four fixed-rule "
                "criteria on the 2026 test slice. SUPPORTED means only that those "
                "criteria passed under the pre-registered price-only, single-pair, "
                "2-benchmark, fixed-cost assumptions; it is not a profitability or "
                "production-ready claim. NOT SUPPORTED means at least one primary "
                "criterion failed."
            ),
            "limitations": [
                "price returns exclude dividends (matches committed 2020-2025 fixtures)",
                "single pair (AAPL vs MSFT), single ~1-year test window",
                "fixed costs/impact; no fill-latency or market-impact sweep in the primary run",
                "walk-forward is whole-sample with in-window selection (secondary only)",
            ],
        }

        _record(RESULTS / "2026_oos_record.json", record)

        md = [
            "# 2026 Out-of-Sample Result — Fixed SMA-Crossover Rule",
            "",
            f"Generated: {generated}",
            f"Pre-registration: `PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md`",
            f"Primary 2026 OOS verdict: **{primary['verdict']}**",
            "",
            "| Split | Dates | Rows |",
            "|---|---|---|",
            f"| Train | {TRAIN_START.date()}..{TRAIN_END.date()} | {n_train} |",
            f"| Validation | {VAL_START.date()}..{VAL_END.date()} | {n_val} |",
            f"| Test (2026 OOS) | {TEST_START.date()}..{TEST_END.date()} | {n_test} |",
            "",
            "## Primary criteria (2026 test slice, fixed rule)",
            "",
            "| Criterion | Passed | Observed |",
            "|---|---|---|",
        ]
        for c in primary["criteria"]:
            observed = c.get("observed", "")
            md.append(f"| {c['name']} | {'PASS' if c['passed'] else 'FAIL'} | {observed} |")
        m = primary["metrics"]
        md += [
            "",
            f"Net test Sharpe: {m.get('sharpe_ratio')}",
            f"Net test total return: {m.get('total_return')}",
            f"Deflated alpha ratio: {(m.get('deflated_alpha') or {}).get('deflated_alpha_ratio')}",
            f"Capacity: {m.get('capacity')}",
            "",
            "## Secondary whole-sample walk-forward (not part of primary verdict)",
            "",
            f"OOS Sharpe: {wf.get('oos_sharpe')}; total OOS return: {wf.get('total_oos_return')}; "
            f"periods: {wf.get('n_periods')}",
            "",
            "This layer re-selects parameters per window across the full 2020-2026 sample; "
            "it is a robustness reading only and is not a pure 2026 OOS estimate.",
            "",
            "## Limitations",
            "",
        ]
        md += [f"- {x}" for x in record["limitations"]]
        (RESULTS / "2026_oos_summary.md").write_text("\n".join(md) + "\n")

        print()
        print(f"Primary 2026 OOS verdict: {primary['verdict']}")
        for c in primary["criteria"]:
            print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['name']}")
        print(f"Record: {RESULTS / '2026_oos_record.json'}")
        print(f"Summary: {RESULTS / '2026_oos_summary.md'}")
        return 0


if __name__ == "__main__":
    sys.exit(main())