#!/usr/bin/env python3
"""Run the pre-registered 2025 held-out evaluation of the fixed SMA rule.

Builds 2020-2025 panels from the committed fixtures only, realizes the
date-defined train/validation/test split (train 2020-2023, validation 2024,
test 2025), runs the fixed-rule primary test (criteria 1-4) on the 2025 test
slice, and writes a deterministic JSON + markdown record.

The rule, costs, and thresholds are frozen by
PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md. Nothing is re-fit or re-tuned
on 2025. A completed test exits 0 whether or not the hypothesis is SUPPORTED;
gated execution, invalid data, a mismatched fixture/pin, or a split-boundary
failure exits 1. The 2026 primary record and the two top-2 held-out artifacts
must remain byte-identical to their pinned SHA-256 values.

Gate: this is a genuine out-of-sample evaluation of 2025, which is not part of
any training window. It requires the explicit diagnostic override
QUANT_ALLOW_HELDOUT=1; without it the script prints a GATED message and exits 0.
"""

import hashlib
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
SKILL = ROOT / "skills" / "quantitative-backtesting"
REAL = SKILL / "assets" / "example_data" / "real_market_data"
RESULTS = ROOT / "results" / "2025_heldout_sma"
RECORD_NAME = "2025_heldout_sma_record.json"
SUMMARY_NAME = "2025_heldout_sma_summary.md"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SKILL / "scripts"))

import run_2026_oos as oos  # noqa: E402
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
VAL_END = pd.Timestamp("2024-12-31")
TEST_START = pd.Timestamp("2025-01-02")
TEST_END = pd.Timestamp("2025-12-30")

N_TRAIN = 1006
N_VAL = 252
N_TEST = 249
N_TOTAL = 1507

PRIMARY_2026_RECORD = ROOT / "results" / "2026_oos" / "2026_oos_record.json"
HELDOUT_DUAL_MOMENTUM = SKILL / "results" / "heldout_dual_momentum.json"
HELDOUT_ZSCORE = SKILL / "results" / "heldout_zscore_mean_reversion.json"

PINNED_PRIMARY_2026_SHA256 = (
    "bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b"
)
PINNED_HELDOUT_DUAL_MOMENTUM_SHA256 = (
    "f351f019dfd31b6efbf421bed04dbf713b415a1d0aabaeb429383f40d22958c0"
)
PINNED_HELDOUT_ZSCORE_SHA256 = (
    "4eb07703dc6ae01fece6441444eabea3b8ee9804f1d8cfed61a5f46c17419acf"
)

CRITERIA = (
    (
        "oos_sharpe_gt_zero",
        "oos_sharpe > 0 (net of costs)",
    ),
    (
        "oos_total_return_positive",
        "oos_total_return > 0 (net of costs)",
    ),
    (
        "deflated_alpha_ratio_gt_threshold",
        "deflated_alpha_ratio > 0.5 (multiple-benchmark deflated alpha)",
    ),
    (
        "capacity_gt_initial_capital",
        "strategy capacity (notional) > initial capital at advertised impact level",
    ),
)

