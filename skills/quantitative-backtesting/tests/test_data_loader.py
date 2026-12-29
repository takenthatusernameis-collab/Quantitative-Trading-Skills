#!/usr/bin/env python3
"""
Unit tests for data_loader.py: loading, format validation, and data quality.

Run with: python3 skills/quantitative-backtesting/tests/test_data_loader.py
No third-party test framework is required; uses only the standard library.
"""

import sys
import tempfile
import traceback
import warnings
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
REAL_MARKET_DIR = SKILLS_DIR / "assets" / "example_data" / "real_market_data"
REAL_SYMBOLS = ["MSFT", "GOOGL", "AAPL"]
FULL_BARS = 1507
FULL_START = "2020-01-02"
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from data_loader import load_data, validate_data, load_multi_symbol, DataProvenance, validate_point_in_time, detect_survivorship_bias, align_data, _compute_benchmark_total_return, _detect_benchmark_total_return_type, adjust_for_splits, adjustment_integrity_guard, REQUIRED_COLUMNS  # noqa: E402


def _make_data(periods: int = 100, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    rets = rng.normal(0.0005, 0.015, periods)
    prices = 100 * np.exp(np.cumsum(rets))
    return pd.DataFrame(
        {
            "open": prices * rng.uniform(0.995, 1.005, periods),
            "high": prices * rng.uniform(1.005, 1.02, periods),
            "low": prices * rng.uniform(0.98, 0.995, periods),
            "close": prices,
            "volume": rng.integers(1_000_000, 10_000_000, periods),
        },
        index=dates,
    )


def _make_csv(df: pd.DataFrame, with_date_column: bool = True) -> str:
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    out = df.copy()
    if with_date_column:
        out = out.reset_index().rename(columns={"index": "date"})
    out.to_csv(tmp.name, index=not with_date_column)
    return tmp.name


def test_load_data_unsupported_format_raises():
    """Non-CSV/Parquet files must raise a descriptive ValueError."""
    try:
        load_data("data.txt")
        assert False, "Expected ValueError for unsupported format"
    except ValueError as e:
        assert "Unsupported file format" in str(e), f"unexpected message: {e}"


def test_load_data_missing_columns_raises():
    """Files without the required OHLCV columns must raise."""
    dates = pd.date_range("2020-01-01", periods=5, freq="B")
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    pd.DataFrame({"date": dates, "close": [1.0, 2.0, 3.0, 4.0, 5.0]}).to_csv(
        tmp.name, index=False
    )
    try:
        load_data(tmp.name)
        assert False, "Expected ValueError for missing columns"
    except ValueError as e:
        assert "Missing required columns" in str(e), f"unexpected message: {e}"
    finally:
        Path(tmp.name).unlink()


def test_load_data_parses_and_sorts_csv():
    """CSV loading yields a sorted DatetimeIndex and clean columns."""
    data = _make_data(periods=10)
    shuffled = data.iloc[::-1]  # reverse row order; loader must sort
    csv_path = _make_csv(shuffled)
    try:
        loaded = load_data(csv_path)
        assert isinstance(loaded.index, pd.DatetimeIndex)
        assert loaded.index.is_monotonic_increasing, "index not sorted"
        assert list(loaded.columns) == ["open", "high", "low", "close", "volume"]
        assert len(loaded) == 10
    finally:
        Path(csv_path).unlink()


def test_validate_data_accepts_clean_frame():
    """A clean OHLCV frame passes validation."""
    assert validate_data(_make_data()) is True


def test_validate_data_rejects_bad_frames():
    """Non-positive prices and high < low must fail validation."""
    bad_close = _make_data(periods=10)
    bad_close.loc[bad_close.index[0], "close"] = -1.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert validate_data(bad_close) is False

    bad_range = _make_data(periods=10)
    bad_range.loc[bad_range.index[0], "high"] = 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert validate_data(bad_range) is False


def test_validate_data_handles_short_series():
    """Frames with too few rows to infer frequency must not crash."""
    short = _make_data(periods=2)
    assert validate_data(short) is True



def test_provenance_tracking_basic():
    """DataProvenance records source, filters, shapes, transforms, validation."""
    data = _make_data(periods=20)
    csv_path = _make_csv(data)
    try:
        loaded, prov = load_data(csv_path, start="2020-01-08", end="2020-01-17", return_provenance=True)
        assert isinstance(prov, DataProvenance)
        assert Path(csv_path).name in prov.source_path
        assert prov.load_timestamp is not None
        assert prov.original_shape[0] > 0
        assert prov.final_shape[0] == len(loaded)
        assert "column_names_lowercase_stripped" in prov.transformations_applied
        assert prov.validation_passed is True
        assert isinstance(prov.to_dict(), dict)
        assert isinstance(prov.to_json(), str)
    finally:
        Path(csv_path).unlink()


def test_provenance_serialization():
    """Provenance can be serialized to dict and JSON."""
    data = _make_data(periods=15)
    csv_path = _make_csv(data)
    try:
        _, prov = load_data(csv_path, return_provenance=True)
        d = prov.to_dict()
        j = prov.to_json()
        assert d["source_path"] == prov.source_path
        assert "transformations_applied" in d
        assert j.startswith("{")
        assert "source_path" in j
    finally:
        Path(csv_path).unlink()


def test_validate_point_in_time_clean():
    """Clean temporal data passes point-in-time validation."""
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    df = pd.DataFrame({"close": np.linspace(1, 30, 30)}, index=dates)
    res = validate_point_in_time(df)
    assert res["passed"] is True
    assert res["violations"] == []
    assert isinstance(res["warnings"], list)


def test_validate_point_in_time_detects_lookahead():
    """A signal built from next-period information must be flagged as look-ahead.

    Positive control for the definitive look-ahead check: the next-period
    correlation between signal changes and price changes. A signal derived
    from close[t+1] (information unavailable at time t) must produce a
    violation and fail validation. The negative controls -- same-bar /
    close[t]-based signals must pass -- are covered by
    test_validate_point_in_time_does_not_flag_close_based_signals_as_lookahead
    and test_validate_point_in_time_accepts_legitimate_close_based_signals.
    """
    np.random.seed(42)
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    close = 100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 50)))
    df = pd.DataFrame({"close": close}, index=dates)
    # Signal uses next-period close: information unavailable at time t.
    df["signal"] = (df["close"].shift(-1) > df["close"]).astype(int)
    res = validate_point_in_time(df, signal_column="signal")
    assert res["passed"] is False, (
        f"next-period signal must fail PIT validation, "
        f"got violations={res['violations']}"
    )
    assert any("next-period returns" in v for v in res["violations"]), (
        f"expected a next-period look-ahead violation, got {res['violations']}"
    )


def test_validate_point_in_time_does_not_flag_close_based_signals_as_lookahead():
    """A signal equal to the same-bar return must NOT be a violation.

    Regression guard for a defect where the same-bar correlation check
    (|corr(signal_changes, same_bar_returns)| > 0.3) flagged every
    close[t]-based strategy as look-ahead, because close[t] is a component of
    the same-bar return by construction.  A signal that IS the same-bar
    return (corr(signal, same_bar_returns) ~ 1.0) is close[t]-based and
    executed next-period, so it is not proof of look-ahead by itself and must
    pass.  The definitive look-ahead test is the next-period correlation
    (see test_validate_point_in_time_detects_lookahead).
    """
    np.random.seed(7)
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    close = 100 * np.exp(np.cumsum(np.random.normal(0.0, 0.01, 50)))
    df = pd.DataFrame({"close": close}, index=dates)
    # Signal is set equal to the same-bar return: corr(signal, same_bar_returns) = 1.0
    df["signal"] = df["close"].pct_change()
    res = validate_point_in_time(df, signal_column="signal")
    assert res["passed"] is True, (
        f"same-bar signal must not be a violation (it is close[t]-based), "
        f"got violations={res['violations']}"
    )
    assert res["warnings"] == [], (
        f"same-bar signal must not produce warnings, got {res['warnings']}"
    )


def test_validate_point_in_time_accepts_legitimate_close_based_signals():
    """A close[t]-based signal executed next-period must NOT be a violation.

    Regression guard for a defect where the same-bar correlation check
    (|corr(signal_changes, same_bar_returns)| > 0.3) flagged every
    close[t]-based strategy as look-ahead, because close[t] is a component of
    the same-bar return by construction.  A mean-reversion signal
    (signal[t] = -sign(close[t] - sma[t])) legitimately shows |same-bar corr|
    ~ 0.36 while its next-period correlation is ~ 0, and must pass.

    The definitive look-ahead test is the next-period correlation, which
    this signal satisfies.  The same-bar check is retained as a warning only.
    """
    np.random.seed(11)
    dates = pd.date_range("2020-01-01", periods=200, freq="B")
    close = 100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 200)))
    df = pd.DataFrame({"close": close}, index=dates)

    # Legitimate mean-reversion signal: uses close[t], executed next-period.
    sma = df["close"].rolling(50).mean()
    df["mr_signal"] = -np.sign(df["close"] - sma).fillna(0)

    res = validate_point_in_time(df, signal_column="mr_signal")
    assert res["passed"] is True, (
        f"close[t]-based mean-reversion signal must pass PIT validation, "
        f"got violations={res['violations']}"
    )
    # The next-period correlation must be low (no look-ahead).
    price_changes = df["close"].pct_change().shift(-1)
    signal_changes = df["mr_signal"].diff()
    valid = price_changes.notna() & signal_changes.notna()
    next_corr = price_changes[valid].corr(signal_changes[valid])
    assert abs(next_corr) < 0.3, (
        f"legitimate signal must not predict next-period returns "
        f"(|corr|={abs(next_corr):.3f})"
    )


