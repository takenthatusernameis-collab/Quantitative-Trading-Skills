#!/usr/bin/env python3
"""Cross-asset-class fixed-selection diagnostic.

For each of the six locked audit asset classes, freeze the frictionless
(0.00-cost) per-period parameter selection across all borrow/funding cost
levels {0.00, 0.01, 0.03, 0.05} and compare the resulting OOS Sharpe /
total return and directional claims (criteria 1/2) against the free-selection
baseline. This tests whether each class's directional-claim pass/fail is
robust to frozen parameter selection, or driven by cost-sensitive parameter
selection drift.

The commodity class is the only class whose per-period selection changes
across cost levels in the locked cross-asset audit grid (fold 3 switches
lookback 126 -> 63 at >= 0.01, coinciding with the 0.00 -> 0.01 Sharpe
uptick that drives commodity's criterion-1 failure). This diagnostic asks:
does freezing selection remove commodity's c1 failure, and do the other five
classes' directional claims hold under fixed selection?

This is a diagnostic sensitivity, not a SUPPORTED / NOT SUPPORTED profitability
evaluation; no profitability claim is made. It does not alter the locked audit
grid or historical results.

The runner freezes the frictionless (0.00) per-period selection and requires
the fixed 0.00 run to reproduce the free 0.00 run exactly on Sharpe, total
return, per-period parameters, position counts, and point-in-time status;
`walk_forward.py` evaluates a pinned combination through the same grid-search
code path so this invariant holds. DSR/alpha p-values are recorded but are
not compared across free/fixed selection: freezing changes the effective
number of trials and therefore the deflation correction.

Usage:
  python3 audit_fixed_selection_all_classes.py \
      --output results/fixed_selection_all_classes.json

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

CLASSES = {
    "futures": "futures_real",
    "fx": "fx_real",
    "commodity": "commodity_real",
    "sector_etf": "sector_etf",
    "index_etf": "index_etf_real",
    "largecap_single_name": "largecap_single_name_real",
}

LEVELS = [0.00, 0.01, 0.03, 0.05]
COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"lookback": [63, 126, 252], "allow_short": [True]}

PREREGISTRATION = (
    REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md"
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_panel(cls_dir: str, held_out_start: pd.Timestamp | None) -> dict[str, pd.DataFrame]:
    panel: dict[str, pd.DataFrame] = {}
    for path in sorted((BASE / cls_dir).glob("*.csv")):
        if path.name == "COMMON_DATE_INDEX.csv":
            continue
        df = pd.read_csv(path)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        if held_out_start is not None:
            df = df[df.index < held_out_start]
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


def _run_level(panel, benchmark, level, fixed_params=None):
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
    if fixed_params is not None:
        kwargs["fixed_params_per_period"] = fixed_params
    with contextlib.redirect_stdout(buf):
        result = walk_forward_analysis(**kwargs)
    summary = result.get("summary", {})
    dsr = summary.get("deflated_sharpe") or {}
    return {
        "sharpe_ratio": summary.get("oos_sharpe"),
        "total_return": summary.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr.get("p_value"),
        "benchmark_alpha_pvalue": summary.get("alpha_pvalue"),
        "n_periods": summary.get("n_periods"),
        "periods_with_position": summary.get("periods_with_position"),
        "point_in_time_passed": (result.get("point_in_time_validation") or {}).get("passed"),
        **_exposure_stats(result),
        "best_params_per_period": result.get("best_params_per_period"),
        "elapsed_s": round(time.time() - started, 3),
    }


def _directional(sharpes, returns):
    ok1 = all(a >= b for a, b in zip(sharpes, sharpes[1:]))
    ok2 = all(a >= b for a, b in zip(returns, returns[1:]))
    return bool(ok1), bool(ok2)


def _assert_fixed_baseline_matches_free(free_row, fixed_row, cls: str) -> None:
    """The fixed-selection run at 0.00 must reproduce the free run exactly.

    The frozen parameters are the free 0.00 per-period selection, so the
    0.00 fixed run is a no-op and must be identical on every metric that
    feeds the directional classification. This catches a fixed-params code
    path that is not equivalent to the grid search (which would silently
    contaminate every fixed row with a different implementation).
    """
    checks = {
        "sharpe_ratio": free_row["sharpe_ratio"],
        "total_return": free_row["total_return"],
        "best_params_per_period": free_row["best_params_per_period"],
        "periods_with_position": free_row["periods_with_position"],
        "n_periods": free_row["n_periods"],
        "point_in_time_passed": free_row["point_in_time_passed"],
        "periods_gross_book_gt_1": free_row["periods_gross_book_gt_1"],
        "periods_net_exposure_negative": free_row["periods_net_exposure_negative"],
    }
    for key, expected in checks.items():
        actual = fixed_row[key]
        if isinstance(expected, float):
            ok = actual == expected
        else:
            ok = actual == expected
        if not ok:
            raise AssertionError(
                f"{cls}: fixed 0.00 baseline != free 0.00 on {key}: "
                f"free={expected!r} fixed={actual!r}; "
                "the fixed-params path is not equivalent to the grid search"
            )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        default="results/fixed_selection_all_classes.json",
        help="Output JSON path.",
    )
    parser.add_argument(
        "--classes",
        default=",".join(CLASSES),
        help="Comma-separated class keys (default: all six in-scope classes).",
    )
    parser.add_argument(
        "--held-out-start",
        default=None,
        help="Optional exclusive start timestamp; unset keeps the locked full-history grid.",
    )
    args = parser.parse_args()

    selected = [c.strip() for c in args.classes.split(",") if c.strip()]
    unknown = [c for c in selected if c not in CLASSES]
    if unknown:
        parser.error(f"unknown class(es): {unknown}; choose from {list(CLASSES)}")

    held_out_start = pd.Timestamp(args.held_out_start) if args.held_out_start else None

    class_results = {}
    for cls in selected:
        cls_dir = CLASSES[cls]
        panel = _load_panel(cls_dir, held_out_start)
        benchmark = _build_benchmark(panel)

        # Free-selection baseline at all levels; capture frictionless
        # (level 0.00) per-period selection to freeze.
        free_rows = []
        frictionless_params = None
        for level in LEVELS:
            metrics = _run_level(panel, benchmark, level, fixed_params=None)
            free_rows.append(metrics)
            if level == 0.00:
                frictionless_params = metrics["best_params_per_period"]

        free_sharpes = [r["sharpe_ratio"] for r in free_rows]
        free_returns = [r["total_return"] for r in free_rows]
        free_c1, free_c2 = _directional(free_sharpes, free_returns)

        # Fixed-selection: hold frictionless per-period selection at every level.
        # walk_forward_analysis expects fixed_params_per_period keyed by period index.
        frictionless_fixed = {
            i: params for i, params in enumerate(frictionless_params)
        } if frictionless_params is not None else None
        fixed_rows = []
        for level in LEVELS:
            metrics = _run_level(panel, benchmark, level, fixed_params=frictionless_fixed)
            fixed_rows.append(metrics)
        _assert_fixed_baseline_matches_free(free_rows[0], fixed_rows[0], cls)
        fixed_sharpes = [r["sharpe_ratio"] for r in fixed_rows]
        fixed_returns = [r["total_return"] for r in fixed_rows]
        fixed_c1, fixed_c2 = _directional(fixed_sharpes, fixed_returns)

        c1_flipped = free_c1 != fixed_c1
        c2_flipped = free_c2 != fixed_c2
        selection_changes_free = any(
            free_rows[i]["best_params_per_period"] != free_rows[i + 1]["best_params_per_period"]
            for i in range(len(free_rows) - 1)
        )

        class_results[cls] = {
            "fixture_dir": cls_dir,
            "n_symbols": len(panel),
            "free_sharpes": free_sharpes,
            "free_returns": free_returns,
            "fixed_sharpes": fixed_sharpes,
            "fixed_returns": fixed_returns,
            "c1_free": free_c1,
            "c2_free": free_c2,
            "c1_fixed": fixed_c1,
            "c2_fixed": fixed_c2,
            "c1_flipped": c1_flipped,
            "c2_flipped": c2_flipped,
            "selection_changes_free": selection_changes_free,
            "fixed_baseline_matches_free": True,
            "frictionless_params": frictionless_params,
            "free_rows": free_rows,
            "fixed_rows": fixed_rows,
        }
        print(
            f"{cls:20s} free_c1={free_c1} fixed_c1={fixed_c1} "
            f"free_c2={free_c2} fixed_c2={fixed_c2} "
            f"selection_changes_free={selection_changes_free} "
            f"c1_flipped={c1_flipped} c2_flipped={c2_flipped}",
            flush=True,
        )

    all_c1_robust = all(not r["c1_flipped"] for r in class_results.values())
    all_c2_robust = all(not r["c2_flipped"] for r in class_results.values())
    commodity_isolated = all(
        not r["selection_changes_free"] for cls, r in class_results.items() if cls != "commodity"
    )

    manifest = {
        "diagnostic": "fixed_selection_all_classes",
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
        },
        "fixtures": {
            cls: {
                "dir": CLASSES[cls],
                "n_symbols": len(_load_panel(CLASSES[cls], held_out_start)),
                "files": {
                    path.name: _sha256(path)
                    for path in sorted((BASE / CLASSES[cls]).glob("*.csv"))
                    if path.name != "COMMON_DATE_INDEX.csv"
                },
            }
            for cls in selected
        },
        "summary": {
            "all_c1_robust_to_fixed_selection": bool(all_c1_robust),
            "all_c2_robust_to_fixed_selection": bool(all_c2_robust),
            "selection_artifact_isolated_to_commodity": bool(commodity_isolated),
            "classes": {cls: {
                "c1_free": r["c1_free"], "c1_fixed": r["c1_fixed"],
                "c2_free": r["c2_free"], "c2_fixed": r["c2_fixed"],
                "c1_flipped": r["c1_flipped"], "c2_flipped": r["c2_flipped"],
                "selection_changes_free": r["selection_changes_free"],
            } for cls, r in class_results.items()},
        },
        "class_results": class_results,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out}")
    print(f"all_c1_robust={all_c1_robust} all_c2_robust={all_c2_robust} "
          f"selection_isolated_to_commodity={commodity_isolated}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
