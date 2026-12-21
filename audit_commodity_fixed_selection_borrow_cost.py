#!/usr/bin/env python3
"""Commodity fixed-selection borrow-cost diagnostic (reproduction runner).

Implements the locked grid and pre-registered criteria in
NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md:

  * Class: time_series_momentum, allow_short=True (short-capable)
  * Asset class: commodities (commodity_real/, committed fixtures only)
  * Lookback grid: [63, 126, 252]; protocol 24/12/12, book pricing
  * Costs: borrow_cost == funding_cost in {0.00, 0.01, 0.03, 0.05}
  * 3 bps round-trip (2 bps commission + 1 bps slippage)
  * apply_deflation=True, validate_pit=True, panel_warmup=False

Fixed selection: the frictionless (0.00) best params_per_period is captured
once and held constant across every swept cost level via
walk_forward_analysis(fixed_params_per_period=...), so fold 3 remains at
lookback 126 at every level. No per-fold re-optimization at swept levels.

This isolates whether the audit's commodity criterion-1 failure (the
0.00 -> 0.01 Sharpe uptick) is selection-induced (fold 3 switching 126 -> 63)
or a genuine finite-sample / cost-model effect.

Committed real fixtures only; no synthetic data, no live network. The output
is deterministic except for wall-clock timing, which is excluded from the
artifact rows.

Usage:
  python3 audit_commodity_fixed_selection_borrow_cost.py \
      --output results/commodity_fixed_selection_borrow_cost.json
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import io
import json
import sys
from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent
SKILLS_DIR = REPO_ROOT / "skills" / "quantitative-backtesting"
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from strategy_builder import build_strategy  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

BASE = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
CLASS_DIR = "commodity_real"

LEVELS = [0.00, 0.01, 0.03, 0.05]
COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True]}

PREREGISTRATION = (
    REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md"
)

CRITERIA = {
    "F1_sharpe_monotonic_down_fixed_selection": (
        "Net OOS Sharpe decreases monotonically across adjacent swept cost "
        "levels under fixed selection."
    ),
    "F2_return_monotonic_down_fixed_selection": (
        "Net OOS total return decreases monotonically across adjacent swept "
        "cost levels under fixed selection."
    ),
    "F3_sharpe_finite_frictionless": (
        "OOS Sharpe is finite and non-NaN at the frictionless level under "
        "fixed selection."
    ),
    "F4_dsr_pvalue_lt_0.10_all_levels": (
        "Deflated Sharpe p-value < 0.10 at every swept level."
    ),
    "F5_benchmark_alpha_pvalue_lt_0.05_all_levels": (
        "Benchmark alpha p-value < 0.05 vs. commodity buy-and-hold at every "
        "swept level."
    ),
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_panel(cls_dir: str) -> dict[str, pd.DataFrame]:
    panel: dict[str, pd.DataFrame] = {}
    for path in sorted((BASE / cls_dir).glob("*.csv")):
        if path.name == "COMMON_DATE_INDEX.csv":
            continue
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[path.stem] = df
    if not panel:
        raise FileNotFoundError(f"no committed fixtures in {BASE / cls_dir}")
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


def _run_level(
    panel: dict[str, pd.DataFrame],
    benchmark: pd.DataFrame,
    level: float,
    fixed_params_per_period: dict[int, dict] | None,
) -> dict:
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=PARAM_GRID,
            fixed_params_per_period=fixed_params_per_period,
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
    summary = result.get("summary", {})
    dsr = summary.get("deflated_sharpe") or {}
    return {
        "borrow_cost": level,
        "funding_cost": level,
        "sharpe_ratio": summary.get("oos_sharpe"),
        "total_return": summary.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr.get("p_value"),
        "benchmark_alpha_pvalue": summary.get("alpha_pvalue"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
        "benchmark_total_return": summary.get("benchmark_total_return"),
        "point_in_time_passed": (
            result.get("point_in_time_validation") or {}
        ).get("passed"),
        "best_params_per_period": result.get("best_params_per_period"),
        **_exposure_stats(result),
    }


def _criteria(rows: list[dict]) -> dict[str, bool]:
    ok1 = all(
        a["sharpe_ratio"] is not None
        and b["sharpe_ratio"] is not None
        and a["sharpe_ratio"] >= b["sharpe_ratio"]
        for a, b in zip(rows, rows[1:])
    )
    ok2 = all(
        a["total_return"] is not None
        and b["total_return"] is not None
        and a["total_return"] >= b["total_return"]
        for a, b in zip(rows, rows[1:])
    )
    ok3 = (
        rows[0]["sharpe_ratio"] is not None
        and rows[0]["sharpe_ratio"] > 0
    )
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
    return {
        "F1_sharpe_monotonic_down_fixed_selection": bool(ok1),
        "F2_return_monotonic_down_fixed_selection": bool(ok2),
        "F3_sharpe_finite_frictionless": bool(ok3),
        "F4_dsr_pvalue_lt_0.10_all_levels": bool(ok4),
        "F5_benchmark_alpha_pvalue_lt_0.05_all_levels": bool(ok5),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="/tmp/commodity_fixed_selection_borrow_cost.json",
        help="Output JSON path.",
    )
    args = parser.parse_args()

    panel = _load_panel(CLASS_DIR)
    benchmark = _build_benchmark(panel)

    # Frictionless run with the full grid: capture the fixed selection.
    frictionless = _run_level(panel, benchmark, 0.00, None)
    best_params_per_period = frictionless.get("best_params_per_period") or []
    fixed_params_per_period = {
        i: dict(params) for i, params in enumerate(best_params_per_period)
    }

    print(
        f"frictionless best_params_per_period: {best_params_per_period}",
        flush=True,
    )

    # Sweep cost levels holding the frictionless selection fixed.
    rows: list[dict] = [frictionless]
    for level in LEVELS[1:]:
        row = _run_level(panel, benchmark, level, fixed_params_per_period)
        rows.append(row)
        print(
            f"commodity level={level:.2f} sharpe={row['sharpe_ratio']} "
            f"ret={row['total_return']} dsr_p={row['deflated_sharpe_pvalue']} "
            f"alpha_p={row['benchmark_alpha_pvalue']} "
            f"pos={row['periods_with_position']}/{row['n_periods']}",
            flush=True,
        )

    criteria = _criteria(rows)

    # Fixed selection held constant? Verify no selection drift at swept levels.
    selection_held = all(
        (r.get("best_params_per_period") or []) == best_params_per_period
        for r in rows
    )

    # Pre-registered classification (Section 2 decision rule).
    if criteria["F1_sharpe_monotonic_down_fixed_selection"]:
        classification = "selection-induced"
        classification_reason = (
            "Under fixed selection the commodity Sharpe decreases monotonically "
            "across all adjacent cost levels (F1 PASS), so the audit's 0.00 -> "
            "0.01 uptick is removed by holding the frictionless selection "
            "(fold 3 at lookback 126) constant. Classified as selection-induced, "
            "not a direct cost-model violation."
        )
    else:
        classification = "genuine_cost_effect"
        classification_reason = (
            "Under fixed selection the commodity Sharpe still rises at an "
            "adjacent cost step (F1 FAIL), so the c1 failure persists even with "
            "the frictionless selection held constant. Classified as a genuine "
            "finite-sample / cost-model effect."
        )

    manifest = {
        "diagnostic": "commodity_fixed_selection_borrow_cost",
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
            "fixed_selection": True,
            "fixed_params_per_period": fixed_params_per_period,
        },
        "fixtures": {
            CLASS_DIR: {
                "dir": CLASS_DIR,
                "n_symbols": len(panel),
                "files": {
                    path.name: _sha256(path)
                    for path in sorted((BASE / CLASS_DIR).glob("*.csv"))
                    if path.name != "COMMON_DATE_INDEX.csv"
                },
            }
        },
        "criteria_definitions": CRITERIA,
        "criteria": criteria,
        "selection_held_constant": bool(selection_held),
        "frictionless_selection": best_params_per_period,
        "classification": classification,
        "classification_reason": classification_reason,
        "rows": rows,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out} ({len(rows)} rows)")
    print(f"criteria: {criteria}")
    print(f"classification: {classification}")
    print(classification_reason)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
