#!/usr/bin/env python3
"""Market-impact capacity sensitivity for EMA crossover on the committed
three-asset panel (AAPL / MSFT / GOOGL). Mirrors the simple momentum capacity
sensitivity test, sweeping the market-impact coefficient across ascending
levels at 3bps round-trip costs.
"""
import contextlib
import io
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

import json
from strategy_builder import build_strategy  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002
SLIPPAGE = 0.0001

CAPACITY_SENSITIVITY_LEVELS = [0.0, 0.05, 0.1, 0.2]

PARAM_GRID = {
    "fast_period": [12],
    "slow_period": [26],
}

TRAIN_MONTHS = 12
TEST_MONTHS = 12
STEP_MONTHS = 12


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()
        panel[Path(name).stem] = df
    return panel


def _factory(params):
    return build_strategy("ema_crossover", json.dumps(params))


def _run_walk_forward(impact_coefficient):
    return walk_forward_analysis(
        data=_build_panel(),
        strategy_factory=_factory,
        param_grid=PARAM_GRID,
        train_months=TRAIN_MONTHS,
        test_months=TEST_MONTHS,
        step_months=STEP_MONTHS,
        commission=COMMISSION,
        slippage=SLIPPAGE,
        impact_coefficient=impact_coefficient,
        panel_pricing="book",
        apply_deflation=True,
        validate_pit=True,
    )


def _summarize(impact_coefficient, result):
    summary = result["summary"]
    capacity = summary.get("capacity")
    if isinstance(capacity, dict):
        capacity = capacity.get("cost_adjusted_capacity")
    capacity_book = summary.get("capacity_book")
    print(
        "CAPACITY SENSITIVITY SWEEP: "
        f"impact_coefficient={impact_coefficient:.4f} "
        f"capacity={('None (impact disabled)' if capacity is None else f'${capacity:,.0f}')} "
        f"capacity_book={('N/A' if capacity_book is None else f'${capacity_book:,.0f}')}"
    )
    return {
        "impact_coefficient": impact_coefficient,
        "capacity": capacity,
        "capacity_book": capacity_book,
        "periods_with_position": summary.get("periods_with_position"),
    }


def test_ema_crossover_capacity_sensitivity_sweep_real_triple_panel():
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        assert (SRC / name).exists(), f"missing fixture {name}"

    buffer = io.StringIO()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        with contextlib.redirect_stdout(buffer):
            rows = [
                _summarize(level, _run_walk_forward(level))
                for level in CAPACITY_SENSITIVITY_LEVELS
            ]
            finite = [r for r in rows if r["capacity"] is not None]
            first = finite[0]
            last = finite[-1]
            print(
                "  Capacity falls with market impact: "
                f"${first['capacity']:,.0f} at impact_coefficient={first['impact_coefficient']} -> "
                f"${last['capacity']:,.0f} at impact_coefficient={last['impact_coefficient']}."
            )

    assert [r["impact_coefficient"] for r in rows] == list(CAPACITY_SENSITIVITY_LEVELS)
    assert rows[0]["impact_coefficient"] == 0.0
    assert rows[0]["capacity"] is None
    assert rows[0]["capacity_book"] is None

    # Non-vacuity guard: the strategy must actually take a position in every
    # period. Without this, a broken strategy factory (e.g. a missing import)
    # yields periods_with_position == 0 while still emitting finite, monotonically
    # falling capacity numbers, and the sweep would pass vacuously.
    for r in rows:
        assert r["periods_with_position"] and r["periods_with_position"] > 0, (
            "strategy took no position in any period (vacuous panel run): "
            f"impact_coefficient={r['impact_coefficient']}"
        )

    finite = [r for r in rows if r["capacity"] is not None]
    assert len(finite) >= 2
    for r in finite:
        assert float(r["capacity"]) > 0
    for prev, curr in zip(finite, finite[1:]):
        assert curr["capacity"] < prev["capacity"], (
            "capacity does not fall as market impact rises: "
            f"impact {prev['impact_coefficient']} -> {prev['capacity']:,.0f}, "
            f"impact {curr['impact_coefficient']} -> {curr['capacity']:,.0f}"
        )

    out = buffer.getvalue()
    assert "CAPACITY SENSITIVITY SWEEP" in out
    assert "Capacity falls with market impact" in out
    flat_warnings = [str(w.message) for w in caught if "flat (zero) portfolio signal" in str(w.message)]
    assert flat_warnings == [], f"unexpected flat-signal warning: {flat_warnings}"


if __name__ == "__main__":
    test_ema_crossover_capacity_sensitivity_sweep_real_triple_panel()
    print("OK")