HELDOUT_GATE_ENV = "QUANT_ALLOW_HELDOUT"
GATED_MESSAGE = (
    "GATED: this is a genuine 2025 out-of-sample evaluation. "
    "Set QUANT_ALLOW_HELDOUT=1 to run it explicitly (diagnostic override)."
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify_pins() -> None:
    """Fail closed unless the 2026 primary and both top-2 held-out artifacts match."""
    pinned = (
        (PRIMARY_2026_RECORD, PINNED_PRIMARY_2026_SHA256),
        (HELDOUT_DUAL_MOMENTUM, PINNED_HELDOUT_DUAL_MOMENTUM_SHA256),
        (HELDOUT_ZSCORE, PINNED_HELDOUT_ZSCORE_SHA256),
    )
    for path, expected in pinned:
        if not path.is_file():
            raise FileNotFoundError(f"missing pinned baseline artifact: {path}")
        actual = _sha256(path)
        if actual != expected:
            raise ValueError(
                f"baseline artifact changed: {path} SHA-256 {actual} != {expected}; "
                "the 2025 held-out comparison baseline is no longer the pinned state"
            )


def _build_panels(tmp: Path) -> dict[str, pd.DataFrame]:
    """Build AAPL/MSFT 2020-2025 panels from the committed fixtures only."""
    panels: dict[str, pd.DataFrame] = {}
    for symbol in SYMBOLS:
        df = oos._load_price_csv(REAL / f"{symbol}.csv")
        if df["date"].min() != TRAIN_START or df["date"].max() != TEST_END:
            raise ValueError(
                f"{symbol}: fixture range {df['date'].min().date()}"
                f"..{df['date'].max().date()}, expected "
                f"{TRAIN_START.date()}..{TEST_END.date()}"
            )
        out = tmp / f"{symbol}_2020_2025.csv"
        df.to_csv(out, index=False)
        panels[symbol] = df
    if not panels["AAPL"]["date"].equals(panels["MSFT"]["date"]):
        raise ValueError("AAPL/MSFT do not share a common trading index")
    return panels


def _verify_split(split: dict) -> None:
    sep = split.get("separation_check", {})
    if not sep.get("disjoint") or not sep.get("chronological"):
        raise RuntimeError(f"split separation check failed: {sep}")
    sizes = {k: sep.get(k) for k in ("train_size", "val_size", "test_size")}
    if sizes != {
        "train_size": N_TRAIN,
        "val_size": N_VAL,
        "test_size": N_TEST,
    }:
        raise RuntimeError(f"split sizes {sizes} != expected 1006/252/249")
    if pd.Timestamp(split["train_end"]) != TRAIN_END:
        raise RuntimeError(f"train_end {split['train_end']} != {TRAIN_END.date()}")
    if pd.Timestamp(split["val_start"]) != VAL_START:
        raise RuntimeError(f"val_start {split['val_start']} != {VAL_START.date()}")
    if pd.Timestamp(split["val_end"]) != VAL_END:
        raise RuntimeError(f"val_end {split['val_end']} != {VAL_END.date()}")
    if pd.Timestamp(split["test_start"]) != TEST_START:
        raise RuntimeError(f"test_start {split['test_start']} != {TEST_START.date()}")
    if pd.Timestamp(split["test_end"]) != TEST_END:
        raise RuntimeError(f"test_end {split['test_end']} != {TEST_END.date()}")


def _compute_criteria(metrics: dict) -> dict:
    """Recompute C1-C4 from the engine metrics (independent of the engine's flags)."""
    da = metrics.get("deflated_alpha") or {}
    values = {
        "oos_sharpe_gt_zero": metrics.get("sharpe_ratio"),
        "oos_total_return_positive": metrics.get("total_return"),
        "deflated_alpha_ratio_gt_threshold": da.get("deflated_alpha_ratio"),
        "capacity_gt_initial_capital": metrics.get("capacity"),
    }
    passed = {
        "oos_sharpe_gt_zero": (
            values["oos_sharpe_gt_zero"] is not None
            and float(values["oos_sharpe_gt_zero"]) > 0.0
        ),
        "oos_total_return_positive": (
            values["oos_total_return_positive"] is not None
            and float(values["oos_total_return_positive"]) > 0.0
        ),
        "deflated_alpha_ratio_gt_threshold": (
            values["deflated_alpha_ratio_gt_threshold"] is not None
            and float(values["deflated_alpha_ratio_gt_threshold"]) > 0.5
        ),
        "capacity_gt_initial_capital": (
            values["capacity_gt_initial_capital"] is not None
            and float(values["capacity_gt_initial_capital"]) > INITIAL_CAPITAL
        ),
    }
    return {"values": values, "passed": passed}


def _record(out: Path, payload: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    (out / RECORD_NAME).write_text(
        json.dumps(payload, indent=2, default=str, sort_keys=False) + "\n"
    )


def _summary(record: dict) -> str:
    primary = record["primary_2025_heldout"]
    metrics = primary["metrics"]
    da = metrics.get("deflated_alpha") or {}
    split = record["data"]["split"]
    lines = [
        "# 2025 Held-Out Result — Fixed SMA-Crossover Rule",
        "",
        f"Pre-registration: `PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md`",
        f"Primary 2025 held-out verdict: **{primary['verdict']}**",
        "",
        "## Split (date-defined)",
        "",
        "| Split | Dates | Rows |",
        "|---|---|---|",
        f"| Train | {TRAIN_START.date()}..{TRAIN_END.date()} | {N_TRAIN} |",
        f"| Validation | {VAL_START.date()}..{VAL_END.date()} | {N_VAL} |",
        f"| Test (2025 OOS) | {TEST_START.date()}..{TEST_END.date()} | {N_TEST} |",
        f"| Total | {TRAIN_START.date()}..{TEST_END.date()} | {N_TOTAL} |",
        "",
        "## Primary criteria (2025 test slice, fixed rule)",
        "",
        "| Criterion | Passed |",
        "|---|---|",
    ]
    for c in primary["criteria"]:
        lines.append(f"| {c['name']} | {'PASS' if c['passed'] else 'FAIL'} |")
    lines += [
        "",
        "## Metrics",
        "",
        f"Net test Sharpe: {metrics.get('sharpe_ratio')}",
        f"Net test total return: {metrics.get('total_return')}",
        f"Benchmark total return: {metrics.get('benchmark_total_return')}",
        f"Alpha: {metrics.get('alpha')}",
        f"Deflated alpha ratio: {da.get('deflated_alpha_ratio')} "
        f"(p={da.get('p_value')}, benchmarks={da.get('n_benchmarks')}, "
        f"observations={da.get('n_observations')})",
        f"Capacity: {metrics.get('capacity')}",
        f"Test observations: {metrics.get('test_resolution', {}).get('n_test_observations')}",
        f"Minimum detectable alpha: "
        f"{metrics.get('test_resolution', {}).get('min_detectable_alpha')}",
        "",
        "## Integrity",
        "",
        f"2026 primary record SHA-256: `{record['integrity']['primary_2026_record_sha256']}`",
        f"Top-2 held-out dual-momentum SHA-256: "
        f"`{record['integrity']['heldout_dual_momentum_sha256']}`",
        f"Top-2 held-out z-score SHA-256: "
        f"`{record['integrity']['heldout_zscore_mean_reversion_sha256']}`",
        "",
        "## Interpretation",
        "",
        record["interpretation"],
        "",
        "## Limitations",
        "",
    ]
    lines += [f"- {x}" for x in record["limitations"]]
    lines += [
        "",
        "## Reproduction",
        "",
        "```",
        "QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python run_2025_heldout_sma.py",
        "```",
        "",
    ]
    return "\n".join(lines)


def analyze(output_dir: Path | None = None) -> dict:
    """Run the pre-registered 2025 held-out evaluation and write the record."""
    out = Path(output_dir) if output_dir is not None else RESULTS
    _verify_pins()
    oos._verify_committed_fixtures()

    with tempfile.TemporaryDirectory(prefix="oos2025_") as tmp:
        tmp_path = Path(tmp)
        panels = _build_panels(tmp_path)
        n = len(panels["AAPL"])
        if n != N_TOTAL:
            raise RuntimeError(f"panel rows {n} != expected {N_TOTAL}")
        n_train = int((panels["AAPL"]["date"] <= TRAIN_END).sum())
        n_val = int(
            ((panels["AAPL"]["date"] >= VAL_START) & (panels["AAPL"]["date"] <= VAL_END)).sum()
        )
        n_test = int((panels["AAPL"]["date"] >= TEST_START).sum())
        if (n_train, n_val, n_test) != (N_TRAIN, N_VAL, N_TEST):
            raise RuntimeError(
                f"panel year counts {(n_train, n_val, n_test)} != "
                f"{(N_TRAIN, N_VAL, N_TEST)}"
            )
        if n != n_train + n_val + n_test:
            raise RuntimeError("panel year counts do not sum to total")
        train_frac, val_frac, test_frac = oos._fractions_for_boundaries(
            n, n_train, n_train + n_val
        )

        aapl_path = tmp_path / "AAPL_2020_2025.csv"
        msft_path = tmp_path / "MSFT_2020_2025.csv"

        print("=" * 80)
        print("2025 HELD-OUT EVALUATION — PRE-REGISTERED FIXED SMA RULE")
        print("=" * 80)
        print(f"Panel: AAPL strategy vs MSFT benchmark, "
              f"{TRAIN_START.date()}..{TEST_END.date()} ({n} rows)")
        print(f"Split: train {TRAIN_START.date()}..{TRAIN_END.date()} ({n_train}), "
              f"val {VAL_START.date()}..{VAL_END.date()} ({n_val}), "
              f"test {TEST_START.date()}..{TEST_END.date()} ({n_test})")
        print(f"Fractions: train={train_frac:.12f} val={val_frac:.12f} "
              f"test={test_frac:.12f}")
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
        _verify_split(split)

        local = _compute_criteria(primary["metrics"])
        engine_names = {c["name"] for c in primary["criteria"]}
        expected_names = {name for name, _ in CRITERIA}
        if engine_names != expected_names:
            raise RuntimeError(
                f"engine criteria {sorted(engine_names)} != pre-registered "
                f"{sorted(expected_names)}"
            )
        for c in primary["criteria"]:
            if c["passed"] != local["passed"][c["name"]]:
                raise RuntimeError(
                    f"engine criterion flag disagrees with recomputed value: "
                    f"{c['name']} engine={c['passed']} local={local['passed'][c['name']]}"
                )
        if primary["all_pass"] != all(local["passed"].values()):
            raise RuntimeError("engine all_pass disagrees with recomputed conjunction")

        record = {
            "schema_version": 1,
            "kind": "pre_registered_2025_heldout_record",
            "preregistration": "PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md",
            "status": "completed",
            "hypothesis": (
                "The fixed SMA-crossover rule (10/30, long-only, price returns) "
                "produces positive out-of-sample risk-adjusted returns on 2025 "
                "net of 2 bps commission + 1 bps slippage, with multiple-benchmark "
                "deflated alpha ratio > 0.5 and capacity > 100,000."
            ),
            "method": {
                "strategy": STRATEGY,
                "fast_period": FAST_PERIOD,
                "slow_period": SLOW_PERIOD,
                "commission": COMMISSION,
                "slippage": SLIPPAGE,
                "impact_coefficient": IMPACT_COEFFICIENT,
                "initial_capital": INITIAL_CAPITAL,
                "benchmarks": ["AAPL", "MSFT"],
                "primary_criteria": [name for name, _ in CRITERIA],
                "include_walk_forward_in_primary_verdict": False,
                "parameter_search": None,
                "n_trials": None,
                "gate": "QUANT_ALLOW_HELDOUT=1 explicit diagnostic override",
            },
            "data": {
                "instruments": list(SYMBOLS),
                "price_basis": "split-adjusted close, price returns only (dividends excluded)",
                "committed_2020_2025_sha256": {
                    s: _sha256(REAL / f"{s}.csv") for s in SYMBOLS
                },
                "panel_rows": n,
                "panel_range": [str(TRAIN_START.date()), str(TEST_END.date())],
                "uses_2026_data": False,
                "uses_network": False,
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
            "primary_2025_heldout": {
                "verdict": primary["verdict"],
                "all_pass": primary["all_pass"],
                "criteria": primary["criteria"],
                "metrics": primary["metrics"],
            },
            "integrity": {
                "primary_2026_record_sha256": PINNED_PRIMARY_2026_SHA256,
                "heldout_dual_momentum_sha256": PINNED_HELDOUT_DUAL_MOMENTUM_SHA256,
                "heldout_zscore_mean_reversion_sha256": PINNED_HELDOUT_ZSCORE_SHA256,
                "baseline_unchanged": True,
            },
            "interpretation": (
                "Primary 2025 held-out verdict is the conjunction of the four "
                "fixed-rule criteria on the 2025 test slice. SUPPORTED means only "
                "that those criteria passed under the pre-registered price-only, "
                "single-pair, 2-benchmark, fixed-cost assumptions; it is not a "
                "profitability, robustness, or production-ready claim. NOT "
                "SUPPORTED means at least one primary criterion failed."
            ),
            "limitations": [
                "price returns exclude dividends (matches committed 2020-2025 fixtures)",
                "single pair (AAPL vs MSFT), single ~1-year test window",
                "fixed costs/impact; no fill-latency or market-impact sweep in the primary run",
                "2025 lies inside the 2026 validation window; no parameters were selected there, "
                "so the rule remains out-of-sample, but this is not an independent replication "
                "of the 2026 protocol and the windows share study history",
                "walk-forward is excluded from the primary verdict by design",
            ],
        }

        _record(out, record)
        (out / SUMMARY_NAME).write_text(_summary(record))

    print()
    print(f"Primary 2025 held-out verdict: {record['primary_2025_heldout']['verdict']}")
    for c in record["primary_2025_heldout"]["criteria"]:
        print(f"  [{'PASS' if c['passed'] else 'FAIL'}] {c['name']}")
    print(f"Record: {out / RECORD_NAME}")
    print(f"Summary: {out / SUMMARY_NAME}")
    return record


def main() -> int:
    if os.environ.get(HELDOUT_GATE_ENV) != "1":
        print(GATED_MESSAGE)
        return 0
    analyze()
    return 0


if __name__ == "__main__":
    sys.exit(main())