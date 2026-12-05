#!/usr/bin/env python3
"""Extended-OOS cross-family walk-forward comparison on the committed triple panel.

Runs each of the four families (SMA crossover, time-series momentum, dual
momentum, multi-pair z-score mean reversion) at its pinned param grid with a
longer out-of-sample window: train_months=24, test_months=6, step_months=6
(panel_warmup=False, opt-in default). This raises the number of OOS periods
from 3 (committed pinned-protocol test) to ~7, still far too few for any
statistical comparison.

Records OOS Sharpe/return/n_periods/periods_with_position per family plus an
explicit, pre-registered, honest exploratory ranking (rank by OOS Sharpe) to a
JSON artifact. The ranking is labelled UNDERPOWERED (n≈7): no significance
claim, no deflated_sharpe gate, and no family is described as profitable or
robust. Families that produce no positions at this protocol (periods_with_position
== 0) are recorded as vacuous findings rather than dropped or asserted away.
Offline, committed fixtures only.

Empirical baseline at 24/6/6 (committed fixtures, panel_warmup=False):
- sma_crossover: n_periods=7, periods_with_position=7, oos_sharpe=0.7438
- multi_pair_zscore_mean_reversion: n_periods=7, periods_with_position=7, oos_sharpe=0.6671
- time_series_momentum: n_periods=7, periods_with_position=0 (vacuous)
- dual_momentum: n_periods=7, periods_with_position=0 (vacuous)
"""
import contextlib
import io
import json
import math
import sys
import warnings
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import walk_forward_analysis
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
ARTIFACT = SKILLS_DIR / "results" / "walk_forward_cross_family_comparison_extended_oos.json"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
COMMISSION = 0.0002
SLIPPAGE = 0.0001

# train_months=24 keeps the 252-day lookback defined; test/step=6 raises OOS
# periods from 3 -> ~7 on the ~72-month panel. n≈7 is explicitly underpowered.
FAMILIES = {
    "sma_crossover": {
        "grid": {"fast_period": [20], "slow_period": [50]},
        "protocol": (24, 6, 6),
    },
    "time_series_momentum": {
        "grid": {"lookback": [126, 189, 252]},
        "protocol": (24, 6, 6),
    },
    "dual_momentum": {
        "grid": {"lookback": [189, 252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
        "protocol": (24, 6, 6),
    },
    "multi_pair_zscore_mean_reversion": {
        "grid": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
        "protocol": (24, 6, 6),
    },
}

# Families empirically confirmed non-vacuous at 24/6/6 on committed fixtures.
# These carry a non-vacuity regression assertion; the rest are recorded as-is.
NON_VACUOUS_FAMILIES = ("sma_crossover", "multi_pair_zscore_mean_reversion")


def _build_panel():
    panel = {}
    for name in SYMBOLS:
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _run_one(name, spec):
    train, test, step = spec["protocol"]

    def _factory(params):
        return build_strategy(name, json.dumps(params))

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            result = walk_forward_analysis(
                data=_build_panel(),
                strategy_factory=_factory,
                param_grid=spec["grid"],
                train_months=train,
                test_months=test,
                step_months=step,
                commission=COMMISSION,
                slippage=SLIPPAGE,
                panel_pricing="book",
                panel_warmup=False,
                apply_deflation=True,
                validate_pit=True,
            )
    summary = result["summary"]
    periods_with_position = int(summary["periods_with_position"])
    n_periods = int(summary["n_periods"])
    sharpe = summary.get("oos_sharpe")
    ret = summary.get("total_oos_return")
    vacuous = periods_with_position == 0
    if not vacuous:
        assert isinstance(sharpe, (int, float)) and math.isfinite(sharpe), f"{name}: non-finite sharpe"
        assert isinstance(ret, (int, float)) and math.isfinite(ret), f"{name}: non-finite return"
    return {
        "family": name,
        "protocol": [train, test, step],
        "n_periods": n_periods,
        "periods_with_position": periods_with_position,
        "oos_sharpe": float(sharpe) if sharpe is not None else None,
        "oos_total_return": float(ret) if ret is not None else None,
        "vacuous": bool(vacuous),
    }


def test_cross_family_comparison_extended_oos():
    for name in SYMBOLS:
        assert (SRC / name).exists()

    records = []
    for name, spec in FAMILIES.items():
        records.append(_run_one(name, spec))

    # Regression guard: families confirmed non-vacuous at this protocol must stay so.
    for rec in records:
        if rec["family"] in NON_VACUOUS_FAMILIES:
            assert rec["periods_with_position"] > 0, f"{rec['family']}: unexpectedly vacuous"
            assert rec["oos_sharpe"] is not None, f"{rec['family']}: unexpectedly missing sharpe"

    # Explicit, pre-registered, honest exploratory ranking over non-vacuous
    # families only, ranked by OOS Sharpe descending. Labelled UNDERPOWERED
    # (n≈7): no significance claim, no deflated_sharpe gate, no profitability
    # or robustness claim. Vacuous families are excluded from the ranking and
    # documented explicitly.
    non_vacuous = [r for r in records if not r["vacuous"]]
    ranking = sorted(non_vacuous, key=lambda r: r["oos_sharpe"], reverse=True)
    for i, rec in enumerate(ranking, start=1):
        rec["exploratory_rank"] = i
        rec["rank_label"] = "UNDERPOWERED"

    payload = {
        "note": "UNDERPOWERED exploratory ranking only (n≈7 OOS periods); no significance claim, no profitability/robustness claim. Vacuous families (periods_with_position==0) are excluded from ranking and documented explicitly.",
        "families": records,
        "ranking": ranking,
    }

    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACT, "w") as f:
        json.dump(payload, f, indent=2)
    assert ARTIFACT.exists()

    lines = []
    for i, rec in enumerate(ranking, start=1):
        lines.append(
            f"{i}. {rec['family']} sharpe={rec['oos_sharpe']:+.4f} ret={rec['oos_total_return']:+.4f} "
            f"n={rec['n_periods']} pwp={rec['periods_with_position']}"
        )
    for rec in records:
        if rec["vacuous"]:
            lines.append(
                f"VACUOUS: {rec['family']} n={rec['n_periods']} pwp={rec['periods_with_position']} "
                f"(excluded from ranking)"
            )
    print(f"EXTENDED-OOS CROSS-FAMILY RESULTS (UNDERPOWERED, n≈7): " + " | ".join(lines))
