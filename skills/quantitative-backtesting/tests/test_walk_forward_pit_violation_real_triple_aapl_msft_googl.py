#!/usr/bin/env python3
"""Point-in-time violation sensitivity on REAL committed data (AAPL/MSFT/GOOGL).

Mirrors test_pit_violation_sensitivity_synthetic.py but on the committed
real-market triple panel instead of a synthetic random walk. This validates
that the engine's strict point-in-time gate detects and aborts a deliberate
one-bar look-ahead on REAL data -- i.e. the look-ahead-bias control is
operative where it matters, not only on a synthetic fixture.

SINGLE-ASSET CONTROLLED PAIR (AAPL only; everything else identical):
    clean      signal[t] = sign(close[t]   - close[t-1])   -- current return
    look-ahead signal[t] = sign(close[t+1] - close[t])      -- next-period return

MULTI-ASSET PANEL CONTROLLED PAIR (AAPL/MSFT/GOOGL):
    clean      signal[t] = sign(close[t]   - close[t-1]) per asset
    look-ahead signal[t] = sign(close[t+1] - close[t]) per asset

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
from walk_forward import walk_forward_analysis, _dict_to_multiindex  # noqa: E402

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

SYMBOL = "AAPL"
SYMBOLS = ["AAPL", "MSFT", "GOOGL"]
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


def _load_panel():
    """Load dict panel from the three committed CSVs."""
    return {sym: _load_asset(sym) for sym in SYMBOLS}


def _clean_signal(close: pd.Series) -> pd.Series:
    """Close[t]-based momentum: long when current bar was up (no look-ahead)."""
    return (close.pct_change() > 0).astype(float).reindex(close.index).fillna(0.0)


def _lookahead_signal(close: pd.Series) -> pd.Series:
    """Close[t+1]-based momentum: long when NEXT bar is up (deliberate look-ahead)."""
    nxt = close.pct_change().shift(-1)
    return (nxt > 0).astype(float).reindex(close.index).fillna(0.0)


def _panel_positions(close_df: pd.DataFrame, signal_fn) -> pd.DataFrame:
    """Per-asset signals for a close DataFrame (columns are symbols)."""
    positions = pd.DataFrame(
        0.0, index=close_df.index, columns=close_df.columns, dtype=float
    )
    for symbol in close_df.columns:
        positions[symbol] = signal_fn(close_df[symbol])
    return positions


class _MomentumStrategy:
    """Momentum strategy that works for single-asset and panel data."""

    def __init__(self, config, signal_fn):
        self.config = config
        self.name = config.name
        self.parameters = config.parameters
        self._signal_fn = signal_fn

    def generate_signals(self, data):
        # Dict panel
        if isinstance(data, dict):
            if not data:
                return pd.Series(dtype=float)
            common_index = None
            for df in data.values():
                common_index = (
                    df.index if common_index is None else common_index.intersection(df.index)
                )
            if common_index is None or len(common_index) == 0:
                return pd.Series(dtype=float)
            common_index = common_index.sort_values()
            per_asset = pd.DataFrame(
                0.0, index=common_index, columns=list(data.keys()), dtype=float
            )
            for symbol, df in data.items():
                per_asset[symbol] = self._signal_fn(df.loc[common_index, "close"])
            return per_asset.mean(axis=1)

        # MultiIndex panel
        if isinstance(data.columns, pd.MultiIndex):
            if "close" not in data.columns.get_level_values(0):
                raise ValueError("MultiIndex data must have 'close' as first level column")
            close_df = data["close"]
            per_asset = _panel_positions(close_df, self._signal_fn)
            return per_asset.mean(axis=1)

        # Single-asset fallback (used by PIT validation per-asset)
        return self._signal_fn(data["close"])


def _clean_factory(params):
    return _MomentumStrategy(StrategyConfig(name="clean", parameters=params or {}), _clean_signal)


def _lookahead_factory(params):
    return _MomentumStrategy(StrategyConfig(name="lookahead", parameters=params or {}), _lookahead_signal)


def _pit_result_single(signals):
    df = _load_asset(SYMBOL).copy()
    df["_pit_signal"] = signals
    return validate_point_in_time(df, signal_column="_pit_signal", lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD)


def _pit_result_panel(signals_dict):
    """Run PIT validation on panel signals per asset."""
    panel = _dict_to_multiindex(_load_panel())
    all_violations = []
    all_warnings = []
    passed = True
    for sym in SYMBOLS:
        flat = panel.xs(sym, axis=1, level=1).copy()
        flat["_pit_signal"] = signals_dict[sym]
        sig = validate_point_in_time(flat, signal_column="_pit_signal", lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD)
        sig["warnings"] = [w for w in sig.get("warnings", []) if "identical values" not in w]
        if sig.get("violations"):
            all_violations.extend(sig["violations"])
        if sig.get("warnings"):
            all_warnings.extend(sig["warnings"])
        if not sig.get("passed", True):
            passed = False
    return {
        "passed": passed,
        "violations": list(set(all_violations)),
        "warnings": list(set(all_warnings)),
    }


def _run_wf_single(strategy_factory, pit_strict):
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


def _run_wf_panel(strategy_factory, pit_strict):
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = walk_forward_analysis(
            data=_load_panel(),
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


# ========================================================================
# Single-asset tests (AAPL only) -- preserved from original
# ========================================================================

def test_clean_signal_passes_pit_on_real_data():
    """Negative control: the close[t]-based signal is not a look-ahead."""
    df = _load_asset(SYMBOL)
    signals = _clean_signal(df["close"])
    pit = _pit_result_single(signals)
    assert pit["passed"] is True, f"clean real-data signal flagged: {pit}"
    assert pit["violations"] == []


def test_lookahead_signal_detected_as_pit_violation_on_real_data():
    """Positive control: the next-period signal is flagged on real data."""
    df = _load_asset(SYMBOL)
    signals = _lookahead_signal(df["close"])
    pit = _pit_result_single(signals)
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
    clean_res, _ = _run_wf_single(_clean_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"clean real run flagged under strict PIT: {clean_pit}"

    raised = False
    try:
        _run_wf_single(_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the real-data look-ahead signal"


# ========================================================================
# Multi-asset panel tests (AAPL/MSFT/GOOGL)
# ========================================================================

def test_panel_clean_signal_passes_pit_on_real_data():
    """Negative control: per-asset close[t]-based signals are not look-ahead."""
    panel_dict = _load_panel()
    panel = _dict_to_multiindex(panel_dict)
    strategy = _MomentumStrategy(StrategyConfig(name="panel_clean", parameters={}), _clean_signal)
    signals = strategy.generate_signals(panel)
    pit = _pit_result_panel(_panel_signals_from_strategy(strategy, panel))
    assert pit["passed"] is True, f"panel clean real-data signal flagged: {pit}"
    assert pit["violations"] == []


def test_panel_lookahead_signal_detected_as_pit_violation_on_real_data():
    """Positive control: per-asset next-period signals are flagged on real data."""
    panel_dict = _load_panel()
    panel = _dict_to_multiindex(panel_dict)
    strategy = _MomentumStrategy(StrategyConfig(name="panel_lookahead", parameters={}), _lookahead_signal)
    signals_dict = _panel_signals_from_strategy(strategy, panel)
    pit = _pit_result_panel(signals_dict)
    assert pit["passed"] is False, f"panel look-ahead real-data signal not detected: {pit}"
    # Check that violations mention look-ahead/correlation per asset
    combined = " ".join(pit.get("violations", [])).lower()
    assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
        f"violation did not indicate look-ahead/correlation: {pit.get('violations')}"
    )
    # Ensure violations are detected for all three assets (3 violations, one per asset)
    assert len(pit.get("violations", [])) == len(SYMBOLS), (
        f"expected {len(SYMBOLS)} violations (one per asset), got {len(pit.get('violations', []))}: {pit.get('violations')}"
    )


def test_strict_pit_aborts_on_panel_lookahead_but_not_clean():
    """Strict gate completes on panel clean real data and aborts (ValueError) on
    the panel look-ahead, so the inflated record cannot be published."""
    clean_res, _ = _run_wf_panel(_clean_factory, pit_strict=True)
    clean_pit = clean_res.get("point_in_time_validation") or {}
    assert clean_pit.get("passed") is True, f"panel clean real run flagged under strict PIT: {clean_pit}"

    # The PIT result includes per-asset validation (violations aggregated from each asset)
    # For clean signal, no violations should be present
    assert clean_pit.get("violations") == [], f"unexpected violations in clean panel: {clean_pit.get('violations')}"

    raised = False
    try:
        _run_wf_panel(_lookahead_factory, pit_strict=True)
    except ValueError as exc:
        raised = True
        assert "point-in-time" in str(exc).lower(), f"unexpected abort reason: {exc}"
    assert raised, "strict PIT did not abort on the panel look-ahead signal"


def test_validate_point_in_time_flags_panel_lookahead_per_asset():
    """Direct call to validate_point_in_time flags the look-ahead per asset.

    This mirrors the panel PIT validation logic in walk_forward_analysis (lines
    874-895): for each symbol in the panel, extract flat data, generate signals,
    and run validate_point_in_time with the signal column.
    """
    panel_dict = _load_panel()
    panel = _dict_to_multiindex(panel_dict)
    strategy = _MomentumStrategy(StrategyConfig(name="panel_lookahead", parameters={}), _lookahead_signal)
    signals_dict = _panel_signals_from_strategy(strategy, panel)

    # The panel validation in walk_forward_analysis does NOT flag the raw panel
    # data (no signal column) as a look-ahead violation. It only flags when
    # signals are provided. So we test the per-asset signal validation path.
    for sym in SYMBOLS:
        flat = panel.xs(sym, axis=1, level=1).copy()
        flat["_pit_signal"] = signals_dict[sym]
        sig = validate_point_in_time(flat, signal_column="_pit_signal", lookahead_warning_threshold=LOOKAHEAD_CORRELATION_THRESHOLD)
        assert sig["passed"] is False, f"per-asset PIT validation passed for {sym} (should fail): {sig}"
        combined = " ".join(sig.get("violations", [])).lower()
        assert "correlat" in combined or "look-ahead" in combined or "look ahead" in combined, (
            f"per-asset violation for {sym} did not indicate look-ahead/correlation: {sig.get('violations')}"
        )


def _panel_signals_from_strategy(strategy, panel):
    """Extract per-asset signals from a strategy for panel data."""
    if isinstance(panel.columns, pd.MultiIndex):
        close_df = panel["close"]
        signals = {}
        for sym in SYMBOLS:
            signals[sym] = strategy._signal_fn(close_df[sym])
        return signals
    return {}


if __name__ == "__main__":
    # Single-asset tests
    test_clean_signal_passes_pit_on_real_data()
    print("PASS  test_clean_signal_passes_pit_on_real_data")
    test_lookahead_signal_detected_as_pit_violation_on_real_data()
    print("PASS  test_lookahead_signal_detected_as_pit_violation_on_real_data")
    test_strict_pit_aborts_on_real_lookahead_but_not_clean()
    print("PASS  test_strict_pit_aborts_on_real_lookahead_but_not_clean")

    # Multi-asset panel tests
    test_panel_clean_signal_passes_pit_on_real_data()
    print("PASS  test_panel_clean_signal_passes_pit_on_real_data")
    test_panel_lookahead_signal_detected_as_pit_violation_on_real_data()
    print("PASS  test_panel_lookahead_signal_detected_as_pit_violation_on_real_data")
    test_strict_pit_aborts_on_panel_lookahead_but_not_clean()
    print("PASS  test_strict_pit_aborts_on_panel_lookahead_but_not_clean")
    test_validate_point_in_time_flags_panel_lookahead_per_asset()
    print("PASS  test_validate_point_in_time_flags_panel_lookahead_per_asset")
    print("OK")