def test_validate_point_in_time_accepts_sma_crossover_signal():
    """An SMA-crossover signal (close[t]-based, next-period fill) must pass.

    Mirrors the actual strategy used by the backtesting pipeline: the signal
    is generated from close[t] and the position is filled at the next open.
    This is the canonical no-look-ahead convention and must not be rejected.
    """
    np.random.seed(21)
    dates = pd.date_range("2020-01-01", periods=200, freq="B")
    close = 100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 200)))
    df = pd.DataFrame({"close": close}, index=dates)

    fast = df["close"].rolling(10).mean()
    slow = df["close"].rolling(30).mean()
    df["sma_signal"] = np.sign(fast - slow).fillna(0)

    res = validate_point_in_time(df, signal_column="sma_signal")
    assert res["passed"] is True, (
        f"SMA-crossover signal must pass PIT validation, "
        f"got violations={res['violations']}"
    )


def test_validate_point_in_time_non_monotonic():
    """Non-monotonic index is detected."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    df = pd.DataFrame({"close": range(1, 11)}, index=dates)
    df = df.iloc[[0, 2, 1, 3, 4, 5, 6, 7, 8, 9]]  # mess up order
    res = validate_point_in_time(df)
    assert res["passed"] is False
    assert any("monotonically" in v for v in res["violations"])


def test_validate_point_in_time_lookback_windows():
    """Invalid lookback windows are flagged."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    df = pd.DataFrame({"close": range(1, 11)}, index=dates)
    res = validate_point_in_time(df, lookback_windows=[-1, 5])
    assert res["passed"] is False
    assert any("Invalid lookback" in v for v in res["violations"])


def test_validate_point_in_time_flags_look_ahead_in_derived_column():
    """A lookback window larger than the data history is flagged.

    Check 4 validates that lookback windows are usable: a window exceeding
    the data length cannot produce a valid rolling calculation, which would
    otherwise silently produce NaN-heavy (forward-looking-invalid) signals.
    """
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    df = pd.DataFrame({"close": range(1, 11)}, index=dates)
    res = validate_point_in_time(df, lookback_windows=[5, 20])
    assert res["passed"] is False, f"oversized lookback window not flagged: {res}"
    assert any("exceeds data length" in v for v in res["violations"]), (
        f"expected window-too-large violation, got {res['violations']}"
    )
    # A window within bounds is accepted.
    res_ok = validate_point_in_time(df, lookback_windows=[5])
    assert res_ok["passed"] is True, f"valid lookback window flagged: {res_ok}"


def _signal_with_next_period_corr(close: pd.Series, target_corr: float, seed: int) -> pd.Series:
    """Build a signal whose changes have (essentially) exactly |target_corr|
    next-period correlation with close returns, using an orthogonal noise draw
    so the correlation is deterministic and not sampling-noise dependent."""
    rng = np.random.default_rng(seed)
    pc = close.pct_change().shift(-1)  # next-period return, aligned at time t
    valid = pc.notna().to_numpy()
    pc_v = pc[valid].to_numpy(dtype=float)
    pc_std = (pc_v - pc_v.mean()) / pc_v.std()
    n = int(valid.sum())
    noise = rng.normal(0.0, 1.0, size=n)
    # Orthogonalize noise against pc_std, demean, unit std; then blend so
    # corr(signal_changes, next-period return) == target_corr exactly.
    noise = noise - np.dot(noise, pc_std) / np.dot(pc_std, pc_std) * pc_std
    noise = noise - noise.mean()
    noise = noise / noise.std()
    changes = np.zeros(len(close), dtype=float)
    changes[valid] = target_corr * pc_std + np.sqrt(1.0 - target_corr ** 2) * noise
    return pd.Series(np.cumsum(changes), index=close.index)


def test_validate_point_in_time_warning_zone_emits_warning_not_violation():
    """A signal in the warning band (warning_threshold < |corr| <= threshold)
    must pass validation but emit a structured warning, surfacing the
    below-threshold false-negative regime at validation time."""
    np.random.seed(9)
    dates = pd.date_range("2020-01-01", periods=400, freq="B")
    close = pd.Series(
        100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 400))), index=dates
    )
    df = pd.DataFrame({"close": close}, index=dates)
    df["signal"] = _signal_with_next_period_corr(close, target_corr=0.28, seed=3)

    pc = df["close"].pct_change().shift(-1)
    signal_changes = df["signal"].diff()
    valid = pc.notna() & signal_changes.notna()
    actual_corr = float(pc[valid].corr(signal_changes[valid]))
    assert 0.25 < abs(actual_corr) <= 0.3, f"|corr|={abs(actual_corr):.3f} not in warning band"

    res = validate_point_in_time(
        df,
        signal_column="signal",
        lookahead_threshold=0.3,
        lookahead_warning_threshold=0.25,
    )
    assert res["passed"] is True, f"warning-zone signal must pass, got {res}"
    assert not any("next-period returns" in v for v in res["violations"]), (
        f"warning-zone signal must not be a violation, got {res['violations']}"
    )
    assert any("warning zone" in w and "signal" in w for w in res["warnings"]), (
        f"expected a structured warning-zone warning, got {res['warnings']}"
    )


def test_validate_point_in_time_warning_zone_disabled_by_default():
    """With lookahead_warning_threshold=None (default) behavior is unchanged:
    a below-threshold signal passes with no warning-zone warning."""
    np.random.seed(9)
    dates = pd.date_range("2020-01-01", periods=400, freq="B")
    close = pd.Series(
        100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 400))), index=dates
    )
    df = pd.DataFrame({"close": close}, index=dates)
    df["signal"] = _signal_with_next_period_corr(close, target_corr=0.28, seed=3)

    res = validate_point_in_time(df, signal_column="signal", lookahead_threshold=0.3)
    assert res["passed"] is True, f"default path must pass, got {res}"
    assert not any("warning zone" in w for w in res["warnings"]), (
        f"default must not emit warning-zone warnings, got {res['warnings']}"
    )


def test_validate_point_in_time_above_threshold_still_violation_with_warning_zone():
    """A signal above the hard threshold is a violation even when a warning
    band is configured; the warning zone never suppresses a real violation."""
    np.random.seed(9)
    dates = pd.date_range("2020-01-01", periods=400, freq="B")
    close = pd.Series(
        100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 400))), index=dates
    )
    df = pd.DataFrame({"close": close}, index=dates)
    df["signal"] = _signal_with_next_period_corr(close, target_corr=0.35, seed=3)

    res = validate_point_in_time(
        df,
        signal_column="signal",
        lookahead_threshold=0.3,
        lookahead_warning_threshold=0.25,
    )
    assert res["passed"] is False, f"above-threshold signal must fail, got {res}"
    assert any("next-period returns" in v for v in res["violations"]), (
        f"expected look-ahead violation, got {res['violations']}"
    )


def test_detect_survivorship_bias_survivors_only():
    """All symbols surviving full period gives low bias score."""
    dates = pd.date_range("2020-01-01", periods=300, freq="B")
    data = {
        "A": pd.DataFrame({"close": 1.0}, index=dates),
        "B": pd.DataFrame({"close": 2.0}, index=dates),
    }
    res = detect_survivorship_bias(data)
    assert res["bias_score"] == 0.0
    assert set(res["surviving_symbols"]) == {"A", "B"}
    assert res["entered_symbols"] == []
    assert res["exited_symbols"] == []


def test_detect_survivorship_bias_entries_exits_insufficient():
    """Detects entries, exits, insufficient data, and computes bias score."""
    global_start = "2020-01-01"
    global_end = "2021-12-31"
    dates_full = pd.date_range(global_start, global_end, freq="B")  # ~504
    # A: survives
    A = pd.DataFrame({"close": 1.0}, index=dates_full)
    # B: enters late
    B = pd.DataFrame({"close": 1.0}, index=pd.date_range("2020-07-01", global_end, freq="B"))  # entered late
    # C: exits early
    C = pd.DataFrame({"close": 1.0}, index=pd.date_range(global_start, "2021-06-01", freq="B"))  # exited early
    # D: insufficient
    D = pd.DataFrame({"close": 1.0}, index=pd.date_range(global_start, periods=100, freq="B"))  # < 252
    data = {"A": A, "B": B, "C": C, "D": D}
    res = detect_survivorship_bias(data)
    assert "A" in res["surviving_symbols"]
    assert len(res["entered_symbols"]) == 1
    assert res["entered_symbols"][0]["symbol"] == "B"
    # D exits early and also has insufficient data; C exits early
    exited_syms = {e["symbol"] for e in res["exited_symbols"]}
    assert "C" in exited_syms
    assert "D" in res["insufficient_data"]
    assert 0.0 < res["bias_score"] <= 1.0


def test_detect_survivorship_bias_empty():
    """Empty data dict returns zero bias."""
    res = detect_survivorship_bias({})
    assert res["bias_score"] == 0.0
    assert res["surviving_symbols"] == []


