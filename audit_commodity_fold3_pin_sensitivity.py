#!/usr/bin/env python3
"""Commodity fold-3 pin-sensitivity diagnostic (pre-registered).

Pre-registration: FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md

Runs free selection over the full lookback grid for every walk-forward period
except period 3 (fold 3), which is pinned to a single lookback PIN ∈ {63, 126,
252} at every cost level {0.00, 0.01, 0.03, 0.05}, on committed commodity
fixtures only. One variant per pin; periods 0,1,2,4,5,6,7 remain freely
selected in every variant.

The fold-3-only diagnostic showed freezing fold 3 at its frictionless lookback
126 removes the 0.00 -> 0.01 Sharpe uptick and matches the canonical
all-period-fixed sequence within 1e-9. This variant isolates whether that is
because of the specific 126 -> 63 switch (pin 63 should reproduce the uptick)
or because any non-63 pin suffices (pin 126 and/or pin 252 remove it).

The runner asserts the selection-stability precondition: freely selected
periods != 3 reproduce the frictionless selection at every level, and normal
(free-selection) rows reproduce the locked audit pattern (fold 3 = 126 at 0.00
-> 63 at >= 0.01) within 1e-9. The pin-126 fixed sequence must equal the
fold-3-only canonical sequence within 1e-9 (internal consistency).

This is a diagnostic sensitivity, not a SUPPORTED/NOT SUPPORTED profitability
evaluation; no profitability claim is made. It does not alter the canonical
runner, pre-registrations, or results JSON; it is recorded as new files only.

Usage:
  python3 audit_commodity_fold3_pin_sensitivity.py \
      --output results/commodity_fixed_selection_fold3_pin_sensitivity.json

The output is deterministic except for wall-clock timing, which is excluded.
Monotonicity criteria are strict: an equal adjacent pair fails. F3 is the
pre-registered non-strict "uptick disappears" rule (equality counts as no
uptick); F1/F2/F4/F5 are strict, and classification requires all of them.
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

# Fold-3 pins evaluated, one variant per pin. Period 3 is pinned to the given
# lookback at every cost level; periods 0,1,2,4,5,6,7 are freely selected.
PINS = [63, 126, 252]

# Frictionless commodity selection (fold index -> params), the expectation for
# every freely selected period at every cost level.
FRICTIONLESS_SELECTION = {
    i: {"lookback": 63 if i < 2 else 126, "allow_short": True}
    for i in range(8)
}

# Fold-3-only canonical fixed sequence (results/commodity_fixed_selection_fold3_only.json
# and results/commodity_fixed_selection_fold3.json), used for the pin-126
# internal-consistency check.
FOLD3_ONLY_CANONICAL_FIXED_SHARPES = [
    -0.28342510870866183,
    -0.31915076209153925,
    -0.39059175024533643,
    -0.46201812946234466,
]

PREREGISTRATION = (
    REPO_ROOT / "FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md"
)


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


def _fixed_params_for_pin(pin: int) -> dict:
    """fixed_params_per_period value passed to walk_forward (period-keyed)."""
    return {3: {"lookback": pin, "allow_short": True}}


def _fixed_selection_record(pin: int) -> dict:
    """Clean pin -> params record for the locked_grid artifact (not period-keyed)."""
    return {"lookback": pin, "allow_short": True}


def _run_level(panel: dict[str, pd.DataFrame], benchmark: pd.DataFrame,
               level: float, fixed: bool, fixed_selection: dict | None) -> dict:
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
        kwargs["fixed_params_per_period"] = fixed_selection or {}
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


def _criteria(sharpes: list[float], returns: list[float],
              dsr_pvalues: list[float | None], alpha_pvalues: list[float | None]) -> dict[str, bool]:
    ok1 = all(a > b for a, b in zip(sharpes, sharpes[1:]))
    ok2 = all(a > b for a, b in zip(returns, returns[1:]))
    ok3 = sharpes[0] is not None and sharpes[0] > 0
    ok4 = all(
        p is not None and p < 0.10 for p in dsr_pvalues
    )
    ok5 = all(
        p is not None and p < 0.05 for p in alpha_pvalues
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


def _classification(criteria: dict[str, bool]) -> str:
    if (
        criteria["f3_uptick_disappears"]
        and criteria["f1_fixed_sharpe_monotonic_down"]
        and criteria["f2_fixed_return_monotonic_down"]
        and criteria["f4_remaining_pairs_decline"]
        and criteria["f5_fixed_c1_pass"]
    ):
        return "selection-induced"
    return "genuine-finite-sample-or-cost-model"


def _assert_selection_stability(normal_rows: list[dict]) -> None:
    """Selection-stability precondition: freely selected periods must reproduce
    the frictionless selection at every level, and fold 3 must follow the
    locked audit pattern (126 at 0.00, 63 at >= 0.01)."""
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
                expected = FRICTIONLESS_SELECTION[i]
            assert bpp[i] == expected, (
                f"level {level}: period {i} selection {bpp[i]} != expected {expected}; "
                "selection-stability precondition failed"
            )


def _fold3_of(normal_rows: list[dict]) -> dict[float, dict]:
    out: dict[float, dict] = {}
    for row in normal_rows:
        out[row["borrow_cost"]] = row["best_params_per_period"][3]
    return out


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

    # Normal (free-selection) rows: run once, shared across all pins. Must
    # reproduce the locked audit fold-3 pattern and the frictionless selection
    # for every other period at every level.
    normal_rows: list[dict] = []
    for level in LEVELS:
        metrics = _run_level(panel, benchmark, level, fixed=False, fixed_selection=None)
        normal_rows.append(
            {
                "class": CLASS,
                "fixture_dir": CLASS_DIR,
                "n_symbols": len(panel),
                "mode": "normal",
                "borrow_cost": level,
                "funding_cost": level,
                "pin": None,
                **metrics,
            }
        )
        print(
            f"{CLASS:10s} mode=normal level={level:.2f} "
            f"sharpe={metrics['sharpe_ratio']} ret={metrics['total_return']} "
            f"dsr_p={metrics['deflated_sharpe_pvalue']} "
            f"alpha_p={metrics['benchmark_alpha_pvalue']} "
            f"pos={metrics['periods_with_position']}/{metrics['n_periods']}",
            flush=True,
        )

    _assert_selection_stability(normal_rows)
    normal_sharpes = [r["sharpe_ratio"] for r in normal_rows]
    normal_returns = [r["total_return"] for r in normal_rows]
    fold3_selection = _fold3_of(normal_rows)
    audit_pattern = {
        0.0: {"lookback": 126, "allow_short": True},
        0.01: {"lookback": 63, "allow_short": True},
        0.03: {"lookback": 63, "allow_short": True},
        0.05: {"lookback": 63, "allow_short": True},
    }
    for level, sel in fold3_selection.items():
        assert sel == audit_pattern[level], (
            f"normal fold-3 selection at level {level} is {sel}, expected "
            f"{audit_pattern[level]}; locked audit pattern not reproduced"
        )

    per_pin: dict[str, dict] = {}
    rows: list[dict] = []
    rows.extend(normal_rows)

    for pin in PINS:
        fixed_selection = _fixed_params_for_pin(pin)
        fixed_rows: list[dict] = []
        for level in LEVELS:
            metrics = _run_level(panel, benchmark, level, fixed=True,
                                 fixed_selection=fixed_selection)
            fixed_rows.append(
                {
                    "class": CLASS,
                    "fixture_dir": CLASS_DIR,
                    "n_symbols": len(panel),
                    "mode": "fixed",
                    "borrow_cost": level,
                    "funding_cost": level,
                    "pin": pin,
                    **metrics,
                }
            )
            print(
                f"{CLASS:10s} mode=fixed pin={pin} level={level:.2f} "
                f"sharpe={metrics['sharpe_ratio']} ret={metrics['total_return']} "
                f"dsr_p={metrics['deflated_sharpe_pvalue']} "
                f"alpha_p={metrics['benchmark_alpha_pvalue']} "
                f"pos={metrics['periods_with_position']}/{metrics['n_periods']}",
                flush=True,
            )
        rows.extend(fixed_rows)

        fixed_sharpes = [r["sharpe_ratio"] for r in fixed_rows]
        fixed_returns = [r["total_return"] for r in fixed_rows]
        dsr_pvalues = [r["deflated_sharpe_pvalue"] for r in fixed_rows]
        alpha_pvalues = [r["benchmark_alpha_pvalue"] for r in fixed_rows]
        criteria = _criteria(fixed_sharpes, fixed_returns, dsr_pvalues, alpha_pvalues)
        classification = _classification(criteria)

        pin_key = str(pin)
        pin_entry: dict = {
            "fixed_selection": fixed_selection,
            "fixed_sharpes": fixed_sharpes,
            "fixed_returns": fixed_returns,
            "criteria_fixed": criteria,
            "classification": classification,
            "uptick_disappears": criteria["f3_uptick_disappears"],
        }
        if pin == 126:
            diffs = [abs(a - b) for a, b in zip(fixed_sharpes,
                                                FOLD3_ONLY_CANONICAL_FIXED_SHARPES)]
            max_dev = max(diffs) if diffs else 0.0
            pin_entry["canonical_fold3_only_fixed_sharpes"] = (
                FOLD3_ONLY_CANONICAL_FIXED_SHARPES
            )
            pin_entry["max_deviation_from_fold3_only_canonical_sharpe"] = max_dev
            pin_entry["within_1e-9_of_fold3_only_canonical"] = max_dev <= 1e-9
            if not pin_entry["within_1e-9_of_fold3_only_canonical"]:
                raise SystemExit(
                    f"pin-126 fixed Sharpe sequence {fixed_sharpes} deviates from "
                    f"fold-3-only canonical {FOLD3_ONLY_CANONICAL_FIXED_SHARPES} by "
                    f"{max_dev} > 1e-9"
                )
        per_pin[pin_key] = pin_entry

    classification_by_pin = {
        pin_key: entry["classification"] for pin_key, entry in per_pin.items()
    }
    uptick_disappears_by_pin = {
        pin_key: entry["uptick_disappears"] for pin_key, entry in per_pin.items()
    }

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
            "fold_3_pins": PINS,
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
            "fixed_selection": {str(pin): _fixed_selection_record(pin) for pin in PINS},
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
        "normal_sharpes": normal_sharpes,
        "normal_returns": normal_returns,
        "normal_rows": normal_rows,
        "per_pin": per_pin,
        "classification_by_pin": classification_by_pin,
        "uptick_disappears_by_pin": uptick_disappears_by_pin,
        "selection_stability_precondition": True,
        "locked_audit_pattern_reproduced": True,
        "rows": rows,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out} ({len(rows)} rows)")
    print("classification by pin:", classification_by_pin)
    print("uptick disappears by pin:", uptick_disappears_by_pin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
