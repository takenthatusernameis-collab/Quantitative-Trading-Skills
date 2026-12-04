#!/usr/bin/env python3
"""Point-in-time violation sensitivity on REAL committed data (AAPL/MSFT/GOOGL).

Mirrors test_pit_violation_sensitivity_synthetic.py but on the committed
real-market triple panel instead of a synthetic random walk. This validates
that the engine's strict point-in-time gate detects and aborts a deliberate
one-bar look-ahead on REAL data -- i.e. the look-ahead-bias control is
operative where it matters, not only on a synthetic fixture.

Controlled pair (single asset AAPL; everything else identical):
    clean      signal[t] = sign(close[t]   - close[t-1])   -- current return
    look-ahead signal[t] = sign(close[t+1] - close[t])      -- next-period return

The look-ahead signal acts on tomorrow's return today (perfect foresight).
validate_point_in_time flags signal changes that correlate with next-period
returns; with pit_strict=True walk_forward_analysis must abort before the
inflated record can be reported.

NOT evidence about AAPL/MSFT/GOOGL profitability: the look-ahead signal is a
deliberate methodological control, not a trading signal. OFFLINE, committed
fixtures only; no live network.
"""
import contextlib
import io
import sys
from pathlib import Path

import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
if str(SKILLS_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import validate_point_in_time  # noqa: E402
from strategy_builder import StrategyConfig  # noqa: E402
from walk_forward import walk_forward_analysis  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOL = "AAPL"
COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"fast_period": [20], "slow_period": [50]}

LOOKAHEAD_CORRELATION_THRESHOLD = 0.3


def _load_asset(symbol):
    df = pd.read_csv(SRC / f"{symbol}.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df.set_index("date").sort_index()


class _CleanSignalStrategy:
    """Long when the current bar was up (close[t]-based, no look-ahead)."""

    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        close = data["close"]
        return (close.pct_change() > 0).astype(float).reindex(data.index).fillna(0.0)


class _LookaheadSignalStrategy:
    """Long when the NEXT bar is up (close[t+1]-based, deliberate look-ahead)."""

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


def _pit_result(signals):
    df = _load_asset(SYMBOL).copy()
    df["_pit_signal"] = signals
    return validate_point_in_time(df, signal_column="_pit_signal", lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD)


def _run_wf(strategy_factory, pit_strict):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=_load_asset(SYMBOL),
            strategy_factory=strategy_factory,
            param_grid=PARAM_GRID,
            train_months=TRAIN_MONTHS,
            test_months=TEST_MONTHS,
            step_months=STEP_MONTHS,
            commission=COMMISSION,
            slippage=SLIPPAGE,
            validate_pit=True,
            pit_strict=pit_strict,
        )
    return result, buffer.getvalue()


def test_clean_signal_passes_pit_on_real_data():
    """Negative control: the close[t]-based signal is not a look-ahead."""
    df = _load_asset(SYMBOL)
    signals = _CleanSignalStrategy(StrategyConfig(name="clean", parameters={})).generate_signals(df)
    pit = _pit_result(signals)
    assert pit["passed"] is True, f"clean real-data signal flagged: {pit}"
    assert pit["violations"] == []


def test_lookahead_signal_detected_as_pit_violation_on_real_data():
    """Positive control: the next-period signal is flagged on real data."""
    df = _load_asset(SYMBOL)
    signals = _LookaheadSignalStrategy(StrategyConfig(name="look", parameters={})).generate_signals(df)
    pit = _pit_result(signals)
    assert pit["passed"] is False, f"look-ahead real-data signal not detected: {pit}"
    combined = " ".join(pit.get("violations", [])).lower()
    assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
        f"violation did not indicate look-ahead/correlation: {pit.get('violations')}"
    )
    assert f"threshold={LOOKAHEAD_CORRELATION_THRESHOLD:.3f}" in combined, (
        f"threshold not reflected in violation: {combined}"
    )


def test_strict_pit_aborts_on_real_lookahead_but_not_clean():
    """Strict gate completes on clean real data and aborts (ValueError) on the
    real-data look-ahead, so the inflated record cannot be published."""
    clean_res, _ = _run_wf(_clean_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"clean real run flagged under strict PIT: {clean_pit}"

    raised = False
    try:
        _run_wf(_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the real-data look-ahead signal"


if __name__ == "__main__":
    test_clean_signal_passes_pit_on_real_data()
    print("PASS  test_clean_signal_passes_pit_on_real_data")
    test_lookahead_signal_detected_as_pit_violation_on_real_data()
    print("PASS  test_lookahead_signal_detected_as_pit_violation_on_real_data")
    test_strict_pit_aborts_on_real_lookahead_but_not_clean()
    print("PASS  test_strict_pit_aborts_on_real_lookahead_but_not_clean")
    print("OK")