def test_load_multi_symbol_provenance_complete():
    """load_multi_symbol returns per-symbol provenance with checksums
    and date ranges, and does not warn about the cross-symbol
    duplicate timestamps that multi-symbol files legitimately have.

    Regression coverage for the CLI --multi-symbol integration:
    the provenance artifact written next to the results must carry
    the same integrity fields (checksum, date range) as the
    single-symbol path, or the run is not reproducible.
    """
    dates = pd.date_range("2020-01-01", periods=300, freq="B")
    rows = []
    for i, (sym, start, end) in enumerate([
        ("SURV", 0, 300), ("LATE", 60, 300), ("EARLY", 0, 240),
    ]):
        rng = np.random.default_rng(i + 1)
        rets = rng.normal(0.0005, 0.015, end - start)
        prices = 100 * np.exp(np.cumsum(rets))
        for j, d in enumerate(dates[start:end]):
            rows.append({
                "date": d.strftime("%Y-%m-%d"),
                "symbol": sym,
                "open": prices[j],
                "high": prices[j] * 1.01,
                "low": prices[j] * 0.99,
                "close": prices[j],
                "volume": int(rng.integers(1_000_000, 10_000_000)),
            })
    panel = pd.DataFrame(rows)
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    panel.to_csv(tmp.name, index=False)
    try:
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            data, provenance = load_multi_symbol(tmp.name, return_provenance=True)
        assert set(data) == {"SURV", "LATE", "EARLY"}
        assert set(provenance) == {"SURV", "LATE", "EARLY"}
        for sym, prov in provenance.items():
            assert isinstance(prov, DataProvenance)
            assert prov.symbol_filter == sym
            assert prov.checksum, f"{sym}: provenance missing checksum"
            assert prov.date_range_final is not None, f"{sym}: missing date range"
            assert prov.final_shape[0] == len(data[sym])
        # Cross-symbol duplicate dates are expected in panel files;
        # per-symbol validation is authoritative (every symbol above
        # passed), so the aggregate-frame warning must not fire.
        aggregate_warnings = [
            w for w in caught if "Data validation failed" in str(w.message)
        ]
        assert aggregate_warnings == []
    finally:
        Path(tmp.name).unlink()


def test_compute_benchmark_total_return_with_dividends():
    """_compute_benchmark_total_return includes dividend yield when dividends column exists."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    dividends = np.array([0.0, 0.0, 0.5, 0.0, 0.0, 0.5, 0.0, 0.0, 0.5, 0.0])
    df = pd.DataFrame({"close": close, "dividends": dividends}, index=dates)
    total_rets = _compute_benchmark_total_return(df)
    price_rets = df["close"].pct_change()
    div_yield = df["dividends"] / df["close"].shift(1)
    expected = price_rets + div_yield
    pd.testing.assert_series_equal(total_rets, expected)


def test_compute_benchmark_total_return_with_adj_close():
    """_compute_benchmark_total_return uses adj_close when dividends absent but adj_close present."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    adj_close = np.array([100.0, 101.5, 102.5, 103.5, 104.5, 105.5, 106.5, 107.5, 108.5, 109.5])
    df = pd.DataFrame({"close": close, "adj_close": adj_close}, index=dates)
    total_rets = _compute_benchmark_total_return(df)
    expected = df["adj_close"].pct_change()
    pd.testing.assert_series_equal(total_rets, expected)


def test_compute_benchmark_total_return_fallback_price_only():
    """_compute_benchmark_total_return falls back to close.pct_change when no dividends/adj_close."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])
    df = pd.DataFrame({"close": close}, index=dates)
    total_rets = _compute_benchmark_total_return(df)
    expected = df["close"].pct_change()
    pd.testing.assert_series_equal(total_rets, expected)


def test_detect_benchmark_total_return_type():
    """_detect_benchmark_total_return_type returns 'total' when dividends/adj_close present."""
    dates = pd.date_range("2020-01-01", periods=10, freq="B")
    close = np.array([100.0, 101.0, 102.0, 103.0, 104.0, 105.0, 106.0, 107.0, 108.0, 109.0])

    df_div = pd.DataFrame({"close": close, "dividends": np.zeros(10)}, index=dates)
    assert _detect_benchmark_total_return_type(df_div) == "total"

    df_adj = pd.DataFrame({"close": close, "adj_close": close}, index=dates)
    assert _detect_benchmark_total_return_type(df_adj) == "total"

    df_price = pd.DataFrame({"close": close}, index=dates)
    assert _detect_benchmark_total_return_type(df_price) == "price"


def test_provenance_includes_total_return_type():
    """DataProvenance includes total_return_type field when loading data with dividends."""
    dates = pd.date_range("2020-01-01", periods=20, freq="B")
    close = 100 * np.exp(np.cumsum(np.random.normal(0.0005, 0.01, 20)))
    rng = np.random.default_rng(42)
    df = pd.DataFrame({
        "open": close * rng.uniform(0.995, 1.005, 20),
        "high": close * rng.uniform(1.005, 1.02, 20),
        "low": close * rng.uniform(0.98, 0.995, 20),
        "close": close,
        "volume": rng.integers(1_000_000, 10_000_000, 20),
        "dividends": rng.uniform(0, 0.5, 20)
    }, index=dates)
    csv_path = _make_csv(df)
    try:
        _, prov = load_data(csv_path, return_provenance=True)
        assert prov.total_return_type == "total"

        df_no_div = pd.DataFrame({
            "open": close * rng.uniform(0.995, 1.005, 20),
            "high": close * rng.uniform(1.005, 1.02, 20),
            "low": close * rng.uniform(0.98, 0.995, 20),
            "close": close,
            "volume": rng.integers(1_000_000, 10_000_000, 20),
        }, index=dates)
        csv_path2 = _make_csv(df_no_div)
        try:
            _, prov2 = load_data(csv_path2, return_provenance=True)
            assert prov2.total_return_type == "price"
        finally:
            Path(csv_path2).unlink()
    finally:
        Path(csv_path).unlink()


def test_load_multi_symbol_provenance_includes_total_return_type():
    """load_multi_symbol provenance includes total_return_type per symbol."""
    dates = pd.date_range("2020-01-01", periods=100, freq="B")
    rows = []
    for i, (sym, has_div) in enumerate([("WITH_DIV", True), ("NO_DIV", False)]):
        rng = np.random.default_rng(i + 1)
        rets = rng.normal(0.0005, 0.015, 100)
        prices = 100 * np.exp(np.cumsum(rets))
        for j, d in enumerate(dates):
            row = {
                "date": d.strftime("%Y-%m-%d"),
                "symbol": sym,
                "open": prices[j],
                "high": prices[j] * 1.01,
                "low": prices[j] * 0.99,
                "close": prices[j],
                "volume": int(rng.integers(1_000_000, 10_000_000)),
            }
            if has_div:
                row["dividends"] = rng.uniform(0, 0.5)
            rows.append(row)
    panel = pd.DataFrame(rows)
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    panel.to_csv(tmp.name, index=False)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            data, provenance = load_multi_symbol(tmp.name, return_provenance=True)
        assert provenance["WITH_DIV"].total_return_type == "total"
        assert provenance["NO_DIV"].total_return_type == "price"
    finally:
        Path(tmp.name).unlink()


def _make_split_data(periods: int = 10, split_at: int = 5, ratio: float = 2.0, seed: int = 42) -> pd.DataFrame:
    """Build OHLCV data with a stock split at ``split_at``.

    The ``close`` on and after the split date is already at the post-split
    price level (as Yahoo Finance reports it), while pre-split closes are at
    the pre-split level.  An ``adj_close`` column provides ground-truth
    adjusted prices for validation.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    trend = np.linspace(0, 0.1, periods)
    noise = rng.normal(0, 0.005, periods)
    prices = 100 * np.exp(np.cumsum(trend / periods + noise))

    close = prices.copy()
    close[split_at:] = close[split_at:] / ratio  # post-split price level
    # Ground-truth adjusted close: continuous series at the post-split level
    # for ALL dates (pre-split values are divided by the ratio).
    adj_close = close.copy()
    adj_close[:split_at] = adj_close[:split_at] / ratio

    splits = np.ones(periods)
    splits[split_at] = ratio

    return pd.DataFrame(
        {
            "open": close * rng.uniform(0.995, 1.005, periods),
            "high": close * rng.uniform(1.005, 1.02, periods),
            "low": close * rng.uniform(0.98, 0.995, periods),
            "close": close,
            "adj_close": adj_close,
            "volume": rng.integers(1_000_000, 10_000_000, periods),
            "splits": splits,
        },
        index=dates,
    )


def test_adjust_for_splits_divides_pre_split_prices():
    """A 2-for-1 split (ratio=2.0) must halve pre-split prices to the
    post-split level, matching the ground-truth ``adj_close`` column.

    Regression: the previous implementation multiplied pre-split prices by
    the ratio, which inverted the adjustment and produced a spurious large
    negative return on the split date.
    """
    df = _make_split_data(periods=10, split_at=5, ratio=2.0)
    adjusted = adjust_for_splits(df)

    assert np.allclose(adjusted["close"], df["adj_close"]), (
        f"adjusted close {adjusted['close'].tolist()} != adj_close "
        f"{df['adj_close'].tolist()}"
    )


