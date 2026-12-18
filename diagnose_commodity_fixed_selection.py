#!/usr/bin/env python3
"""Commodity fixed-selection diagnostic.

Pre-registered in NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md
(authored before this script was run; grid, criteria, and classification rule
are locked there and are not tuned to any result produced here).

Holds commodity walk-forward fold 3 at its frictionless lookback (126) while
sweeping borrow/funding cost at the locked levels on committed commodity
fixtures only, to test whether the locked audit's commodity c1 failure
(Sharpe -0.2834 -> -0.2751 at 0.00 -> 0.01) is selection-induced (fold 3
switches lookback 126 -> 63 at >= 0.01) or a genuine finite-sample/cost-model
effect.

At each cost level the engine runs twice on the same commodity panel:
  (A) free selection over lookback [63, 126, 252] (reproduces the locked rows);
  (B) fixed selection over lookback [126] only; period 3's OOS test returns
      from (B) are stitched into the (A) record. Period boundaries are
      asserted identical between (A) and (B).

No skill code, fixture, threshold, pin, or CLI default is changed. The locked
audit grid and results (results/cross_asset_borrow_cost_realism.json) are not
touched; nothing here is committed.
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

import audit_cross_asset_borrow_cost_realism as audit  # noqa: E402
from walk_forward import (  # noqa: E402
    DEFAULT_IMPACT_AGGREGATION,
    DEFAULT_IMPACT_MODEL,
    _annualization_factor,
    _benchmark_stats,
    _compute_benchmark_returns,
    _calculate_walk_forward_summary,
    _window_book_diagnostic,
    deflated_sharpe_ratio,
    walk_forward_analysis,
)
from performance import _t_two_sided_pvalue  # noqa: E402

FOLD_FIXED = 3
FIXED_LOOKBACK = 126
N_PERIODS_EXPECTED = 8
CLS = "commodity"
CLS_DIR = audit.CLASSES[CLS]
LEVELS = audit.LEVELS
COMMISSION = audit.COMMISSION
SLIPPAGE = audit.SLIPPAGE
TRAIN_MONTHS = audit.TRAIN_MONTHS
TEST_MONTHS = audit.TEST_MONTHS
STEP_MONTHS = audit.STEP_MONTHS
PARAM_GRID = audit.PARAM_GRID
BASE = audit.BASE
PREREG = REPO_ROOT / "NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md"
LOCKED_RESULTS = REPO_ROOT / "results" / "cross_asset_borrow_cost_realism.json"

RUN_KWARGS = dict(
    train_months=TRAIN_MONTHS,
    test_months=TEST_MONTHS,
    step_months=STEP_MONTHS,
    commission=COMMISSION,
    slippage=SLIPPAGE,
    panel_pricing="book",
    impact_coefficient=0.0,
    adv_window=20,
    initial_capital=100000.0,
    apply_deflation=True,
    validate_pit=True,
    panel_warmup=False,
)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _factory(params: dict):
    return audit.build_strategy("time_series_momentum", json.dumps(params))


def _load_panel():
    return audit._load_panel(CLS_DIR, held_out_start=None)


def _build_benchmark(panel):
    return audit._build_benchmark(panel)


def _capture(fn, *args, **kwargs):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out = fn(*args, **kwargs)
    return out, buf.getvalue()


def _exposure_from_books(books):
    gross, net = [], []
    for diag in books:
        if not diag:
            continue
        if diag.get("gross_book") is not None:
            gross.append(float(diag["gross_book"]))
        if diag.get("net_exposure") is not None:
            net.append(float(diag["net_exposure"]))
    return {
        "periods_total": len(books),
        "periods_gross_book_gt_1": sum(g > 1.0 + 1e-12 for g in gross),
        "periods_net_exposure_negative": sum(n < -1e-12 for n in net),
        "max_gross_book": max(gross) if gross else None,
        "mean_net_exposure": (sum(net) / len(net)) if net else None,
    }


def _run_level(panel, benchmark, level):
    fixed_grid = {"lookback": [FIXED_LOOKBACK], "allow_short": [True]}

    result_a, _ = _capture(
        walk_forward_analysis,
        panel,
        _factory,
        PARAM_GRID,
        borrow_cost=level,
        funding_cost=level,
        benchmark=benchmark,
        **RUN_KWARGS,
    )
    result_b, _ = _capture(
        walk_forward_analysis,
        panel,
        _factory,
        fixed_grid,
        borrow_cost=level,
        funding_cost=level,
        benchmark=benchmark,
        **RUN_KWARGS,
    )

    periods_a = result_a["periods"]
    periods_b = result_b["periods"]
    assert len(periods_a) == N_PERIODS_EXPECTED and len(periods_b) == N_PERIODS_EXPECTED

    # Period boundaries are deterministic from the panel index; assert they
    # match between the free and fixed runs before stitching.
    for i, (pa, pb) in enumerate(zip(periods_a, periods_b)):
        for key in ("train_start", "train_end", "test_start", "test_end"):
            assert pa[key] == pb[key], f"period {i} {key} mismatch between free and fixed runs"

    # Stitch: fold 3 holds the frictionless lookback 126 (run B); every other
    # fold selects freely (run A).
    hybrid = []
    fixed_tr3 = periods_b[FOLD_FIXED]["test_returns"]
    fixed_bp3 = periods_b[FOLD_FIXED]["best_params"]
    fixed_sharpe3 = periods_b[FOLD_FIXED]["test_sharpe"]
    for i, pa in enumerate(periods_a):
        p = dict(pa)
        if i == FOLD_FIXED:
            p = dict(pa)
            p["test_returns"] = fixed_tr3
            p["best_params"] = fixed_bp3
            p["test_sharpe"] = fixed_sharpe3
        hybrid.append(p)

    oos_returns = pd.concat(
        [p["test_returns"] for p in hybrid if p.get("test_returns") is not None and len(p.get("test_returns"))]
    )

    # Free-selection record (run A) over its own concatenated OOS returns:
    # this must reproduce the locked audit commodity row exactly, which is the
    # harness's self-check that the stitching harness itself is sound.
    oos_a = pd.concat(
        [p["test_returns"] for p in periods_a if p.get("test_returns") is not None and len(p.get("test_returns"))]
    )
    ann_factor = _annualization_factor(oos_returns.index)
    ann_factor_a = _annualization_factor(oos_a.index)

    summary = _calculate_walk_forward_summary(
        oos_returns, hybrid, periods_with_position=N_PERIODS_EXPECTED
    )
    summary_a = _calculate_walk_forward_summary(
        oos_a, periods_a, periods_with_position=N_PERIODS_EXPECTED
    )

    # DSR trials for the stitched diagnostic design (3 combos x 7 free
    # periods + 1 fixed combo at fold 3) vs the free design (3 combos x 8
    # periods).
    trial_sharpes = []
    trial_sharpes_a = []
    for i in range(N_PERIODS_EXPECTED):
        src = periods_b[i] if i == FOLD_FIXED else periods_a[i]
        trial_sharpes.extend(src.get("trial_sharpes") or [])
        trial_sharpes_a.extend(periods_a[i].get("trial_sharpes") or [])
    n_trials = len(trial_sharpes)
    n_trials_a = len(trial_sharpes_a)
    assert n_trials >= 1 and n_trials_a >= 1
    dsr = deflated_sharpe_ratio(
        float(summary["oos_sharpe"]), oos_returns, n_trials=n_trials, trial_sharpes=trial_sharpes
    )
    dsr_a = deflated_sharpe_ratio(
        float(summary_a["oos_sharpe"]), oos_a, n_trials=n_trials_a, trial_sharpes=trial_sharpes_a
    )

    bench_returns = _compute_benchmark_returns(benchmark, oos_returns)
    bench_stats = _benchmark_stats(oos_returns, bench_returns, ann_factor)
    bench_stats_a = _benchmark_stats(oos_a, _compute_benchmark_returns(benchmark, oos_a), ann_factor_a)

    # Book diagnostics on the hybrid record (fold 3 priced at lookback 126).
    books = []
    for i, p in enumerate(hybrid):
        diag = _window_book_diagnostic(
            _factory,
            p.get("best_params"),
            periods_a[i]["test_data"],
            p.get("test_returns"),
            panel_pricing="book",
            impact_aggregation=DEFAULT_IMPACT_AGGREGATION,
            impact_model=DEFAULT_IMPACT_MODEL,
        )
        books.append(diag or {})
    exposure = _exposure_from_books(books)

    pit = result_a.get("point_in_time_validation") or {}

    free_row = {
        "level": level,
        "sharpe_ratio": summary_a.get("oos_sharpe"),
        "total_return": summary_a.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr_a.get("p_value"),
        "benchmark_alpha_pvalue": bench_stats_a.get("alpha_pvalue"),
        "n_trials": n_trials_a,
        "periods_with_position": N_PERIODS_EXPECTED,
        "point_in_time_passed": bool(pit.get("passed")),
    }

    return {
        "level": level,
        "sharpe_ratio": summary.get("oos_sharpe"),
        "total_return": summary.get("total_oos_return"),
        "deflated_sharpe_pvalue": dsr.get("p_value"),
        "deflated_sharpe_ratio": dsr.get("deflated_sharpe_ratio"),
        "expected_max_sharpe": dsr.get("expected_max_sharpe"),
        "n_trials": n_trials,
        "benchmark_alpha_pvalue": bench_stats.get("alpha_pvalue"),
        "benchmark_total_return": bench_stats.get("benchmark_total_return"),
        "n_periods": N_PERIODS_EXPECTED,
        "periods_with_position": N_PERIODS_EXPECTED,
        "point_in_time_passed": bool(pit.get("passed")),
        **exposure,
        "free_run": free_row,
        "best_params_per_period_free": [p.get("best_params") for p in periods_a],
        "fold3_free_best_params": periods_a[FOLD_FIXED]["best_params"],
        "fold3_fixed_best_params": fixed_bp3,
        "fold3_free_test_sharpe": periods_a[FOLD_FIXED]["test_sharpe"],
        "fold3_fixed_test_sharpe": fixed_sharpe3,
        "elapsed_s": 0.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="results/commodity_fixed_selection.json")
    parser.add_argument(
        "--determinism-check",
        default="/tmp/commodity_fixed_selection_repro.json",
        help="Second run path for the determinism check.",
    )
    args = parser.parse_args()

    locked = json.loads(LOCKED_RESULTS.read_text())
    locked_rows = {r["borrow_cost"]: r for r in locked["rows"] if r["class"] == CLS}

    panel = _load_panel()
    benchmark = _build_benchmark(panel)

    rows = []
    for level in LEVELS:
        started = time.time()
        row = _run_level(panel, benchmark, level)
        row["elapsed_s"] = round(time.time() - started, 3)

        # Reproducibility checks vs the locked audit: the free-selection run
        # (A) must reproduce the locked commodity row exactly. The stitched
        # diagnostic row intentionally diverges at levels >= 0.01 (that is the
        # effect under test) and is NOT compared to the locked row.
        free = row["free_run"]
        locked_row = locked_rows[level]
        for key in ("sharpe_ratio", "total_return", "deflated_sharpe_pvalue", "benchmark_alpha_pvalue"):
            locked_val = locked_row[key]
            free_val = free[key]
            assert locked_val is not None and free_val is not None, f"missing {key} at level {level}"
            assert abs(float(locked_val) - float(free_val)) < 1e-9, (
                f"free run does not reproduce locked audit at level {level}: "
                f"{key} locked={locked_val} free={free_val}"
            )

        # Locked selection pattern: fold 3 is 126 at 0.00, 63 at >= 0.01.
        fp3 = row["fold3_free_best_params"]
        if level == 0.00:
            assert fp3 == {"lookback": FIXED_LOOKBACK, "allow_short": True}, fp3
        else:
            assert fp3 == {"lookback": 63, "allow_short": True}, fp3

        row["repro_check"] = {
            "free_run_matches_locked_audit": True,
            "fold3_selection_pattern_locked": True,
        }
        rows.append(row)
        print(
            f"commodity level={level:.2f} sharpe={row['sharpe_ratio']:+.6f} "
            f"ret={row['total_return']:+.6f} dsr_p={row['deflated_sharpe_pvalue']} "
            f"alpha_p={row['benchmark_alpha_pvalue']} "
            f"fold3 free(63/126)={row['fold3_free_best_params']} "
            f"fold3 fixed=126 test_sharpe_free={row['fold3_free_test_sharpe']:+.6f} "
            f"test_sharpe_fixed={row['fold3_fixed_test_sharpe']:+.6f}",
            flush=True,
        )

    # Classification inputs (D1/D2 from the pre-registration).
    sharpes = [r["sharpe_ratio"] for r in rows]
    returns = [r["total_return"] for r in rows]
    d1 = all(b <= a for a, b in zip(sharpes, sharpes[1:]))  # weakly decreasing
    d1_uptick_gone = sharpes[1] <= sharpes[0]
    d2 = all(b < a for a, b in zip(returns, returns[1:]))

    manifest = {
        "diagnostic": "commodity_fixed_selection",
        "pre_registration": {"path": str(PREREG.relative_to(REPO_ROOT)), "sha256": _sha256(PREREG)},
        "locked_audit": {
            "runner": str((REPO_ROOT / "audit_cross_asset_borrow_cost_realism.py").relative_to(REPO_ROOT)),
            "runner_sha256": _sha256(REPO_ROOT / "audit_cross_asset_borrow_cost_realism.py"),
            "results": str(LOCKED_RESULTS.relative_to(REPO_ROOT)),
            "results_sha256": _sha256(LOCKED_RESULTS),
        },
        "locked_grid": {
            "class": CLS,
            "fixture_dir": CLS_DIR,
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
            "held_out_start": None,
        },
        "design": {
            "fold_fixed": FOLD_FIXED,
            "fixed_lookback": FIXED_LOOKBACK,
            "n_periods": N_PERIODS_EXPECTED,
            "stitch": "periods 0,1,2,4,5,6,7 from free selection; period 3 from fixed lookback 126",
            "n_trials_convention": "evaluated finite-training-Sharpe combos in the stitched design",
        },
        "fixtures": {
            CLS: {
                "dir": CLS_DIR,
                "n_symbols": len(panel),
                "files": {
                    path.name: _sha256(path)
                    for path in sorted((BASE / CLS_DIR).glob("*.csv"))
                    if path.name != "COMMON_DATE_INDEX.csv"
                },
            }
        },
        "classification_inputs": {
            "D1_uptick_gone": bool(d1_uptick_gone),
            "D1_weakly_decreasing": bool(d1),
            "D2_return_strictly_decreasing": bool(d2),
            "sharpes": sharpes,
            "total_returns": returns,
            "fold3_free_vs_fixed_test_sharpe": [
                {"level": r["level"], "free": r["fold3_free_test_sharpe"], "fixed": r["fold3_fixed_test_sharpe"]}
                for r in rows
            ],
        },
        "rows": rows,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, indent=2, default=str) + "\n")
    print(f"wrote {out} ({len(rows)} rows)")
    print(
        f"classification inputs: D1 uptick gone={d1_uptick_gone}, "
        f"D1 weakly decreasing={d1}, D2 return strictly decreasing={d2}"
    )
    print(f"sharpes: {[f'{s:+.6f}' for s in sharpes]}")
    print(f"returns: {[f'{r:+.6f}' for r in returns]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
