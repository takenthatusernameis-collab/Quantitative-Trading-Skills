#!/usr/bin/env python3
"""Commodity fixed-selection diagnostic (deterministic runner).

Implements the pre-registration NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md:
  strategy: time_series_momentum, allow_short=True
  protocol: 24/12/12 (train/test/step months), panel_pricing="book"
  costs: 3 bps round-trip (2 bps commission + 1 bps slippage)
  borrow_cost == funding_cost in {0.00, 0.01, 0.03, 0.05}
  apply_deflation=True, validate_pit=True, panel_warmup=False
  committed commodity_real fixtures only (DBA, DBC, GLD, SLV, UNG, USO)

Arms (as originally written in commit 619699e, BEFORE re-measurement):
  Arm A (frictionless selection): lookback grid [63, 126, 252] per fold
  Arm B (frozen frictionless selection): lookback fixed at 126 for all folds

STATUS: unexecuted alternative design. The recorded results
(results/commodity_fixed_selection.json) and the active pre-registration use
the FOLD-3-ONLY design implemented by diagnose_commodity_fixed_selection.py
(periods 0,1,2,4,5,6,7 free; period 3 forced to lookback 126). This all-fold
script was added in 619699e after those results and was not re-run; do not
treat its output as the recorded result. If the all-fold-freeze variant is
pursued, it needs a fresh pre-registration and its own results artifact.

Usage:
  python3 audit_commodity_fixed_selection.py \
      --output results/commodity_fixed_selection.json

The output is deterministic except for wall-clock timing, which is excluded.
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

CLASS_KEY = "commodity"
FIXTURE_DIR = "commodity_real"

LEVELS = [0.00, 0.01, 0.03, 0.05]
COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12

ARMS = {
    "A_frictionless_selection": {"lookback": [63, 126, 252], "allow_short": [True]},
    "B_frozen_lookback_126": {"lookback": [126], "allow_short": [True]},
}

PREREGISTRATION = (
    REPO_ROOT
    / "NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md"
)
CRITERIA = {
    "d1_sharpe_monotonic_down": "Net OOS Sharpe decreases at every adjacent cost step.",
    "d2_return_monotonic_down": "Net OOS total return decreases at every adjacent cost step.",
    "s3_sharpe_positive_frictionless": "OOS Sharpe > 0 at the 0.00 level.",
    "s4_dsr_pvalue_lt_0.10_all_levels": "Deflated Sharpe p-value < 0.10 at every level.",
    "s5_benchmark_alpha_pvalue_lt_0.05_all_levels": "Benchmark alpha p-value < 0.05 at every level.",
}


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_panel(held_out_start: pd.Timestamp | None) -> dict[str, pd.DataFrame]:
    panel: dict[str, pd.DataFrame] = {}
    for path in sorted((BASE / FIXTURE_DIR).glob("*.csv")):
        if path.name == "COMMON_DATE_INDEX.csv":
            continue
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        if held_out_start is not None:
            df = df[df.index < held_out_start]
        panel[path.stem] = df
    if not panel:
        raise FileNotFoundError(f"no committed fixtures in {BASE / FIXTURE_DIR}")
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


def _run_level(panel: dict[str, pd.DataFrame], benchmark: pd.DataFrame, arm: str, param_grid: dict, level: float) -> dict:
    started = time.time()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        result = walk_forward_analysis(
            data=panel,
            strategy_factory=_factory,
            param_grid=param_grid,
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
        "arm": arm,
        "borrow_cost": level,
        "funding_cost": level,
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
    ok1 = all(a["sharpe_ratio"] >= b["sharpe_ratio"] for a, b in zip(rows, rows[1:]))
    ok2 = all(a["total_return"] >= b["total_return"] for a, b in zip(rows, rows[1:]))
    ok3 = rows[0]["sharpe_ratio"] is not None and rows[0]["sharpe_ratio"] > 0
    ok4 = all(
        r["deflated_sharpe_pvalue"] is not None and r["deflated_sharpe_pvalue"] < 0.10
        for r in rows
    )
    ok5 = all(
        r["benchmark_alpha_pvalue"] is not None and r["benchmark_alpha_pvalue"] < 0.05
        for r in rows
    )
    return {
        "d1_sharpe_monotonic_down": bool(ok1),
        "d2_return_monotonic_down": bool(ok2),
        "s3_sharpe_positive_frictionless": bool(ok3),
        "s4_dsr_pvalue_lt_0.10_all_levels": bool(ok4),
        "s5_benchmark_alpha_pvalue_lt_0.05_all_levels": bool(ok5),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="results/commodity_fixed_selection.json",
        help="Output JSON path.",
    )
    args = parser.parse_args()

    panel = _load_panel(None)
    benchmark = _build_benchmark(panel)

    rows: list[dict] = []
    for arm, param_grid in ARMS.items():
        for level in LEVELS:
            metrics = _run_level(panel, benchmark, arm, param_grid, level)
            rows.append(metrics)
            print(
                f"{arm:26s} level={level:.2f} sharpe={metrics['sharpe_ratio']} "
                f"ret={metrics['total_return']} dsr_p={metrics['deflated_sharpe_pvalue']} "
                f"alpha_p={metrics['benchmark_alpha_pvalue']} "
                f"pos={metrics['periods_with_position']}/{metrics['n_periods']}",
                flush=True,
            )

    by_arm: dict[str, list[dict]] = {}
    for row in rows:
        by_arm.setdefault(row["arm"], []).append(row)

    criteria_by_arm = {arm: _criteria(rs) for arm, rs in by_arm.items()}

    manifest = {
        "diagnostic": "commodity_fixed_selection",
        "pre_registration": {
            "path": str(PREREGISTRATION.relative_to(REPO_ROOT)),
            "sha256": _sha256(PREREGISTRATION),
        },
        "locked_grid": {
            "strategy": "time_series_momentum",
            "allow_short": True,
            "fixture_dir": FIXTURE_DIR,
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
            "arms": ARMS,
        },
        "fixtures": {
            FIXTURE_DIR: {
                "n_symbols": len(panel),
                "files": {
                    path.name: _sha256(path)
                    for path in sorted((BASE / FIXTURE_DIR).glob("*.csv"))
                    if path.name != "COMMON_DATE_INDEX.csv"
                },
            }
        },
        "criteria_definitions": CRITERIA,
        "criteria_by_arm": criteria_by_arm,
        "rows": rows,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