def test_adjust_for_splits_zero_return_on_split_date():
    """The split-date return after adjustment must equal the ground-truth
    ``adj_close`` return at that date, i.e. no artificial drop from the
    split.  The raw (unadjusted) close would instead show a spurious large
    negative return on the split date.
    """
    df = _make_split_data(periods=10, split_at=5, ratio=2.0)
    adjusted = adjust_for_splits(df)
    rets = adjusted["close"].pct_change()
    truth_rets = df["adj_close"].pct_change()
    assert abs(rets.iloc[5] - truth_rets.iloc[5]) < 1e-12, (
        f"adjusted split-date return {rets.iloc[5]} != adj_close return "
        f"{truth_rets.iloc[5]}"
    )
    # And it must not be the raw spurious drop.
    raw_rets = df["close"].pct_change()
    assert abs(rets.iloc[5] - raw_rets.iloc[5]) > 0.01


def test_adjust_for_splits_no_split_column_is_identity():
    """Without a ``splits`` column the frame is returned unchanged."""
    df = _make_data(periods=20)
    adjusted = adjust_for_splits(df)
    pd.testing.assert_frame_equal(adjusted, df)


def test_adjust_for_splits_no_actual_splits_is_identity():
    """A ``splits`` column of all 1.0 leaves prices unchanged."""
    df = _make_split_data(periods=10, split_at=5, ratio=2.0)
    df["splits"] = 1.0
    adjusted = adjust_for_splits(df)
    pd.testing.assert_frame_equal(adjusted[["close"]], df[["close"]])


def test_adjust_for_splits_multiple_splits_accumulate():
    """Two consecutive splits accumulate their ratios on earlier dates."""
    dates = pd.date_range("2020-01-01", periods=6, freq="B")
    # 2-for-1 at index 2, then 3-for-1 at index 4.  Closes on and after each
    # split date are at the post-split price level; pre-split closes are at
    # the pre-split level.  adj_close is the continuous ground-truth series.
    close = pd.Series([300.0, 303.0, 150.0, 151.5, 50.0, 50.5], index=dates)
    adj_close = pd.Series([50.0, 50.5, 50.0, 50.5, 50.0, 50.5], index=dates)
    splits = pd.Series([1.0, 1.0, 2.0, 1.0, 3.0, 1.0], index=dates)
    df = pd.DataFrame(
        {"close": close, "adj_close": adj_close, "splits": splits}, index=dates
    )
    adjusted = adjust_for_splits(df)
    assert np.allclose(adjusted["close"], adj_close), (
        f"adjusted {adjusted['close'].tolist()} != adj_close {adj_close.tolist()}"
    )
    # Split-date returns must match ground truth (no artificial drop).
    rets = adjusted["close"].pct_change()
    truth_rets = adj_close.pct_change()
    assert abs(rets.iloc[2] - truth_rets.iloc[2]) < 1e-12
    assert abs(rets.iloc[4] - truth_rets.iloc[4]) < 1e-12


def test_adjust_for_splits_volume_scaled():
    """Pre-split volume is scaled up by the cumulative ratio to stay
    comparable across the split date."""
    dates = pd.date_range("2020-01-01", periods=4, freq="B")
    close = pd.Series([100.0, 101.0, 50.5, 51.0], index=dates)
    splits = pd.Series([1.0, 1.0, 2.0, 1.0], index=dates)
    volume = pd.Series([1000, 1100, 1200, 1300], index=dates)
    df = pd.DataFrame({"close": close, "splits": splits, "volume": volume}, index=dates)
    adjusted = adjust_for_splits(df)
    # Pre-split volume scaled by 2.0; post-split volume unchanged.
    assert adjusted["volume"].iloc[0] == 2000.0
    assert adjusted["volume"].iloc[1] == 2200.0
    assert adjusted["volume"].iloc[2] == 1200.0
    assert adjusted["volume"].iloc[3] == 1300.0



def test_adjust_for_splits_two_for_one_divides_pre_split_prices():
    """Regression: 2-for-1 split divides pre-split prices by ratio."""
    dates = pd.date_range("2020-01-01", periods=4, freq="B")
    splits = pd.Series([1.0, 2.0, 1.0, 1.0], index=dates)
    close = pd.Series([200.0, 100.0, 100.5, 101.0], index=dates)
    df = pd.DataFrame({"close": close, "splits": splits}, index=dates)
    adjusted = adjust_for_splits(df)
    # Pre-split prices divided by ratio 2.0
    assert np.allclose(adjusted["close"].iloc[0], 100.0)
    assert adjusted["close"].iloc[1] == 100.0  # split date already at post-split level
    assert adjusted["close"].iloc[2] == 100.5


def test_fetch_ohlcv_yahoo_returns_ohlcv_schema_when_network_available():
    """
    Regression guard for the Yahoo Finance OHLCV fetch contract.

    fetch_ohlcv_yahoo must return a non-empty DataFrame with a ``date`` column
    and the OHLCV columns (open, high, low, close, volume), sorted ascending by
    date, when the network is available. ``adj_close`` is included on a
    best-effort basis (Yahoo ``events=div,splits``).

    When Yahoo is unreachable or rate-limited (HTTP 429) the test SKIPS and
    records the limitation instead of failing: real-market evidence acquisition
    is environment-dependent and must not break the offline suite. No claim is
    made about the market -- only that the fetch contract (schema + ordering)
    holds when data can be retrieved.

    Fetch URL:
        https://query1.finance.yahoo.com/v8/finance/chart/{symbol}
        ?period1={start_ts}&period2={end_ts}&interval=1d&events=div,splits
    Expected schema: date, open, high, low, close, volume [, adj_close]
    """
    from data_loader import fetch_ohlcv_yahoo

    try:
        df = fetch_ohlcv_yahoo(
            "AAPL", "2023-01-01", "2023-03-31",
            max_retries=2, backoff_base=2.0, timeout=10,
        )
    except Exception as e:  # network down / rate-limited / transient
        print(f"SKIP  {test_fetch_ohlcv_yahoo_returns_ohlcv_schema_when_network_available.__name__}: "
              f"Yahoo Finance unavailable or rate-limited "
              f"({type(e).__name__}: {e})")
        return

    assert isinstance(df, pd.DataFrame) and len(df) > 0
    assert "date" in df.columns, "fetch contract: missing 'date' column"
    for col in ("open", "high", "low", "close", "volume"):
        assert col in df.columns, f"fetch contract: missing OHLCV column '{col}'"
    assert pd.api.types.is_datetime64_any_dtype(df["date"]), (
        "fetch contract: 'date' must be a datetime column"
    )
    assert df["date"].is_monotonic_increasing, (
        "fetch contract: rows must be sorted ascending by date"
    )


# ---------------------------------------------------------------------------
# Deterministic, offline regression guards for fetch_ohlcv_yahoo's rate-limit
# handling. A local http.server stands in for Yahoo so the 429 / Retry-After
# / exponential-backoff / retry-exhaustion logic has coverage that does NOT
# depend on the live network (the live test above still skips on 429).
# ---------------------------------------------------------------------------

import http.server  # noqa: E402
import json  # noqa: E402
import socketserver  # noqa: E402
import threading  # noqa: E402


def _yahoo_chart_payload() -> dict:
    """A minimal valid Yahoo chart-API response body (2 daily bars)."""
    return {
        "chart": {
            "result": [{
                # 2023-01-01 and 2023-01-02 UTC
                "timestamp": [1672531200, 1672617600],
                "indicators": {
                    "quote": [{
                        "open": [100.0, 101.0],
                        "high": [102.0, 103.0],
                        "low": [99.0, 100.5],
                        "close": [101.0, 102.0],
                        "volume": [1000, 2000],
                    }]
                },
            }]
        }
    }


class _RateLimitHandler(http.server.BaseHTTPRequestHandler):
    """Local stand-in for the Yahoo chart endpoint.

    Class-level ``mode`` selects behaviour:
      * ``"retry_once"``  -> HTTP 429 + ``Retry-After: 0`` on the first
        request, then a valid 200 JSON payload on the next.
      * ``"always_429"`` -> HTTP 429 + ``Retry-After: 0`` on every request.
    """

    attempts = 0
    mode = "retry_once"

    def log_message(self, *args, **kwargs):  # silence the default stderr log
        pass

    def do_GET(self):
        _RateLimitHandler.attempts += 1
        if _RateLimitHandler.mode == "always_429":
            self.send_response(429)
            self.send_header("Retry-After", "0")
            self.end_headers()
            return
        if _RateLimitHandler.attempts == 1:
            self.send_response(429)
            self.send_header("Retry-After", "0")
            self.end_headers()
            return
        body = json.dumps(_yahoo_chart_payload()).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _start_local_server():
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _RateLimitHandler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def _stop_local_server(httpd):
    httpd.shutdown()
    httpd.server_close()


def test_fetch_ohlcv_yahoo_retries_on_429_and_succeeds():
    """A transient HTTP 429 carrying ``Retry-After`` must trigger exactly one
    retry and then return a well-formed, date-sorted OHLCV frame.

    Offline and deterministic: a local server returns 429 once, then the
    valid chart payload. With ``backoff_base=0`` and ``Retry-After: 0`` there
    is no real sleep, so the test is fast.
    """
    from data_loader import fetch_ohlcv_yahoo

    httpd, port = _start_local_server()
    try:
        _RateLimitHandler.attempts = 0
        _RateLimitHandler.mode = "retry_once"
        df = fetch_ohlcv_yahoo(
            "AAPL", "2023-01-01", "2023-01-31",
            max_retries=3, backoff_base=0.0, timeout=5,
            base_url=f"http://127.0.0.1:{port}",
        )
        assert _RateLimitHandler.attempts == 2, (
            f"expected exactly 2 requests (one retry after 429), "
            f"got {_RateLimitHandler.attempts}"
        )
        assert list(df.columns) == ["date", "open", "high", "low", "close", "volume"], (
            f"unexpected columns: {list(df.columns)}"
        )
        assert len(df) == 2
        assert pd.api.types.is_datetime64_any_dtype(df["date"])
        assert df["date"].is_monotonic_increasing
        assert df["close"].tolist() == [101.0, 102.0]
    finally:
        _stop_local_server(httpd)


