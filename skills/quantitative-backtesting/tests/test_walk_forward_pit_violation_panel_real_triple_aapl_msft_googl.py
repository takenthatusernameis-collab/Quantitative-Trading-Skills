#!/usr/bin/env python3
"""Point-in-time violation sensitivity on the REAL committed AAPL/MSFT/GOOGL panel.

Panel-level counterpart of test_walk_forward_pit_violation_real_triple_aapl_msft_googl.py:
confirms the strict point-in-time gate detects a deliberate one-bar look-ahead
on the multi-asset panel book path (panel_pricing="book"), not just the
single-asset path.

Controlled pair (per-asset close-based signal; everything else identical):
    clean      signal[t] = sign(close[t]   - close[t-1])
    look-ahead signal[t] = sign(close[t+1] - close[t])

OFFLINE, committed fixtures only; no live network.
"""
import contextlib
import io
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
if str(SKILLS_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from strategy_builder import StrategyConfig  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"fast_period": [20], "slow_period": [50]}


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


class _CleanSignalStrategy:
    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        close = data["close"]
        return (close.pct_change() > 0).astype(float).reindex(data.index).fillna(0.0)


class _LookaheadSignalStrategy:
    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        close = data["close"]
        nxt = close.pct_change().shift(-1)
        return (nxt > 0).astype(float).reindex(data.index).fillna(0.0)


def _clean_factory(params):
    return _CleanSignalStrategy(StrategyConfig(name="clean", parameters=params or {}))


def _lookahead_factory(params):
    return _LookaheadSignalStrategy(StrategyConfig(name="lookahead", parameters=params or {}))


def _run_wf(strategy_factory, pit_strict):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=_build_panel(),
            strategy_factory=strategy_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            panel_pricing="book",
            validate_pit=True,
            pit_strict=pit_strict,
        )
    return result, buffer.getvalue()


def test_strict_pit_aborts_on_panel_lookahead_but_not_clean():
    clean_res, _ = _run_wf(_clean_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"clean panel run flagged under strict PIT: {clean_pit}"

    raised = False
    try:
        _run_wf(_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the panel look-ahead signal"


if __name__ == "__main__":
    test_strict_pit_aborts_on_panel_lookahead_but_not_clean()
    print("PASS  test_strict_pit_aborts_on_panel_lookahead_but_not_clean")
    print("OK")
