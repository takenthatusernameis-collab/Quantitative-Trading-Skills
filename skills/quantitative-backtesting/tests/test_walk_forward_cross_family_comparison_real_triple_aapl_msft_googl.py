#!/usr/bin/env python3
"""Cross-family walk-forward comparison on the committed triple panel.

Runs each of the four families (SMA crossover, time-series momentum, dual
momentum, multi-pair z-score mean reversion) at its pinned protocol with
panel_warmup=False (opt-in default) and asserts non-vacuity:
periods_with_position > 0 and finite oos_sharpe. Records OOS Sharpe/return
per family in a JSON artifact. Offline, committed fixtures only.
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
ARTIFACT = SKILLS_DIR / "results" / "walk_forward_cross_family_comparison.json"

SYMBOLS = ("AAPL.csv", "MSFT.csv", "GOOGL.csv")
COMMISSION = 0.0002
SLIPPAGE = 0.0001

FAMILIES = {
    "sma_crossover": {
        "grid": {"fast_period": [20], "slow_period": [50]},
        "protocol": (24, 12, 12),
    },
    "time_series_momentum": {
        "grid": {"lookback": [126, 189, 252]},
        "protocol": (24, 12, 12),
    },
    "dual_momentum": {
        "grid": {"lookback": [189, 252], "top_quantile": [0.5], "risk_free_rate": [0.0]},
        "protocol": (12, 12, 12),
    },
    "multi_pair_zscore_mean_reversion": {
        "grid": {"period": [20], "entry_z": [2.0], "exit_z": [0.5]},
        "protocol": (24, 12, 12),
    },
}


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
    assert summary["periods_with_position"] > 0, f"{name}: no positions"
    sharpe = summary["oos_sharpe"]
    assert isinstance(sharpe, (int, float)) and math.isfinite(sharpe), f"{name}: non-finite sharpe"
    return {
        "family": name,
        "protocol": [train, test, step],
        "periods_with_position": int(summary["periods_with_position"]),
        "n_periods": int(summary["n_periods"]),
        "oos_sharpe": float(sharpe),
        "oos_total_return": float(summary["total_oos_return"]),
    }


def test_cross_family_comparison_non_vacuous():
    for name in SYMBOLS:
        assert (SRC / name).exists()

    records = []
    for name, spec in FAMILIES.items():
        records.append(_run_one(name, spec))

    ARTIFACT.parent.mkdir(parents=True, exist_ok=True)
    with open(ARTIFACT, "w") as f:
        json.dump(records, f, indent=2)
    assert ARTIFACT.exists()