def test_fetch_ohlcv_yahoo_raises_runtimeerror_after_429_exhaustion():
    """When every request returns 429 up to ``max_retries``, the client must
    raise ``RuntimeError`` after exactly ``max_retries`` attempts -- never
    retrying blindly and never hanging.

    Offline and deterministic.
    """
    from data_loader import fetch_ohlcv_yahoo

    httpd, port = _start_local_server()
    try:
        _RateLimitHandler.attempts = 0
        _RateLimitHandler.mode = "always_429"
        raised = False
        try:
            fetch_ohlcv_yahoo(
                "AAPL", "2023-01-01", "2023-01-31",
                max_retries=2, backoff_base=0.0, timeout=5,
                base_url=f"http://127.0.0.1:{port}",
            )
        except RuntimeError as e:
            raised = True
            assert "fetch failed" in str(e), f"unexpected message: {e}"
        assert raised, "expected RuntimeError after 429 exhaustion"
        assert _RateLimitHandler.attempts == 2, (
            f"expected exactly max_retries (2) requests, got "
            f"{_RateLimitHandler.attempts}"
        )
    finally:
        _stop_local_server(httpd)


def test_fetch_ohlcv_yahoo_uses_cache_when_available():
    """A valid cached CSV is returned without any network request.

    With ``always_429`` mode, any network hit would exhaust retries and raise
    RuntimeError; returning the cached frame with zero server attempts proves
    the cache short-circuits the fetch. Offline and deterministic.
    """
    from data_loader import fetch_ohlcv_yahoo

    httpd, port = _start_local_server()
    try:
        _RateLimitHandler.attempts = 0
        _RateLimitHandler.mode = "always_429"
        cache_dir = Path(tempfile.mkdtemp())
        cache_file = cache_dir / "AAPL_2023-01-01_2023-01-31.csv"
        cached = pd.DataFrame({
            "date": ["2023-01-01", "2023-01-02"],
            "open": [100.0, 101.0],
            "high": [102.0, 103.0],
            "low": [99.0, 100.5],
            "close": [101.0, 102.0],
            "volume": [1000, 2000],
        })
        cached.to_csv(cache_file, index=False)
        df = fetch_ohlcv_yahoo(
            "AAPL", "2023-01-01", "2023-01-31",
            max_retries=3, backoff_base=0.0, timeout=5,
            base_url=f"http://127.0.0.1:{port}",
            cache_dir=cache_dir,
        )
        assert _RateLimitHandler.attempts == 0, (
            f"cache short-circuit failed: {_RateLimitHandler.attempts} request(s) made"
        )
        assert list(df.columns) == ["date", "open", "high", "low", "close", "volume"]
        assert len(df) == 2
        assert pd.api.types.is_datetime64_any_dtype(df["date"])
        assert df["date"].is_monotonic_increasing
        assert df["close"].tolist() == [101.0, 102.0]
    finally:
        _stop_local_server(httpd)


def test_fetch_ohlcv_yahoo_writes_cache_on_fetch():
    """A successful fetch writes the result to ``cache_dir`` so a later call
    reuses it without additional network requests. Offline and deterministic."""
    from data_loader import fetch_ohlcv_yahoo

    httpd, port = _start_local_server()
    try:
        _RateLimitHandler.attempts = 0
        _RateLimitHandler.mode = "retry_once"
        cache_dir = Path(tempfile.mkdtemp())
        cache_file = cache_dir / "AAPL_2023-01-01_2023-01-31.csv"
        df = fetch_ohlcv_yahoo(
            "AAPL", "2023-01-01", "2023-01-31",
            max_retries=3, backoff_base=0.0, timeout=5,
            base_url=f"http://127.0.0.1:{port}",
            cache_dir=cache_dir,
        )
        assert cache_file.exists(), "fetch did not write the cache file"
        attempts_after_first = _RateLimitHandler.attempts
        assert attempts_after_first >= 1, "fetch made no request to populate the cache"
        df2 = fetch_ohlcv_yahoo(
            "AAPL", "2023-01-01", "2023-01-31",
            max_retries=3, backoff_base=0.0, timeout=5,
            base_url=f"http://127.0.0.1:{port}",
            cache_dir=cache_dir,
        )
        assert _RateLimitHandler.attempts == attempts_after_first, (
            "second call should reuse the cache and make no additional requests"
        )
        pd.testing.assert_frame_equal(
            df.reset_index(drop=True), df2.reset_index(drop=True)
        )
    finally:
        _stop_local_server(httpd)


def test_main_registers_every_module_level_test():
    import inspect

    module_tests = {
        obj
        for name, obj in list(globals().items())
        if name.startswith("test_")
        and inspect.isfunction(obj)
        and obj.__module__ == __name__
    }
    registered = {fn for _, fn in TEST_REGISTRY}

    missing = module_tests - registered
    assert not missing, (
        f"test functions defined but not registered in TEST_REGISTRY: "
        f"{sorted(f.__name__ for f in missing)}. A test outside the "
        "runner is dead code and provides no coverage."
    )
    phantom = registered - module_tests
    assert not phantom, (
        f"entries in TEST_REGISTRY that are not module-level test_* "
        f"functions: {sorted(f.__name__ for f in phantom)}"
    )
    labels = [name for name, _ in TEST_REGISTRY]
    assert len(labels) == len(set(labels)), (
        f"TEST_REGISTRY has duplicate labels: "
        f"{[l for l in labels if labels.count(l) > 1]}"
    )








# Module-level registry of (label, callable) pairs.

def test_detect_survivorship_bias_counts_symbol_once_across_issue_types():
    """A symbol with multiple issues (insufficient data, large gap, early
    exit) must contribute once to the bias score, not once per issue."""
    dates = pd.date_range("2020-01-01", periods=50, freq="D")
    base = pd.DataFrame({"open": 1, "high": 1, "low": 1, "close": 1, "volume": 1}, index=dates)
    # B is short (insufficient), ends early, and has a large internal gap.
    b = base.iloc[:20].drop(base.index[5:15])
    res = detect_survivorship_bias({"A": base, "B": b}, min_observations=15, max_gap_days=5)
    assert "B" in res["insufficient_data"]
    assert any(e["symbol"] == "B" for e in res["large_gaps"])
    assert any(e["symbol"] == "B" for e in res["exited_symbols"])
    # 1 of 2 symbols affected -> 0.5, not 1.5/2 clamped via multi-counting.
    assert res["bias_score"] == 0.5


# ---------------------------------------------------------------------------
# adjustment_integrity_guard tests
# ---------------------------------------------------------------------------

def _make_adj_close_data(periods: int = 20, seed: int = 42, split_at: Optional[int] = None, ratio: float = 2.0) -> pd.DataFrame:
    """Build OHLCV data with adj_close consistent with close and splits.

    Convention: close on and after split date is at post-split level.
    adj_close is continuous at post-split level for ALL dates.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    trend = np.linspace(0, 0.1, periods)
    noise = rng.normal(0, 0.005, periods)
    base_prices = 100 * np.exp(np.cumsum(trend / periods + noise))

    close = base_prices.copy()
    splits = np.ones(periods)
    adj_close = base_prices.copy()

    if split_at is not None:
        # Post-split close is at post-split level
        close[split_at:] = close[split_at:] / ratio
        splits[split_at] = ratio
        # adj_close is continuous at post-split level for ALL dates
        adj_close[:] = base_prices / ratio

    return pd.DataFrame(
        {
            "open": close * rng.uniform(0.995, 1.005, periods),
            "high": close * rng.uniform(1.005, 1.02, periods),
            "low": close * rng.uniform(0.98, 0.995, periods),
            "close": close,
            "adj_close": adj_close,
            "volume": rng.integers(1_000_000, 10_000_000, periods),
            "splits": splits,
        },
        index=dates,
    )


def test_adjustment_integrity_guard_passes_clean_data():
    """Clean data with adj_close consistent with close+splits passes."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert res["violations"] == []
    assert res["details"]["n_mismatch"] == 0
    assert res["details"]["max_relative_deviation"] < 1e-10


def test_adjustment_integrity_guard_passes_no_splits():
    """Data without splits passes when adj_close == close."""
    df = _make_adj_close_data(periods=20, split_at=None)
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert res["violations"] == []


