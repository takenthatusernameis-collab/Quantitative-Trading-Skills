#!/usr/bin/env python3
"""Commodity fold-3-only fixed-selection diagnostic (pre-registered).

Pre-registration: FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md

Runs free selection over the full lookback grid for every walk-forward period
except period 3 (fold 3), which is pinned to lookback 126 at every cost level
{0.00, 0.01, 0.03, 0.05}, on committed commodity fixtures only.

Because folds 0-1 and 2-7 are selection-stable across cost levels in the locked
grid (only fold 3 switches, 126 at 0.00 -> 63 at >= 0.01), freezing only fold 3
is expected to be numerically equivalent to the canonical all-period-fixed
diagnostic (results/commodity_fixed_selection_fold3.json): fixed Sharpe
-0.2834251087 -> -0.3191507621 -> -0.3905917502 -> -0.4620181295 within 1e-9.

The runner asserts the selection-stability precondition: normal (free-selection)
periods != 3 must equal the frictionless selection at every level, and fold 3
must be 126 at 0.00 and 63 at >= 0.01, reproducing the locked audit pattern.

This is a diagnostic sensitivity, not a SUPPORTED/NOT SUPPORTED profitability
evaluation; no profitability claim is made. It does not alter the canonical
runner, pre-registration, or results JSON; it is recorded as new files only.

Usage:
  python3 audit_commodity_fold3_only.py \
      --output results/commodity_fixed_selection_fold3_pin_sensitivity.json

The output is deterministic except for wall-clock timing, which is excluded.
Monotonicity criteria are strict: an equal adjacent pair fails. f3 is the
pre-registered non-strict "uptick disappears" rule (equality counts as no
uptick); f1/f2/f4/f5 are strict, and classification requires all of them.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import sys
import time
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent
SKILLS_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from strategy_builder import build_strategy  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

BASE = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

CLASS = "commodity"
CLASS_DIR = "commodity_real"
LEVELS = [0.00, 0.01, 0.03, 0.05]
COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True]}

# Fold-3-only fixed selection: period 3 pinned to lookback 126 at every level;
# periods 0,1,2,4,5,6,7 use free selection. Only fold 3 changes across cost
# levels in the locked grid, so this stitch is the minimal sufficient freeze.
PINS = [63, 126, 252]

# Frictionless commodity selection (fold index -> params), the expectation for
# every freely selected period at every cost level.
FRICTIONLESS_SELECTION = {
    i: {"lookback": 63 if i < 2 else 126, "allow_short": True}
    for i in range(8)
}

PREREGISTRATION = (
    REPO_ROOT / "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md"
)
CANONICAL_FIXED_SHARPES = [
    -0.28342510870866183,
    -0.31915076209153925,
    -0.39059175024533643,
    -0.46201812946234466,
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_panel(held_out_start: pd.Timestamp | None) -> dict[str, pd.DataFrame]:
    panel: dict[str, pd.DataFrame] = {}
    for path in sorted((BASE / CLASS_DIR).glob("*.csv")):
        if path.name == "COMMON_DATE_INDEX.csv":
            continue
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        if held_out_start is not None:
            df = df[df.index < held_out_start]
        panel[path.stem] = df
    if not panel:
        raise FileNotFoundError(f"no committed fixtures in {BASE / CLASS_DIR}")
    return panel


def _build_benchmark(panel: dict[str, pd.DataFrame]) -> pd.DataFrame:
    returns = {sym: df["close"].pct_change() for sym, df in panel.items()}
    rets = pd.DataFrame(returns)
    ew_returns = rets.mean(axis=1)
    close = (1.0 + ew_returns.fillna(0)).cumprod()
    return pd.DataFrame({"close": close}, index=close.index)


def _factory(params: dict):
    return build_strategy("time_series_momentum", json.dumps(params))


def _exposure_stats(result: dict) -> dict:
    gross: list[float] = []
    net: list[float] = []
    for period in result.get("periods", []):
        diag = period.get("book_diagnostic") or {}
        if diag.get("gross_book") is not None:
            gross.append(float(diag["gross_book"]))
        if diag.get("net_exposure") is not None:
            net.append(float(diag["net_exposure"]))
    return {
        "periods_total": len(result.get("periods", [])),
        "periods_gross_book_gt_1": sum(g > 1.0 + 1e-12 for g in gross),
        "periods_net_exposure_negative": sum(n < -1e-12 for n in net),
        "min_gross_book": min(gross) if gross else None,
        "max_gross_book": max(gross) if gross else None,
        "mean_net_exposure": (sum(net) / len(net)) if net else None,
    }


def _run_level(panel: dict[str, pd.DataFrame], benchmark: pd.DataFrame,
               level: float, fixed: bool) -> dict:
    started = time.time()
    buf = io.StringIO()
    kwargs = dict(
        data=panel,
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        borrow_cost=level,
        funding_cost=level,
        panel_pricing="book",
        benchmark=benchmark,
        apply_deflation=True,
        validate_pit=True,
        panel_warmup=False,
    )
    if fixed:
        kwargs["fixed_params_per_period"] = FIXED_SELECTION
    with contextlib.redirect_stdout(buf):
        result = walk_forward_analysis(**kwargs)
    summary = result.get("summary", {})
    dsr = summary.get("deflated_sharpe") or {}
    return {
        "mode": "fixed" if fixed else "normal",
        "sharpe_ratio": summary.get("oos_sharpe"),
        "total_return": summary.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr.get("p_value"),
        "benchmark_alpha_pvalue": summary.get("alpha_pvalue"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
        "benchmark_total_return": summary.get("benchmark_total_return"),
        "point_in_time_passed": (result.get("point_in_time_validation") or {}).get("passed"),
        **_exposure_stats(result),
        "best_params_per_period": result.get("best_params_per_period"),
        "elapsed_s": round(time.time() - started, 3),
    }


def _criteria(rows: list[dict]) -> dict[str, bool]:
    sharpes = [r["sharpe_ratio"] for r in rows]
    returns = [r["total_return"] for r in rows]
    ok1 = all(a > b for a, b in zip(sharpes, sharpes[1:]))
    ok2 = all(a > b for a, b in zip(returns, returns[1:]))
    ok3 = sharpes[0] is not None and sharpes[0] > 0
    ok4 = all(
        r["deflated_sharpe_pvalue"] is not None
        and r["deflated_sharpe_pvalue"] < 0.10
        for r in rows
    )
    ok5 = all(
        r["benchmark_alpha_pvalue"] is not None
        and r["benchmark_alpha_pvalue"] < 0.05
        for r in rows
    )
    uptick_disappears = sharpes[1] is not None and sharpes[0] is not None \
        and sharpes[1] <= sharpes[0]
    pairs_decline = (
        sharpes[1] is not None and sharpes[2] is not None and sharpes[1] > sharpes[2]
        and sharpes[2] is not None and sharpes[3] is not None and sharpes[2] > sharpes[3]
    )
    return {
        "c1_sharpe_monotonic_down": bool(ok1),
        "c2_return_monotonic_down": bool(ok2),
        "c3_sharpe_positive_frictionless": bool(ok3),
        "c4_dsr_pvalue_lt_0.10_all_levels": bool(ok4),
        "c5_benchmark_alpha_pvalue_lt_0.05_all_levels": bool(ok5),
        "f1_fixed_sharpe_monotonic_down": bool(ok1),
        "f2_fixed_return_monotonic_down": bool(ok2),
        "f3_uptick_disappears": bool(uptick_disappears),
        "f4_remaining_pairs_decline": bool(pairs_decline),
        "f5_fixed_c1_pass": bool(ok1),
        "f6_dsr_p_ge_0.10_all_levels": bool(not ok4),
        "f7_alpha_p_ge_0.05_all_levels": bool(not ok5),
    }


def _classification(fixed_criteria: dict[str, bool]) -> str:
    if (
        fixed_criteria["f3_uptick_disappears"]
        and fixed_criteria["f1_fixed_sharpe_monotonic_down"]
        and fixed_criteria["f2_fixed_return_monotonic_down"]
        and fixed_criteria["f4_remaining_pairs_decline"]
        and fixed_criteria["f5_fixed_c1_pass"]
    ):
        return "selection-induced"
    return "genuine-finite-sample-or-cost-model"


def _assert_selection_stability(normal_rows: list[dict]) -> None:
    """Selection-stability precondition: freely selected periods must reproduce
    the frictionless selection at every level, and fold 3 must match the locked
    audit pattern (126 at 0.00, 63 at >= 0.01)."""
    expected_frictionless = [
        FRICTIONLESS_SELECTION[i] for i in range(8)
    ]
    for row in normal_rows:
        level = row["borrow_cost"]
        bpp = row["best_params_per_period"]
        assert len(bpp) == 8, f"level {level}: expected 8 periods, got {len(bpp)}"
        for i in range(8):
            if i == 3:
                expected = (
                    {"lookback": 126, "allow_short": True}
                    if level == 0.0
                    else {"lookback": 63, "allow_short": True}
                )
            else:
                expected = expected_frictionless[i]
            assert bpp[i] == expected, (
                f"level {level}: period {i} selection {bpp[i]} != expected {expected}; "
                "selection-stability precondition failed"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="results/commodity_fixed_selection_fold3_pin_sensitivity.json",
        help="Output JSON path.",
    )
    parser.add_argument(
        "--held-out-start",
        default=None,
        help="Optional exclusive start timestamp; unset keeps the locked full-history grid.",
    )
    args = parser.parse_args()

    held_out_start = pd.Timestamp(args.held_out_start) if args.held_out_start else None
    panel = _load_panel(held_out_start)
    benchmark = _build_benchmark(panel)

    rows: list[dict] = []
    for level in LEVELS:
        for mode in ("normal", "fixed"):
            metrics = _run_level(panel, benchmark, level, fixed=(mode == "fixed"))
            rows.append(
                {
                    "class": CLASS,
                    "fixture_dir": CLASS_DIR,
                    "n_symbols": len(panel),
                    "mode": mode,
                    "borrow_cost": level,
                    "funding_cost": level,
                    **metrics,
                }
            )
            print(
                f"{CLASS:10s} mode={mode:6s} level={level:.2f} "
                f"sharpe={metrics['sharpe_ratio']} ret={metrics['total_return']} "
                f"dsr_p={metrics['deflated_sharpe_pvalue']} "
                f"alpha_p={metrics['benchmark_alpha_pvalue']} "
                f"pos={metrics['periods_with_position']}/{metrics['n_periods']}",
                flush=True,
            )

    normal_rows = [r for r in rows if r["mode"] == "normal"]
    fixed_rows = [r for r in rows if r["mode"] == "fixed"]

    _assert_selection_stability(normal_rows)

    normal_criteria = _criteria(normal_rows)
    fixed_criteria = _criteria(fixed_rows)

    fixed_sharpes = [r["sharpe_ratio"] for r in fixed_rows]
    fixed_returns = [r["total_return"] for r in fixed_rows]
    normal_sharpes = [r["sharpe_ratio"] for r in normal_rows]

    # Numerical-equivalence check against the canonical all-period-fixed run.
    canonical_diffs = [
        abs(a - b) for a, b in zip(fixed_sharpes, CANONICAL_FIXED_SHARPES)
    ]
    max_sharpe_diff = max(canonical_diffs) if canonical_diffs else 0.0
    within_tolerance = max_sharpe_diff <= 1e-9
    if not within_tolerance:
        raise SystemExit(
            f"fold-3-only fixed Sharpe sequence {fixed_sharpes} deviates from "
            f"canonical {CANONICAL_FIXED_SHARPES} by {max_sharpe_diff} > 1e-9"
        )

    classification = _classification(fixed_criteria)

    manifest = {
        "diagnostic": "commodity_fixed_selection_fold3_pin_sensitivity",
        "pre_registration": {
            "path": str(PREREGISTRATION.relative_to(REPO_ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "locked_grid": {
            "strategy": "time_series_momentum",
            "allow_short": True,
            "lookback": PARAM_GRID["lookback"],
            "train_months": TRAIN_MONTHS,
            "test_months": TEST_MONTHS,
            "step_months": STEP_MONTHS,
            "panel_pricing": "book",
            "commission": COMMISSION,
            "slippage": SLIPPAGE,
            "borrow_cost_levels": LEVELS,
            "funding_cost_levels": LEVELS,
            "apply_deflation": True,
            "validate_pit": True,
            "panel_warmup": False,
            "held_out_start": args.held_out_start,
            "fixed_selection": {str(k): v for k, v in FIXED_SELECTION.items()},
            "fold_3_only": True,
        },
        "fixtures": {
            CLASS: {
                "dir": CLASS_DIR,
                "n_symbols": len(panel),
                "files": {
                    path.name: _sha256(path)
                    for path in sorted((BASE / CLASS_DIR).glob("*.csv"))
                    if path.name != "COMMON_DATE_INDEX.csv"
                },
            }
        },
        "criteria_normal": normal_criteria,
        "criteria_fixed": fixed_criteria,
        "normal_sharpes": normal_sharpes,
        "fixed_sharpes": fixed_sharpes,
        "fixed_returns": fixed_returns,
        "uptick_disappears": fixed_criteria["f3_uptick_disappears"],
        "classification": classification,
        "canonical_all_period_fixed_sharpes": CANONICAL_FIXED_SHARPES,
        "max_deviation_from_canonical_sharpe": max_sharpe_diff,
        "within_1e-9_of_canonical": within_tolerance,
        "rows": rows,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out} ({len(rows)} rows)")
    print(f"classification: {classification}")
    print(f"fixed Sharpe by level: {fixed_sharpes}")
    print(f"max deviation from canonical fixed sharpes: {max_sharpe_diff}")
    print(f"within 1e-9 of canonical: {within_tolerance}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
