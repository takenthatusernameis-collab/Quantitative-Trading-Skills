#!/usr/bin/env python3
"""Point-in-time violation sensitivity on REAL committed PANEL data (AAPL/MSFT/GOOGL).

Mirrors test_walk_forward_pit_violation_real_triple_aapl_msft_googl.py but
extends it to the MULTI-ASSET PANEL case, validating that the engine's strict
point-in-time gate detects and aborts a deliberate one-bar look-ahead when the
data is a panel priced through walk_forward_analysis(panel_pricing="book", ...).

Controlled pair (panel; everything else identical):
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

COMMISSION = 0.0002
SLIPPAGE = 0.0001
TRAIN_MONTHS = 24
TEST_MONTHS = 12
STEP_MONTHS = 12
PARAM_GRID = {"fast_period": [20], "slow_period": [50]}

LOOKAHEAD_CORRELATION_THRESHOLD = 0.3


def _build_panel():
    """Load the committed triple panel as a dict of symbol -> OHLCV DataFrame."""
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


class _CleanSignalStrategy:
    """Long when the current bar was up (close[t]-based, no look-ahead)."""

    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        # For panel data, data is a MultiIndex DataFrame with (symbol, field) columns
        # Generate a scalar signal per timestamp (shared across assets) based on
        # the panel's aggregate return, or per-asset signals.
        # Here we use the mean close return across assets as the signal driver.
        if isinstance(data.columns, pd.MultiIndex):
            close = data.xs("close", axis=1, level=1)
            ret = close.pct_change().mean(axis=1)
        else:
            close = data["close"]
            ret = close.pct_change()
        return (ret > 0).astype(float).reindex(data.index).fillna(0.0)


class _LookaheadSignalStrategy:
    """Long when the NEXT bar is up (close[t+1]-based, deliberate look-ahead)."""

    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        if isinstance(data.columns, pd.MultiIndex):
            close = data.xs("close", axis=1, level=1)
            ret = close.pct_change().mean(axis=1)
        else:
            close = data["close"]
            ret = close.pct_change()
        # Look-ahead: use next-period return
        nxt = ret.shift(-1)
        return (nxt > 0).astype(float).reindex(data.index).fillna(0.0)


def _clean_factory(params):
    return _CleanSignalStrategy(StrategyConfig(name="clean", parameters=params or {}))


def _lookahead_factory(params):
    return _LookaheadSignalStrategy(StrategyConfig(name="lookahead", parameters=params or {}))


def _panel_close(data):
    """Per-asset close DataFrame (columns = symbols) from dict / MultiIndex / single."""
    if isinstance(data, dict):
        idx = None
        for df in data.values():
            idx = df.index if idx is None else idx.intersection(df.index)
        if idx is None or len(idx) == 0:
            return pd.DataFrame()
        idx = idx.sort_values()
        return pd.DataFrame({s: df.loc[idx, "close"] for s, df in data.items()}, index=idx)
    if isinstance(data.columns, pd.MultiIndex):
        return data["close"]
    return pd.DataFrame({"close": data["close"]})


class _CleanBookStrategy:
    """Clean per-asset target book: weights are close[t]-based (no look-ahead).

    ``generate_signals`` is a clean scalar net exposure; ``generate_target_weights``
    is the per-asset book that actually drives the book-mode return.
    """

    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        close = _panel_close(data)
        ret = close.pct_change().mean(axis=1)
        return (ret > 0).astype(float).reindex(close.index).fillna(0.0)

    def generate_target_weights(self, data):
        close = _panel_close(data)
        if close.empty:
            return None
        w = (close.pct_change() > 0).astype(float)
        return w.reindex(close.index).fillna(0.0)


class _BookLookaheadStrategy:
    """Scalar signal is CLEAN but the per-asset book is LOOK-AHEAD.

    ``generate_signals`` uses close[t] (passes the scalar PIT screen), while
    ``generate_target_weights`` uses close[t+1] (next-period return). In book
    mode the book is the single source of truth for the return, so a look-ahead
    confined to the book must still abort the strict PIT gate.
    """

    def __init__(self, config):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters

    def generate_signals(self, data):
        close = _panel_close(data)
        ret = close.pct_change().mean(axis=1)
        return (ret > 0).astype(float).reindex(close.index).fillna(0.0)

    def generate_target_weights(self, data):
        close = _panel_close(data)
        if close.empty:
            return None
        nxt = close.pct_change().shift(-1)  # look-ahead: next-period return
        w = (nxt > 0).astype(float)
        return w.reindex(close.index).fillna(0.0)


def _clean_book_factory(params):
    return _CleanBookStrategy(StrategyConfig(name="cleanbook", parameters=params or {}))


def _book_lookahead_factory(params):
    return _BookLookaheadStrategy(StrategyConfig(name="booklook", parameters=params or {}))


def _pit_result(signals):
    """Run PIT validation on panel with a scalar signal column."""
    df = _build_panel()
    # For PIT validation on panel, we need a flat frame. The validate_point_in_time
    # works on single-asset frames, so we test per-symbol or on an aggregated frame.
    # Here we create an aggregated frame with the signal for validation.
    agg = pd.DataFrame(index=df["AAPL"].index)
    agg["close"] = df["AAPL"]["close"]  # use AAPL as reference for validation
    agg["_pit_signal"] = signals
    return validate_point_in_time(
        agg, signal_column="_pit_signal", lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD
    )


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
            validate_pit=True,
            pit_strict=pit_strict,
            panel_pricing="book",
        )
    return result, buffer.getvalue()


def test_clean_signal_passes_pit_on_real_panel():
    """Negative control: the close[t]-based signal is not a look-ahead on panel data."""
    panel = _build_panel()
    # Validate each symbol's data individually
    for sym, df in panel.items():
        signals = _CleanSignalStrategy(StrategyConfig(name="clean", parameters={})).generate_signals(df)
        pit = validate_point_in_time(df.assign(_pit_signal=signals), signal_column="_pit_signal")
        assert pit["passed"] is True, f"clean real-data signal flagged for {sym}: {pit}"
        assert pit["violations"] == []

    # Also validate on the panel level (aggregated signal)
    panel_concat = pd.concat(panel, axis=1)
    signals_panel = _CleanSignalStrategy(StrategyConfig(name="clean", parameters={})).generate_signals(
        panel_concat
    )
    pit = _pit_result(signals_panel)
    assert pit["passed"] is True, f"clean panel signal flagged: {pit}"
    assert pit["violations"] == []


def test_lookahead_signal_detected_as_pit_violation_on_real_panel():
    """Positive control: the next-period signal is flagged on real panel data."""
    panel = _build_panel()
    # Validate each symbol's data individually
    for sym, df in panel.items():
        signals = _LookaheadSignalStrategy(StrategyConfig(name="look", parameters={})).generate_signals(df)
        pit = validate_point_in_time(df.assign(_pit_signal=signals), signal_column="_pit_signal")
        assert pit["passed"] is False, f"look-ahead real-data signal not detected for {sym}: {pit}"
        combined = " ".join(pit.get("violations", [])).lower()
        assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
            f"violation did not indicate look-ahead/correlation: {pit.get('violations')}"
        )
        assert f"threshold={LOOKAHEAD_CORRELATION_THRESHOLD:.3f}" in combined, (
            f"threshold not reflected in violation: {combined}"
        )

    # Also validate on the panel level (aggregated signal)
    panel_concat = pd.concat(panel, axis=1)
    signals_panel = _LookaheadSignalStrategy(StrategyConfig(name="look", parameters={})).generate_signals(
        panel_concat
    )
    pit = _pit_result(signals_panel)
    assert pit["passed"] is False, f"look-ahead panel signal not detected: {pit}"
    combined = " ".join(pit.get("violations", [])).lower()
    assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
        f"violation did not indicate look-ahead/correlation: {pit.get('violations')}"
    )
    assert f"threshold={LOOKAHEAD_CORRELATION_THRESHOLD:.3f}" in combined, (
        f"threshold not reflected in violation: {combined}"
    )


def test_strict_pit_aborts_on_real_lookahead_but_not_clean_panel():
    """Strict gate completes on clean real panel data and aborts (ValueError) on the
    real-data look-ahead, so the inflated record cannot be published."""
    clean_res, _ = _run_wf(_clean_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"clean real panel run flagged under strict PIT: {clean_pit}"

    raised = False
    try:
        _run_wf(_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the real-data look-ahead signal (panel)"


def test_clean_book_weights_pass_pit_on_real_panel():
    """Negative control: a close[t]-based per-asset book is not a look-ahead."""
    panel = _build_panel()
    book = _CleanBookStrategy(StrategyConfig(name="cleanbook", parameters={})).generate_target_weights(panel)
    for sym, df in panel.items():
        close = df["close"]
        w = book[sym].reindex(close.index).fillna(0.0)
        pit = validate_point_in_time(
            pd.DataFrame({"close": close, "_pit_signal": w}),
            signal_column="_pit_signal",
            lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD,
        )
        assert pit["passed"] is True, f"clean book flagged for {sym}: {pit}"
        assert pit["violations"] == []


def test_lookahead_book_weights_detected_as_pit_violation_on_real_panel():
    """Positive control: a close[t+1]-based per-asset book is flagged per asset."""
    panel = _build_panel()
    book = _BookLookaheadStrategy(StrategyConfig(name="booklook", parameters={})).generate_target_weights(panel)
    for sym, df in panel.items():
        close = df["close"]
        w = book[sym].reindex(close.index).fillna(0.0)
        pit = validate_point_in_time(
            pd.DataFrame({"close": close, "_pit_signal": w}),
            signal_column="_pit_signal",
            lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD,
        )
        assert pit["passed"] is False, f"look-ahead book not detected for {sym}: {pit}"
        combined = " ".join(pit.get("violations", [])).lower()
        assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
            f"violation did not indicate look-ahead/correlation: {pit.get('violations')}"
        )
        assert f"threshold={LOOKAHEAD_CORRELATION_THRESHOLD:.3f}" in combined, (
            f"threshold not reflected in violation: {combined}"
        )


def test_strict_pit_aborts_on_real_book_lookahead_but_not_clean_book():
    """Regression guard for the book-mode PIT blind spot.

    A look-ahead confined to ``generate_target_weights`` (the book that drives
    the book-mode return) must abort under ``pit_strict=True`` even though the
    scalar ``generate_signals`` is clean. The clean book must still complete.
    """
    clean_res, _ = _run_wf(_clean_book_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"clean book flagged under strict PIT: {clean_pit}"

    raised = False
    try:
        _run_wf(_book_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the real-data look-ahead book (panel book mode)"


if __name__ == "__main__":
    test_clean_signal_passes_pit_on_real_panel()
    print("PASS  test_clean_signal_passes_pit_on_real_panel")
    test_lookahead_signal_detected_as_pit_violation_on_real_panel()
    print("PASS  test_lookahead_signal_detected_as_pit_violation_on_real_panel")
    test_strict_pit_aborts_on_real_lookahead_but_not_clean_panel()
    print("PASS  test_strict_pit_aborts_on_real_lookahead_but_not_clean_panel")
    test_clean_book_weights_pass_pit_on_real_panel()
    print("PASS  test_clean_book_weights_pass_pit_on_real_panel")
    test_lookahead_book_weights_detected_as_pit_violation_on_real_panel()
    print("PASS  test_lookahead_book_weights_detected_as_pit_violation_on_real_panel")
    test_strict_pit_aborts_on_real_book_lookahead_but_not_clean_book()
    print("PASS  test_strict_pit_aborts_on_real_book_lookahead_but_not_clean_book")
    print("OK")