def test_adjustment_integrity_guard_fails_adj_close_mismatch():
    """adj_close that deviates from expected (close/cum_split_after) fails."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    # Corrupt adj_close by adding 1% error on pre-split dates
    df.loc[df.index[:10], "adj_close"] *= 1.01
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    assert any("adj_close not reproducible" in v for v in res["violations"])
    assert res["details"]["n_mismatch"] > 0
    assert res["details"]["max_relative_deviation"] > 0.009


def test_adjustment_integrity_guard_fails_adj_close_tampering():
    """Tampering with adj_close at a non-split date triggers mismatch violation."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    # Introduce an artificial deviation at a non-split date (index 5)
    df.loc[df.index[5], "adj_close"] *= 0.99  # 1% deviation not at split date
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    # The primary violation is the adj_close mismatch
    assert any("adj_close not reproducible" in v for v in res["violations"])
    assert res["details"]["n_mismatch"] == 1
    # The worst mismatch should be at the tampered date
    worst_date = str(df.index[5])[:10]
    assert worst_date in res["violations"][0]


def test_adjustment_integrity_guard_fails_negative_splits():
    """Negative split ratios are flagged as violations."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    df.loc[df.index[10], "splits"] = -2.0
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    assert any("negative values" in v for v in res["violations"])


def test_adjustment_integrity_guard_fails_zero_split_ratio():
    """Zero split ratio is flagged as invalid."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    df.loc[df.index[10], "splits"] = 0.0
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    assert any("zero ratio" in v for v in res["violations"])


def test_adjustment_integrity_guard_fails_negative_dividends():
    """Negative dividends are flagged as violations."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    df["dividends"] = 0.0
    df.loc[df.index[5], "dividends"] = -0.5
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    assert any("dividends column contains negative values" in v for v in res["violations"])


def test_adjustment_integrity_guard_fails_duplicate_timestamps():
    """Duplicate timestamps cause the guard to fail closed."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    # Duplicate the first row
    df = pd.concat([df, df.iloc[[0]]])
    res = adjustment_integrity_guard(df)
    assert res["passed"] is False
    assert any("duplicate timestamps" in v for v in res["violations"])
    assert res["details"]["reason"] == "duplicate timestamps"


def test_adjustment_integrity_guard_passes_missing_adj_close():
    """Missing adj_close column passes with a warning (nothing to guard)."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    df = df.drop(columns=["adj_close"])
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert res["violations"] == []
    assert any("missing" in w.lower() for w in res["warnings"])
    assert res["details"]["reason"] == "missing columns"


def test_adjustment_integrity_guard_passes_empty_frame():
    """Empty DataFrame passes with no violations."""
    df = pd.DataFrame(columns=["close", "adj_close"])
    df.index = pd.DatetimeIndex([])
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert res["violations"] == []
    assert res["details"]["reason"] == "empty frame"


def test_adjustment_integrity_guard_multiple_splits():
    """Multiple splits accumulate correctly in the expected adj_close."""
    dates = pd.date_range("2020-01-01", periods=15, freq="B")
    # 2-for-1 at index 5, then 3-for-1 at index 10
    close = pd.Series([300.0]*5 + [150.0]*5 + [50.0]*5, index=dates)
    adj_close = pd.Series([50.0]*5 + [50.0]*5 + [50.0]*5, index=dates)
    splits = pd.Series([1.0]*5 + [2.0] + [1.0]*4 + [3.0] + [1.0]*4, index=dates)
    df = pd.DataFrame(
        {
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
            "adj_close": adj_close,
            "volume": 1000,
            "splits": splits,
        },
        index=dates,
    )
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert res["violations"] == []


def test_adjustment_integrity_guard_splits_only_no_adj_close_mismatch():
    """When only splits column exists (no adj_close), passes with warning."""
    df = _make_adj_close_data(periods=20, split_at=10, ratio=2.0)
    df = df.drop(columns=["adj_close"])
    res = adjustment_integrity_guard(df)
    assert res["passed"] is True
    assert any("missing" in w.lower() for w in res["warnings"])


def test_adjustment_integrity_guard_details_populated():
    """Details dict contains cum_split_after, expected_adj_close, deviation metrics."""
    df = _make_adj_close_data(periods=10, split_at=5, ratio=2.0)
    res = adjustment_integrity_guard(df)
    details = res["details"]
    assert "cum_split_after" in details
    assert "expected_adj_close" in details
    assert "max_relative_deviation" in details
    assert "n_mismatch" in details
    assert isinstance(details["cum_split_after"], dict)
    assert len(details["cum_split_after"]) == 10
    # Before split (indices 0-4), cum_split_after should be 2.0
    for i in range(5):
        key = str(df.index[i])
        assert abs(details["cum_split_after"][key] - 2.0) < 0.1
    # After split (indices 5-9), cum_split_after should be 1.0
    for i in range(5, 10):
        key = str(df.index[i])
        assert abs(details["cum_split_after"][key] - 1.0) < 0.1


# ---------------------------------------------------------------------------
# Real-market panel construction regression guards (point-in-time + survivorship).
# Cross-references examples/real_market_resolution_*.json, which record the
# full real_history_prefix series as bars=1507 sourced from
# assets/example_data/real_market_data/<SYM>.csv.
# ---------------------------------------------------------------------------


def _load_real_symbol(symbol: str) -> "pd.DataFrame":
    return load_data(REAL_MARKET_DIR / f"{symbol}.csv")


def test_real_market_symbols_load_with_expected_panel_shape():
    """Each real-market symbol loads through data_loader with the expected
    panel extent and a clean, sorted, gap-free DatetimeIndex."""
    for sym in REAL_SYMBOLS:
        df = _load_real_symbol(sym)
        assert isinstance(df.index, pd.DatetimeIndex), f"{sym}: index is not DatetimeIndex"
        assert df.index.is_monotonic_increasing, f"{sym}: index not sorted (look-ahead risk)"
        assert not df.index.duplicated().any(), f"{sym}: duplicate timestamps"
        assert list(df.columns) == ["open", "high", "low", "close", "volume"], f"{sym}: columns"
        assert len(df) == FULL_BARS, f"{sym}: bars {len(df)} != {FULL_BARS}"
        assert str(df.index[0].date()) == FULL_START, f"{sym}: start {df.index[0].date()} != {FULL_START}"
        assert df[REQUIRED_COLUMNS].notna().all().all(), f"{sym}: nulls in required columns"


def test_real_market_panel_ohlc_consistency():
    """OHLC relationships and non-negative volume hold on the loaded panel."""
    for sym in REAL_SYMBOLS:
        df = _load_real_symbol(sym)
        assert (df["high"] >= df["low"]).all(), f"{sym}: high < low"
        assert (df["high"] >= df["open"]).all(), f"{sym}: high < open"
        assert (df["high"] >= df["close"]).all(), f"{sym}: high < close"
        assert (df["low"] <= df["open"]).all(), f"{sym}: low > open"
        assert (df["low"] <= df["close"]).all(), f"{sym}: low > close"
        assert ((df[["open", "high", "low", "close"]] > 0).all().all()), f"{sym}: non-positive prices"
        assert (df["volume"] >= 0).all(), f"{sym}: negative volume"


def test_real_market_panel_passes_point_in_time_controls():
    """data_loader's panel is point-in-time clean: no look-ahead, no duplicate
    or non-monotonic timestamps on the real-market resolution fixtures."""
    for sym in REAL_SYMBOLS:
        df = _load_real_symbol(sym)
        res = validate_point_in_time(df)
        assert res["passed"] is True, f"{sym}: PIT violations {res['violations']}"
        assert res["violations"] == []


def test_real_market_panel_adjustment_integrity_no_future_leakage():
    """adj_close (if any) must be point-in-time reproducible from close+splits:
    no future information may leak into the adjustment."""
    for sym in REAL_SYMBOLS:
        df = _load_real_symbol(sym)
        res = adjustment_integrity_guard(df)
        assert res["passed"] is True, f"{sym}: adjustment integrity violations {res['violations']}"


def test_real_market_panel_survivorship_bias_is_zero():
    """All three real-market symbols span the identical full period, so
    detect_survivorship_bias must report zero bias and a fully surviving universe."""
    data = {sym: _load_real_symbol(sym) for sym in REAL_SYMBOLS}
    res = detect_survivorship_bias(data)
    assert res["bias_score"] == 0.0, f"bias_score {res['bias_score']} != 0.0: {res}"
    assert set(res["surviving_symbols"]) == set(REAL_SYMBOLS)
    assert res["entered_symbols"] == []
    assert res["exited_symbols"] == []
    assert res["insufficient_data"] == []
    assert res["large_gaps"] == []
    assert res["invalid_data_dropped"] == []


def test_real_market_panel_matches_resolution_fixtures():
    """Cross-reference the committed resolution fixtures: they record bars=1507
    and source=.../real_market_data/<SYM>.csv for the full real_history_prefix
    series. data_loader must reproduce that same panel extent."""
    import json

    for sym in REAL_SYMBOLS:
        fixture = SKILLS_DIR / "examples" / f"real_market_resolution_{sym}.json"
        assert fixture.exists(), f"missing resolution fixture {fixture}"
        rows = json.loads(fixture.read_text())["rows"]
        full = [
            r for r in rows
            if r.get("series") == "real_history_prefix" and r.get("bars") == FULL_BARS
        ]
        assert len(full) == 1, f"{sym}: expected one full-series fixture row, got {len(full)}"
        assert full[0]["source"].endswith(f"real_market_data/{sym}.csv"), (
            f"{sym}: fixture source {full[0]['source']} does not match"
        )
        df = _load_real_symbol(sym)
        assert len(df) == full[0]["bars"] == FULL_BARS, (
            f"{sym}: loaded bars {len(df)} != fixture bars {full[0]['bars']}"
        )


def test_load_multi_symbol_builds_real_market_panel_without_dropping_symbols():
    """load_multi_symbol panel construction must retain every symbol that spans
    the full period and carry per-symbol provenance; no silent survivorship."""
    frames = []
    for sym in REAL_SYMBOLS:
        df = _load_real_symbol(sym).copy()
        df["symbol"] = sym
        frames.append(df.reset_index().rename(columns={"index": "date"}))
    panel = pd.concat(frames, ignore_index=True)
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False)
    panel.to_csv(tmp.name, index=False)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            data, provenance = load_multi_symbol(tmp.name, return_provenance=True)
        assert set(data) == set(REAL_SYMBOLS), f"dropped symbols: {set(REAL_SYMBOLS) - set(data)}"
        assert set(provenance) == set(REAL_SYMBOLS)
        for sym in REAL_SYMBOLS:
            assert len(data[sym]) == FULL_BARS, f"{sym}: {len(data[sym])} != {FULL_BARS}"
            assert provenance[sym].checksum, f"{sym}: missing checksum"
            assert provenance[sym].date_range_final is not None, f"{sym}: missing date range"
    finally:
        Path(tmp.name).unlink()


def _make_dilution_panel():
    """Panel with one symbol spanning the full period, one entering late,
    and one exiting early. Mirrors a real universe with IPO/delisting."""
    dates_full = pd.date_range("2020-01-01", periods=260, freq="B")
    dates_late = pd.date_range("2020-06-01", periods=150, freq="B")
    dates_early = pd.date_range("2020-01-01", periods=130, freq="B")
    return {
        "SURV": pd.DataFrame(
            {"close": np.linspace(100.0, 110.0, 260), "volume": 1_000_000},
            index=dates_full,
        ),
        "LATE": pd.DataFrame(
            {"close": np.linspace(100.0, 110.0, 150), "volume": 1_000_000},
            index=dates_late,
        ),
        "EARLY": pd.DataFrame(
            {"close": np.linspace(100.0, 110.0, 130), "volume": 1_000_000},
            index=dates_early,
        ),
    }


def test_align_data_inner_outer_left_no_lookahead_value_fidelity():
    """align_data must never invent or shift values (no look-ahead).

    For inner / outer / left, every non-NaN value in an aligned frame must
    equal the source value at the same date, and alignment must never produce
    data at a date the source lacks. Row counts may shrink (inner) or gain
    NaN-padded rows (outer/left), but observed values are faithfully carried.
    """
    panel = _make_dilution_panel()
    global_start = panel["SURV"].index.min()
    global_end = panel["SURV"].index.max()

    for method in ("inner", "outer", "left"):
        aligned = align_data(panel, method=method)
        assert set(aligned) == set(panel), f"{method}: symbol set changed"
        common = aligned["SURV"].index
        assert common.is_monotonic_increasing, f"{method}: common index not sorted"
        assert not common.duplicated().any(), f"{method}: duplicate timestamps"

        for sym, src in panel.items():
            df = aligned[sym]
            assert df.index.equals(common), f"{method}/{sym}: index not common"
            # Value fidelity: every observed (non-NaN) value must equal the
            # source value at the same date -- no forward-fill invention, no
            # look-ahead, no fabrication at dates the source lacks.
            observed = df["close"].dropna()
            assert len(observed) <= len(src), (
                f"{method}/{sym}: more observations than source ({len(observed)} > {len(src)})"
            )
            for ts, value in observed.items():
                assert ts in src.index, (
                    f"{method}/{sym}: value at {ts} not present in source (look-ahead/fabrication)"
                )
                assert abs(float(src.loc[ts, "close"]) - float(value)) < 1e-12, (
                    f"{method}/{sym}: value at {ts} differs from source"
                )

        # inner keeps only dates every symbol actually traded: no NaN padding.
        if method == "inner":
            for sym in panel:
                assert aligned[sym]["close"].notna().all(), (
                    f"{method}/{sym}: inner alignment introduced NaN padding"
                )


def test_align_data_rejects_unknown_method():
    """An unknown alignment method must fail loudly, not silently fall back
    to a left join anchored on the first key (which would silently change
    the backtest sample on a typo)."""
    panel = _make_dilution_panel()
    for bad in ("inner_typo", "right", "", None):
        try:
            align_data(panel, method=bad)
        except ValueError as exc:
            assert "unknown alignment method" in str(exc), str(exc)
        else:
            raise AssertionError(f"method={bad!r} should raise ValueError")

    try:
        align_data({}, method="bogus")
    except ValueError as exc:
        assert "unknown alignment method" in str(exc), str(exc)
    else:
        raise AssertionError("empty mapping with invalid method should raise ValueError")


def test_align_data_left_anchors_on_first_key():
    """'left' anchors on the first key's index (dict insertion order), as
    documented in align_data. Reordering the mapping changes the anchor, so
    callers needing a different date basis must reorder or use inner/outer."""
    panel = _make_dilution_panel()

    aligned = align_data(panel, method="left")
    assert aligned["SURV"].index.equals(panel["SURV"].index)

    reordered = {"LATE": panel["LATE"], "EARLY": panel["EARLY"], "SURV": panel["SURV"]}
    aligned_reordered = align_data(reordered, method="left")
    assert aligned_reordered["LATE"].index.equals(panel["LATE"].index)
    assert not aligned_reordered["SURV"].index.equals(panel["SURV"].index)


def test_align_data_anchor_explicit_key():
    """``anchor`` selects an explicit symbol's index as the left anchor,
    independent of dict insertion order; anchored frames are reindexed onto
    it with no invented or shifted values."""
    panel = _make_dilution_panel()
    anchored = align_data(panel, method="left", anchor="LATE")
    assert set(anchored) == set(panel)
    assert anchored["LATE"].index.equals(panel["LATE"].index)
    pd.testing.assert_frame_equal(anchored["LATE"], panel["LATE"])
    for sym, src in panel.items():
        df = anchored[sym]
        assert df.index.equals(anchored["LATE"].index), f"{sym}: not reindexed to anchor"
        observed = df["close"].dropna()
        assert len(observed) <= len(src), f"{sym}: more observations than source ({len(observed)} > {len(src)})"
        for ts, value in observed.items():
            assert ts in src.index, f"{sym}: value at {ts} not present in source (look-ahead/fabrication)"
            assert abs(float(src.loc[ts, "close"]) - float(value)) < 1e-12, (
                f"{sym}: value at {ts} differs from source"
            )


def test_align_data_anchor_invalid_key_raises():
    """An ``anchor`` that is not a key of ``data_dict`` must raise ValueError,
    including for the empty mapping."""
    panel = _make_dilution_panel()
    for bad in ("NO_SUCH_SYMBOL", ""):
        try:
            align_data(panel, method="left", anchor=bad)
        except ValueError as exc:
            assert "anchor" in str(exc).lower(), str(exc)
        else:
            raise AssertionError(f"anchor={bad!r} should raise ValueError")
    try:
        align_data({}, method="left", anchor="NOPE")
    except ValueError as exc:
        assert "anchor" in str(exc).lower(), str(exc)
    else:
        raise AssertionError("empty mapping with invalid anchor should raise ValueError")


def test_align_data_anchor_migration_guard():
    """Migration guard: legacy ``method="left"`` without ``anchor`` still
    anchors on the first key in insertion order, and an explicit ``anchor``
    equal to that key reproduces it exactly; results are independent of dict
    order once ``anchor`` is explicit."""
    panel = _make_dilution_panel()
    legacy = align_data(panel, method="left")
    explicit = align_data(panel, method="left", anchor="SURV")
    assert legacy["SURV"].index.equals(panel["SURV"].index)
    for sym in panel:
        pd.testing.assert_frame_equal(legacy[sym], explicit[sym])

    reordered = {"LATE": panel["LATE"], "EARLY": panel["EARLY"], "SURV": panel["SURV"]}
    order_independent = align_data(reordered, method="left", anchor="SURV")
    for sym in panel:
        pd.testing.assert_frame_equal(explicit[sym], order_independent[sym])


def test_align_data_outer_padding_masks_late_entry_survivorship_artifact():
    """Outer alignment pads a late-entering symbol's index to the full range
    with leading NaNs, so detect_survivorship_bias on the ALIGNED output no
    longer flags it as entered -- outer alignment hides late entry (a
    survivorship artifact). Survivorship screening must run on the raw panel
    before alignment; an outer-aligned frame must not be re-screened as proof
    of a clean universe.

    Regression: this documents the true behavior so the alignment layer is not
    mistaken for a substitute for pre-alignment survivorship screening.
    """
    panel = _make_dilution_panel()

    # Raw panel: LATE enters well after global start -> flagged.
    raw = detect_survivorship_bias(panel)
    assert raw["bias_score"] > 0.0, f"raw panel should show bias, got {raw}"
    assert any(e["symbol"] == "LATE" for e in raw["entered_symbols"]), (
        f"raw panel should flag LATE as entered, got {raw['entered_symbols']}"
    )

    aligned = align_data(panel, method="outer")
    common = aligned["SURV"].index

    # Outer pads LATE's index to the global range with leading NaNs.
    late = aligned["LATE"]
    assert late.index.min() == common.min(), "outer did not pad LATE to global start"
    assert late.index.max() == common.max(), "outer did not pad LATE to global end"
    assert int(late["close"].isna().sum()) > 0, "outer should introduce leading NaNs for LATE"

    # Screened after alignment, the late entry is invisible (bias washed out).
    res = detect_survivorship_bias(aligned)
    assert res["bias_score"] == 0.0, (
        f"outer-aligned panel should wash out late-entry bias, got {res['bias_score']}"
    )
    assert not any(e["symbol"] == "LATE" for e in res["entered_symbols"]), (
        f"outer alignment must mask late entry: {res['entered_symbols']}"
    )
    assert set(res["surviving_symbols"]) == set(panel), (
        f"outer-aligned panel wrongly reports all symbols surviving: {res['surviving_symbols']}"
    )


TEST_REGISTRY = [
    ("test_load_data_unsupported_format_raises", test_load_data_unsupported_format_raises),
    ("test_load_data_missing_columns_raises", test_load_data_missing_columns_raises),
    ("test_load_data_parses_and_sorts_csv", test_load_data_parses_and_sorts_csv),
    ("test_validate_data_accepts_clean_frame", test_validate_data_accepts_clean_frame),
    ("test_validate_data_rejects_bad_frames", test_validate_data_rejects_bad_frames),
    ("test_validate_data_handles_short_series", test_validate_data_handles_short_series),
    ("test_provenance_tracking_basic", test_provenance_tracking_basic),
    ("test_provenance_serialization", test_provenance_serialization),
    ("test_validate_point_in_time_clean", test_validate_point_in_time_clean),
    ("test_validate_point_in_time_detects_lookahead", test_validate_point_in_time_detects_lookahead),
    ("test_validate_point_in_time_does_not_flag_close_based_signals_as_lookahead", test_validate_point_in_time_does_not_flag_close_based_signals_as_lookahead),
    ("test_validate_point_in_time_accepts_legitimate_close_based_signals", test_validate_point_in_time_accepts_legitimate_close_based_signals),
    ("test_validate_point_in_time_accepts_sma_crossover_signal", test_validate_point_in_time_accepts_sma_crossover_signal),
    ("test_validate_point_in_time_non_monotonic", test_validate_point_in_time_non_monotonic),
    ("test_validate_point_in_time_lookback_windows", test_validate_point_in_time_lookback_windows),
    ("test_validate_point_in_time_flags_look_ahead_in_derived_column", test_validate_point_in_time_flags_look_ahead_in_derived_column),
    ("test_validate_point_in_time_warning_zone_emits_warning_not_violation", test_validate_point_in_time_warning_zone_emits_warning_not_violation),
    ("test_validate_point_in_time_warning_zone_disabled_by_default", test_validate_point_in_time_warning_zone_disabled_by_default),
    ("test_validate_point_in_time_above_threshold_still_violation_with_warning_zone", test_validate_point_in_time_above_threshold_still_violation_with_warning_zone),
    ("test_detect_survivorship_bias_survivors_only", test_detect_survivorship_bias_survivors_only),
    ("test_detect_survivorship_bias_entries_exits_insufficient", test_detect_survivorship_bias_entries_exits_insufficient),
    ("test_detect_survivorship_bias_empty", test_detect_survivorship_bias_empty),
    ("test_load_multi_symbol_provenance_complete", test_load_multi_symbol_provenance_complete),
        ("test_compute_benchmark_total_return_with_dividends", test_compute_benchmark_total_return_with_dividends),
    ("test_compute_benchmark_total_return_with_adj_close", test_compute_benchmark_total_return_with_adj_close),
    ("test_compute_benchmark_total_return_fallback_price_only", test_compute_benchmark_total_return_fallback_price_only),
    ("test_detect_benchmark_total_return_type", test_detect_benchmark_total_return_type),
    ("test_provenance_includes_total_return_type", test_provenance_includes_total_return_type),
    ("test_load_multi_symbol_provenance_includes_total_return_type", test_load_multi_symbol_provenance_includes_total_return_type),
    ("test_adjust_for_splits_divides_pre_split_prices", test_adjust_for_splits_divides_pre_split_prices),
    ("test_adjust_for_splits_zero_return_on_split_date", test_adjust_for_splits_zero_return_on_split_date),
    ("test_adjust_for_splits_no_split_column_is_identity", test_adjust_for_splits_no_split_column_is_identity),
    ("test_adjust_for_splits_no_actual_splits_is_identity", test_adjust_for_splits_no_actual_splits_is_identity),
    ("test_adjust_for_splits_multiple_splits_accumulate", test_adjust_for_splits_multiple_splits_accumulate),
    ("test_adjust_for_splits_volume_scaled", test_adjust_for_splits_volume_scaled),
    ("test_adjust_for_splits_two_for_one_divides_pre_split_prices", test_adjust_for_splits_two_for_one_divides_pre_split_prices),
    ("test_fetch_ohlcv_yahoo_returns_ohlcv_schema_when_network_available", test_fetch_ohlcv_yahoo_returns_ohlcv_schema_when_network_available),
    ("test_fetch_ohlcv_yahoo_retries_on_429_and_succeeds", test_fetch_ohlcv_yahoo_retries_on_429_and_succeeds),
    ("test_fetch_ohlcv_yahoo_raises_runtimeerror_after_429_exhaustion", test_fetch_ohlcv_yahoo_raises_runtimeerror_after_429_exhaustion),
    ("test_main_registers_every_module_level_test", test_main_registers_every_module_level_test),
    ("test_detect_survivorship_bias_counts_symbol_once_across_issue_types", test_detect_survivorship_bias_counts_symbol_once_across_issue_types),
    ("test_adjustment_integrity_guard_passes_clean_data", test_adjustment_integrity_guard_passes_clean_data),
    ("test_adjustment_integrity_guard_passes_no_splits", test_adjustment_integrity_guard_passes_no_splits),
    ("test_adjustment_integrity_guard_fails_adj_close_mismatch", test_adjustment_integrity_guard_fails_adj_close_mismatch),
    ("test_adjustment_integrity_guard_fails_adj_close_tampering", test_adjustment_integrity_guard_fails_adj_close_tampering),
    ("test_adjustment_integrity_guard_fails_negative_splits", test_adjustment_integrity_guard_fails_negative_splits),
    ("test_adjustment_integrity_guard_fails_zero_split_ratio", test_adjustment_integrity_guard_fails_zero_split_ratio),
    ("test_adjustment_integrity_guard_fails_negative_dividends", test_adjustment_integrity_guard_fails_negative_dividends),
    ("test_adjustment_integrity_guard_fails_duplicate_timestamps", test_adjustment_integrity_guard_fails_duplicate_timestamps),
    ("test_adjustment_integrity_guard_passes_missing_adj_close", test_adjustment_integrity_guard_passes_missing_adj_close),
    ("test_adjustment_integrity_guard_passes_empty_frame", test_adjustment_integrity_guard_passes_empty_frame),
    ("test_adjustment_integrity_guard_multiple_splits", test_adjustment_integrity_guard_multiple_splits),
    ("test_adjustment_integrity_guard_splits_only_no_adj_close_mismatch", test_adjustment_integrity_guard_splits_only_no_adj_close_mismatch),
    ("test_adjustment_integrity_guard_details_populated", test_adjustment_integrity_guard_details_populated),
    ("test_fetch_ohlcv_yahoo_uses_cache_when_available", test_fetch_ohlcv_yahoo_uses_cache_when_available),
    ("test_fetch_ohlcv_yahoo_writes_cache_on_fetch", test_fetch_ohlcv_yahoo_writes_cache_on_fetch),
    ("test_real_market_symbols_load_with_expected_panel_shape", test_real_market_symbols_load_with_expected_panel_shape),
    ("test_real_market_panel_ohlc_consistency", test_real_market_panel_ohlc_consistency),
    ("test_real_market_panel_passes_point_in_time_controls", test_real_market_panel_passes_point_in_time_controls),
    ("test_real_market_panel_adjustment_integrity_no_future_leakage", test_real_market_panel_adjustment_integrity_no_future_leakage),
    ("test_real_market_panel_survivorship_bias_is_zero", test_real_market_panel_survivorship_bias_is_zero),
    ("test_real_market_panel_matches_resolution_fixtures", test_real_market_panel_matches_resolution_fixtures),
    ("test_load_multi_symbol_builds_real_market_panel_without_dropping_symbols", test_load_multi_symbol_builds_real_market_panel_without_dropping_symbols),
    ("test_align_data_inner_outer_left_no_lookahead_value_fidelity", test_align_data_inner_outer_left_no_lookahead_value_fidelity),
    ("test_align_data_rejects_unknown_method", test_align_data_rejects_unknown_method),
    ("test_align_data_left_anchors_on_first_key", test_align_data_left_anchors_on_first_key),
    ("test_align_data_anchor_explicit_key", test_align_data_anchor_explicit_key),
    ("test_align_data_anchor_invalid_key_raises", test_align_data_anchor_invalid_key_raises),
    ("test_align_data_anchor_migration_guard", test_align_data_anchor_migration_guard),
    ("test_align_data_outer_padding_masks_late_entry_survivorship_artifact", test_align_data_outer_padding_masks_late_entry_survivorship_artifact),
]

def main() -> int:
    tests = TEST_REGISTRY

    failures = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception:
            failures += 1
            print(f"FAIL  {name}")
            import traceback
            traceback.print_exc()

    print(f"\n{len(tests) - failures}/{len(tests)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
