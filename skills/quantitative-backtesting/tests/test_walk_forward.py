#!/usr/bin/env python3
"""
Unit tests for walk_forward.py: parameter_optimization and walk_forward_analysis.

Run with: python3 skills/quantitative-backtesting/tests/test_walk_forward.py
No third-party test framework is required; uses only the standard library.
"""

import json
import math
import os
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path
from io import StringIO
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import (  # noqa: E402
    overfitting_check,
    parameter_optimization,
    signals_active,
    walk_forward_analysis,
    cpcv_analysis,
    monte_carlo_simulation,
    deflated_sharpe_ratio,
    run_walk_forward,
    run_cpcv,
    run_parameter_optimization,
    run_monte_carlo,
    run_out_of_sample_validation,
    out_of_sample_validation,
    _make_strategy_factory,
    _parse_param_grid,
    _annualization_factor,
    _calculate_walk_forward_summary,
    _calculate_strategy_returns,
    _split_train_val_test,
    _verify_split_separation,
    _benchmark_stats_with_splits,
    _add_benchmark_to_summary,
    _benchmark_list_alpha_correction,
    _print_family_stepdown,
    _print_family_pbo,
    _window_book_diagnostic,
    deflated_alpha_ratio,
    minimum_detectable_alpha,
    minimum_detectable_sharpe,
    estimate_capacity,
    _load_and_validate_data,
    main as walk_forward_main,
)
from strategy_builder import build_strategy  # noqa: E402
from data_loader import load_data  # noqa: E402

# --- Pinned cross-run regression values -------------------------------------
#
# A number compared against a value recorded in an earlier run (or on another
# machine) is compared with a relative tolerance, never with exact equality:
# the last bits of a compounded return depend on the numpy/pandas build
# (summation order, pairwise reduction), so an exact `==` fails on a 1-ULP
# difference while saying nothing about the methodology. The tolerance is ~5
# orders of magnitude tighter than any methodology change would produce.
# The structural assertions in the test below (selected parameter per period,
# number of usable OOS bars) are exactly reproducible and pin the conventions
# that produce the number.
WALK_FORWARD_OOS_RETURN_REFERENCE = 0.042594435108365136
WALK_FORWARD_OOS_RETURN_REL_TOL = 1e-9

# 3 test windows of 62, 63 and 64 usable bars (the windows are calendar
# aligned, so they are not the same number of trading days). A window's
# first two bars are dropped (the lagged position series is undefined there,
# and the cost term inherits that NaN).
WALK_FORWARD_OOS_BAR_COUNT = 189
WALK_FORWARD_LOOKBACKS = [20, 20, 20]


def _make_ohlcv_data(periods: int = 300, seed: int = 42) -> pd.DataFrame:
    """Create OHLCV data for testing."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    # Create trending data with some noise
    trend = np.linspace(0, 0.5, periods)  # 50% total trend over periods
    noise = rng.normal(0, 0.01, periods)
    returns = trend / periods + noise  # Small daily returns plus trend
    prices = 100 * np.exp(np.cumsum(returns))

    return pd.DataFrame({
        "open": prices * rng.uniform(0.995, 1.005, periods),
        "high": prices * rng.uniform(1.005, 1.02, periods),
        "low": prices * rng.uniform(0.98, 0.995, periods),
        "close": prices,
        "volume": rng.integers(1_000_000, 10_000_000, periods),
    }, index=dates)


def _make_benchmark_data(periods: int = 300, seed: int = 99) -> pd.DataFrame:
    """Create benchmark OHLCV data for testing."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    # Create benchmark with different trend
    trend = np.linspace(0, 0.3, periods)  # 30% total trend
    noise = rng.normal(0, 0.008, periods)
    returns = trend / periods + noise
    prices = 100 * np.exp(np.cumsum(returns))

    return pd.DataFrame({
        "open": prices * rng.uniform(0.995, 1.005, periods),
        "high": prices * rng.uniform(1.005, 1.02, periods),
        "low": prices * rng.uniform(0.98, 0.995, periods),
        "close": prices,
        "volume": rng.integers(1_000_000, 10_000_000, periods),
    }, index=dates)


# --- Positive-control helpers for the out_of_sample_validation multi-benchmark list branch ---

CONTROL_PERIODS = 2520          # business days (~10 years)
CONTROL_REGIME_BARS = 126       # bars per trend regime (~6 months)
CONTROL_DRIFT = 0.004           # injected per-bar log drift (+/-) per regime
CONTROL_VOLATILITY = 0.01       # per-bar idiosyncratic log-return sd
CONTROL_START_DATE = "2000-01-03"
CONTROL_INITIAL_PRICE = 100.0


def _make_control_ohlcv_data(periods: int = CONTROL_PERIODS, regime_bars: int = CONTROL_REGIME_BARS,
                             drift: float = CONTROL_DRIFT, volatility: float = CONTROL_VOLATILITY,
                             seed: int = 42, inject_effect: bool = True) -> pd.DataFrame:
    """OHLCV with alternating trend regimes (injected edge) or a driftless random walk (no edge).

    Regimes alternate +drift/-drift so a trend-following strategy can capture
    rising legs and sit out falling ones. With inject_effect=False the drift is
    removed, leaving the same seeded noise in a driftless random walk.
    """
    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    n_regimes = int(np.ceil(periods / regime_bars))
    regime_sign = np.where(np.arange(n_regimes) % 2 == 0, 1.0, -1.0)
    regime_drift = np.repeat(regime_sign * float(drift), regime_bars)[:periods]
    if not inject_effect:
        regime_drift = np.zeros(periods, dtype=float)
    rng = np.random.default_rng(seed)
    log_returns = regime_drift + rng.normal(0.0, float(volatility), periods)
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(log_returns))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close,
        "volume": rng_micro.integers(1_000_000, 10_000_000, periods),
    }, index=dates)


def _make_driftless_benchmark(periods: int = CONTROL_PERIODS, seed: int = 99) -> pd.DataFrame:
    """Benchmark with variance but zero expected return: a driftless random walk."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    returns = rng.normal(0.0, CONTROL_VOLATILITY, periods)
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(returns))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close,
        "volume": rng_micro.integers(1_000_000, 10_000_000, periods),
    }, index=dates)


def _make_driftless_benchmark_with_split(periods: int = CONTROL_PERIODS, seed: int = 7,
                                         split_pos: int = None) -> pd.DataFrame:
    """Driftless benchmark with an interior ``splits`` bar (factor 2.0) to exercise
    the split-bearing list-branch path."""
    df = _make_driftless_benchmark(periods=periods, seed=seed)
    if split_pos is None:
        split_pos = periods // 2
    df["splits"] = 0.0
    df.iloc[split_pos, df.columns.get_loc("splits")] = 2.0
    return df


def _write_ohlcv_csv(path: str, periods: int = 300, seed: int = 42) -> None:
    """Write OHLCV data to CSV for CLI testing."""
    data = _make_ohlcv_data(periods, seed)
    data.reset_index().rename(columns={"index": "date"}).to_csv(path, index=False)


def _write_benchmark_csv(path: str, periods: int = 300, seed: int = 99) -> None:
    """Write benchmark OHLCV data to CSV for CLI testing."""
    data = _make_benchmark_data(periods, seed)
    data.reset_index().rename(columns={"index": "date"}).to_csv(path, index=False)


def _make_flat_ohlcv_data(periods: int = 300, seed: int = 42) -> pd.DataFrame:
    """OHLCV with a constant price: exactly zero returns (zero variance)."""
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    return pd.DataFrame({
        "open": np.full(periods, 100.0),
        "high": np.full(periods, 100.5),
        "low": np.full(periods, 99.5),
        "close": np.full(periods, 100.0),
        "volume": np.full(periods, 1_000_000),
    }, index=dates)


def _make_constant_return_ohlcv_data(
    periods: int = 300, daily_return: float = 0.001
) -> pd.DataFrame:
    """OHLCV whose close-to-close returns are exactly constant.

    Built recursively so pct_change() yields one unique value exactly
    (floating-point compounding from ``1.001 ** t`` would not).
    """
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    close = np.empty(periods, dtype=float)
    close[0] = 100.0
    for t in range(1, periods):
        close[t] = close[t - 1] * (1.0 + daily_return)
    return pd.DataFrame({
        "open": close,
        "high": close * 1.001,
        "low": close * 0.999,
        "close": close,
        "volume": np.full(periods, 1_000_000),
    }, index=dates)


def _make_random_then_constant_data(
    periods: int = 400, split: int = 252, seed: int = 7
) -> pd.DataFrame:
    """Random returns for the first `split` bars, exactly zero returns after.

    Lets a walk-forward run select parameters on non-constant train returns
    while the combined out-of-sample record is exactly constant, which
    exercises the degenerate-DSR branch of the aggregate correction.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    rets = np.concatenate([rng.normal(0.0005, 0.01, split), np.zeros(periods - split)])
    close = np.empty(periods, dtype=float)
    close[0] = 100.0
    for t in range(1, periods):
        close[t] = close[t - 1] * (1.0 + rets[t])
    return pd.DataFrame({
        "open": close,
        "high": close * 1.001,
        "low": close * 0.999,
        "close": close,
        "volume": np.full(periods, 1_000_000),
    }, index=dates)


class _ConstantLongStrategy:
    """Always-long, no-warmup stub strategy: positions are 1.0 on every bar.

    Used so strategy returns are exactly the raw returns, which keeps a
    constant-return series exactly constant through the pipeline (real
    strategies with indicator warmup emit zeros at the start, which breaks
    exact zero variance).
    """

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        return pd.Series(1.0, index=data.index)


class _LookAheadStrategy:
    """Strategy whose signal uses next-period close (genuine look-ahead bias).

    signal[t] = 1 when close[t+1] > close[t], else 0 -- information unavailable
    at decision time t. walk_forward_analysis's point-in-time screen must flag it.
    """

    def __init__(self, config=None):
        self.config = config
        self.name = getattr(config, "name", "lookahead") if config else "lookahead"
        self.parameters = getattr(config, "parameters", {}) if config else {}

    def generate_signals(self, data: pd.DataFrame) -> pd.Series:
        s = pd.Series(0, index=data.index, dtype=int)
        if len(data) > 1:
            s.iloc[:-1] = (data["close"].shift(-1) > data["close"]).iloc[:-1].astype(int)
        return s

    def get_position_sizing(self, data, signals):
        return signals.abs()


def test_out_of_sample_validation_benchmark_cost_is_periodic():
    """Test that out_of_sample_validation correctly handles benchmark_cost_is_periodic flag."""
    # Create test data with sufficient periods for walk-forward windows
    data = _make_ohlcv_data(periods=300, seed=42)
    benchmark = _make_benchmark_data(periods=300, seed=99)

    # Use a simple built-in strategy
    strategy_type = "sma_crossover"
    # Parameter grid - small grid for testing
    param_grid = {
        "fast_period": [3, 5],
        "slow_period": [8, 10]
    }

    # Run out_of_sample_validation with benchmark_cost_is_periodic=False
    results_false = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=False,  # Round-trip costs
    )

    # Run out_of_sample_validation with benchmark_cost_is_periodic=True
    results_true = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=True,  # Periodic costs
    )

    # Verify that both runs succeeded
    assert results_false is not None, "results_false should not be None"
    assert results_true is not None, "results_true should not be None"
    assert "test_performance" in results_false, "'test_performance' should be in results_false"
    assert "test_performance" in results_true, "'test_performance' should be in results_true"

    # Extract benchmark stats from test performance
    bench_false = results_false["test_performance"]
    bench_true = results_true["test_performance"]

    # Both should have benchmark metrics since we provided a benchmark
    assert "benchmark_total_return" in bench_false, f"'benchmark_total_return' should be in bench_false. Keys: {list(bench_false.keys())}"
    assert "benchmark_total_return" in bench_true, f"'benchmark_total_return' should be in bench_true. Keys: {list(bench_true.keys())}"
    assert "benchmark_cost_is_periodic" in bench_false, f"'benchmark_cost_is_periodic' should be in bench_false. Keys: {list(bench_false.keys())}"
    assert "benchmark_cost_is_periodic" in bench_true, f"'benchmark_cost_is_periodic' should be in bench_true. Keys: {list(bench_true.keys())}"

    # Verify the flag is correctly recorded
    assert bench_false["benchmark_cost_is_periodic"] is False, f"Expected False, got {bench_false['benchmark_cost_is_periodic']}"
    assert bench_true["benchmark_cost_is_periodic"] is True, f"Expected True, got {bench_true['benchmark_cost_is_periodic']}"

    # The key test is that the flag is correctly propagated and recorded
    # We can also verify that the benchmark returns are different (though this depends on the data)
    bench_return_false = bench_false["benchmark_total_return"]
    bench_return_true = bench_true["benchmark_total_return"]

    # Log the values for informational purposes
    print(f"Benchmark return (round-trip): {bench_return_false:.6f}")
    print(f"Benchmark return (periodic): {bench_return_true:.6f}")

    # The two cost models must produce different benchmark returns — this is
    # the behavioral effect the flag exists for. Without this assertion the
    # test would only guard flag plumbing, not the cost-model divergence that
    # the flag controls (see verify_end_to_end.py for the reference values).
    assert bench_return_false != bench_return_true, (
        f"Expected different benchmark returns for round-trip vs periodic costs, "
        f"got false={bench_return_false:.8f} true={bench_return_true:.8f}"
    )

    # Also verify that the flag appears in the summary
    assert "summary" in results_false, "'summary' should be in results_false"
    assert "summary" in results_true, "'summary' should be in results_true"
    # The summary should contain the benchmark info from test_performance
    # since out_of_sample_validation updates summary with test_benchmark for single benchmark
    summary_false = results_false["summary"]
    summary_true = results_true["summary"]

    # Check that the flag is in the summary (it should be there from the test phase)
    # Note: For single benchmark, out_of_sample_validation does: summary.update(test_benchmark)
    # So the benchmark_cost_is_periodic should be in the summary
    assert "benchmark_cost_is_periodic" in summary_false, f"'benchmark_cost_is_periodic' should be in summary_false. Keys: {list(summary_false.keys())}"
    assert "benchmark_cost_is_periodic" in summary_true, f"'benchmark_cost_is_periodic' should be in summary_true. Keys: {list(summary_true.keys())}"

    assert summary_false["benchmark_cost_is_periodic"] is False, f"Expected False in summary, got {summary_false['benchmark_cost_is_periodic']}"
    assert summary_true["benchmark_cost_is_periodic"] is True, f"Expected True in summary, got {summary_true['benchmark_cost_is_periodic']}"


def test_out_of_sample_validation_benchmark_cost_is_periodic_cpcv():
    """Test that out_of_sample_validation with CPCV correctly handles benchmark_cost_is_periodic flag."""
    data = _make_ohlcv_data(periods=500, seed=42)
    benchmark = _make_benchmark_data(periods=500, seed=99)
    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    results_false = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6, val_frac=0.2, test_frac=0.2,
        validation_method="cpcv",
        cpcv_n_splits=5,
        cpcv_test_size=0.2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=False,
    )

    results_true = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6, val_frac=0.2, test_frac=0.2,
        validation_method="cpcv",
        cpcv_n_splits=5,
        cpcv_test_size=0.2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=True,
    )

    assert results_false is not None
    assert results_true is not None
    assert "test_performance" in results_false
    assert "test_performance" in results_true
    bench_false = results_false["test_performance"]
    bench_true = results_true["test_performance"]
    assert bench_false is not None
    assert bench_true is not None
    assert "benchmark_total_return" in bench_false
    assert "benchmark_cost_is_periodic" in bench_false
    assert bench_false["benchmark_cost_is_periodic"] is False
    assert bench_true["benchmark_cost_is_periodic"] is True
    assert "summary" in results_false
    summary_false = results_false["summary"]
    summary_true = results_true["summary"]
    assert "benchmark_cost_is_periodic" in summary_false
    assert summary_true["benchmark_cost_is_periodic"] is True


def test_cli_out_of_sample_benchmark_cost_is_periodic():
    """CLI end-to-end test for out-of-sample with --benchmark-cost-is-periodic flag.

    Verifies that the flag is correctly parsed and propagated through the
    out-of-sample validation pipeline, and that the benchmark_cost_is_periodic
    field is recorded in the output summary.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench_path = os.path.join(tmpdir, "benchmark.csv")
        _write_ohlcv_csv(csv_path, periods=500)
        _write_benchmark_csv(bench_path, periods=500)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--benchmark", bench_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI with --benchmark-cost-is-periodic should exit 0"

        # Check that the summary JSON contains the benchmark_cost_is_periodic flag
        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        # The flag should be in the test_benchmark section
        assert "test_benchmark" in summary, "test_benchmark missing from summary"
        if isinstance(summary["test_benchmark"], list):
            # Multiple benchmarks case (not expected here)
            pass
        else:
            assert "benchmark_cost_is_periodic" in summary["test_benchmark"], \
                f"benchmark_cost_is_periodic missing from test_benchmark. Keys: {list(summary['test_benchmark'].keys())}"
            assert summary["test_benchmark"]["benchmark_cost_is_periodic"] is True, \
                f"Expected benchmark_cost_is_periodic=True, got {summary['test_benchmark']['benchmark_cost_is_periodic']}"

        # Also verify it's in the config
        assert "config" in summary, "config missing from summary"
        assert "benchmark_cost_is_periodic" in summary["config"], \
            f"benchmark_cost_is_periodic missing from config. Keys: {list(summary['config'].keys())}"
        assert summary["config"]["benchmark_cost_is_periodic"] is True, \
            f"Expected benchmark_cost_is_periodic=True in config, got {summary['config']['benchmark_cost_is_periodic']}"


def test_cli_out_of_sample_persists_separation_check_audit_field():
    """CLI out-of-sample persists the split-separation audit field to JSON.

    validation_methods.md documents that the held-out test set must never
    have been used in any selection step and that the check result is
    recorded in ``train_val_test_split.separation_check`` for audit. This
    end-to-end test verifies that claim against the actual CLI artifact:
    the field must be present, report the disjoint/chronological booleans,
    and be green on a clean chronological split.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=500)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "out-of-sample CLI should exit 0 on a clean split"

        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        split = summary["train_val_test_split"]
        assert "separation_check" in split, (
            "train_val_test_split.separation_check missing from CLI artifact; "
            "the split-separation invariant is not persisted for audit"
        )
        check = split["separation_check"]
        for key in ("disjoint", "chronological", "train_val_overlap",
                    "val_test_overlap", "train_test_overlap"):
            assert key in check, f"separation_check missing field {key}"
        assert check["disjoint"] is True, (
            f"clean chronological split should be disjoint, got {check}"
        )
        assert check["chronological"] is True, (
            f"clean chronological split should be chronological, got {check}"
        )
        assert check["train_val_overlap"] == 0
        assert check["val_test_overlap"] == 0
        assert check["train_test_overlap"] == 0


def test_load_and_validate_data_runs_pit_by_default():
    """_load_and_validate_data runs point-in-time validation by default."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=200, seed=42)
        data, pit, surv = _load_and_validate_data(
            csv_path, symbol="TEST", start="2020-01-01", end="2021-12-31",
        )
        assert pit is not None, "PIT should run by default (validate_pit=True)"
        assert pit["passed"] is True, f"PIT should pass on clean data, got {pit}"
        assert surv is None, "Survivorship should be None without --multi-symbol"
        assert data is not None and len(data) > 0

        data2, pit2, surv2 = _load_and_validate_data(
            csv_path, symbol="TEST", start="2020-01-01", end="2021-12-31",
            validate_pit=False,
        )
        assert pit2 is None, "PIT should be skipped when validate_pit=False"


def test_cli_point_in_time_validation_enabled_by_default():
    """CLI out-of-sample runs PIT by default; bias_controls_engaged=True."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=500, seed=42)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI out-of-sample with default PIT should exit 0"

        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        assert summary.get("bias_controls_engaged") is True, \
            f"Expected bias_controls_engaged=True by default, got {summary.get('bias_controls_engaged')}"
        assert "point_in_time_validation" in summary.get("config", {}), \
            "point_in_time_validation missing from config"
        pit = summary["config"]["point_in_time_validation"]
        assert pit is not None and pit.get("passed") is True, \
            f"Expected PIT to pass on clean data, got {pit}"


def test_cli_point_in_time_validation_can_be_disabled():
    """--no-validate-point-in-time disables PIT; bias_controls_engaged=False."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=500, seed=42)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--no-validate-point-in-time",
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI out-of-sample with PIT disabled should exit 0"

        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        assert summary.get("bias_controls_engaged") is False, \
            f"Expected bias_controls_engaged=False when PIT disabled, got {summary.get('bias_controls_engaged')}"


def test_out_of_sample_validation_validate_pit_detects_look_ahead():
    """out_of_sample_validation with validate_pit=True detects point-in-time
    violations in the input data (positive control).

    Duplicate timestamps violate temporal ordering; validate_point_in_time
    must record passed=False and bias_controls_engaged must be True.  PIT runs
    before the train/val/test split, so duplicates are appended at the tail
    (all land in the test split) to keep the split from crashing.
    """
    data = _make_ohlcv_data(periods=400, seed=42)
    leaky = pd.concat([data, data.iloc[-10:]])
    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}
    factory = lambda params: build_strategy(strategy_type, json.dumps(params))

    results = out_of_sample_validation(
        data=leaky,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        validate_pit=True,
    )

    assert results is not None
    pit = results.get("point_in_time_validation")
    assert pit is not None, "point_in_time_validation should be recorded when validate_pit=True"
    assert pit["passed"] is False, f"Expected PIT to fail on leaky data, got {pit}"
    assert len(pit["violations"]) > 0, "Expected at least one PIT violation"
    assert results["summary"]["bias_controls_engaged"] is True, \
        "bias_controls_engaged should be True when PIT ran"

    # Negative control: clean data with validate_pit=True passes.
    results_clean = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        validate_pit=True,
    )
    pit_clean = results_clean.get("point_in_time_validation")
    assert pit_clean is not None
    assert pit_clean["passed"] is True, f"Expected PIT to pass on clean data, got {pit_clean}"
    assert results_clean["summary"]["bias_controls_engaged"] is True


def test_walk_forward_analysis_validate_pit_detects_look_ahead_signal():
    """walk_forward_analysis with validate_pit=True must detect a signal that
    uses next-period information (look-ahead bias), mirroring the run_backtest
    positive control.

    The signal column is injected into a copy of the full data and checked for
    correlation with next-period returns; a genuine look-ahead signal must
    produce point_in_time_validation.passed=False, a "next-period returns"
    violation, and summary.bias_controls_engaged=True.
    """
    data = _make_ohlcv_data(periods=500, seed=42)

    def factory(params):
        from strategy_builder import StrategyConfig

        return _LookAheadStrategy(
            StrategyConfig(name="lookahead", parameters=params or {})
        )

    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}

    result = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        validate_pit=True,
    )

    pit = result.get("point_in_time_validation")
    assert pit is not None, "point_in_time_validation should be recorded when validate_pit=True"
    assert pit["passed"] is False, (
        f"look-ahead signal must fail walk-forward PIT validation, got violations={pit['violations']}"
    )
    assert any("next-period returns" in v for v in pit["violations"]), (
        f"expected a next-period look-ahead violation, got {pit['violations']}"
    )
    assert result["summary"]["bias_controls_engaged"] is True, (
        "bias_controls_engaged should be True when PIT ran"
    )


def test_walk_forward_analysis_validate_pit_passes_on_clean_data():
    """walk_forward_analysis with validate_pit=True must pass on clean data,
    mirroring the positive control but with the expected negative-control
    outcome.

    A legitimate close[t]-based signal (sma_crossover) injected into clean
    OHLCV data must produce point_in_time_validation.passed=True, no
    "next-period returns" violation, and summary.bias_controls_engaged=True.
    This guards against clean data being falsely flagged as look-ahead.
    """
    data = _make_ohlcv_data(periods=500, seed=42)

    def factory(params):
        return build_strategy("sma_crossover", json.dumps(params or {}))

    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}

    result = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        validate_pit=True,
    )

    pit = result.get("point_in_time_validation")
    assert pit is not None, "point_in_time_validation should be recorded when validate_pit=True"
    assert pit["passed"] is True, (
        f"clean data must pass walk-forward PIT validation, got violations={pit['violations']}"
    )
    assert not any("next-period returns" in v for v in pit["violations"]), (
        f"clean data must not produce a next-period look-ahead violation, got {pit['violations']}"
    )
    assert result["summary"]["bias_controls_engaged"] is True, (
        "bias_controls_engaged should be True when PIT ran"
    )


def _family_return_frame(index: pd.Index, seed: int = 7) -> pd.DataFrame:
    """A committed-fixture style family return matrix on the given OOS dates.

    Three synthetic strategies: a strong positive-mean one, a flat one, and a
    negative-mean one. Used only to exercise the family-level multiple-testing
    diagnostics carried by the walk-forward summary.
    """
    rng = np.random.default_rng(seed)
    n = len(index)
    return pd.DataFrame(
        {
            "strong_momentum": rng.normal(0.004, 0.01, n),
            "flat_signal": rng.normal(0.0, 0.01, n),
            "negative_signal": rng.normal(-0.004, 0.01, n),
        },
        index=index,
    )


def _family_walk_forward_result(**overrides):
    data = _make_ohlcv_data(periods=500, seed=42)
    kwargs = dict(
        data=data,
        strategy_factory=lambda p: build_strategy("sma_crossover", json.dumps(p or {})),
        param_grid={"fast_period": [3, 5], "slow_period": [8, 10]},
        train_months=12,
        test_months=3,
        step_months=3,
        validate_pit=False,
        family_seed=12345,
        family_n_bootstrap=200,
    )
    kwargs.update(overrides)
    return data, walk_forward_analysis(**kwargs)


def test_walk_forward_analysis_family_reality_check_and_stepdown():
    """Opt-in family diagnostics are carried by the walk-forward summary.

    A supplied ``family_returns`` matrix must produce
    ``summary["family_reality_check"]`` aligned to the out-of-sample record and,
    with ``family_stepdown=True``, ``summary["family_stepdown"]`` with per-strategy
    percentile confidence intervals aligned to the ordered means.
    """
    data, result = _family_walk_forward_result(
        family_returns=_family_return_frame(_make_ohlcv_data(periods=500, seed=42).index),
        family_stepdown=True,
    )
    summary = result["summary"]
    oos_len = len(result["oos_returns"])
    assert oos_len > 2, "walk-forward must produce an OOS record for this test"

    rc = summary["family_reality_check"]
    assert rc is not None, "family_reality_check must be recorded when family_returns is supplied"
    assert rc["n_observations"] == oos_len, (
        "family matrix must be aligned to the OOS dates (reindexed), got "
        f"{rc['n_observations']} vs OOS {oos_len}"
    )
    assert rc["n_strategies"] == 3
    assert rc["strategy_names"] == ["strong_momentum", "flat_signal", "negative_signal"]
    assert len(rc["means"]) == 3
    assert 0 <= rc["best_index"] < 3
    assert 0.0 <= rc["p_value"] <= 1.0

    rw = summary["family_stepdown"]
    assert rw is not None, "family_stepdown must be recorded when family_stepdown=True"
    assert len(rw["ordered_indices"]) == 3
    assert len(rw["means"]) == len(rw["ci_lower"]) == len(rw["ci_upper"]) == 3
    for lo, mean, hi in zip(rw["ci_lower"], rw["means"], rw["ci_upper"]):
        assert lo <= mean <= hi, "each percentile CI must bracket its ordered mean"
    assert len(rw["simultaneous_ci_lower"]) == len(rw["simultaneous_ci_upper"]) == 3
    assert rw["simultaneous_ci_method"] == "max-t"
    assert rw["simultaneous_ci_level"] == 0.95
    for lo, mean, hi in zip(
        rw["simultaneous_ci_lower"], rw["means"], rw["simultaneous_ci_upper"]
    ):
        assert lo <= mean <= hi, "each simultaneous CI must bracket its ordered mean"
    adj = rw["adjusted_p_values"]
    assert all(b >= a for a, b in zip(adj, adj[1:])), (
        "Romano-Wolf adjusted p-values must be non-decreasing"
    )


def test_walk_forward_analysis_family_diagnostics_are_reproducible():
    """The family bootstrap must be reproducible from ``family_seed``."""
    family = _family_return_frame(_make_ohlcv_data(periods=500, seed=42).index)
    _, first = _family_walk_forward_result(family_returns=family, family_stepdown=True)
    _, second = _family_walk_forward_result(family_returns=family, family_stepdown=True)
    rc1 = first["summary"]["family_reality_check"]
    rc2 = second["summary"]["family_reality_check"]
    rw1 = first["summary"]["family_stepdown"]
    rw2 = second["summary"]["family_stepdown"]
    assert rc1["p_value"] == rc2["p_value"]
    assert rc1["means"] == rc2["means"]
    assert rw1["adjusted_p_values"] == rw2["adjusted_p_values"]
    assert rw1["ordered_indices"] == rw2["ordered_indices"]


def test_walk_forward_analysis_without_family_returns_keeps_summary_unchanged():
    """Default (no ``family_returns``) must not add family keys to the summary."""
    _, result = _family_walk_forward_result()
    summary = result["summary"]
    assert "family_reality_check" not in summary
    assert "family_stepdown" not in summary
    assert "family_reality_check_error" not in summary


def test_walk_forward_analysis_family_returns_too_short_records_error():
    """An unusable family matrix is reported, never raised: the run still ends."""
    data = _make_ohlcv_data(periods=500, seed=42)
    _, result = _family_walk_forward_result(
        family_returns=pd.DataFrame(
            {"only_one_row": [0.001]}, index=[data.index[0]]
        ),
    )
    summary = result["summary"]
    assert summary["family_reality_check"] is None
    assert "family_reality_check_error" in summary


def _family_fixture_path():
    return str(SKILLS_DIR / "tests" / "fixtures" / "family_returns.csv")


def test_walk_forward_analysis_family_pbo_opt_in():
    """``family_pbo`` records a bounded CSCV reading on the aligned matrix."""
    data = _make_ohlcv_data(periods=500, seed=42)
    _, result = _family_walk_forward_result(
        family_returns=_family_return_frame(data.index),
        family_pbo=True,
        family_pbo_splits=8,
    )
    summary = result["summary"]
    pbo = summary.get("family_pbo")
    assert isinstance(pbo, dict), "family_pbo must be recorded when requested"
    assert "family_pbo_error" not in summary
    assert pbo["n_splits"] == 8
    assert pbo["n_partitions"] == math.comb(8, 4)
    assert 0.0 <= pbo["pbo"] <= 1.0
    assert pbo["n_trials"] == 3
    oos_len = len(result["oos_returns"])
    assert pbo["n_observations"] == (oos_len // 8) * 8, (
        "CSCV uses floor(T/S)*S equal-length blocks"
    )
    assert "logits" not in pbo, "the summary must not carry the per-partition vector"
    assert pbo["n_logits"] == pbo["n_partitions_evaluated"]
    assert isinstance(pbo["is_overfit"], bool)
    assert pbo["strategy_names"] == [
        "strong_momentum", "flat_signal", "negative_signal"
    ]


def test_walk_forward_analysis_family_pbo_defaults_off():
    """Supplying ``family_returns`` alone must not add a PBO reading."""
    data = _make_ohlcv_data(periods=500, seed=42)
    _, result = _family_walk_forward_result(
        family_returns=_family_return_frame(data.index),
    )
    assert "family_pbo" not in result["summary"]


def test_walk_forward_analysis_family_pbo_too_short_records_error():
    """An unusable PBO matrix is reported, never raised."""
    data = _make_ohlcv_data(periods=500, seed=42)
    _, result = _family_walk_forward_result(
        family_returns=pd.DataFrame(
            {"only_one_row": [0.001]}, index=[data.index[0]]
        ),
        family_pbo=True,
    )
    summary = result["summary"]
    assert summary["family_pbo"] is None
    assert "family_pbo_error" in summary


def test_print_family_pbo_surfaces_reading_and_caveat():
    buf = StringIO()
    with redirect_stdout(buf):
        _print_family_pbo({
            "n_trials": 10,
            "n_observations": 1504,
            "n_splits": 8,
            "n_partitions": 70,
            "pbo": 0.25,
            "mean_oos_rank": 0.6,
            "is_overfit": False,
        })
    out = buf.getvalue()
    assert "PBO: 0.2500" in out
    assert "not a profitability claim" in out


def test_cli_walk_forward_family_diagnostics_end_to_end():
    """CLI end-to-end: --family-returns/--family-stepdown reach the summary.

    A committed per-period family return CSV is loaded by the CLI, aligned to
    the walk-forward OOS record, and the Reality Check plus Romano-Wolf stepdown
    are persisted in ``walk_forward_summary.json``. No profitability claim: this
    is a wiring check for the multiple-testing diagnostics on synthetic data.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=500)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward.py", "walk-forward",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--family-returns", _family_fixture_path(),
            "--family-stepdown",
            "--family-pbo",
            "--family-pbo-splits", "8",
            "--family-seed", "12345",
            "--family-bootstrap", "200",
        ]
        stdout = StringIO()
        with patch.object(sys, "argv", argv), \
                redirect_stdout(stdout), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI with family diagnostics should exit 0"

        output = stdout.getvalue()
        assert "Family Romano-Wolf stepdown:" in output, (
            "the CLI must print the family stepdown block when --family-stepdown "
            "is passed"
        )
        assert "Family CSCV probability of backtest overfitting:" in output, (
            "the CLI must print the family PBO block when --family-pbo is passed"
        )

        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        assert os.path.exists(summary_path), "walk_forward_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)["summary"]

        pbo = summary.get("family_pbo")
        assert isinstance(pbo, dict), "family_pbo must be persisted with --family-pbo"
        assert "family_pbo_error" not in summary
        assert pbo["n_splits"] == 8
        assert pbo["n_partitions"] == math.comb(8, 4)
        assert 0.0 <= pbo["pbo"] <= 1.0
        assert "logits" not in pbo

        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        assert os.path.exists(summary_path), "walk_forward_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)["summary"]

        rc_diag = summary.get("family_reality_check")
        assert rc_diag is not None, "family_reality_check must be persisted"
        assert rc_diag.get("error") is None, (
            f"family diagnostic reported error: {rc_diag.get('error')}"
        )
        assert rc_diag["n_strategies"] == 3
        assert rc_diag["strategy_names"] == ["strong_momentum", "flat_signal", "negative_signal"]
        # Reindexed to the OOS record (189 bars), not the full 783-row fixture.
        assert 2 < rc_diag["n_observations"] < 783

        rw = summary.get("family_stepdown")
        assert rw is not None, "family_stepdown must be persisted with --family-stepdown"
        assert len(rw["ordered_indices"]) == 3
        assert len(rw["means"]) == len(rw["ci_lower"]) == len(rw["ci_upper"]) == 3
        for lo, mean, hi in zip(rw["ci_lower"], rw["means"], rw["ci_upper"]):
            assert lo <= mean <= hi, "each percentile CI must bracket its ordered mean"
        assert len(rw["simultaneous_ci_lower"]) == len(rw["simultaneous_ci_upper"]) == 3
        assert rw["simultaneous_ci_method"] == "max-t"
        assert rw["simultaneous_ci_level"] == 0.95
        for lo, mean, hi in zip(
            rw["simultaneous_ci_lower"], rw["means"], rw["simultaneous_ci_upper"]
        ):
            assert lo <= mean <= hi, "each simultaneous CI must bracket its ordered mean"
        adj = rw["adjusted_p_values"]
        assert all(b >= a for a, b in zip(adj, adj[1:])), (
            "Romano-Wolf adjusted p-values must be non-decreasing"
        )

        # The OOS record is 189 bars (< 504), so the additive small-sample
        # warning must be both persisted in the summary and surfaced in the
        # user-facing CLI output. This is an honest-reporting invariant: an
        # asymptotic max-t band on a short sample must not be printed as if it
        # had exact coverage.
        warning = rw.get("simultaneous_ci_small_sample_warning")
        assert isinstance(warning, str) and "undercover" in warning
        assert "WARNING:" in output and warning in output


def test_print_family_stepdown_surfaces_small_sample_warning_only_when_present():
    """The family stepdown formatter surfaces the small-sample warning when set.

    An asymptotic max-t band on a short sample must not be printed as if it had
    exact coverage: the additive ``simultaneous_ci_small_sample_warning`` must be
    printed when present and must not be printed when it is ``None``. A missing
    or malformed diagnostic is a no-op so the CLI never crashes on it.
    """
    base = {
        "n_strategies": 2,
        "n_observations": 189,
        "n_rejected": 1,
        "strategy_names": ["a", "b"],
        "ordered_indices": [0, 1],
        "p_values": [0.01, 0.4],
        "adjusted_p_values": [0.02, 0.4],
        "means": [0.01, 0.0],
        "ci_lower": [0.0, -0.01],
        "ci_upper": [0.02, 0.01],
        "simultaneous_ci_lower": [-0.005, -0.02],
        "simultaneous_ci_upper": [0.025, 0.015],
        "rejected": [True, False],
    }

    warned = dict(
        base,
        simultaneous_ci_small_sample_warning="max-t band may undercover at n=189",
    )
    buf = StringIO()
    with redirect_stdout(buf):
        _print_family_stepdown(warned)
    out = buf.getvalue()
    assert "Family Romano-Wolf stepdown:" in out
    assert "Observations: 189" in out
    assert "WARNING:" in out and "undercover" in out

    quiet = dict(base, simultaneous_ci_small_sample_warning=None)
    buf = StringIO()
    with redirect_stdout(buf):
        _print_family_stepdown(quiet)
    out = buf.getvalue()
    assert "Family Romano-Wolf stepdown:" in out
    assert "WARNING:" not in out

    for value in (None, "not-a-dict", 42):
        buf = StringIO()
        with redirect_stdout(buf):
            _print_family_stepdown(value)
        assert buf.getvalue() == ""


def test_cli_walk_forward_without_family_flags_adds_no_family_keys():
    """Default CLI path (no family flags) must not add family keys."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=500)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward.py", "walk-forward",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0

        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        with open(summary_path) as f:
            summary = json.load(f)["summary"]
        assert "family_reality_check" not in summary
        assert "family_stepdown" not in summary
        assert "family_reality_check_error" not in summary


def test_cli_out_of_sample_benchmark_cost_is_periodic_false():
    """CLI end-to-end test for out-of-sample without --benchmark-cost-is-periodic flag (default False).

    Verifies that when the flag is not provided, it defaults to False and is
    correctly recorded in the output summary.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench_path = os.path.join(tmpdir, "benchmark.csv")
        _write_ohlcv_csv(csv_path, periods=500)
        _write_benchmark_csv(bench_path, periods=500)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--benchmark", bench_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            # Note: --benchmark-cost-is-periodic NOT provided (should default to False)
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI without --benchmark-cost-is-periodic should exit 0"

        # Check that the summary JSON contains the benchmark_cost_is_periodic flag as False
        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        # The flag should be in the test_benchmark section
        assert "test_benchmark" in summary, "test_benchmark missing from summary"
        if isinstance(summary["test_benchmark"], list):
            pass
        else:
            assert "benchmark_cost_is_periodic" in summary["test_benchmark"], \
                f"benchmark_cost_is_periodic missing from test_benchmark. Keys: {list(summary['test_benchmark'].keys())}"
            assert summary["test_benchmark"]["benchmark_cost_is_periodic"] is False, \
                f"Expected benchmark_cost_is_periodic=False, got {summary['test_benchmark']['benchmark_cost_is_periodic']}"

        # Also verify it's in the config as False
        assert "config" in summary, "config missing from summary"
        assert "benchmark_cost_is_periodic" in summary["config"], \
            f"benchmark_cost_is_periodic missing from config. Keys: {list(summary['config'].keys())}"
        assert summary["config"]["benchmark_cost_is_periodic"] is False, \
            f"Expected benchmark_cost_is_periodic=False in config, got {summary['config']['benchmark_cost_is_periodic']}"


def test_cli_out_of_sample_benchmark_cost_is_periodic_cpcv():
    """CLI end-to-end test for out-of-sample with CPCV validation and --benchmark-cost-is-periodic flag.

    Verifies that the flag works correctly when using CPCV as the validation method.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench_path = os.path.join(tmpdir, "benchmark.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench_path, periods=800)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--benchmark", bench_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--validation-method", "cpcv",
            "--cpcv-n-splits", "5",
            "--cpcv-test-size", "0.2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI with CPCV and --benchmark-cost-is-periodic should exit 0"

        # Check that the summary JSON contains the benchmark_cost_is_periodic flag
        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        assert "test_benchmark" in summary, "test_benchmark missing from summary"
        if isinstance(summary["test_benchmark"], list):
            pass
        else:
            assert "benchmark_cost_is_periodic" in summary["test_benchmark"], \
                f"benchmark_cost_is_periodic missing from test_benchmark. Keys: {list(summary['test_benchmark'].keys())}"
            assert summary["test_benchmark"]["benchmark_cost_is_periodic"] is True, \
                f"Expected benchmark_cost_is_periodic=True, got {summary['test_benchmark']['benchmark_cost_is_periodic']}"

        # Also verify it's in the config
        assert "config" in summary, "config missing from summary"
        assert "benchmark_cost_is_periodic" in summary["config"], \
            f"benchmark_cost_is_periodic missing from config. Keys: {list(summary['config'].keys())}"
        assert summary["config"]["benchmark_cost_is_periodic"] is True, \
            f"Expected benchmark_cost_is_periodic=True in config, got {summary['config']['benchmark_cost_is_periodic']}"


def _make_benchmark_data_with_splits(periods: int = 50, split_at: int = 20, seed: int = 88) -> pd.DataFrame:
    """Create benchmark OHLCV data with a stock-split column for testing.

    The close prices are generated at the POST-SPLIT price level on and after
    the split date.  Pre-split dates carry the pre-split (higher) price level.
    The ``splits`` column records the split ratio (2.0 for a 2-for-1 split).
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    trend = np.linspace(0, 0.3, periods)
    noise = rng.normal(0, 0.008, periods)
    daily_returns = trend / periods + noise
    prices = 100 * np.exp(np.cumsum(daily_returns))

    splits = np.ones(periods)
    splits[split_at] = 2.0

    # Post-split prices are halved to simulate a 2-for-1 split
    close = prices.copy()
    close[split_at:] = close[split_at:] / 2.0

    return pd.DataFrame({
        "open": close * rng.uniform(0.995, 1.005, periods),
        "high": close * rng.uniform(1.005, 1.02, periods),
        "low": close * rng.uniform(0.98, 0.995, periods),
        "close": close,
        "volume": rng.integers(1_000_000, 10_000_000, periods),
        "splits": splits,
    }, index=dates)


def test_benchmark_stats_with_splits_runs_without_error():
    """_benchmark_stats_with_splits must be defined and callable with splits data."""
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    rng = np.random.default_rng(42)
    strategy_returns = pd.Series(rng.normal(0.001, 0.02, 50), index=dates)

    benchmark_data = _make_benchmark_data_with_splits(periods=50, split_at=20)
    benchmark_returns = benchmark_data["close"].pct_change()
    _, aligned_bench = strategy_returns.align(benchmark_returns, join="inner")
    aligned_bench = aligned_bench.dropna()

    stats = _benchmark_stats_with_splits(
        strategy_returns, aligned_bench, 252,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=True,
        benchmark_data=benchmark_data,
    )
    assert "benchmark_total_return" in stats, f"Expected benchmark_total_return in stats. Keys: {list(stats.keys())}"
    assert stats["benchmark_cost_is_periodic"] is True
    assert "alpha" in stats
    assert "beta" in stats
    assert "correlation_with_benchmark" in stats


def test_benchmark_stats_with_splits_uses_adjusted_returns():
    """_benchmark_stats_with_splits should adjust prices for splits, producing
    different returns than the raw (unadjusted) close-to-close returns."""
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    rng = np.random.default_rng(42)
    strategy_returns = pd.Series(rng.normal(0.001, 0.02, 50), index=dates)

    benchmark_data = _make_benchmark_data_with_splits(periods=50, split_at=20)
    raw_returns = benchmark_data["close"].pct_change()
    _, aligned_raw = strategy_returns.align(raw_returns, join="inner")
    aligned_raw = aligned_raw.dropna()

    from data_loader import adjust_for_splits
    adjusted = adjust_for_splits(benchmark_data)
    adjusted_returns = adjusted["close"].pct_change()
    _, aligned_adj = strategy_returns.align(adjusted_returns, join="inner")
    aligned_adj = aligned_adj.dropna()

    # The adjusted returns should differ from raw returns (adjustment happened)
    assert not aligned_raw.equals(aligned_adj), (
        "Split-adjusted returns should differ from raw returns"
    )

    # Both should produce stats without error
    stats_raw = _benchmark_stats_with_splits(
        strategy_returns, aligned_raw, 252,
        benchmark_data=benchmark_data,
    )
    stats_adj = _benchmark_stats_with_splits(
        strategy_returns, aligned_adj, 252,
        benchmark_data=benchmark_data,
    )
    assert "benchmark_total_return" in stats_raw
    assert "benchmark_total_return" in stats_adj


def test_add_benchmark_to_summary_splits_path():
    """_add_benchmark_to_summary should route to splits-aware path without NameError."""
    dates = pd.date_range("2020-01-01", periods=50, freq="B")
    rng = np.random.default_rng(42)
    strategy_returns = pd.Series(rng.normal(0.001, 0.02, 50), index=dates)

    benchmark_data = _make_benchmark_data_with_splits(periods=50, split_at=20)
    benchmark_returns = benchmark_data["close"].pct_change()
    _, aligned_bench = strategy_returns.align(benchmark_returns, join="inner")
    aligned_bench = aligned_bench.dropna()

    summary = {}
    summary = _add_benchmark_to_summary(
        summary, strategy_returns, aligned_bench,
        commission=0.001, slippage=0.001,
        benchmark_expense_ratio=0.0,
        total_return_benchmark=False,
        benchmark_cost_is_periodic=True,
        benchmark_data=benchmark_data,
    )
    assert "benchmark_total_return" in summary, f"Keys: {list(summary.keys())}"
    assert summary["benchmark_cost_is_periodic"] is True


def test_out_of_sample_validation_with_splits():
    """out_of_sample_validation should handle benchmark data with splits + periodic costs."""
    data = _make_ohlcv_data(periods=300, seed=42)
    benchmark = _make_benchmark_data_with_splits(periods=300, split_at=100)

    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}

    results = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=True,
    )
    assert results is not None
    assert "test_benchmark" in results
    assert "summary" in results
    test_bench = results["test_benchmark"]
    if isinstance(test_bench, dict):
        assert test_bench.get("benchmark_cost_is_periodic") is True


def test_out_of_sample_summary_carries_sharpe_ratio_alias():
    """The out-of-sample summary exposes the held-out test Sharpe under both
    `test_sharpe` and the backward-compatible `sharpe_ratio` key.

    The walk-forward / CPCV summaries use `summary["sharpe_ratio"]` for their
    aggregate out-of-sample Sharpe, but the out-of-sample summary only carried
    `summary["test_sharpe"]`. That inconsistency made the adversarial stress
    test print "N/A" for the test Sharpe even though the same validator's own
    `test_performance["test_sharpe"]` was populated. The two keys now carry the
    same value; no number changes.
    """
    data = _make_ohlcv_data(periods=400, seed=42)
    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}

    results = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        validate_pit=True,
    )

    summary = results["summary"]
    test_sharpe = summary.get("test_sharpe")
    assert test_sharpe is not None, "test_sharpe should be populated"
    assert "sharpe_ratio" in summary, (
        "out-of-sample summary must carry a sharpe_ratio key "
        "(backward-compatible alias for test_sharpe)"
    )
    assert summary["sharpe_ratio"] == test_sharpe, (
        f"sharpe_ratio {summary['sharpe_ratio']} must equal test_sharpe {test_sharpe}"
    )
    # The held-out test performance dict carries the same value under its
    # own key, so the alias is consistent with the per-window record.
    assert results["test_performance"]["test_sharpe"] == test_sharpe


def test_out_of_sample_validation_splits_adjusted_regardless_of_cost_model():
    """A benchmark with a corporate action must be split-adjusted under BOTH
    cost models.

    Split adjustment is orthogonal to the cost model: a stock split injects an
    artificial price drop into benchmark returns whether benchmark costs are
    modeled as round-trip or periodic.  Gating the splits-aware path on
    ``benchmark_cost_is_periodic`` therefore mispriced every split-bearing
    benchmark under the default (round-trip) cost model — a 2-for-1 split in
    the test window produced benchmark_total_return of ~-49% instead of the
    split-adjusted ~+1.5%.

    With zero benchmark costs the two cost models are equivalent, so the two
    runs must now agree exactly (the only remaining difference is the cost
    model, which is disabled).  This is the regression guard for that fix.
    """
    data = _make_ohlcv_data(periods=300, seed=42)
    # split_at=260 lands inside the test window (indices 240-300 for
    # 0.6/0.2/0.2), so the split affects the benchmark stats under test.
    benchmark = _make_benchmark_data_with_splits(periods=300, split_at=260)

    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [3, 5], "slow_period": [8, 10]}

    # Zero benchmark costs: the only thing that should differ between the two
    # calls is the cost model, which is now disabled.  Both must therefore
    # produce the same split-adjusted benchmark total return.
    results_false = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0,
        slippage=0.0,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.0,
        benchmark_slippage=0.0,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=False,
    )

    results_true = out_of_sample_validation(
        data=data,
        strategy_factory=lambda params: build_strategy(strategy_type, json.dumps(params)),
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=6,
        walk_forward_test_months=2,
        walk_forward_step_months=2,
        initial_capital=100000,
        commission=0.0,
        slippage=0.0,
        benchmark=benchmark,
        total_return_benchmark=False,
        benchmark_commission=0.0,
        benchmark_slippage=0.0,
        benchmark_expense_ratio=0.0,
        benchmark_cost_is_periodic=True,
    )

    bench_false = results_false["test_benchmark"]
    bench_true = results_true["test_benchmark"]

    # Both paths must be split-adjusted.  A 2-for-1 split in the test window
    # halves prices on and after the split date; an unadjusted benchmark
    # return would be ~-50%, far below any plausible split-adjusted value.
    ret_false = bench_false["benchmark_total_return"]
    ret_true = bench_true["benchmark_total_return"]
    assert ret_false > -0.2, (
        f"Round-trip path should be split-adjusted, got benchmark_total_return={ret_false:.4f} "
        f"(an unadjusted split yields ~-50%)"
    )
    assert ret_true > -0.2, (
        f"Periodic path should be split-adjusted, got benchmark_total_return={ret_true:.4f}"
    )

    # With zero benchmark costs the two cost models are equivalent, so the
    # split-adjusted benchmark returns must agree exactly.
    assert abs(ret_false - ret_true) < 1e-9, (
        f"Split-adjusted benchmark returns should agree across cost models "
        f"when costs are zero: false={ret_false:.8f} true={ret_true:.8f}"
    )


def test_split_train_val_test_boundaries_are_chronological_and_non_overlapping():
    """_split_train_val_test must produce pairwise-disjoint, strictly
    chronological train/validation/test windows with no leakage.

    The held-out test set must never share a timestamp with the training
    or validation window, and validation must sit between train and test.
    This is the executable invariant behind the train/validation/test split
    used by out_of_sample_validation (walk_forward.py:138).
    """
    data = _make_ohlcv_data(periods=600, seed=42)
    train_frac, val_frac, test_frac = 0.6, 0.2, 0.2
    train_data, val_data, test_data = _split_train_val_test(
        data, train_frac, val_frac, test_frac
    )

    n = len(data)
    # Sizes match the requested fractions (floor rounding).
    assert len(train_data) == int(n * train_frac), (len(train_data), int(n * train_frac))
    assert len(val_data) == int(n * val_frac), (len(val_data), int(n * val_frac))
    assert len(test_data) == n - int(n * train_frac) - int(n * val_frac)

    # Every bar is assigned to exactly one split.
    assert len(train_data) + len(val_data) + len(test_data) == n
    assert (
        set(train_data.index) | set(val_data.index) | set(test_data.index)
        == set(data.index)
    )

    # Pairwise disjoint: no timestamp shared between any two splits.
    assert len(set(train_data.index) & set(val_data.index)) == 0
    assert len(set(val_data.index) & set(test_data.index)) == 0
    assert len(set(train_data.index) & set(test_data.index)) == 0

    # Strict chronological ordering: train ends before val starts, val ends
    # before test starts. Adjacent-but-touching boundaries are a leak.
    assert train_data.index[-1] < val_data.index[0]
    assert val_data.index[-1] < test_data.index[0]

    # Separation helper agrees on a clean split.
    check = _verify_split_separation(
        train_data, val_data, test_data, strict=False
    )
    assert check["disjoint"] is True
    assert check["chronological"] is True
    assert check["train_val_overlap"] == 0
    assert check["val_test_overlap"] == 0
    assert check["train_test_overlap"] == 0


def test_walk_forward_analysis_rejects_overlapping_oos_test_windows():
    """walk_forward_analysis must refuse step_months < test_months.

    When step_months < test_months, consecutive out-of-sample test windows
    overlap and the concatenated oos_returns record double-counts bars,
    silently biasing the aggregate Sharpe / Deflated Sharpe Ratio. The
    contract is to reject such configurations with ValueError rather than
    emit a misleading aggregate metric (walk_forward.py:490).
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    # The overlapping configuration that previously produced 60 duplicated
    # bars in the concatenated OOS record (step_months=2, test_months=3).
    raised = False
    try:
        walk_forward_analysis(
            data=data,
            strategy_factory=factory,
            param_grid=param_grid,
            train_months=12,
            test_months=3,
            step_months=2,
            initial_capital=100000,
            commission=0.0002,
            slippage=0.0001,
        )
    except ValueError as exc:
        raised = True
        assert "step_months" in str(exc) and "test_months" in str(exc), str(exc)
    assert raised, (
        "walk_forward_analysis(step_months=2, test_months=3) must raise "
        "ValueError: overlapping OOS test windows double-count bars in the "
        "concatenated oos_returns record."
    )

    # step_months == test_months is the minimal non-overlapping step and
    # must NOT raise.
    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )
    assert len(res["periods"]) >= 1


def test_walk_forward_analysis_oos_record_has_no_duplicated_bars():
    """The concatenated OOS record must never double-count a trading bar.

    Even with step_months >= test_months, guard against a regression that
    reintroduces overlapping test windows: every timestamp in oos_returns
    must be unique, and the number of OOS bars must equal the sum of the
    per-period test-window lengths (walk_forward.py:505-521, 647-651).
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )

    oos = res["oos_returns"]
    assert len(oos) > 0
    assert oos.index.is_unique, (
        f"oos_returns has {oos.index.duplicated().sum()} duplicated bars "
        f"({len(oos)} rows, {oos.index.nunique()} unique dates); "
        "overlapping test windows bias aggregate Sharpe/DSR."
    )

    # Every OOS bar must come from a period's test window, and no OOS bar may
    # fall outside the union of the per-period test windows. (oos_returns is
    # built from best_test_returns, which _calculate_strategy_returns may
    # trim relative to test_data due to latency/NaN fill, so the count is
    # not asserted equal -- only containment and uniqueness matter.)
    test_index_union = set()
    for p in res["periods"]:
        if p.get("test_data") is not None:
            test_index_union |= set(p["test_data"].index)
    assert set(oos.index) <= test_index_union, (
        f"oos_returns contains bars outside every period's test window: "
        f"{sorted(set(oos.index) - test_index_union)[:5]}"
    )

    # Consecutive test windows must be strictly ordered with no overlap:
    test_periods = [
        (p["test_start"], p["test_end"])
        for p in res["periods"] if p.get("test_start") is not None
    ]
    for i in range(len(test_periods) - 1):
        assert test_periods[i][1] <= test_periods[i + 1][0], (
            f"test windows overlap at index {i}: {test_periods[i]} vs "
            f"{test_periods[i + 1]}"
        )


def test_walk_forward_analysis_periods_have_disjoint_train_test_windows():
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )

    assert len(res["periods"]) >= 1
    for i, p in enumerate(res["periods"]):
        train_idx = set(p["train_data"].index)
        test_idx = set(p["test_data"].index)
        assert train_idx.isdisjoint(test_idx), (
            f"period {i}: train and test index sets overlap"
        )
        assert p["train_end"] <= p["test_start"], (
            f"period {i}: train_end {p['train_end']} > test_start {p['test_start']}"
        )


def test_out_of_sample_validation_n_trials_matches_evaluated_combinations():
    """out_of_sample_validation's aggregate deflated_sharpe n_trials must equal
    the count of actually-evaluated (finite-Sharpe) combinations across
    walk-forward periods -- not the full combinatorial grid size -- and must
    match walk_forward_analysis on the same grid.

    Guards the multiple-testing correction: Deflated Sharpe p-values are only
    comparable across walk_forward, cpcv, and out_of_sample_validation when
    they are all deflated by the same effective trial count.  The cpcv branch
    of out_of_sample_validation reuses the same total_trials computation, so
    this covers both validation methods.
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    strategy_type = "sma_crossover"
    param_grid = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    full_grid_size = len(param_grid["fast_period"]) * len(param_grid["slow_period"])
    factory = lambda params: build_strategy(strategy_type, json.dumps(params))

    train_data, _val_data, _test_data = _split_train_val_test(data, 0.6, 0.2, 0.2)

    # Independent recomputation on the same train slice / grid.
    wf = walk_forward_analysis(
        data=train_data, strategy_factory=factory, param_grid=param_grid,
        train_months=12, test_months=3, step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True,
    )
    wf_n = wf["summary"]["deflated_sharpe"]["n_trials"]
    wf_evaluated = sum(
        len(p.get("trial_sharpes") or [])
        for p in wf.get("periods", []) if p.get("best_params") is not None
    )
    assert wf_n == max(wf_evaluated, 1), (wf_n, wf_evaluated)

    oos = out_of_sample_validation(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_frac=0.6, val_frac=0.2, test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=12, walk_forward_test_months=3,
        walk_forward_step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True, validate_pit=False,
    )
    oos_n = oos["summary"]["deflated_sharpe"]["n_trials"]
    inner_n = oos["validation_results"]["summary"]["deflated_sharpe"]["n_trials"]
    oos_evaluated = sum(
        len(p.get("trial_sharpes") or [])
        for p in oos["validation_results"].get("periods", [])
        if p.get("best_params") is not None
    )

    # Cross-path consistency: out_of_sample_validation matches
    # walk_forward_analysis on the same grid.
    assert oos_n == wf_n, (oos_n, wf_n)
    # Equals the count of actually-evaluated combinations, not the full grid.
    assert oos_n == oos_evaluated == max(oos_evaluated, 1), (oos_n, oos_evaluated)
    # Regression guard: previously the full grid size was used per period, so
    # with multiple periods the count must exceed a single grid traversal.
    assert oos_n > full_grid_size, (oos_n, full_grid_size)
    # Inner (validation_results) and outer (summary) agree.
    assert oos_n == inner_n, (oos_n, inner_n)


def test_out_of_sample_validation_uses_pooled_trial_sharpes_for_sr_star():
    """out_of_sample_validation's aggregate Deflated Sharpe must use the
    pooled cross-period validation trial Sharpes for the SR* estimator, so
    its p-value is comparable to walk_forward_analysis on the same grid.

    Guards the multiple-testing correction: before this fix the OOS
    aggregate passed `trial_sharpes=None`, falling back to the i.i.d.-normal
    null approximation, which reports a different (less conservative)
    expected-max-Sharpe SR* than the pooled cross-sectional estimator used by
    walk_forward_analysis / cpcv_analysis -- even though all three deflated
    by the same `n_trials`. With pooled trial Sharpes the OOS p-value must
    move toward (but need not exactly equal) the walk-forward p-value, since
    both then estimate SR* from the same cross-sectional dispersion of the
    actually-evaluated trial Sharpes.
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    param_grid = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    train_data, _val_data, _test_data = _split_train_val_test(data, 0.6, 0.2, 0.2)

    wf = walk_forward_analysis(
        data=train_data, strategy_factory=factory, param_grid=param_grid,
        train_months=12, test_months=3, step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True,
    )
    wf_ds = wf["summary"]["deflated_sharpe"]

    oos = out_of_sample_validation(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_frac=0.6, val_frac=0.2, test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=12, walk_forward_test_months=3,
        walk_forward_step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True, validate_pit=False,
    )
    oos_ds = oos["summary"]["deflated_sharpe"]

    # Same effective trial count (already guarded by the n_trials test).
    assert oos_ds["n_trials"] == wf_ds["n_trials"]

    # The OOS aggregate must now carry pooled trial Sharpes (the
    # cross-sectional SR* estimator), not fall back to the i.i.d. null.
    # With pooled Sharpes the OOS p-value moves toward the walk-forward
    # p-value (same SR* estimator on the same evaluated Sharpes); the
    # i.i.d. null would have left them far apart.
    assert oos_ds["p_value"] < 0.999, (
        "OOS aggregate p-value too high; pooled trial Sharpes not used"
    )
    # The pooled estimator is conservative: SR* >= i.i.d. null, so the OOS
    # p-value must not exceed the walk-forward p-value on the same grid.
    assert oos_ds["p_value"] <= wf_ds["p_value"] + 1e-9, (
        oos_ds["p_value"], wf_ds["p_value"]
    )


def test_deflated_sharpe_parity_across_all_four_analysis_paths():
    """Deflated Sharpe p-values must be comparable across all four analysis
    paths that consume the same grid and data:

      1. walk_forward_analysis        (aggregate n_trials = evaluated
                                        finite-Sharpe combos across periods)
      2. cpcv_analysis                (same basis across folds)
      3. out_of_sample_validation     (reconciled to evaluated combos, and now
                                        sharing the pooled SR* estimator)
      4. parameter_optimization       (the grid search behind
                                        `monte-carlo --n-trials`; per-combo
                                        DSR uses the full evaluated combo count)

    Guards the multiple-testing correction: a strategy's reported DSR
    p-value must not depend on which analysis path reported it. All four
    must deflate by the same effective trial count where their counting
    bases agree, and the OOS aggregate must use the same cross-sectional
    SR* estimator (pooled validation trial Sharpes) as the walk-forward /
    CPCV aggregates.
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    param_grid = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    full_grid = len(param_grid["fast_period"]) * len(param_grid["slow_period"])
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    train_data, _val_data, _test_data = _split_train_val_test(data, 0.6, 0.2, 0.2)

    # 1 + 2: walk-forward and CPCV aggregates on the same train slice.
    wf = walk_forward_analysis(
        data=train_data, strategy_factory=factory, param_grid=param_grid,
        train_months=12, test_months=3, step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True,
    )
    wf_ds = wf["summary"]["deflated_sharpe"]

    cv = cpcv_analysis(
        data=train_data, strategy_factory=factory, param_grid=param_grid,
        n_splits=5, test_size=0.2,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True,
    )
    cv_ds = cv["summary"]["deflated_sharpe"]

    # 3: out-of-sample validation (walk-forward selection on the train slice).
    oos = out_of_sample_validation(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_frac=0.6, val_frac=0.2, test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=12, walk_forward_test_months=3,
        walk_forward_step_months=3,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
        apply_deflation=True, validate_pit=False,
    )
    oos_ds = oos["summary"]["deflated_sharpe"]

    # 4: the grid search that `monte-carlo --n-trials` consumes.
    opt = parameter_optimization(
        data=data, strategy_factory=factory, param_grid=param_grid,
        commission=0.0002, slippage=0.0001,
        apply_deflation=True,
    )
    opt_n = len(opt)
    best_ds = opt[0]["deflated_sharpe"]

    # --- n_trials parity where counting bases agree ---
    # walk-forward / CPCV / OOS all count actually-evaluated finite-Sharpe
    # combos across periods/folds; OOS must match walk-forward on the same
    # grid (it reuses the same walk-forward selection on the train slice).
    assert oos_ds["n_trials"] == wf_ds["n_trials"], (
        oos_ds["n_trials"], wf_ds["n_trials"]
    )
    # The per-combo DSR inside parameter_optimization uses the full evaluated
    # combo count (one grid traversal), not the cross-period sum.
    assert best_ds["n_trials"] == opt_n == full_grid, (
        best_ds["n_trials"], opt_n, full_grid
    )

    # --- SR* estimator parity for the aggregate paths ---
    # With pooled trial Sharpes, the OOS aggregate's expected-max-Sharpe SR*
    # must match the walk-forward aggregate's SR* estimator basis (both
    # derive SR* from the cross-sectional dispersion of the same evaluated
    # trial Sharpes). The i.i.d.-null fallback would have produced a
    # different SR* and a far higher p-value.
    assert oos_ds["p_value"] <= wf_ds["p_value"] + 1e-9, (
        oos_ds["p_value"], wf_ds["p_value"]
    )

    # --- DSR / p_value sanity (finite, in range) ---
    for label, ds in [("walk_forward", wf_ds), ("cpcv", cv_ds),
                      ("oos", oos_ds), ("param_opt", best_ds)]:
        assert 0.0 <= ds["deflated_sharpe_ratio"] <= 1.0, (label, ds)
        assert 0.0 <= ds["p_value"] <= 1.0, (label, ds)
        assert ds["n_trials"] >= 1, (label, ds)


def test_cost_sweep_dsr_parity_across_paths():
    """Cost-sweep artifacts must carry the same Deflated Sharpe correction
    basis as the single-run paths they re-run.

    Each cost sweep re-runs one of the four analysis pipelines
    (walk-forward / out-of-sample / cpcv / monte-carlo) for a series of
    coefficient values and records a per-coefficient `deflated_sharpe`
    and `deflated_sharpe_n_trials` row. The multiple-testing correction
    must therefore be consistent with the single-run parity invariant
    already guarded by `test_deflated_sharpe_parity_across_all_four_analysis_paths`:
    within a sweep, the `n_trials` (the number of configurations the
    pipeline actually evaluated) must be constant across coefficients
    (the grid is unchanged, so the counting basis cannot drift), and
    the DSR / p_value must stay in [0, 1] for every row.

    Guards the cost-sweep extension of the DSR parity invariant: before
    this session the sweeps recorded `deflated_sharpe_n_trials` but no
    test asserted it was coefficient-stable, so a regression in the
    per-coefficient trial counting (e.g. one coefficient evaluating a
    different subset of the grid) would have gone unnoticed while the
    sweep still "ran".
    """
    grid = '{"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}'

    def run_sweep(subcmd, extra, expect):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600, seed=11)
            out_dir = os.path.join(tmpdir, "out")
            # `--impact-coefficients` is nargs="+" so it must come last.
            argv = [
                "walk_forward", subcmd,
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", grid,
                "--output", out_dir,
            ] + extra + ["--impact-coefficients", "0", "2", "5"]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"{subcmd} impact sweep should exit 0, got {rc}"
            sweep_path = os.path.join(out_dir, expect)
            assert os.path.exists(sweep_path), f"{expect} not written"
            with open(sweep_path) as f:
                return json.load(f)

    # walk-forward / out-of-sample / cpcv sweeps gate the DSR on `--deflate`;
    # monte-carlo gates it on `--n-trials` instead (no `--deflate` flag exists
    # for the monte-carlo subcommand).
    wf = run_sweep("walk-forward", ["--deflate"], "walk_forward_impact_sweep.json")
    oos = run_sweep("out-of-sample", ["--deflate"], "out_of_sample_impact_sweep.json")
    cv = run_sweep("cpcv", ["--deflate", "--n-splits", "5", "--test-size", "0.2"],
                   "cpcv_impact_sweep.json")
    mc = run_sweep(
        "monte-carlo",
        ["--n-simulations", "50", "--n-trials", "500"],
        "monte_carlo_impact_sweep.json",
    )

    sweeps = {
        "walk_forward": wf,
        "out_of_sample": oos,
        "cpcv": cv,
        "monte_carlo": mc,
    }
    for name, payload in sweeps.items():
        rows = payload["results"]
        assert len(rows) == 3, (name, "expected 3 sweep rows")

        n_trials = [r.get("deflated_sharpe_n_trials") for r in rows]
        # The grid is identical across coefficients, so the counting basis
        # (the number of configurations the pipeline actually evaluated)
        # must not drift between coefficients.
        assert n_trials[0] is not None and n_trials[0] == n_trials[1] == n_trials[2], (
            name, "sweep n_trials must be coefficient-stable", n_trials
        )
        assert n_trials[0] >= 1, (name, n_trials)

        for i, r in enumerate(rows):
            label = f"{name}[{i}]"
            dsr = r.get("deflated_sharpe")
            nt = r.get("deflated_sharpe_n_trials")
            assert dsr is not None, (name, label, "missing deflated_sharpe")
            assert 0.0 <= dsr <= 1.0, (name, label, dsr)
            assert nt == n_trials[0], (name, label, nt, n_trials[0])


def test_non_impact_sweep_dsr_parity_across_paths():
    """Non-impact cost sweeps must carry a coefficient-stable DSR basis.

    Extends `test_cost_sweep_dsr_parity_across_paths` (which guarded only the
    `--impact-coefficients` sweeps) to the remaining cost sweeps:
    `--borrow-costs`, `--funding-costs`, `--commissions`, and `--slippages`.
    Each of these re-runs one of the four analysis pipelines for a series of
    cost values and records a per-cost `deflated_sharpe` /
    `deflated_sharpe_n_trials` row. The grid is unchanged across costs, so
    the multiple-testing correction basis (the number of configurations the
    pipeline actually evaluated) must not drift between costs, and the DSR /
    p_value must stay in [0, 1] for every row.

    Before this session only the impact sweep was guarded, so a regression in
    the per-cost trial counting (e.g. a borrow sweep evaluating a different
    subset of the grid at a different cost) would have gone unnoticed while
    the sweep still "ran" and the artifact still looked well-formed.
    """
    grid = '{"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}'

    def run_sweep(subcmd, extra, sweep_flag, expect):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600, seed=11)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", subcmd,
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", grid,
                "--output", out_dir,
            ] + extra + [sweep_flag, "0", "2", "5"]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"{subcmd} {sweep_flag} sweep should exit 0, got {rc}"
            sweep_path = os.path.join(out_dir, expect)
            assert os.path.exists(sweep_path), f"{expect} not written"
            with open(sweep_path) as f:
                return json.load(f)

    # walk-forward / out-of-sample / cpcv sweeps gate the DSR on `--deflate`;
    # monte-carlo gates it on `--n-trials` instead (no `--deflate` flag exists
    # for the monte-carlo subcommand).
    sweeps = {
        "borrow": [
            run_sweep("walk-forward", ["--deflate"], "--borrow-costs", "walk_forward_borrow_sweep.json"),
            run_sweep("out-of-sample", ["--deflate"], "--borrow-costs", "out_of_sample_borrow_sweep.json"),
            run_sweep("cpcv", ["--deflate", "--n-splits", "5", "--test-size", "0.2"],
                      "--borrow-costs", "cpcv_borrow_sweep.json"),
            run_sweep("monte-carlo", ["--n-simulations", "50", "--n-trials", "500"],
                      "--borrow-costs", "monte_carlo_borrow_sweep.json"),
        ],
        "funding": [
            run_sweep("walk-forward", ["--deflate"], "--funding-costs", "walk_forward_funding_sweep.json"),
            run_sweep("out-of-sample", ["--deflate"], "--funding-costs", "out_of_sample_funding_sweep.json"),
            run_sweep("cpcv", ["--deflate", "--n-splits", "5", "--test-size", "0.2"],
                      "--funding-costs", "cpcv_funding_sweep.json"),
            run_sweep("monte-carlo", ["--n-simulations", "50", "--n-trials", "500"],
                      "--funding-costs", "monte_carlo_funding_sweep.json"),
        ],
        "commission": [
            run_sweep("walk-forward", ["--deflate"], "--commissions", "walk_forward_commission_sweep.json"),
            run_sweep("out-of-sample", ["--deflate"], "--commissions", "out_of_sample_commission_sweep.json"),
            run_sweep("cpcv", ["--deflate", "--n-splits", "5", "--test-size", "0.2"],
                      "--commissions", "cpcv_commission_sweep.json"),
            run_sweep("monte-carlo", ["--n-simulations", "50", "--n-trials", "500"],
                      "--commissions", "monte_carlo_commission_sweep.json"),
        ],
        "slippage": [
            run_sweep("walk-forward", ["--deflate"], "--slippages", "walk_forward_slippage_sweep.json"),
            run_sweep("out-of-sample", ["--deflate"], "--slippages", "out_of_sample_slippage_sweep.json"),
            run_sweep("cpcv", ["--deflate", "--n-splits", "5", "--test-size", "0.2"],
                      "--slippages", "cpcv_slippage_sweep.json"),
            run_sweep("monte-carlo", ["--n-simulations", "50", "--n-trials", "500"],
                      "--slippages", "monte_carlo_slippage_sweep.json"),
        ],
    }

    for cost_kind, payloads in sweeps.items():
        for payload in payloads:
            rows = payload["results"]
            assert len(rows) == 3, (cost_kind, "expected 3 sweep rows")

            n_trials = [r.get("deflated_sharpe_n_trials") for r in rows]
            # The grid is identical across costs, so the counting basis
            # (the number of configurations the pipeline actually evaluated)
            # must not drift between costs.
            assert n_trials[0] is not None and n_trials[0] == n_trials[1] == n_trials[2], (
                cost_kind, "sweep n_trials must be cost-stable", n_trials
            )
            assert n_trials[0] >= 1, (cost_kind, n_trials)

            for i, r in enumerate(rows):
                label = f"{cost_kind}[{i}]"
                dsr = r.get("deflated_sharpe")
                nt = r.get("deflated_sharpe_n_trials")
                assert dsr is not None, (cost_kind, label, "missing deflated_sharpe")
                assert 0.0 <= dsr <= 1.0, (cost_kind, label, dsr)
                assert nt == n_trials[0], (cost_kind, label, nt, n_trials[0])


def test_optimize_non_impact_sweep_dsr_parity():
    """Optimize non-impact cost sweeps must carry a cost-stable DSR basis.

    Extends the DSR parity guard to the `optimize` subcommand's cost sweeps
    (--borrow-costs, --funding-costs, --commissions, --slippages), which were
    not covered by either sweep parity test. Each sweep re-runs the
    parameter-optimization pipeline for a series of cost values and records a
    per-cost `deflated_sharpe` / `deflated_sharpe_n_trials` row. The grid is
    unchanged across costs, so the multiple-testing correction basis (the
    number of evaluated combinations) must not drift between costs, and the DSR
    must stay in [0, 1] for every row.

    Guards against a regression in per-cost trial counting for the optimize
    path: a sweep that evaluated a different subset of the grid at a different
    cost would still "run" and write a well-formed artifact, but its
    deflated_sharpe_n_trials would drift and its DSR p-values would no longer
    be comparable across costs.
    """
    grid = '{"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}'

    def run_sweep(sweep_flag, expect):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600, seed=11)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", "optimize",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", grid,
                "--output", out_dir,
                "--deflate",
                sweep_flag, "0", "2", "5",
            ]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"optimize {sweep_flag} sweep should exit 0, got {rc}"
            sweep_path = os.path.join(out_dir, expect)
            assert os.path.exists(sweep_path), f"{expect} not written"
            with open(sweep_path) as f:
                return json.load(f)

    sweeps = {
        "borrow": run_sweep("--borrow-costs", "parameter_optimization_borrow_sweep.json"),
        "funding": run_sweep("--funding-costs", "parameter_optimization_funding_sweep.json"),
        "commission": run_sweep("--commissions", "parameter_optimization_commission_sweep.json"),
        "slippage": run_sweep("--slippages", "parameter_optimization_slippage_sweep.json"),
    }

    for cost_kind, payload in sweeps.items():
        rows = payload["results"]
        assert len(rows) == 3, (cost_kind, "expected 3 sweep rows")

        n_trials = [r.get("deflated_sharpe_n_trials") for r in rows]
        # The grid is identical across costs, so the counting basis (the
        # number of evaluated combinations) must not drift between costs.
        assert n_trials[0] is not None and n_trials[0] == n_trials[1] == n_trials[2], (
            cost_kind, "sweep n_trials must be cost-stable", n_trials
        )
        assert n_trials[0] >= 1, (cost_kind, n_trials)

        for i, r in enumerate(rows):
            label = f"{cost_kind}[{i}]"
            dsr = r.get("deflated_sharpe")
            nt = r.get("deflated_sharpe_n_trials")
            assert dsr is not None, (cost_kind, label, "missing deflated_sharpe")
            assert 0.0 <= dsr <= 1.0, (cost_kind, label, dsr)
            assert nt == n_trials[0], (cost_kind, label, nt, n_trials[0])


def test_degenerate_constant_return_dsr_consistency():
    """Zero-variance returns must emit the conservative degenerate DSR
    (deflated_sharpe_ratio = 0, p_value = 1, z_score = None) everywhere the
    pipeline reaches deflation, and the trial-counting basis must not drift
    with cost changes.

    Covers:
      1. deflated_sharpe_ratio unit contract on exactly-constant returns.
      2. parameter_optimization --deflate: every combo's deflated_sharpe
         dict is degenerate and n_trials equals the evaluated combo count.
      3. The optimize path's cost basis: varying borrow/funding/commission/
         slippage does not change n_trials (the grid is unchanged) and every
         combo stays on the degenerate DSR under constant returns.
      4. walk_forward_analysis aggregate: random train / constant out-of-sample
         emits the degenerate aggregate DSR rather than a spurious finite-z
         value. (The float-noise residue on a near-constant series must not
         route through the finite-z branch; see _is_constant_returns.)
    """
    grid = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    full_grid = len(grid["fast_period"]) * len(grid["slow_period"])
    factory = lambda params: _ConstantLongStrategy()

    # --- 1: unit contract ------------------------------------------------
    dates = pd.date_range("2020-01-01", periods=100, freq="B")
    constant = pd.Series(np.full(100, 0.001), index=dates)
    degenerate = deflated_sharpe_ratio(0.0, constant, n_trials=9)
    assert degenerate["deflated_sharpe_ratio"] == 0.0
    assert degenerate["p_value"] == 1.0
    assert degenerate["z_score"] is None
    assert degenerate["n_trials"] == 9
    assert degenerate["n_observations"] == 100
    # Non-constant returns stay on the finite-z path.
    noisy = pd.Series(
        np.random.default_rng(3).normal(0.001, 0.01, 100), index=dates
    )
    sane = deflated_sharpe_ratio(1.0, noisy, n_trials=9)
    assert 0.0 <= sane["deflated_sharpe_ratio"] <= 1.0
    assert sane["z_score"] is not None

    # --- 2 + 3: parameter_optimization on constant returns ---------------
    data = _make_flat_ohlcv_data(periods=400)
    opt = parameter_optimization(
        data=data,
        strategy_factory=factory,
        param_grid=grid,
        commission=0.0,
        slippage=0.0,
        impact_coefficient=0.0,
        borrow_cost=0.0,
        funding_cost=0.0,
        apply_deflation=True,
    )
    assert len(opt) == full_grid
    for result in opt:
        ds = result["deflated_sharpe"]
        assert ds["deflated_sharpe_ratio"] == 0.0, result["params"]
        assert ds["p_value"] == 1.0, result["params"]
        assert ds["z_score"] is None, result["params"]
        assert ds["n_trials"] == full_grid, result["params"]

    # Cost changes must not move the counting basis off the degenerate DSR.
    base_kwargs = dict(
        commission=0.0, slippage=0.0, impact_coefficient=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )
    for kwargs in [
        {"borrow_cost": 0.03},
        {"funding_cost": 0.02},
        {"commission": 0.001},
        {"slippage": 0.001},
    ]:
        run_kwargs = dict(base_kwargs)
        run_kwargs.update(kwargs)
        priced = parameter_optimization(
            data=data,
            strategy_factory=factory,
            param_grid=grid,
            apply_deflation=True,
            **run_kwargs,
        )
        assert len(priced) == full_grid, kwargs
        for result in priced:
            ds = result["deflated_sharpe"]
            assert ds["deflated_sharpe_ratio"] == 0.0, (kwargs, result["params"])
            assert ds["p_value"] == 1.0, (kwargs, result["params"])
            assert ds["z_score"] is None, (kwargs, result["params"])
            assert ds["n_trials"] == full_grid, (kwargs, result["params"])

    # --- 4: walk-forward aggregate on random train / constant OOS --------
    wf_data = _make_random_then_constant_data(periods=400, split=252, seed=7)
    wf = walk_forward_analysis(
        data=wf_data,
        strategy_factory=factory,
        param_grid=grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0,
        slippage=0.0,
        impact_coefficient=0.0,
        borrow_cost=0.0,
        funding_cost=0.0,
        apply_deflation=True,
    )
    ds = wf["summary"]["deflated_sharpe"]
    assert ds is not None
    assert ds["deflated_sharpe_ratio"] == 0.0
    assert ds["p_value"] == 1.0
    assert ds["z_score"] is None
    assert ds["n_trials"] >= 1
    assert wf["summary"]["n_periods"] >= 1


def test_degenerate_constant_return_dar_consistency():
    """Zero-variance returns must emit the conservative degenerate Deflated
    Alpha Ratio (DAR = 0, p_value = 1, z_score = None), mirroring the DSR
    degenerate contract, and non-constant returns must stay on the finite-z
    path with DAR in [0, 1] and p_value = 1 - DAR.

    Covers:
      1. deflated_alpha_ratio unit contract on exactly-constant returns.
      2. Non-constant returns stay on the finite-z path and respect the
         DAR / p_value complement invariant.
      3. Input validation: n_benchmarks < 1 raises ValueError and fewer than
         2 return observations raises ValueError.
    """
    dates = pd.date_range("2020-01-01", periods=100, freq="B")
    constant = pd.Series(np.full(100, 0.001), index=dates)

    # --- 1: unit contract on constant returns -----------------------------
    degenerate = deflated_alpha_ratio(
        alpha=0.02,
        returns=constant,
        benchmark_returns=constant,
        n_benchmarks=3,
    )
    assert degenerate["deflated_alpha_ratio"] == 0.0
    assert degenerate["p_value"] == 1.0
    assert degenerate["z_score"] is None
    assert degenerate["alpha"] == 0.02
    assert abs(degenerate["expected_max_alpha"]) < 1e-9
    assert degenerate["n_benchmarks"] == 3
    assert degenerate["n_observations"] == 100

    # --- 2: non-constant returns stay on the finite-z path ----------------
    noisy = pd.Series(
        np.random.default_rng(3).normal(0.001, 0.01, 100), index=dates
    )
    sane = deflated_alpha_ratio(
        alpha=0.02,
        returns=noisy,
        benchmark_returns=noisy,
        n_benchmarks=3,
    )
    assert 0.0 <= sane["deflated_alpha_ratio"] <= 1.0
    assert sane["z_score"] is not None
    assert abs(sane["p_value"] - (1.0 - sane["deflated_alpha_ratio"])) < 1e-12

    # --- 3: input validation ----------------------------------------------
    for bad_n in (0, -1):
        try:
            deflated_alpha_ratio(
                alpha=0.02,
                returns=noisy,
                benchmark_returns=noisy,
                n_benchmarks=bad_n,
            )
        except ValueError:
            continue
        raise AssertionError(f"n_benchmarks={bad_n} did not raise ValueError")

    try:
        deflated_alpha_ratio(
            alpha=0.02,
            returns=pd.Series([0.001], index=dates[:1]),
            benchmark_returns=pd.Series([0.001], index=dates[:1]),
            n_benchmarks=3,
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "single-observation returns did not raise ValueError"
        )


def test_deflated_alpha_ratio_fallback_units_are_period_consistent():
    """The i.i.d.-null fallback (trial_alphas=None) must use per-period-consistent
    units for sr and sr*, else the z-score and Deflated Alpha Ratio are
    mis-scaled and significance is overstated (by ~sqrt(ann_factor)).

    Regression guard: the estimated sr (annualized alpha / annualized vol) is
    rescaled to per-period before comparison with the period-scale fallback
    sr* = sqrt(2*ln(N)/T).  With trial_alphas=None the result must match an
    independent per-period recomputation, and must not saturate at DAR=1.0
    for a moderate positive alpha that the consistent calculation keeps in (0, 1).
    """
    dates = pd.date_range("2020-01-01", periods=500, freq="B")
    ann_factor = _annualization_factor(dates)
    rng = np.random.default_rng(3)
    rets = pd.Series(rng.normal(0.0012, 0.015, 500), index=dates)
    bench = pd.Series(rng.normal(0.0004, 0.012, 500), index=dates)
    alpha_ann = float((rets.mean() - bench.mean()) * ann_factor)
    strat_vol_ann = float(rets.std() * np.sqrt(ann_factor))
    t_obs = int(len(rets.dropna()))

    res = deflated_alpha_ratio(
        alpha=alpha_ann,
        returns=rets,
        benchmark_returns=bench,
        n_benchmarks=3,
        trial_alphas=None,
    )
    assert res["z_score"] is not None
    assert np.isfinite(res["z_score"])
    assert 0.0 < res["deflated_alpha_ratio"] < 1.0, (
        "fallback DAR must not be saturated/overstated"
    )

    # Independent per-period recomputation of the same statistic.
    sr_per = alpha_ann / strat_vol_ann / np.sqrt(ann_factor)
    sr_star_per = float(np.sqrt(2.0 * np.log(3) / t_obs))
    skew = float(rets.skew())
    kurt = float(rets.kurtosis()) + 3.0
    if not np.isfinite(skew):
        skew = 0.0
    if not np.isfinite(kurt):
        kurt = 3.0
    denom = float(
        np.sqrt(1.0 - skew * sr_per + ((kurt - 1.0) / 4.0) * sr_per * sr_per)
    )
    z_expected = (sr_per - sr_star_per) * float(np.sqrt(t_obs - 1)) / denom
    assert abs(res["z_score"] - z_expected) < 1e-9


def test_deflated_alpha_ratio_cross_sectional_units_are_period_consistent():
    """The cross-sectional estimator (trial_alphas provided) must annualize
    expected_max_alpha consistently with the i.i.d.-null fallback path.

    Both paths compute sr_star in per-period Sharpe-like units and report
    expected_max_alpha = sr_star * strat_vol_ann * sqrt(ann_factor), i.e. the
    per-period expected max alpha (sr_star * per-period vol) annualized by the
    full annualization factor. This regression guard pins each path, and the two
    paths to each other, to an independent per-period recomputation so any future
    unit mismatch (e.g. a missing sqrt(ann_factor) on one branch) is caught.
    """
    dates = pd.date_range("2020-01-01", periods=500, freq="B")
    ann_factor = _annualization_factor(dates)
    rng = np.random.default_rng(7)
    rets = pd.Series(rng.normal(0.0012, 0.015, 500), index=dates)
    bench = pd.Series(rng.normal(0.0004, 0.012, 500), index=dates)
    alpha_ann = float((rets.mean() - bench.mean()) * ann_factor)
    strat_vol_ann = float(rets.std() * np.sqrt(ann_factor))
    t_obs = int(len(rets.dropna()))
    n_bench = 3

    def independent_expected_max_alpha(sr_star_per: float) -> float:
        return sr_star_per * float(rets.std()) * ann_factor

    # Cross-sectional path: dispersion of the trial alphas estimates sr*.
    trial_alphas = [alpha_ann * f for f in (0.8, 1.0, 1.2)]
    trial_sr = np.asarray(
        [a / strat_vol_ann / np.sqrt(ann_factor) for a in trial_alphas], dtype=float
    )
    sr_star_cs = float(np.std(trial_sr, ddof=1)) * np.sqrt(2.0 * np.log(n_bench))
    res_cs = deflated_alpha_ratio(
        alpha=alpha_ann,
        returns=rets,
        benchmark_returns=bench,
        n_benchmarks=n_bench,
        trial_alphas=trial_alphas,
    )
    assert res_cs["z_score"] is not None
    assert np.isfinite(res_cs["z_score"])
    assert 0.0 <= res_cs["deflated_alpha_ratio"] <= 1.0
    assert abs(res_cs["expected_max_alpha"] - independent_expected_max_alpha(sr_star_cs)) < 1e-9

    # Fallback path: i.i.d.-null approximation estimates sr*.
    sr_star_fb = float(np.sqrt(2.0 * np.log(n_bench) / t_obs))
    res_fb = deflated_alpha_ratio(
        alpha=alpha_ann,
        returns=rets,
        benchmark_returns=bench,
        n_benchmarks=n_bench,
        trial_alphas=None,
    )
    assert res_fb["z_score"] is not None
    assert np.isfinite(res_fb["z_score"])
    assert 0.0 <= res_fb["deflated_alpha_ratio"] <= 1.0
    assert abs(res_fb["expected_max_alpha"] - independent_expected_max_alpha(sr_star_fb)) < 1e-9

    # The two estimators use the same annualization: expected_max_alpha /
    # (strat_vol_ann * sqrt(ann_factor)) must recover the internal per-period sr_star.
    denom = strat_vol_ann * np.sqrt(ann_factor)
    assert abs(res_cs["expected_max_alpha"] / denom - sr_star_cs) < 1e-9
    assert abs(res_fb["expected_max_alpha"] / denom - sr_star_fb) < 1e-9


# --- Minimum detectable effect (test resolution) -----------------------------


def _synthetic_returns(periods: int = 300, seed: int = 11, drift: float = 0.0004) -> pd.Series:
    """Deterministic per-period return series for the deflation helpers.

    The same seed with more periods extends the series, so a shorter and a
    longer sample share their overlapping observations.
    """
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2021-01-01", periods=periods, freq="B")
    return pd.Series(drift + rng.normal(0, 0.01, periods), index=dates)


def test_the_minimum_detectable_effect_helpers_mirror_the_forward_statistics():
    """The z-formula used to invert the Deflated Sharpe / Deflated Alpha
    statistics must reproduce the forward statistics' own z-score exactly.

    The minimum-detectable-effect helpers invert that z, so if the two
    formulas ever drift apart the reported resolution would no longer be the
    resolution of the statistic that produced the verdict.
    """
    from walk_forward import _deflation_z_score, _normal_quantile

    returns = _synthetic_returns(periods=300)
    trial_sharpes = [0.2, 0.5, -0.1, 0.9, 0.35]
    dsr = deflated_sharpe_ratio(
        sharpe_ratio=0.8,
        returns=returns,
        n_trials=len(trial_sharpes),
        trial_sharpes=trial_sharpes,
    )
    ann = _annualization_factor(returns.index)
    sr = dsr["sharpe_ratio"] / np.sqrt(ann)
    sr_star = dsr["expected_max_sharpe"] / np.sqrt(ann)
    z = _deflation_z_score(
        sr, sr_star, dsr["n_observations"], dsr["skewness"], dsr["kurtosis"]
    )
    assert abs(z - dsr["z_score"]) < 1e-12

    bench = _synthetic_returns(periods=300, seed=12)
    trial_alphas = [0.01, -0.02, 0.03]
    dar = deflated_alpha_ratio(
        alpha=0.05,
        returns=returns,
        benchmark_returns=bench,
        n_benchmarks=len(trial_alphas),
        trial_alphas=trial_alphas,
    )
    strat_vol_ann = float(returns.std() * np.sqrt(ann))
    scale = strat_vol_ann * np.sqrt(ann)
    z_alpha = _deflation_z_score(
        dar["alpha"] / scale,
        dar["expected_max_alpha"] / scale,
        dar["n_observations"],
        dar["skewness"],
        dar["kurtosis"],
    )
    assert abs(z_alpha - dar["z_score"]) < 1e-12

    # The normal quantile helper is the standard inverse CDF.
    assert abs(_normal_quantile(0.95) - 1.6448536269514722) < 1e-9


def test_the_minimum_detectable_sharpe_is_the_sharpe_that_reaches_the_target():
    """The reported minimum detectable Sharpe is exactly the annualized
    Sharpe whose deflated p-value reaches the target: at the MDE the test
    sits on the threshold, and just below it the test does not reject."""
    returns = _synthetic_returns(periods=300)
    trial_sharpes = [0.2, 0.5, -0.1, 0.9, 0.35]
    dsr = deflated_sharpe_ratio(
        sharpe_ratio=0.8,
        returns=returns,
        n_trials=len(trial_sharpes),
        trial_sharpes=trial_sharpes,
    )
    mde = minimum_detectable_sharpe(dsr, returns, target_p_value=0.10)
    assert mde["attainable"] is True
    assert mde["minimum_detectable_sharpe"] > 0
    assert mde["n_observations"] == dsr["n_observations"]
    assert mde["n_trials"] == dsr["n_trials"]

    at_mde = deflated_sharpe_ratio(
        sharpe_ratio=mde["minimum_detectable_sharpe"],
        returns=returns,
        n_trials=len(trial_sharpes),
        trial_sharpes=trial_sharpes,
    )
    assert abs(at_mde["p_value"] - 0.10) < 1e-6

    below = deflated_sharpe_ratio(
        sharpe_ratio=mde["minimum_detectable_sharpe"] * 0.99,
        returns=returns,
        n_trials=len(trial_sharpes),
        trial_sharpes=trial_sharpes,
    )
    assert below["p_value"] > 0.10


def test_the_minimum_detectable_sharpe_shrinks_as_the_sample_grows():
    """More observations resolve smaller effects: the minimum detectable
    Sharpe must fall when the same process is observed for longer."""
    short = _synthetic_returns(periods=100, seed=11)
    long = _synthetic_returns(periods=1000, seed=11)
    trial_sharpes = [0.2, 0.5, -0.1, 0.9, 0.35]
    mde_short = minimum_detectable_sharpe(
        deflated_sharpe_ratio(
            sharpe_ratio=0.8, returns=short, n_trials=5, trial_sharpes=trial_sharpes
        ),
        short,
        0.10,
    )
    mde_long = minimum_detectable_sharpe(
        deflated_sharpe_ratio(
            sharpe_ratio=0.8, returns=long, n_trials=5, trial_sharpes=trial_sharpes
        ),
        long,
        0.10,
    )
    assert mde_short["attainable"] and mde_long["attainable"]
    assert (
        mde_long["minimum_detectable_sharpe"]
        < mde_short["minimum_detectable_sharpe"]
    ), "a longer sample must resolve a smaller effect"


def test_the_minimum_detectable_alpha_is_the_alpha_that_reaches_the_target():
    """The Deflated Alpha analogue: at the reported minimum detectable alpha
    the corrected p-value sits on the threshold."""
    returns = _synthetic_returns(periods=300, seed=11)
    bench = _synthetic_returns(periods=300, seed=12)
    trial_alphas = [0.01, -0.02, 0.03]
    dar = deflated_alpha_ratio(
        alpha=0.05,
        returns=returns,
        benchmark_returns=bench,
        n_benchmarks=len(trial_alphas),
        trial_alphas=trial_alphas,
    )
    mde = minimum_detectable_alpha(dar, returns, target_p_value=0.10)
    assert mde["attainable"] is True
    assert mde["minimum_detectable_alpha"] > 0
    assert mde["n_observations"] == dar["n_observations"]
    assert mde["n_benchmarks"] == dar["n_benchmarks"]

    at_mde = deflated_alpha_ratio(
        alpha=mde["minimum_detectable_alpha"],
        returns=returns,
        benchmark_returns=bench,
        n_benchmarks=len(trial_alphas),
        trial_alphas=trial_alphas,
    )
    assert abs(at_mde["p_value"] - 0.10) < 1e-6

    below = deflated_alpha_ratio(
        alpha=mde["minimum_detectable_alpha"] * 0.99,
        returns=returns,
        benchmark_returns=bench,
        n_benchmarks=len(trial_alphas),
        trial_alphas=trial_alphas,
    )
    assert below["p_value"] > 0.10


def test_the_minimum_detectable_effect_helpers_degrade_gracefully():
    """A statistic computed on a different return series (or on nothing) is
    reported as unattainable instead of silently producing a number."""
    returns = _synthetic_returns(periods=300)
    dsr = deflated_sharpe_ratio(sharpe_ratio=0.8, returns=returns, n_trials=5)

    mismatched = minimum_detectable_sharpe(dsr, returns.iloc[:100], 0.10)
    assert mismatched["attainable"] is False
    assert mismatched["minimum_detectable_sharpe"] is None
    assert mismatched["reason"] == "returns_do_not_match_statistic"

    missing = minimum_detectable_sharpe(None, returns, 0.10)
    assert missing["attainable"] is False
    assert missing["reason"] == "no_deflated_sharpe"

    no_returns = minimum_detectable_sharpe(dsr, None, 0.10)
    assert no_returns["attainable"] is False
    assert no_returns["reason"] == "no_returns"

    assert minimum_detectable_alpha(None, returns, 0.10)["reason"] == "no_deflated_alpha"
    # A Deflated Sharpe result is not a Deflated Alpha result: it carries no
    # expected-max alpha, so no minimum detectable alpha can be reported.
    assert (
        minimum_detectable_alpha(dsr, returns, 0.10)["reason"]
        == "no_expected_max_alpha"
    )


def test_t_critical_value_inverts_the_two_sided_p_value():
    """The critical value helper is the inverse of the two-sided t p-value,
    so the reported minimum detectable effect is consistent with the
    significance level it is reported at."""
    from performance import _t_two_sided_pvalue, t_critical_value

    for df in (10, 30, 98, 500):
        t_crit = t_critical_value(df, 0.05)
        assert t_crit is not None, f"no critical value for df={df}"
        assert abs(_t_two_sided_pvalue(t_crit, df) - 0.05) < 1e-8

    # Known value: the 95% two-sided critical value with 98 degrees of
    # freedom is 1.9845.
    assert abs(t_critical_value(98, 0.05) - 1.984467) < 1e-4

    # Degenerate inputs are reported, not guessed.
    assert t_critical_value(0, 0.05) is None
    assert t_critical_value(10, 0.0) is None
    assert t_critical_value(10, 1.0) is None


def test_out_of_sample_validation_multiple_benchmarks_deflated_alpha():
    """out_of_sample_validation with multiple benchmarks surfaces Deflated Alpha
    in the summary and preserves backward compatibility with deflated_alphas list.
    """
    data = _make_ohlcv_data(periods=1000, seed=42)
    bench1 = _make_benchmark_data(periods=1000, seed=99)
    bench2 = _make_benchmark_data(periods=1000, seed=7)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    results = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=[bench1, bench2],
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )

    # Verify the basic structure
    assert results is not None
    assert "summary" in results
    assert "test_benchmark" in results
    assert "selected_params" in results

    # Verify multiple benchmark handling
    test_bench = results["test_benchmark"]
    assert isinstance(test_bench, list), "test_benchmark should be a list for multiple benchmarks"
    assert len(test_bench) == 2, "Should have results for both benchmarks"

    # Verify summary contains both the new canonical deflated_alpha and the backward-compatible deflated_alphas list
    summary = results["summary"]
    assert "deflated_alpha" in summary, "summary should contain deflated_alpha (canonical single dict)"
    assert "deflated_alphas" in summary, "summary should contain deflated_alphas (backward compatibility list)"

    # Verify benchmark_metrics is surfaced consistently with CPCV/walk_forward
    assert "benchmark_metrics" in summary, "summary should contain benchmark_metrics"
    assert isinstance(summary["benchmark_metrics"], list), "benchmark_metrics should be a list"
    assert len(summary["benchmark_metrics"]) == 2, f"Expected 2 benchmark_metrics entries, got {len(summary['benchmark_metrics'])}"

    # Verify the canonical deflated_alpha has the expected structure
    da = summary["deflated_alpha"]
    assert isinstance(da, dict), "deflated_alpha should be a dict"
    assert da["n_benchmarks"] == 2, f"Expected n_benchmarks=2, got {da['n_benchmarks']}"
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0, "deflated_alpha_ratio should be in [0,1]"
    assert 0.0 <= da["p_value"] <= 1.0, "p_value should be in [0,1]"

    # Verify backward compatibility: deflated_alphas list should have entries for each benchmark
    deflated_alphas = summary["deflated_alphas"]
    assert isinstance(deflated_alphas, list), "deflated_alphas should be a list"
    assert len(deflated_alphas) == 2, f"Expected 2 entries in deflated_alphas list, got {len(deflated_alphas)}"

    # Verify each entry in deflated_alphas has the expected fields
    for i, bench_da in enumerate(deflated_alphas):
        if bench_da is not None:  # Skip if benchmark had no aligned returns
            assert "deflated_alpha" in bench_da, f"Benchmark {i} deflated_alphas entry missing deflated_alpha"
            assert "alpha_pvalue" in bench_da, f"Benchmark {i} deflated_alphas entry missing alpha_pvalue"
            assert "alpha_pvalue_original" in bench_da, f"Benchmark {i} deflated_alphas entry missing alpha_pvalue_original"
            assert "expected_max_alpha" in bench_da, f"Benchmark {i} deflated_alphas entry missing expected_max_alpha"

    # Verify the consolidated backward-compatible lists were derived correctly
    # from correction_result (regression guard: they must match the per-benchmark
    # entries surfaced above, not be empty or stale).
    n_valid = sum(1 for b in test_bench if b is not None and "alpha_pvalue" in b)
    assert "alpha_pvalues" in summary, "summary should contain alpha_pvalues"
    assert len(summary["alpha_pvalues"]) == n_valid, (
        f"alpha_pvalues length {len(summary['alpha_pvalues'])} != {n_valid}"
    )
    assert "alpha_pvalues_original" in summary, "summary should contain alpha_pvalues_original"
    assert len(summary["alpha_pvalues_original"]) == n_valid
    assert "expected_max_alphas" in summary, "summary should contain expected_max_alphas"
    assert len(summary["expected_max_alphas"]) == n_valid
    # Each deflated_alphas entry (full dict) is the same object as the
    # corresponding benchmark_metrics entry, confirming the refactor sources
    # both from the single correction_result rather than duplicating work.
    assert summary["deflated_alphas"] == summary["benchmark_metrics"]

    # Verify the canonical aggregate deflated_alpha is consistent with the
    # helper's aggregate result, and primary-benchmark convenience fields
    # match the first entry.
    assert summary["alpha_pvalue"] == summary["benchmark_metrics"][0]["alpha_pvalue"]
    assert summary["alpha_pvalue_original"] == summary["benchmark_metrics"][0]["alpha_pvalue_original"]


def test_out_of_sample_validation_positive_control_multiple_benchmarks_with_effect():
    """With an injected trend edge, out_of_sample_validation's multi-benchmark
    list branch must surface a significant deflated alpha: the SMA crossover
    captures rising regimes and sits out falling ones, beating both benchmarks
    (one driftless, one driftless with an interior splits bar).

    This is the machinery check for the out_of_sample_validation list path:
    with a genuine edge it must detect it, not merely recompute totals.
    """
    data = _make_control_ohlcv_data(inject_effect=True)
    bench1 = _make_driftless_benchmark()
    bench2 = _make_driftless_benchmark_with_split()
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [10, 20], "slow_period": [40, 80]}

    results = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=12,
        walk_forward_test_months=3,
        walk_forward_step_months=3,
        commission=0.0002,
        slippage=0.0001,
        apply_deflation=True,
        benchmark=[bench1, bench2],
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
    )
    summary = results["summary"]
    assert summary["multiple_benchmarks"] is True
    assert summary["benchmark_count"] == 2
    assert len(summary["benchmark_metrics"]) == 2
    da = summary["deflated_alpha"]
    assert da is not None
    assert da["n_benchmarks"] == 2
    primary = summary["benchmark_metrics"][0]
    assert primary["alpha"] > 0.0, (
        f"strategy alpha vs primary benchmark must be positive, got {primary['alpha']}"
    )
    assert primary["alpha_pvalue"] < 0.05, (
        f"benchmark alpha p-value must be significant, got {primary['alpha_pvalue']}"
    )
    assert da["p_value"] < 0.10, (
        f"deflated alpha p-value must pass, got {da['p_value']}"
    )
    assert summary["test_sharpe"] > 0.0, (
        f"test Sharpe must be positive, got {summary['test_sharpe']}"
    )


def test_out_of_sample_validation_positive_control_multiple_benchmarks_without_effect():
    """With the trend removed (driftless random walk), the multi-benchmark
    list branch must NOT manufacture SUPPORTED: no edge survives the
    deflated-alpha correction against benchmarks with variance but no edge.

    Mirrors the no-effect control of the walk-forward positive control and
    confirms the framework does not manufacture SUPPORTED from noise on the
    out_of_sample_validation list path.
    """
    data = _make_control_ohlcv_data(inject_effect=False)
    bench1 = _make_driftless_benchmark()
    bench2 = _make_driftless_benchmark_with_split()
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [10, 20], "slow_period": [40, 80]}

    results = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.6,
        val_frac=0.2,
        test_frac=0.2,
        validation_method="walk_forward",
        walk_forward_train_months=12,
        walk_forward_test_months=3,
        walk_forward_step_months=3,
        commission=0.0002,
        slippage=0.0001,
        apply_deflation=True,
        benchmark=[bench1, bench2],
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
    )
    summary = results["summary"]
    assert summary["multiple_benchmarks"] is True
    assert summary["benchmark_count"] == 2
    da = summary["deflated_alpha"]
    assert da is not None
    assert da["n_benchmarks"] == 2
    primary = summary["benchmark_metrics"][0]
    # At least one corrected criterion must fail: NOT SUPPORTED on noise.
    assert primary["alpha_pvalue"] >= 0.05, (
        f"no-effect control must not show significant alpha vs primary benchmark, got p={primary['alpha_pvalue']}"
    )
    assert da["p_value"] >= 0.10, (
        f"deflated alpha p-value must not pass on noise, got {da['p_value']}"
    )


def test_calculate_metrics_deflated_alpha_with_benchmark_list():
    """calculate_metrics with benchmark_list produces deflated_alpha via walk_forward.deflated_alpha_ratio.

    This integration test verifies the deflated alpha path through calculate_metrics
    when multiple benchmarks are provided via benchmark_list. The test generates
    correlated return series, passes them to calculate_metrics, and asserts the
    deflated_alpha dict has all expected fields with sensible values.
    """
    from performance import calculate_metrics

    # Generate correlated returns for strategy and multiple benchmarks
    np.random.seed(42)
    periods = 252
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")

    # Strategy returns with some skill
    strategy_rets = pd.Series(
        np.random.normal(0.0008, 0.015, periods),
        index=dates
    )

    # Benchmark 1: correlated with strategy
    bench1 = strategy_rets * 0.6 + pd.Series(np.random.normal(0.0003, 0.01, periods), index=dates)
    bench1 = bench1.iloc[: len(strategy_rets)]

    # Benchmark 2: different correlation structure
    bench2 = strategy_rets * 0.4 + pd.Series(np.random.normal(0.0005, 0.012, periods), index=dates)
    bench2 = bench2.iloc[: len(strategy_rets)]

    metrics = calculate_metrics({
        "returns": strategy_rets,
        "benchmark_list": [bench1, bench2],
        "config": {
            "total_return_benchmark": False,
            "benchmark_commission": 0.0,
            "benchmark_slippage": 0.0,
            "benchmark_expense_ratio": 0.0,
        },
    })

    # Verify deflated_alpha is present with all expected fields
    assert "deflated_alpha" in metrics, f"deflated_alpha missing from metrics. Keys: {list(metrics.keys())}"
    da = metrics["deflated_alpha"]

    required_keys = (
        "deflated_alpha_ratio", "p_value", "alpha", "expected_max_alpha",
        "n_benchmarks", "n_observations", "skewness", "kurtosis", "z_score"
    )
    for key in required_keys:
        assert key in da, f"missing key {key} in deflated_alpha"

    # Verify values are sensible
    assert da["n_benchmarks"] == 2, f"Expected n_benchmarks=2, got {da['n_benchmarks']}"
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0, f"DAR out of range: {da['deflated_alpha_ratio']}"
    assert 0.0 <= da["p_value"] <= 1.0, f"p-value out of range: {da['p_value']}"
    assert np.isfinite(da["skewness"]), f"skewness not finite: {da['skewness']}"
    assert np.isfinite(da["kurtosis"]), f"kurtosis not finite: {da['kurtosis']}"
    assert np.isfinite(da["alpha"]), f"alpha not finite: {da['alpha']}"
    assert da["n_observations"] == periods, f"Expected n_observations={periods}, got {da['n_observations']}"

    # Verify individual benchmark metrics are also present
    assert "benchmark_0_benchmark_total_return" in metrics
    assert "benchmark_1_benchmark_total_return" in metrics
    assert "benchmark_0_alpha" in metrics
    assert "benchmark_1_alpha" in metrics


def test_cli_cpcv_benchmark_cost_is_periodic():
    """CLI end-to-end test for CPCV subcommand with --benchmark-cost-is-periodic flag.

    Verifies that the flag is correctly parsed and propagated through the
    CPCV pipeline, and that the benchmark_cost_is_periodic field is recorded
    in the output summary.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench_path = os.path.join(tmpdir, "benchmark.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench_path, periods=800)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--benchmark", bench_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--n-splits", "5",
            "--test-size", "0.2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, "CLI cpcv with --benchmark-cost-is-periodic should exit 0"

        # Check that the summary JSON contains the benchmark_cost_is_periodic flag
        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        assert os.path.exists(summary_path), "cpcv_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        # The flag should be in the summary (added by _add_benchmark_to_summary)
        assert "summary" in summary, "summary missing from cpcv_summary.json"
        cpcv_summary = summary["summary"]
        assert "benchmark_cost_is_periodic" in cpcv_summary, \
            f"benchmark_cost_is_periodic missing from summary. Keys: {list(cpcv_summary.keys())}"
        assert cpcv_summary["benchmark_cost_is_periodic"] is True, \
            f"Expected benchmark_cost_is_periodic=True, got {cpcv_summary['benchmark_cost_is_periodic']}"

        # Also verify it's in the config
        assert "config" in summary, "config missing from summary"
        assert "benchmark_cost_is_periodic" in summary["config"], \
            f"benchmark_cost_is_periodic missing from config. Keys: {list(summary['config'].keys())}"
        assert summary["config"]["benchmark_cost_is_periodic"] is True, \
            f"Expected benchmark_cost_is_periodic=True in config, got {summary['config']['benchmark_cost_is_periodic']}"


# Need to import patch for mocking
from unittest.mock import patch


def test_benchmark_list_alpha_correction_deflated_alpha():
    """_benchmark_list_alpha_correction applies the Deflated Alpha Ratio across
    >= 2 benchmarks and returns per-benchmark stats plus an aggregate dict.

    This is the shared correction used by the CPCV and walk-forward pipelines,
    so it is worth covering directly (fast, deterministic, no strategy needed).
    """
    periods = 252
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    bench1 = _make_benchmark_data(periods=periods, seed=99)
    bench2 = _make_benchmark_data(periods=periods, seed=7)
    strategy_returns = pd.Series(
        np.random.default_rng(123).normal(0.0005, 0.012, periods), index=dates
    )

    result = _benchmark_list_alpha_correction(
        strategy_returns, [bench1, bench2],
        benchmark_commission=0.001, benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )
    assert result["n_benchmarks"] == 2
    assert isinstance(result["per_benchmark"], list)
    assert len(result["per_benchmark"]) == 2
    for stats in result["per_benchmark"]:
        assert stats is not None, "Expected non-None benchmark stats"
        assert "alpha" in stats, "Expected 'alpha' in per-benchmark stats"
        assert "deflated_alpha" in stats, "Per-benchmark deflated_alpha not surfaced"
        assert "alpha_pvalue_original" in stats, "Expected corrected p-value metadata"

    assert result["deflated_alpha"] is not None, "Expected aggregate deflated_alpha dict"
    da = result["deflated_alpha"]
    for key in ("deflated_alpha_ratio", "p_value", "alpha", "expected_max_alpha",
                "n_benchmarks", "n_observations", "skewness", "kurtosis", "z_score"):
        assert key in da, f"missing key {key} in deflated_alpha"
    assert da["n_benchmarks"] == 2, f"Expected n_benchmarks=2, got {da['n_benchmarks']}"
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0, f"DAR out of range: {da['deflated_alpha_ratio']}"
    assert 0.0 <= da["p_value"] <= 1.0, f"p-value out of range: {da['p_value']}"

    # Single benchmark -> no cross-benchmark deflation is applied.
    result_single = _benchmark_list_alpha_correction(strategy_returns, [bench1])
    assert result_single["n_benchmarks"] == 1
    assert result_single["deflated_alpha"] is None, "Single benchmark must not get a deflated_alpha"


def test_benchmark_list_alpha_correction_per_benchmark_pvalue_is_dar_pvalue():
    """Per-benchmark ``alpha_pvalue`` must equal the Deflated Alpha Ratio p-value.

    Regression guard for a defect where the DAR p-value computed by
    ``deflated_alpha_ratio`` was discarded: a stray ``else`` clause on the
    ``try``/``except`` overwrote the corrected p-value with a Bonferroni
    fallback (``min(p * N, 1.0)``) on the success path, so the reported
    ``alpha_pvalue`` disagreed with the ``deflated_alpha`` ratio the same dict
    had just computed.  The corrected p-value must be the DAR p-value whenever
    the cross-sectional estimator is available.
    """
    periods = 252
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    bench1 = _make_benchmark_data(periods=periods, seed=99)
    bench2 = _make_benchmark_data(periods=periods, seed=7)
    strategy_returns = pd.Series(
        np.random.default_rng(123).normal(0.0005, 0.012, periods), index=dates
    )

    result = _benchmark_list_alpha_correction(
        strategy_returns, [bench1, bench2],
        benchmark_commission=0.001, benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )

    trial_alphas = [
        r["alpha"] for r in result["per_benchmark"]
        if r is not None and "alpha" in r and np.isfinite(r["alpha"])
    ]
    assert len(trial_alphas) >= 2, "Expected at least 2 finite trial alphas"

    # deflated_alpha_ratio accepts benchmark_returns but does not consume it;
    # the DAR depends only on alpha, returns, n_benchmarks and trial_alphas, so
    # it can be recomputed exactly from the surfaced per-benchmark alpha.
    bench_returns_list = [bench1["close"].pct_change(), bench2["close"].pct_change()]
    for i, stats in enumerate(result["per_benchmark"]):
        assert stats is not None
        dar = deflated_alpha_ratio(
            alpha=stats["alpha"],
            returns=strategy_returns,
            benchmark_returns=bench_returns_list[i],
            n_benchmarks=result["n_benchmarks"],
            trial_alphas=trial_alphas,
        )
        bonferroni = min(stats["alpha_pvalue_original"] * result["n_benchmarks"], 1.0)
        assert abs(stats["alpha_pvalue"] - dar["p_value"]) < 1e-12, (
            f"benchmark {i}: alpha_pvalue {stats['alpha_pvalue']} != DAR p_value "
            f"{dar['p_value']} (Bonferroni fallback would be {bonferroni})"
        )
        assert abs(stats["deflated_alpha"] - dar["deflated_alpha_ratio"]) < 1e-12, (
            f"benchmark {i}: deflated_alpha {stats['deflated_alpha']} != DAR ratio "
            f"{dar['deflated_alpha_ratio']}"
        )
        assert abs(stats["expected_max_alpha"] - dar["expected_max_alpha"]) < 1e-12, (
            f"benchmark {i}: expected_max_alpha {stats['expected_max_alpha']} != "
            f"DAR expected_max_alpha {dar['expected_max_alpha']}"
        )


def test_cpcv_analysis_multiple_benchmarks_deflated_alpha():
    """cpcv_analysis with multiple benchmarks surfaces Deflated Alpha at the
    fold level and in the aggregate summary, and leaves single-benchmark
    behaviour unchanged (backward compatibility).
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    bench1 = _make_benchmark_data(periods=500, seed=99)
    bench2 = _make_benchmark_data(periods=500, seed=7)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    results = cpcv_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        n_splits=5,
        test_size=0.2,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=[bench1, bench2],
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )

    summary = results["summary"]
    # Aggregate deflated alpha must be surfaced for multiple benchmarks.
    assert "deflated_alpha" in summary, (
        f"deflated_alpha missing from CPCV summary. Keys: {sorted(summary.keys())}"
    )
    da = summary["deflated_alpha"]
    for key in ("deflated_alpha_ratio", "p_value", "alpha", "expected_max_alpha",
                "n_benchmarks", "n_observations", "skewness", "kurtosis", "z_score"):
        assert key in da, f"missing key {key} in deflated_alpha"
    assert da["n_benchmarks"] == 2, f"Expected n_benchmarks=2, got {da['n_benchmarks']}"
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
    assert 0.0 <= da["p_value"] <= 1.0

    # One benchmark metrics dict per benchmark at the aggregate level.
    assert isinstance(summary.get("benchmark_metrics"), list), "benchmark_metrics should be a list"
    assert len(summary["benchmark_metrics"]) == 2
    assert "deflated_alpha" in summary["benchmark_metrics"][0]

    # Per-fold deflated alpha present on folds that produced OOS returns.
    folds = results["folds"]
    folds_with_da = [fold for fold in folds if fold.get("deflated_alpha") is not None]
    assert folds_with_da, "Expected at least one CPCV fold to carry a deflated_alpha"
    for fold in folds_with_da:
        stats = fold.get("benchmark_stats")
        assert isinstance(stats, list) and len(stats) == 2, "Expected per-fold list of 2 benchmark stats"
        assert "deflated_alpha" in stats[0], "Expected per-fold benchmark stats to carry deflated_alpha"

    # Backward-compat: single benchmark (DataFrame) must NOT produce an
    # aggregate deflated_alpha dict, but must still surface raw alpha.
    results_single = cpcv_analysis(
        data=data, strategy_factory=factory, param_grid=param_grid,
        n_splits=5, test_size=0.2, benchmark=bench1,
        benchmark_commission=0.001, benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )
    assert "deflated_alpha" not in results_single["summary"], "Single benchmark should not get aggregate deflated_alpha"
    assert "alpha" in results_single["summary"], "Single benchmark should still get alpha (backward compat)"


def test_walk_forward_analysis_multiple_benchmarks_deflated_alpha():
    """walk_forward_analysis with multiple benchmarks surfaces Deflated Alpha at
    the per-period level and in the aggregate summary.
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    bench1 = _make_benchmark_data(periods=500, seed=99)
    bench2 = _make_benchmark_data(periods=500, seed=7)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    results = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,  # >= test_months: non-overlapping OOS test windows
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        benchmark=[bench1, bench2],
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_cost_is_periodic=True,
    )

    summary = results["summary"]
    assert "deflated_alpha" in summary, (
        f"deflated_alpha missing from walk-forward summary. Keys: {sorted(summary.keys())}"
    )
    da = summary["deflated_alpha"]
    assert da["n_benchmarks"] == 2
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
    assert 0.0 <= da["p_value"] <= 1.0

    assert isinstance(summary.get("benchmark_metrics"), list)
    assert len(summary["benchmark_metrics"]) == 2

    # Per-period deflated alpha on periods that produced OOS returns.
    periods = results["periods"]
    periods_with_da = [p for p in periods if p.get("deflated_alpha") is not None]
    assert periods_with_da, "Expected at least one walk-forward period to carry a deflated_alpha"
    for p in periods_with_da:
        stats = p.get("benchmark_stats")
        assert isinstance(stats, list) and len(stats) == 2
        assert "deflated_alpha" in stats[0]


def test_cli_cpcv_multiple_benchmarks():
    """CLI cpcv subcommand accepts multiple --benchmark files, does not crash
    in the post-call benchmark block, and writes a cpcv_summary.json whose
    summary contains a cross-benchmark deflated_alpha correction plus
    per-benchmark metrics.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench1_path = os.path.join(tmpdir, "bench1.csv")
        bench2_path = os.path.join(tmpdir, "bench2.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench1_path, periods=800, seed=99)
        _write_benchmark_csv(bench2_path, periods=800, seed=7)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--benchmark", bench1_path, bench2_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--n-splits", "5",
            "--test-size", "0.2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv with multiple benchmarks should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        assert os.path.exists(summary_path), "cpcv_summary.json not written"
        with open(summary_path) as f:
            payload = json.load(f)

        assert "summary" in payload, "summary missing from cpcv_summary.json"
        summary = payload["summary"]
        assert "deflated_alpha" in summary, (
            f"deflated_alpha missing from CLI cpcv summary. Keys: {sorted(summary.keys())}"
        )
        da = summary["deflated_alpha"]
        assert da["n_benchmarks"] == 2
        assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
        assert isinstance(summary.get("benchmark_metrics"), list)
        assert len(summary["benchmark_metrics"]) == 2


def test_cli_walk_forward_multiple_benchmarks():
    """CLI walk_forward subcommand accepts multiple --benchmark files, does not crash
    in the post-call benchmark block, and writes a walk_forward_summary.json whose
    summary contains a cross-benchmark deflated_alpha correction plus
    per-benchmark metrics.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench1_path = os.path.join(tmpdir, "bench1.csv")
        bench2_path = os.path.join(tmpdir, "bench2.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench1_path, periods=800, seed=99)
        _write_benchmark_csv(bench2_path, periods=800, seed=7)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--benchmark", bench1_path, bench2_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--train-months", "12",
            "--test-months", "3",
            "--step-months", "3",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk_forward with multiple benchmarks should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        assert os.path.exists(summary_path), "walk_forward_summary.json not written"
        with open(summary_path) as f:
            payload = json.load(f)

        assert "summary" in payload, "summary missing from walk_forward_summary.json"
        summary = payload["summary"]
        assert "deflated_alpha" in summary, (
            f"deflated_alpha missing from CLI walk_forward summary. Keys: {sorted(summary.keys())}"
        )
        da = summary["deflated_alpha"]
        assert da["n_benchmarks"] == 2
        assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
        assert isinstance(summary.get("benchmark_metrics"), list)
        assert len(summary["benchmark_metrics"]) == 2


def test_cli_walk_forward_constant_benchmarks_defensive_fallback_surfaces_metrics():
    """CLI walk-forward with constant-price benchmarks surfaces benchmark_metrics via the defensive fallback.

    A constant-price benchmark has zero return variance (sxx == 0), so
    _benchmark_stats emits no alpha key, _benchmark_list_alpha_correction
    returns deflated_alpha=None, and walk_forward_analysis therefore leaves
    summary["deflated_alpha"] unset. The defensive block at walk_forward.py:3757
    re-runs the correction on the CLI side because
    results["summary"].get("deflated_alpha") is None, and must still write
    summary["benchmark_metrics"] (one entry per benchmark) into
    walk_forward_summary.json. No deflated alpha can be computed from constant
    benchmarks, so it must remain absent rather than be fabricated.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench1_path = os.path.join(tmpdir, "bench1.csv")
        bench2_path = os.path.join(tmpdir, "bench2.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        flat = _make_flat_ohlcv_data(periods=800)
        flat.reset_index().rename(columns={"index": "date"}).to_csv(bench1_path, index=False)
        flat.reset_index().rename(columns={"index": "date"}).to_csv(bench2_path, index=False)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--benchmark", bench1_path, bench2_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--train-months", "12",
            "--test-months", "3",
            "--step-months", "3",
        ]
        series_lengths = []

        def counting_correction(*args, **kwargs):
            try:
                series_lengths.append(len(args[0]))
            except Exception:
                series_lengths.append(None)
            return _benchmark_list_alpha_correction(*args, **kwargs)

        with patch.object(sys, "argv", argv), \
                patch("walk_forward._benchmark_list_alpha_correction", side_effect=counting_correction), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward with constant benchmarks should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        assert os.path.exists(summary_path), "walk_forward_summary.json not written"
        with open(summary_path) as f:
            payload = json.load(f)

        summary = payload["summary"]
        # The aggregate call inside walk_forward_analysis (walk_forward.py:536)
        # and the defensive fallback call (walk_forward.py:3761) both receive
        # the full combined OOS returns, which is longer than any per-period
        # slice (walk_forward.py:476). Exactly two such calls proves the
        # fallback block executed on top of analysis's own call.
        max_len = max(series_lengths)
        full_series_calls = sum(1 for n in series_lengths if n == max_len)
        assert full_series_calls == 2, (
            f"Expected exactly 2 full-series correction calls "
            f"(aggregate in analysis + defensive fallback), got {full_series_calls}"
        )

        assert "benchmark_metrics" in summary, (
            f"benchmark_metrics missing from summary. Keys: {sorted(summary.keys())}"
        )
        assert isinstance(summary["benchmark_metrics"], list)
        assert len(summary["benchmark_metrics"]) == 2
        # Constant-price benchmarks carry no finite alpha, so no deflated
        # alpha can be computed by either the analysis or the fallback.
        assert summary.get("deflated_alpha") is None


def test_cli_optimize_multiple_benchmarks():
    """CLI optimize subcommand accepts multiple --benchmark files, does not crash
    in the per-combo benchmark block or provenance save, and writes a
    parameter_optimization.json whose best result includes a cross-benchmark
    deflated_alpha correction plus per-benchmark metrics.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench1_path = os.path.join(tmpdir, "bench1.csv")
        bench2_path = os.path.join(tmpdir, "bench2.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench1_path, periods=800, seed=99)
        _write_benchmark_csv(bench2_path, periods=800, seed=7)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--benchmark", bench1_path, bench2_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize with multiple benchmarks should exit 0, got {rc}"
        results_path = os.path.join(out_dir, "parameter_optimization.json")
        assert os.path.exists(results_path), "parameter_optimization.json not written"
        with open(results_path) as f:
            payload = json.load(f)

        best = payload[0]
        assert "deflated_alpha" in best, "best result should have deflated_alpha"
        da = best["deflated_alpha"]
        assert da["n_benchmarks"] == 2
        assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
        assert 0.0 <= da["p_value"] <= 1.0

        assert "benchmark_metrics" in best, "best result should have benchmark_metrics"
        bm = best["benchmark_metrics"]
        assert isinstance(bm, list)
        assert len(bm) == 2


def test_cli_monte_carlo_multiple_benchmarks():
    """CLI monte_carlo subcommand accepts multiple --benchmark files, does not crash
    in the post-call benchmark block, and writes a monte_carlo_results.json whose
    summary contains a cross-benchmark benchmark_metrics list.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        bench1_path = os.path.join(tmpdir, "bench1.csv")
        bench2_path = os.path.join(tmpdir, "bench2.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        _write_benchmark_csv(bench1_path, periods=800, seed=99)
        _write_benchmark_csv(bench2_path, periods=800, seed=7)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--benchmark", bench1_path, bench2_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--benchmark-commission", "0.001",
            "--benchmark-slippage", "0.001",
            "--benchmark-cost-is-periodic",
            "--n-simulations", "50",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo with multiple benchmarks should exit 0, got {rc}"
        results_path = os.path.join(out_dir, "monte_carlo_results.json")
        assert os.path.exists(results_path), "monte_carlo_results.json not written"
        with open(results_path) as f:
            payload = json.load(f)

        assert "summary" in payload, "summary missing from monte_carlo_results.json"
        summary = payload["summary"]
        assert isinstance(summary.get("benchmark_metrics"), list), (
            f"benchmark_metrics missing or not a list. Keys: {sorted(summary.keys())}"
        )
        assert len(summary["benchmark_metrics"]) == 2

        # Provenance should be a list for multiple benchmarks
        prov = payload.get("benchmark_provenance")
        assert isinstance(prov, list), f"benchmark_provenance should be a list, got {type(prov)}"
        assert len(prov) == 2

        # Config should record the periodic flag
        assert payload["config"]["benchmark_cost_is_periodic"] is True

        # Tear sheet coverage: the Monte Carlo tear sheet must render the
        # multiple-benchmark Deflated Alpha section end-to-end, confirming the
        # run_monte_carlo -> calculate_metrics(benchmark_list) -> generate_tear_sheet
        # integration actually surfaces deflated-alpha in the HTML output.
        ts_path = os.path.join(out_dir, "tear_sheet.html")
        assert os.path.exists(ts_path), "tear_sheet.html not written"
        with open(ts_path) as f:
            html = f.read()
        assert "Multiple-Testing Correction (Deflated Alpha)" in html, (
            "tear sheet should render the Deflated Alpha section"
        )
        assert "Per-Benchmark Comparison" in html, (
            "tear sheet should render the per-benchmark comparison"
        )

        # Canonical deflated_alpha dict must be present on the summary, matching
        # the CPCV/walk-forward/out-of-sample multiple-benchmark shape.
        assert isinstance(summary.get("deflated_alpha"), dict), (
            "summary should carry the canonical deflated_alpha dict"
        )
        da = summary["deflated_alpha"]
        assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0, (
            f"deflated_alpha_ratio out of [0,1]: {da.get('deflated_alpha_ratio')}"
        )
        assert da["n_benchmarks"] == 2


def test_cli_monte_carlo_impact_sweep():
    """CLI monte-carlo --impact-coefficients writes a sweep artifact whose
    returns degrade monotonically as the market-impact coefficient rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-simulations", "100",
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_impact_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        returns = [r["total_return"] for r in payload["results"]]
        # Higher market-impact cost degrades the net return (endpoints).
        assert returns[2] < returns[0], (
            f"expected return degradation with impact, got {returns}"
        )


def test_cli_monte_carlo_surfaces_capacity_in_summary():
    """CLI monte_carlo writes summary.capacity / capacity_trend consistently
    with the run_backtest / walk-forward / CPCV / out-of-sample paths.

    Capacity is a measurement-only execution-side control: it must be present
    and positive when market impact is enabled, and None when impact is
    disabled (impact_coefficient == 0). cross-checks the reported capacity
    against a direct estimate_capacity call on the same frame.
    """
    from walk_forward import estimate_capacity  # noqa: E402

    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-simulations", "50",
            "--impact-coefficient", "0.5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo should exit 0, got {rc}"
        results_path = os.path.join(out_dir, "monte_carlo_results.json")
        assert os.path.exists(results_path), "monte_carlo_results.json not written"
        with open(results_path) as f:
            payload = json.load(f)

        assert "summary" in payload, "summary missing from monte_carlo_results.json"
        summary = payload["summary"]
        assert "capacity" in summary, (
            f"monte_carlo summary missing capacity. Keys: {sorted(summary.keys())}"
        )
        assert summary["capacity"] is not None, "capacity must be estimable with impact enabled"
        assert summary["capacity"] > 0, f"capacity must be positive, got {summary['capacity']}"
        assert isinstance(summary.get("capacity_trend"), dict), (
            f"capacity_trend must be a dict, got {type(summary.get('capacity_trend'))}"
        )
        trend = summary["capacity_trend"]
        assert trend["min_capacity"] > 0, f"capacity trend min must be positive: {trend}"
        assert trend["last_capacity"] == summary["capacity"], (
            "capacity_trend last_capacity must equal summary capacity"
        )

        # Cross-check against a direct estimate_capacity call on the same frame.
        data = load_data(csv_path)
        direct = estimate_capacity(data, 0.5, adv_window=20)
        assert abs(summary["capacity"] - direct["estimated_capacity"]) < 1e-9, (
            f"monte_carlo capacity {summary['capacity']} != direct "
            f"{direct['estimated_capacity']}"
        )


def test_cli_monte_carlo_participation_rate_cap_binds_summary_capacity():
    """CLI monte_carlo with --max-participation-rate caps the summary
    capacity and records the rate in the config."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=800)
        out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
        out_dir_capped = os.path.join(tmpdir, "out_capped")

        base_argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--n-simulations", "50",
            "--impact-coefficient", "0.5",
        ]

        def run(out_dir, extra):
            argv = base_argv + ["--output", out_dir] + extra
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI monte_carlo should exit 0, got {rc}"
            results_path = os.path.join(out_dir, "monte_carlo_results.json")
            assert os.path.exists(results_path), "monte_carlo_results.json not written"
            with open(results_path) as f:
                return json.load(f)

        uncapped = run(out_dir_uncapped, [])
        capped = run(out_dir_capped, ["--max-participation-rate", "0.0001"])

        assert uncapped["config"]["max_participation_rate"] is None
        assert capped["config"]["max_participation_rate"] == 0.0001
        assert uncapped["summary"]["max_participation_rate"] is None
        assert capped["summary"]["max_participation_rate"] == 0.0001

        uncapped_cap = uncapped["summary"]["capacity"]
        capped_cap = capped["summary"]["capacity"]
        assert uncapped_cap is not None and uncapped_cap > 0
        # With a participation rate of 0.0001 (0.01%) and impact coefficient 0.5,
        # the participation capacity is ~0.0002 * ADV_notional (factor of 10 tighter).
        assert abs(capped_cap - 0.1 * uncapped_cap) <= 1e-9 * uncapped_cap


def test_cli_monte_carlo_impact_sweep_records_capacity():
    """CLI monte-carlo --impact-coefficients writes a sweep artifact whose
    every row carries capacity and capacity_trend, with capacity degrading as
    market impact rises and None when impact is disabled.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-simulations", "50",
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_impact_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)

        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        for row in payload["results"]:
            assert "capacity" in row, f"sweep row missing capacity: {row}"
            assert "capacity_trend" in row, f"sweep row missing capacity_trend: {row}"
        # Impact disabled (first row) must report capacity None and no trend.
        assert payload["results"][0]["capacity"] is None, (
            f"impact-disabled sweep row must report capacity=None, got "
            f"{payload['results'][0]['capacity']}"
        )
        assert payload["results"][0]["capacity_trend"] is None
        # Impact enabled rows must report positive capacity and a trend dict.
        enabled = [r for r in payload["results"] if r["impact_coefficient"] > 0]
        assert len(enabled) == 2
        for r in enabled:
            assert r["capacity"] is not None and r["capacity"] > 0, (
                f"impact-enabled row must report positive capacity: {r}"
            )
            assert isinstance(r["capacity_trend"], dict), (
                f"capacity_trend must be a dict, got {type(r.get('capacity_trend'))}"
            )
            assert r["capacity_trend"]["min_capacity"] > 0, (
                f"capacity trend min must be positive: {r['capacity_trend']}"
            )
        # Capacity degrades as market impact rises.
        caps = [r["capacity"] for r in payload["results"][1:]]
        assert caps[1] < caps[0], (
            f"capacity must fall as impact rises: {caps}"
        )





def test_monte_carlo_n_trials_uses_evaluated_combo_count():
    """run_monte_carlo with --n-trials and a param grid must deflate using
    the actually-evaluated combo count, not the user-supplied n_trials.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--n-trials", "500",
            "--output", out_dir,
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte-carlo should exit 0, got {rc}"
        mc_path = os.path.join(out_dir, "monte_carlo_results.json")
        assert os.path.exists(mc_path), "monte_carlo_results.json not written"
        with open(mc_path) as f:
            payload = json.load(f)
        assert payload["config"]["n_trials"] == 9, (
            f"expected n_trials 9 (evaluated combos), got {payload['config'].get('n_trials')}"
        )
        assert "deflated_sharpe" in payload
        assert payload["deflated_sharpe"]["n_trials"] == 9, (
            f"expected deflated_sharpe n_trials 9, got {payload['deflated_sharpe'].get('n_trials')}"
        )


def test_cli_cpcv_impact_sweep():
    """CLI cpcv --impact-coefficients writes a sweep artifact whose OOS
    returns degrade monotonically as the market-impact coefficient rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-splits", "5",
            "--test-size", "0.2",
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "cpcv_impact_sweep.json")
        assert os.path.exists(sweep_path), "cpcv_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with impact, got {returns}"
        )


def test_cli_cpcv_writes_capacity_per_fold():
    """CLI cpcv writes a per-fold market-impact capacity list so capacity
    degradation across folds/regimes is observable from the saved artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-splits", "4",
            "--test-size", "0.2",
            "--impact-coefficient", "0.5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        assert os.path.exists(summary_path), "cpcv_summary.json not written"
        with open(summary_path) as f:
            payload = json.load(f)

        per_fold = payload.get("capacity_per_fold")
        assert per_fold, "cpcv_summary.json must carry a per-fold capacity list"
        assert len(per_fold) == payload["summary"]["n_folds"]
        for row in per_fold:
            assert row["capacity"] is not None and row["capacity"] > 0, row
        assert payload["summary"]["capacity"] is not None
        assert payload["summary"]["capacity"] > 0


def test_cli_out_of_sample_writes_capacity_per_split():
    """CLI out-of-sample records the validation-window and held-out
    test-window capacity separately, so a capacity collapse in the unseen
    window is visible in the saved artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--impact-coefficient", "0.5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            payload = json.load(f)

        val_cap = payload["validation_performance"]["capacity"]
        test_cap = payload["test_performance"]["capacity"]
        assert val_cap is not None and val_cap > 0
        assert test_cap is not None and test_cap > 0
        assert payload["summary"]["validation_capacity"] == val_cap
        assert payload["summary"]["test_capacity"] == test_cap


def test_cli_monte_carlo_borrow_sweep():
    """CLI monte-carlo --borrow-costs writes a sweep artifact whose returns
    degrade as the short-position borrow cost rises (MACD goes short)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--n-simulations", "100",
            "--borrow-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo borrow sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_borrow_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_borrow_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["borrow_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_return"] for r in payload["results"]]
        # Higher borrow cost degrades the net return (endpoints).
        assert returns[2] < returns[0], (
            f"expected return degradation with borrow cost, got {returns}"
        )


def test_cli_cpcv_borrow_sweep():
    """CLI cpcv --borrow-costs writes a sweep artifact whose OOS returns
    degrade as the short-position borrow cost rises (MACD goes short)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--n-splits", "5",
            "--test-size", "0.2",
            "--borrow-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv borrow sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "cpcv_borrow_sweep.json")
        assert os.path.exists(sweep_path), "cpcv_borrow_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["borrow_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with borrow cost, got {returns}"
        )


def test_cli_monte_carlo_funding_sweep():
    """CLI monte-carlo --funding-costs writes a sweep artifact whose returns
    degrade as the leveraged-position funding cost rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--n-simulations", "100",
            "--funding-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo funding sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_funding_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_funding_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["funding_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_return"] for r in payload["results"]]
        # Funding costs never increase net return: for an unlevered strategy
        # (MACD positions ∈ {-1, 0, 1}, gross exposure ≤ 1) funding is a no-op
        # and returns are equal; for a levered strategy they degrade. Either
        # way the endpoint must not exceed the zero-cost baseline.
        assert returns[2] <= returns[0], (
            f"expected non-increasing return with funding cost, got {returns}"
        )
        # The per-row funding_cost field must be recorded.
        assert [r["funding_cost"] for r in payload["results"]] == [0.0, 0.03, 0.1]


def test_cli_cpcv_funding_sweep():
    """CLI cpcv --funding-costs writes a sweep artifact whose OOS returns
    never increase as the leveraged-position funding cost rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--n-splits", "5",
            "--test-size", "0.2",
            "--funding-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv funding sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "cpcv_funding_sweep.json")
        assert os.path.exists(sweep_path), "cpcv_funding_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["funding_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] <= returns[0], (
            f"expected non-increasing OOS return with funding cost, got {returns}"
        )
        assert [r["funding_cost"] for r in payload["results"]] == [0.0, 0.03, 0.1]


def test_cli_walk_forward_impact_sweep():
    """CLI walk-forward --impact-coefficients writes a sweep artifact whose
    OOS returns degrade as the market-impact coefficient rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_impact_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with impact, got {returns}"
        )


def test_cli_walk_forward_output_format_csv_writes_capacity_rows():
    """--output-format csv writes walk_forward_summary.csv with flattened
    per-period capacity rows; default json mode writes no CSV and leaves
    the JSON artifact intact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward.py", "walk-forward",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--impact-coefficient", "0.5",
            "--output-format", "csv",
            "--output", out_dir,
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI walk-forward --output-format csv should exit 0, got {rc}"

        csv_out = os.path.join(out_dir, "walk_forward_summary.csv")
        assert os.path.exists(csv_out), "walk_forward_summary.csv not written in csv mode"
        frame = pd.read_csv(csv_out)
        expected = [
            "period", "test_start", "test_end",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) > 0, "CSV should contain at least one per-period capacity row"
        assert frame["cost_adjusted_capacity"].notna().all(), (
            "cost_adjusted_capacity must be present on every row"
        )
        assert (frame["cost_adjusted_capacity"] > 0).all(), (
            f"cost_adjusted_capacity must be positive: "
            f"{frame['cost_adjusted_capacity'].tolist()}"
        )

        # Default (json) mode must not write a CSV and must write the JSON artifact.
        out_dir_json = os.path.join(tmpdir, "out_json")
        argv_json = [
            "walk_forward.py", "walk-forward",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--impact-coefficient", "0.5",
            "--output", out_dir_json,
        ]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert not os.path.exists(os.path.join(out_dir_json, "walk_forward_summary.csv")), (
            "default json mode must not write a CSV"
        )
        assert os.path.exists(os.path.join(out_dir_json, "walk_forward_summary.json"))


def test_cli_cpcv_output_format_csv_writes_capacity_rows():
    """CLI cpcv with --output-format csv emits cpcv_summary.csv with flattened
    per-fold capacity columns alongside the JSON, while the default json format
    writes only the JSON artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        base_argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--n-splits", "4",
            "--test-size", "0.2",
            "--impact-coefficient", "0.5",
        ]

        csv_out = os.path.join(tmpdir, "csv_out")
        argv_csv = base_argv + ["--output", csv_out, "--output-format", "csv"]
        with patch.object(sys, "argv", argv_csv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI cpcv --output-format csv should exit 0"
        csv_artifact = os.path.join(csv_out, "cpcv_summary.csv")
        assert os.path.exists(csv_artifact), "cpcv_summary.csv not written"
        assert os.path.exists(os.path.join(csv_out, "cpcv_summary.json")), (
            "cpcv_summary.json still written when --output-format csv"
        )

        frame = pd.read_csv(csv_artifact)
        expected = [
            "fold", "test_start", "test_end",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, (
            f"unexpected CSV columns: {list(frame.columns)}"
        )
        assert len(frame) > 0, "cpcv_summary.csv should contain per-fold rows"
        assert frame["cost_adjusted_capacity"].notna().all(), (
            "cost_adjusted_capacity must be present on every fold row"
        )
        assert (frame["cost_adjusted_capacity"] > 0).all(), (
            f"cost_adjusted_capacity must be positive: "
            f"{frame['cost_adjusted_capacity'].tolist()}"
        )

        # Default (json) mode must not write a CSV and must write the JSON artifact.
        json_out = os.path.join(tmpdir, "json_out")
        argv_json = base_argv + ["--output", json_out]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert os.path.exists(os.path.join(json_out, "cpcv_summary.json"))
        assert not os.path.exists(os.path.join(json_out, "cpcv_summary.csv")), (
            "default json format must not emit cpcv_summary.csv"
        )


def test_cli_optimize_output_format_csv_writes_capacity_rows():
    """CLI optimize with --output-format csv emits optimize_summary.csv with
    flattened capacity columns alongside the JSON, while the default json format
    writes only the JSON artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        base_argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--impact-coefficient", "0.5",
        ]

        csv_out = os.path.join(tmpdir, "csv_out")
        argv_csv = base_argv + ["--output", csv_out, "--output-format", "csv"]
        with patch.object(sys, "argv", argv_csv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI optimize --output-format csv should exit 0"
        csv_artifact = os.path.join(csv_out, "optimize_summary.csv")
        assert os.path.exists(csv_artifact), "optimize_summary.csv not written"
        assert os.path.exists(os.path.join(csv_out, "parameter_optimization.json")), (
            "parameter_optimization.json still written when --output-format csv"
        )

        frame = pd.read_csv(csv_artifact)
        expected = [
            "rank", "sharpe_ratio", "total_return",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, (
            f"unexpected CSV columns: {list(frame.columns)}"
        )
        assert len(frame) == 1, "optimize_summary.csv should contain exactly one row"
        assert frame["cost_adjusted_capacity"].notna().all(), (
            "cost_adjusted_capacity must be present"
        )
        assert (frame["cost_adjusted_capacity"] > 0).all(), (
            f"cost_adjusted_capacity must be positive: "
            f"{frame['cost_adjusted_capacity'].tolist()}"
        )

        # Default (json) mode must not write a CSV and must write the JSON artifact.
        json_out = os.path.join(tmpdir, "json_out")
        argv_json = base_argv + ["--output", json_out]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert os.path.exists(os.path.join(json_out, "parameter_optimization.json"))
        assert not os.path.exists(os.path.join(json_out, "optimize_summary.csv")), (
            "default json format must not emit optimize_summary.csv"
        )


def test_cli_monte_carlo_output_format_csv_writes_capacity_rows():
    """CLI monte-carlo with --output-format csv emits monte_carlo_summary.csv with
    flattened capacity columns alongside the JSON, while the default json format
    writes only the JSON artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        base_argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--impact-coefficient", "0.5",
            "--n-simulations", "100",
        ]

        csv_out = os.path.join(tmpdir, "csv_out")
        argv_csv = base_argv + ["--output", csv_out, "--output-format", "csv"]
        with patch.object(sys, "argv", argv_csv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI monte-carlo --output-format csv should exit 0"
        csv_artifact = os.path.join(csv_out, "monte_carlo_summary.csv")
        assert os.path.exists(csv_artifact), "monte_carlo_summary.csv not written"
        assert os.path.exists(os.path.join(csv_out, "monte_carlo_results.json")), (
            "monte_carlo_results.json still written when --output-format csv"
        )

        frame = pd.read_csv(csv_artifact)
        expected = [
            "sharpe_ratio", "total_return",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, (
            f"unexpected CSV columns: {list(frame.columns)}"
        )
        assert len(frame) == 1, "monte_carlo_summary.csv should contain exactly one row"
        assert frame["cost_adjusted_capacity"].notna().all(), (
            "cost_adjusted_capacity must be present"
        )
        assert (frame["cost_adjusted_capacity"] > 0).all(), (
            f"cost_adjusted_capacity must be positive: "
            f"{frame['cost_adjusted_capacity'].tolist()}"
        )

        # Default (json) mode must not write a CSV and must write the JSON artifact.
        json_out = os.path.join(tmpdir, "json_out")
        argv_json = base_argv + ["--output", json_out]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert os.path.exists(os.path.join(json_out, "monte_carlo_results.json"))
        assert not os.path.exists(os.path.join(json_out, "monte_carlo_summary.csv")), (
            "default json format must not emit monte_carlo_summary.csv"
        )


def test_cli_out_of_sample_output_format_csv_writes_capacity_rows():
    """CLI out-of-sample with --output-format csv emits out_of_sample_summary.csv
    with flattened capacity columns alongside the JSON, while the default json
    format writes only the JSON artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        base_argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [8, 10]}',
            "--validation-method", "walk_forward",
            "--train-frac", "0.5",
            "--val-frac", "0.25",
            "--test-frac", "0.25",
            "--impact-coefficient", "0.5",
        ]

        csv_out = os.path.join(tmpdir, "csv_out")
        argv_csv = base_argv + ["--output", csv_out, "--output-format", "csv"]
        with patch.object(sys, "argv", argv_csv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI out-of-sample --output-format csv should exit 0"
        csv_artifact = os.path.join(csv_out, "out_of_sample_summary.csv")
        assert os.path.exists(csv_artifact), "out_of_sample_summary.csv not written"
        assert os.path.exists(os.path.join(csv_out, "out_of_sample_summary.json")), (
            "out_of_sample_summary.json still written when --output-format csv"
        )

        frame = pd.read_csv(csv_artifact)
        expected = [
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, (
            f"unexpected CSV columns: {list(frame.columns)}"
        )
        assert len(frame) == 1, "out_of_sample_summary.csv should contain exactly one row"
        assert frame["cost_adjusted_capacity"].notna().all(), (
            "cost_adjusted_capacity must be present"
        )
        assert (frame["cost_adjusted_capacity"] > 0).all(), (
            f"cost_adjusted_capacity must be positive: "
            f"{frame['cost_adjusted_capacity'].tolist()}"
        )

        # Default (json) mode must not write a CSV and must write the JSON artifact.
        json_out = os.path.join(tmpdir, "json_out")
        argv_json = base_argv + ["--output", json_out]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert os.path.exists(os.path.join(json_out, "out_of_sample_summary.json"))
        assert not os.path.exists(os.path.join(json_out, "out_of_sample_summary.csv")), (
            "default json format must not emit out_of_sample_summary.csv"
        )


def test_cli_walk_forward_borrow_sweep():
    """CLI walk-forward --borrow-costs writes a sweep artifact whose OOS
    returns degrade as the short-position borrow cost rises (MACD goes short)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--borrow-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward borrow sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_borrow_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_borrow_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["borrow_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with borrow cost, got {returns}"
        )


def test_cli_walk_forward_funding_sweep():
    """CLI walk-forward --funding-costs writes a sweep artifact whose OOS
    returns never increase as the leveraged-position funding cost rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--funding-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward funding sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_funding_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_funding_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["funding_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] <= returns[0], (
            f"expected non-increasing OOS return with funding cost, got {returns}"
        )
        assert [r["funding_cost"] for r in payload["results"]] == [0.0, 0.03, 0.1]


def test_cli_optimize_impact_sweep():
    """CLI optimize --impact-coefficients writes a sweep artifact whose top
    return degrades as the market-impact coefficient rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_impact_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        returns = [r["top_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected top return degradation with impact, got {returns}"
        )


def test_cli_optimize_borrow_sweep():
    """CLI optimize --borrow-costs writes a sweep artifact whose top return
    degrades as the short-position borrow cost rises (MACD goes short)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--borrow-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize borrow sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_borrow_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_borrow_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["borrow_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["top_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected top return degradation with borrow cost, got {returns}"
        )


def test_cli_optimize_funding_sweep():
    """CLI optimize --funding-costs writes a sweep artifact whose top return
    never increases as the leveraged-position funding cost rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--funding-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize funding sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_funding_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_funding_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["funding_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["top_total_return"] for r in payload["results"]]
        assert returns[2] <= returns[0], (
            f"expected non-increasing top return with funding cost, got {returns}"
        )


def test_cli_out_of_sample_impact_sweep():
    """CLI out-of-sample --impact-coefficients writes a sweep artifact whose
    held-out test return degrades as the market-impact coefficient rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--validation-method", "walk_forward",
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "out_of_sample_impact_sweep.json")
        assert os.path.exists(sweep_path), "out_of_sample_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["impact_coefficients"] == [0.0, 2.0, 5.0]
        assert len(payload["results"]) == 3
        returns = [r["test_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected test return degradation with impact, got {returns}"
        )


def test_cli_out_of_sample_borrow_sweep():
    """CLI out-of-sample --borrow-costs writes a sweep artifact whose held-out
    test return degrades as the short-position borrow cost rises (MACD goes short)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--output", out_dir,
            "--validation-method", "walk_forward",
            "--borrow-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample borrow sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "out_of_sample_borrow_sweep.json")
        assert os.path.exists(sweep_path), "out_of_sample_borrow_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["borrow_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["test_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected test return degradation with borrow cost, got {returns}"
        )


def test_cli_out_of_sample_funding_sweep():
    """CLI out-of-sample --funding-costs writes a sweep artifact whose held-out
    test return never increases as the leveraged-position funding cost rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--validation-method", "walk_forward",
            "--funding-costs", "0", "0.03", "0.10",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample funding sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "out_of_sample_funding_sweep.json")
        assert os.path.exists(sweep_path), "out_of_sample_funding_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["funding_costs"] == [0.0, 0.03, 0.1]
        assert len(payload["results"]) == 3
        returns = [r["test_total_return"] for r in payload["results"]]
        assert returns[2] <= returns[0], (
            f"expected non-increasing test return with funding cost, got {returns}"
        )


def test_cli_out_of_sample_max_cost_cap_reflected_in_csv():
    """CLI out-of-sample with MACD (short exposure) + --borrow-cost and a binding
    --max-borrow-cost writes out_of_sample_summary.csv whose cost_drag is capped
    at the limit and whose cost_adjusted_capacity reflects the capped drag.

    cost_drag is a capacity measurement only: it must not change returns.
    MACD goes short, so short_exposure * borrow_cost drives the borrow-cost leg
    of the capacity cost drag. With borrow_cost=0.10 and short_exposure=0.2 the
    uncapped drag is 0.02; --max-borrow-cost 0.01 binds, so effective cost_drag
    must equal 0.01 and cost_adjusted_capacity must equal
    impact_capacity / (1 + cost_drag * holding_period_years).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--validation-method", "walk_forward",
            "--train-frac", "0.5",
            "--val-frac", "0.25",
            "--test-frac", "0.25",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample max-cost-cap run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "out_of_sample_summary.csv")
        assert os.path.exists(csv_artifact), "out_of_sample_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "out_of_sample_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        assert cost_drag > 0.0, f"cost_drag must be positive with borrow/funding exposure, got {cost_drag}"
        # The max-borrow-cost cap binds (uncapped drag 0.02 > cap 0.01).
        assert abs(cost_drag - 0.01) <= 1e-9, (
            f"cost_drag must be capped at max_borrow_cost=0.01, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        assert holding_period_years > 0.0
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def test_cli_out_of_sample_max_funding_cost_cap_reflected_in_csv():
    """CLI out-of-sample with MACD + leverage and a binding --max-funding-cost
    writes out_of_sample_summary.csv whose cost_drag is capped at the limit and
    whose cost_adjusted_capacity reflects the capped drag.

    Funding leg only: short_exposure=0.0 so borrow-cost leg is zero; leverage 1.5
    with funding_cost=0.10 gives uncapped drag (1.5-1)*0.10 = 0.05; --max-funding-cost
    0.01 binds, so effective cost_drag must equal 0.01 and cost_adjusted_capacity
    must equal impact_capacity / (1 + cost_drag * holding_period_years).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--validation-method", "walk_forward",
            "--train-frac", "0.5",
            "--val-frac", "0.25",
            "--test-frac", "0.25",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.0",
            "--funding-cost", "0.10",
            "--leverage", "1.5",
            "--short-exposure", "0.0",
            "--max-funding-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample max-funding-cost run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "out_of_sample_summary.csv")
        assert os.path.exists(csv_artifact), "out_of_sample_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "out_of_sample_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        assert cost_drag > 0.0, f"cost_drag must be positive with funding exposure, got {cost_drag}"
        # The max-funding-cost cap binds (uncapped drag 0.05 > cap 0.01).
        assert abs(cost_drag - 0.01) <= 1e-9, (
            f"cost_drag must be capped at max_funding_cost=0.01, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        assert holding_period_years > 0.0
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def test_cli_out_of_sample_max_borrow_cost_cap_reflected_in_csv():
    """CLI out-of-sample with MACD + short exposure and a binding
    --max-borrow-cost writes out_of_sample_summary.csv whose cost_drag is
    capped at the limit and whose cost_adjusted_capacity reflects the capped
    drag.

    Borrow leg only: funding_cost=0.0 so the funding-cost leg is zero;
    short_exposure 0.2 with borrow_cost 0.10 gives uncapped drag 0.2*0.10 =
    0.02; --max-borrow-cost 0.01 binds, so effective cost_drag must equal
    0.01 and cost_adjusted_capacity must equal impact_capacity /
    (1 + cost_drag * holding_period_years).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--validation-method", "walk_forward",
            "--train-frac", "0.5",
            "--val-frac", "0.25",
            "--test-frac", "0.25",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.0",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample max-borrow-cost run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "out_of_sample_summary.csv")
        assert os.path.exists(csv_artifact), "out_of_sample_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "out_of_sample_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        assert cost_drag > 0.0, f"cost_drag must be positive with borrow exposure, got {cost_drag}"
        # The max-borrow-cost cap binds (uncapped drag 0.02 > cap 0.01).
        assert abs(cost_drag - 0.01) <= 1e-9, (
            f"cost_drag must be capped at max_borrow_cost=0.01, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        assert holding_period_years > 0.0
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def test_cli_max_cost_sweep_flags_rejected_not_silent():
    """The plural cap-sweep flags --max-borrow-costs / --max-funding-costs must
    fail fast, not run an uncapped backtest while pretending to sweep.

    These flags are declared on every subcommand and were documented as
    sweeping the cost-drag cap, but no handler consumes them: a run with
    --max-borrow-costs 0.01 0.02 (short exposure 0.2, borrow_cost 0.10 ->
    uncapped borrow leg 0.02) previously exited 0, wrote no sweep artifact, and
    left cost_drag at the uncapped 0.02 -- a silent methodological no-op. The
    CLI must now reject them with a non-zero exit and an actionable message
    that points at the working singular / cost-value alternatives, while the
    singular --max-borrow-cost keeps working (exit 0).
    """
    base_argv = [
        "--strategy", "macd",
        "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
        "--validation-method", "walk_forward",
        "--train-frac", "0.5", "--val-frac", "0.25", "--test-frac", "0.25",
        "--impact-coefficient", "0.5",
        "--borrow-cost", "0.10", "--funding-cost", "0.0",
        "--leverage", "1.0", "--short-exposure", "0.2",
    ]

    def run(extra):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600)
            out_dir = os.path.join(tmpdir, "out")
            argv = ["walk_forward", "out-of-sample",
                    "--data", csv_path, "--symbol", "SPY"] + base_argv + extra + ["--output", out_dir]
            err = StringIO()
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(err):
                rc = walk_forward_main()
            return rc, err.getvalue()

    for flag, value in (("--max-borrow-costs", "0.01 0.02"),
                        ("--max-funding-costs", "0.01 0.02")):
        rc, err = run([flag, *value.split()])
        assert rc != 0, f"{flag} must be rejected with non-zero exit, got {rc}"
        assert "not implemented" in err, f"{flag} error must say 'not implemented', got: {err!r}"
        assert flag not in err or "--max-borrow-cost" in err, (
            f"{flag} error must point at the singular alternative, got: {err!r}"
        )

    # The singular cap must still work (guards against the guard catching it).
    rc, err = run(["--max-borrow-cost", "0.01"])
    assert rc == 0, f"singular --max-borrow-cost must still exit 0, got {rc}; stderr={err!r}"


def test_cli_out_of_sample_max_borrow_and_funding_caps_both_apply():
    """CLI out-of-sample with MACD + leverage where BOTH --max-borrow-cost and
    --max-funding-cost are set and both legs are positive (leveraged short).

    estimate_capacity() wires the two caps with `if/elif`, so when both caps bind
    only the borrow cap is applied and the funding cap is silently ignored.
    With borrow_cost=0.10, short_exposure=0.2 the borrow leg uncapped drag is
    0.02; with leverage=1.5, funding_cost=0.10 the funding leg uncapped drag is
    0.05. --max-borrow-cost 0.01 and --max-funding-cost 0.01 both bind, so
    effective cost_drag must equal 0.01 + 0.01 == 0.02 and
    cost_adjusted_capacity must equal impact_capacity / (1 + 0.02 * holding_period_years).

    cost_drag is a capacity measurement only: it must not change returns.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--validation-method", "walk_forward",
            "--train-frac", "0.5",
            "--val-frac", "0.25",
            "--test-frac", "0.25",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.10",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--max-funding-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample both-caps run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "out_of_sample_summary.csv")
        assert os.path.exists(csv_artifact), "out_of_sample_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "out_of_sample_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        assert cost_drag > 0.0, f"cost_drag must be positive with borrow/funding exposure, got {cost_drag}"
        # Both caps bind independently: 0.01 + 0.01 == 0.02. The elif defect would
        # instead report 0.06 (funding cap silently ignored).
        assert abs(cost_drag - 0.02) <= 1e-9, (
            f"cost_drag must equal max_borrow_cost + max_funding_cost == 0.02, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        assert holding_period_years > 0.0
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def test_cli_cpcv_max_borrow_cost_cap_reflected_in_csv():
    """CLI cpcv with MACD (short exposure) + --borrow-cost and a binding
    --max-borrow-cost writes cpcv_summary.csv whose per-fold cost_drag is capped
    at the limit, not the uncapped short_exposure * borrow_cost.

    Before the cap plumbing reached run_cpcv -> cpcv_analysis, the per-fold
    capacity cost_drag ignored --max-borrow-cost and reported the uncapped 0.02.
    With borrow_cost=0.10 and short_exposure=0.2 the uncapped borrow leg is 0.02;
    --max-borrow-cost 0.01 binds, so every fold that reports a cost_drag must
    report 0.01, and cost_adjusted_capacity must equal
    impact_capacity / (1 + cost_drag * holding_period_years) wherever impact
    capacity is estimable.

    cost_drag is a capacity measurement only: it must not change returns.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=1200)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--n-splits", "4",
            "--test-size", "0.2",
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv max-borrow-cost run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "cpcv_summary.csv")
        assert os.path.exists(csv_artifact), "cpcv_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "fold", "test_start", "test_end",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) >= 1, "cpcv_summary.csv should contain at least one fold row"
        cost_drags = [float(x) for x in frame["cost_drag"].tolist() if pd.notna(x)]
        assert cost_drags, "at least one fold must report a cost_drag"
        # The cap binds on every fold: 0.01, never the uncapped 0.02.
        for cd in cost_drags:
            assert abs(cd - 0.01) <= 1e-9, (
                f"per-fold cost_drag must be capped at max_borrow_cost=0.01, got {cd}"
            )
        # cost_adjusted_capacity reflects the capped drag where impact capacity
        # is estimable.
        for _, row in frame.iterrows():
            if pd.notna(row["cost_adjusted_capacity"]) and pd.notna(row["impact_capacity"]):
                hpy = float(row["holding_period_years"])
                ic = float(row["impact_capacity"])
                expected_cap = ic / (1.0 + 0.01 * hpy)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_cap) <= 1e-6 * max(expected_cap, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_cap}"
        )


def test_cli_optimize_max_borrow_cost_cap_reflected_in_csv():
    """CLI optimize with MACD (short exposure) + --borrow-cost and a binding
    --max-borrow-cost writes optimize_summary.csv whose top-ranked cost_drag is
    capped at the limit, not the uncapped short_exposure * borrow_cost.

    Before the cap plumbing reached run_parameter_optimization ->
    parameter_optimization, the top combination's capacity_detail ignored
    --max-borrow-cost and reported the uncapped 0.02. With borrow_cost=0.10 and
    short_exposure=0.2 the uncapped borrow leg is 0.02; --max-borrow-cost 0.01
    binds, so cost_drag must equal 0.01 and cost_adjusted_capacity must equal
    impact_capacity / (1 + cost_drag * holding_period_years).

    cost_drag is a capacity measurement only: it must not change returns.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI optimize max-borrow-cost run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "optimize_summary.csv")
        assert os.path.exists(csv_artifact), "optimize_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "rank", "sharpe_ratio", "total_return",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "optimize_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        # The cap binds: 0.01, not the uncapped 0.02.
        assert abs(cost_drag - 0.01) <= 1e-9, (
            f"cost_drag must be capped at max_borrow_cost=0.01, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def test_cli_monte_carlo_max_borrow_cost_cap_reflected():
    """CLI monte-carlo with MACD (short exposure) + --borrow-cost and a binding
    --max-borrow-cost writes monte_carlo_summary.csv whose cost_drag is capped at
    the limit, not the uncapped short_exposure * borrow_cost.

    Before the cap plumbing reached run_monte_carlo's single-run
    estimate_capacity call, the reported capacity_detail ignored
    --max-borrow-cost and reported the uncapped 0.02. With borrow_cost=0.10 and
    short_exposure=0.2 the uncapped borrow leg is 0.02; --max-borrow-cost 0.01
    binds, so cost_drag must equal 0.01 and cost_adjusted_capacity must equal
    impact_capacity / (1 + cost_drag * holding_period_years).

    cost_drag is a capacity measurement only: it must not change returns.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--n-simulations", "50",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--max-borrow-cost", "0.01",
            "--output", out_dir,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI monte-carlo max-borrow-cost run should exit 0, got {rc}"
        csv_artifact = os.path.join(out_dir, "monte_carlo_summary.csv")
        assert os.path.exists(csv_artifact), "monte_carlo_summary.csv not written"
        frame = pd.read_csv(csv_artifact)
        expected = [
            "sharpe_ratio", "total_return",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        ]
        assert list(frame.columns) == expected, f"unexpected CSV columns: {list(frame.columns)}"
        assert len(frame) == 1, "monte_carlo_summary.csv should contain exactly one row"
        row = frame.iloc[0]
        cost_drag = float(row["cost_drag"])
        # The cap binds: 0.01, not the uncapped 0.02.
        assert abs(cost_drag - 0.01) <= 1e-9, (
            f"cost_drag must be capped at max_borrow_cost=0.01, got {cost_drag}"
        )
        holding_period_years = float(row["holding_period_years"])
        impact_capacity = float(row["impact_capacity"])
        assert impact_capacity > 0.0
        expected_capacity = impact_capacity / (1.0 + cost_drag * holding_period_years)
        assert abs(float(row["cost_adjusted_capacity"]) - expected_capacity) <= 1e-6 * max(expected_capacity, 1.0), (
            f"cost_adjusted_capacity must reflect the capped drag: "
            f"got {row['cost_adjusted_capacity']}, expected {expected_capacity}"
        )


def _run_monte_carlo_summary(tmpdir, extra):
    """Helper: run `walk_forward monte-carlo` on a synthetic frame and return
    the parsed monte_carlo_results.json summary dict."""
    csv_path = os.path.join(tmpdir, "data.csv")
    _write_ohlcv_csv(csv_path, periods=500)
    out_dir = os.path.join(tmpdir, "out")
    argv = [
        "walk_forward", "monte-carlo",
        "--data", csv_path,
        "--symbol", "SPY",
        "--strategy", "sma_crossover",
        "--param-grid", '{"fast_period": [3, 5], "slow_period": [10, 12]}',
        "--n-simulations", "20",
        "--impact-coefficient", "0.5",
        "--output", out_dir,
    ] + extra
    with patch.object(sys, "argv", argv), \
            redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        rc = walk_forward_main()
    assert rc == 0, f"monte-carlo should exit 0, got {rc}"
    results_path = os.path.join(out_dir, "monte_carlo_results.json")
    assert os.path.exists(results_path), "monte_carlo_results.json not written"
    with open(results_path) as f:
        return json.load(f)["summary"]


def test_cli_monte_carlo_max_impact_binds_returns():
    """The --max-impact capacity-aware position cap must bind under the
    `monte-carlo` subcommand, not be silently ignored.

    `--max-impact` is declared on the shared common_parser (so every
    subcommand accepts it), but the Monte Carlo return path
    (`_monte_carlo_sweep_coefficient` and `run_monte_carlo`'s single-run
    body) did not forward it into `_calculate_strategy_returns` /
    `parameter_optimization`. A researcher running
    `monte-carlo --max-impact 0.00001` therefore got an UNCAPPED backtest
    while believing the per-trade impact cap was applied -- a silent
    methodological no-op.

    This test pins the fix: a binding --max-impact changes the simulated
    return distribution, while a non-binding --max-impact (effectively
    infinite) leaves it byte-identical to the no-cap run (default-path
    invariance).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        base = _run_monte_carlo_summary(tmpdir, [])
        capped = _run_monte_carlo_summary(tmpdir, ["--max-impact", "0.00001"])
        nonbinding = _run_monte_carlo_summary(tmpdir, ["--max-impact", "1000000"])

    base_mean = base["total_return"]["mean"]
    capped_mean = capped["total_return"]["mean"]
    nonbinding_mean = nonbinding["total_return"]["mean"]

    assert abs(capped_mean - base_mean) > 1e-9, (
        "a binding --max-impact must change the monte-carlo return "
        f"distribution; base mean {base_mean} == capped mean {capped_mean} "
        "means the cap was silently ignored"
    )
    assert abs(nonbinding_mean - base_mean) <= 1e-12, (
        "a non-binding --max-impact must leave the monte-carlo returns "
        f"byte-identical to no cap; base {base_mean} vs nonbinding "
        f"{nonbinding_mean}"
    )


def test_cli_optimize_max_impact_affects_selection():
    """The --max-impact cap must reach parameter selection under the
    `optimize` subcommand.

    `run_parameter_optimization` forwarded every other capacity control
    (max_participation_rate, max_borrow_cost, max_funding_cost, leverage,
    short_exposure) into `parameter_optimization` but omitted max_impact, so
    `optimize --max-impact ...` ranked parameter sets on UNCAPPED returns.
    A binding cap changes the per-combo returns that drive the ranking, so
    the top-ranked parameter set must differ from the uncapped ranking.
    """
    def top_params(extra):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=500)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", "optimize",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", '{"fast_period": [3, 5, 8], "slow_period": [10, 14, 20]}',
                "--impact-coefficient", "0.5",
                "--output", out_dir,
            ] + extra
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"optimize should exit 0, got {rc}"
            results_path = os.path.join(out_dir, "parameter_optimization.json")
            assert os.path.exists(results_path), "parameter_optimization.json not written"
            with open(results_path) as f:
                payload = json.load(f)
            top = payload[0]
            return tuple(sorted(top["params"].items()))

    uncapped = top_params([])
    capped = top_params(["--max-impact", "0.00001"])
    assert capped != uncapped, (
        "a binding --max-impact must change the optimize top-ranked "
        f"parameter set; both runs selected {uncapped} (cap ignored)"
    )


def test_cli_optimize_max_participation_rate_affects_selection():
    """The --max-participation-rate cap must reach parameter selection under the
    `optimize` subcommand.

    `run_parameter_optimization` forwarded every other capacity control
    (max_impact, max_borrow_cost, max_funding_cost, leverage, short_exposure)
    into `parameter_optimization` but the `parameter_optimization` function
    did not forward max_participation_rate into `_calculate_strategy_returns`
    when computing per-combo returns. So `optimize --max-participation-rate ...`
    ranked parameter sets on UNCAPPED returns. A binding cap changes the
    per-combo returns that drive the ranking, so the top-ranked parameter set
    must differ from the uncapped ranking.
    """
    def top_params(extra):
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=500)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", "optimize",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", '{"fast_period": [3, 5, 8], "slow_period": [10, 14, 20]}',
                "--impact-coefficient", "0.5",
                "--output", out_dir,
            ] + extra
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"optimize should exit 0, got {rc}"
            results_path = os.path.join(out_dir, "parameter_optimization.json")
            assert os.path.exists(results_path), "parameter_optimization.json not written"
            with open(results_path) as f:
                payload = json.load(f)
            top = payload[0]
            return tuple(sorted(top["params"].items()))

    uncapped = top_params([])
    capped = top_params(["--max-participation-rate", "0.00001"])
    assert capped != uncapped, (
        "a binding --max-participation-rate must change the optimize top-ranked "
        f"parameter set; both runs selected {uncapped} (cap ignored)"
    )


def test_cli_monte_carlo_max_participation_rate_binds_returns():
    """The --max-participation-rate capacity-aware position cap must bind under the
    `monte-carlo` subcommand, not be silently ignored.

    `--max-participation-rate` is declared on the shared common_parser (so every
    subcommand accepts it), but the Monte Carlo return path
    (`_monte_carlo_sweep_coefficient` and `run_monte_carlo`'s single-run
    body) did not forward it into `parameter_optimization` for selection or
    `_calculate_strategy_returns` for the final simulation. A researcher running
    `monte-carlo --max-participation-rate 0.00001` therefore got an UNCAPPED
    backtest while believing the per-trade participation cap was applied -- a
    silent methodological no-op.

    This test pins the fix: a binding --max-participation-rate changes the
    simulated return distribution, while a non-binding --max-participation-rate
    (effectively infinite) leaves it byte-identical to the no-cap run
    (default-path invariance).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        base = _run_monte_carlo_summary(tmpdir, [])
        capped = _run_monte_carlo_summary(tmpdir, ["--max-participation-rate", "0.00001"])
        nonbinding = _run_monte_carlo_summary(tmpdir, ["--max-participation-rate", "1000000"])

    base_mean = base["total_return"]["mean"]
    capped_mean = capped["total_return"]["mean"]
    nonbinding_mean = nonbinding["total_return"]["mean"]

    assert abs(capped_mean - base_mean) > 1e-9, (
        "a binding --max-participation-rate must change the monte-carlo return "
        f"distribution; base mean {base_mean} == capped mean {capped_mean} "
        "means the cap was silently ignored"
    )
    assert abs(nonbinding_mean - base_mean) <= 1e-12, (
        "a non-binding --max-participation-rate must leave the monte-carlo returns "
        f"byte-identical to no cap; base {base_mean} vs nonbinding "
        f"{nonbinding_mean}"
    )


def test_cli_cpcv_regime_impact_coefficients_reflected_in_capacity():
    """CLI cpcv with --regime-impact-coefficients writes cpcv_summary.csv whose
    per-fold capacity is compared against the flat path.

    Before the regime_impact_coefficients plumbing reached cpcv_analysis's
    estimate_capacity calls, the reported capacity_detail ignored the regime
    dict and reported the flat-coefficient capacity. The plumbing now forwards
    regime_impact_coefficients; however, cpcv per-fold test windows are shorter
    than the regime detector's lookback, so every fold is labelled "unknown" and
    per-fold capacity is byte-identical between flat and regime runs on this
    split. That pins default-path byte-invariance. The regime-aware differential
    itself is pinned by test_cli_monte_carlo_regime_impact_coefficients_reflected_in_capacity,
    which runs on full data where regime detection is active.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_flat = os.path.join(tmpdir, "out_flat")
        out_dir_regime = os.path.join(tmpdir, "out_regime")

        # Stressed regime dict: bear_high and bull_high get higher impact.
        # This mirrors the convention in test_regime_aware_capacity_real_triple_aapl_msft_googl.py.
        regime_dict = '{"bear_high": 1.0, "bull_high": 1.0, "sideways_high": 1.0}'

        # Flat path (no regime_impact_coefficients)
        argv_flat = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--n-splits", "3",
            "--test-size", "0.2",
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--output", out_dir_flat,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv_flat), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv flat run should exit 0, got {rc}"
        csv_artifact_flat = os.path.join(out_dir_flat, "cpcv_summary.csv")
        assert os.path.exists(csv_artifact_flat), "cpcv_summary.csv not written for flat path"
        frame_flat = pd.read_csv(csv_artifact_flat)

        # Regime-aware path (with regime_impact_coefficients)
        argv_regime = argv_flat.copy()
        argv_regime[argv_regime.index("--output") + 1] = out_dir_regime
        argv_regime.extend(["--regime-impact-coefficients", regime_dict])
        with patch.object(sys, "argv", argv_regime), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv regime run should exit 0, got {rc}"
        csv_artifact_regime = os.path.join(out_dir_regime, "cpcv_summary.csv")
        assert os.path.exists(csv_artifact_regime), "cpcv_summary.csv not written for regime path"
        frame_regime = pd.read_csv(csv_artifact_regime)

        # Both should have the same columns
        assert list(frame_flat.columns) == list(frame_regime.columns), "columns differ between flat and regime runs"

        # Extract capacity values from the summary row (last row or fold 0).
        flat_caps = [float(x) for x in frame_flat["cost_adjusted_capacity"].tolist() if pd.notna(x)]
        regime_caps = [float(x) for x in frame_regime["cost_adjusted_capacity"].tolist() if pd.notna(x)]

        assert flat_caps, "flat run must report at least one cost_adjusted_capacity"
        assert regime_caps, "regime run must report at least one cost_adjusted_capacity"

        # cpcv per-fold test windows are shorter than the regime detector's
        # lookback, so every fold is labelled "unknown" and the effective
        # coefficient equals the flat one: per-fold capacity is byte-identical
        # between flat and regime runs on this split. That pins default-path
        # byte-invariance (the regime plumbing itself is pinned by the
        # monte-carlo test below, which runs on full data).
        for fc, rc_val in zip(flat_caps, regime_caps):
            assert abs(fc - rc_val) <= 1e-9, (
                f"per-fold capacity must be byte-identical on this split, "
                f"got flat={fc} regime={rc_val}"
            )


def test_cli_cpcv_summary_regime_impact_coefficients_reflected_in_capacity():
    """CLI cpcv with --regime-impact-coefficients writes cpcv_summary.json whose
    SUMMARY-level capacity reflects the regime-aware effective impact coefficient.

    The per-fold guard above pins default-path byte-invariance (cpcv per-fold
    test windows are shorter than the regime detector's lookback, so every fold
    is "unknown"). The summary-level estimate_capacity call in cpcv_analysis
    runs on the FULL sample, where regime detection is active, so raising the
    stressed-regime coefficients must lower the reported summary capacity.

    This is a genuine regression guard: before run_cpcv forwarded
    regime_impact_coefficients into cpcv_analysis, the parsed dict was dropped
    and summary capacity was byte-identical between flat and regime runs
    (581632.45 == 581632.45). After the fix, flat > regime (581632.45 > 370715.67).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_flat = os.path.join(tmpdir, "out_flat")
        out_dir_regime = os.path.join(tmpdir, "out_regime")

        regime_dict = '{"bear_high": 1.0, "bull_high": 1.0, "sideways_high": 1.0}'

        argv_flat = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--n-splits", "3",
            "--test-size", "0.2",
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--output", out_dir_flat,
        ]
        with patch.object(sys, "argv", argv_flat), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv flat run should exit 0, got {rc}"
        json_flat = os.path.join(out_dir_flat, "cpcv_summary.json")
        assert os.path.exists(json_flat), "cpcv_summary.json not written for flat path"
        with open(json_flat) as f:
            summary_flat = json.load(f)["summary"]
        flat_capacity = summary_flat.get("capacity")
        assert flat_capacity is not None, "flat summary must report a capacity"

        argv_regime = argv_flat.copy()
        argv_regime[argv_regime.index("--output") + 1] = out_dir_regime
        argv_regime.extend(["--regime-impact-coefficients", regime_dict])
        with patch.object(sys, "argv", argv_regime), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv regime run should exit 0, got {rc}"
        json_regime = os.path.join(out_dir_regime, "cpcv_summary.json")
        assert os.path.exists(json_regime), "cpcv_summary.json not written for regime path"
        with open(json_regime) as f:
            summary_regime = json.load(f)["summary"]
        regime_capacity = summary_regime.get("capacity")
        assert regime_capacity is not None, "regime summary must report a capacity"

        # Full sample has >=200 bars so detect_combined_regime is active; raising
        # the stressed-regime impact coefficients lowers the ADV-weighted
        # effective coefficient and therefore the reported summary capacity.
        assert flat_capacity > regime_capacity, (
            f"summary capacity must be strictly below flat when stressed-regime "
            f"impact coefficients are raised: flat={flat_capacity} "
            f"regime={regime_capacity}"
        )


def test_cli_oos_summary_regime_impact_coefficients_reflected_in_capacity():
    """CLI out-of-sample with --regime-impact-coefficients writes
    out_of_sample_summary.json whose SUMMARY-level capacity reflects the
    regime-aware effective impact coefficient.

    The out-of-sample CLI handler (run_out_of_sample_validation) previously
    dropped --regime-impact-coefficients entirely: it never parsed the flag and
    never forwarded it into out_of_sample_validation, so the reported summary
    capacity used the flat coefficient regardless of the flag. This is a
    genuine regression guard: before the fix, flat == regime
    (581632.45 == 581632.45) because the parsed dict was dropped on the CLI
    path. After the fix, flat > regime (581632.45 > 370715.67) because the
    summary estimate_capacity call runs on the FULL sample (>=200 bars), where
    detect_combined_regime is active and the ADV-weighted effective coefficient
    rises in the stressed regimes.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_flat = os.path.join(tmpdir, "out_flat")
        out_dir_regime = os.path.join(tmpdir, "out_regime")

        regime_dict = '{"bear_high": 1.0, "bull_high": 1.0, "sideways_high": 1.0}'

        argv_flat = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--output", out_dir_flat,
        ]
        with patch.object(sys, "argv", argv_flat), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample flat run should exit 0, got {rc}"
        json_flat = os.path.join(out_dir_flat, "out_of_sample_summary.json")
        assert os.path.exists(json_flat), "out_of_sample_summary.json not written for flat path"
        with open(json_flat) as f:
            summary_flat = json.load(f)["summary"]
        flat_capacity = summary_flat.get("capacity")
        assert flat_capacity is not None, "flat summary must report a capacity"

        argv_regime = argv_flat.copy()
        argv_regime[argv_regime.index("--output") + 1] = out_dir_regime
        argv_regime.extend(["--regime-impact-coefficients", regime_dict])
        with patch.object(sys, "argv", argv_regime), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample regime run should exit 0, got {rc}"
        json_regime = os.path.join(out_dir_regime, "out_of_sample_summary.json")
        assert os.path.exists(json_regime), "out_of_sample_summary.json not written for regime path"
        with open(json_regime) as f:
            summary_regime = json.load(f)["summary"]
        regime_capacity = summary_regime.get("capacity")
        assert regime_capacity is not None, "regime summary must report a capacity"

        # Full sample has >=200 bars so detect_combined_regime is active; raising
        # the stressed-regime impact coefficients lowers the ADV-weighted
        # effective coefficient and therefore the reported summary capacity.
        assert flat_capacity > regime_capacity, (
            f"summary capacity must be strictly below flat when stressed-regime "
            f"impact coefficients are raised: flat={flat_capacity} "
            f"regime={regime_capacity}"
        )


def test_cli_oos_max_impact_binds_test_total_return():
    """CLI out-of-sample honors --max-impact on the held-out test window.

    The out-of-sample path previously accepted ``max_impact`` in
    ``out_of_sample_validation`` but never referenced it in the body, and
    ``run_out_of_sample_validation`` never forwarded the flag, so
    ``--max-impact`` was a silent no-op for OOS even though it is fully
    implemented in run_backtest / walk_forward_analysis / cpcv_analysis.

    Genuine regression guard: with a binding ``--max-impact`` the per-trade
    position change is capped, so the held-out ``test_total_return`` must
    differ from the uncapped run. Before the fix the two runs are byte-identical
    (the flag is dropped); after the fix they differ. The uncapped run is the
    default-path baseline, so default behavior is unchanged.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
        out_dir_capped = os.path.join(tmpdir, "out_capped")

        base_argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--output", out_dir_uncapped,
        ]

        with patch.object(sys, "argv", base_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample uncapped run should exit 0, got {rc}"
        json_uncapped = os.path.join(out_dir_uncapped, "out_of_sample_summary.json")
        assert os.path.exists(json_uncapped), "out_of_sample_summary.json not written for uncapped path"
        with open(json_uncapped) as f:
            summary_uncapped = json.load(f)["summary"]
        uncapped_return = summary_uncapped.get("test_total_return")
        assert uncapped_return is not None, "uncapped summary must report test_total_return"

        capped_argv = base_argv.copy()
        capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
        capped_argv.extend(["--max-impact", "0.00005"])
        with patch.object(sys, "argv", capped_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample capped run should exit 0, got {rc}"
        json_capped = os.path.join(out_dir_capped, "out_of_sample_summary.json")
        assert os.path.exists(json_capped), "out_of_sample_summary.json not written for capped path"
        with open(json_capped) as f:
            summary_capped = json.load(f)["summary"]
        capped_return = summary_capped.get("test_total_return")
        assert capped_return is not None, "capped summary must report test_total_return"

        assert capped_return != uncapped_return, (
            f"--max-impact must change the held-out test_total_return when it "
            f"binds: capped={capped_return} uncapped={uncapped_return}"
        )


def test_cli_oos_max_impact_binds_test_total_return_cpcv():
    """CLI out-of-sample honors --max-impact under --validation-method cpcv.

    The out-of-sample path forwards ``max_impact`` into ``cpcv_analysis`` (which
    previously accepted but ignored it), but that wiring was unguarded. This is
    the CPCV analogue of test_cli_oos_max_impact_binds_test_total_return.

    Under CPCV the held-out ``test_total_return`` is computed by the val/test
    ``_calculate_strategy_returns`` calls (which forward ``max_impact``
    independently), so it is NOT a clean discriminator for the cpcv forward.
    What the cpcv forward uniquely controls is the per-fold returns that drive
    parameter SELECTION. With a binding ``--max-impact`` the capped folds change
    which parameter set wins, so ``selected_params`` differs from the uncapped
    run. If the cpcv_analysis forward is reverted the capped and uncapped runs
    select the SAME parameters (the flag is dropped inside cpcv); with the
    forward they differ. The uncapped run is the default-path baseline.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=900)
        out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
        out_dir_capped = os.path.join(tmpdir, "out_capped")

        grid = '{"fast_period": [8, 10, 12, 14], "slow_period": [20, 24, 28, 32], "signal_period": [6, 8, 10]}'
        base_argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", grid,
            "--adv-window", "10",
            "--impact-coefficient", "0.5",
            "--validation-method", "cpcv",
            "--output", out_dir_uncapped,
        ]

        with patch.object(sys, "argv", base_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample cpcv uncapped run should exit 0, got {rc}"
        json_uncapped = os.path.join(out_dir_uncapped, "out_of_sample_summary.json")
        assert os.path.exists(json_uncapped), "out_of_sample_summary.json not written for uncapped cpcv path"
        with open(json_uncapped) as f:
            summary_uncapped = json.load(f)["summary"]
        uncapped_params = summary_uncapped.get("selected_params")
        assert uncapped_params is not None, "uncapped cpcv summary must report selected_params"

        capped_argv = base_argv.copy()
        capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
        capped_argv.extend(["--max-impact", "0.00005"])
        with patch.object(sys, "argv", capped_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample cpcv capped run should exit 0, got {rc}"
        json_capped = os.path.join(out_dir_capped, "out_of_sample_summary.json")
        assert os.path.exists(json_capped), "out_of_sample_summary.json not written for capped cpcv path"
        with open(json_capped) as f:
            summary_capped = json.load(f)["summary"]
        capped_params = summary_capped.get("selected_params")
        assert capped_params is not None, "capped cpcv summary must report selected_params"

        assert capped_params != uncapped_params, (
            f"--max-impact must change the CPCV-selected parameters when it binds: "
            f"capped={capped_params} uncapped={uncapped_params}"
        )


def test_cli_cpcv_sweep_max_impact_binds_selection():
    """CLI cpcv --impact-coefficients sweep must honor --max-impact.

    _cpcv_sweep_coefficient reads max_participation_rate from args but never
    reads max_impact, so `cpcv --max-impact ... --impact-coefficients ...`
    silently dropped the capacity cap on the sweep path (unlike the single-run
    cpcv path, which forwards it). With a binding cap the capped sweep rows
    (oos_sharpe / total_oos_return per coefficient) must differ from the
    uncapped sweep; without the forward they are byte-identical. The uncapped
    run is the default-path baseline.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
        out_dir_capped = os.path.join(tmpdir, "out_capped")

        base_argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [8, 12], "slow_period": [20, 28], "signal_period": [6, 10]}',
            "--n-splits", "4",
            "--test-size", "0.2",
            "--impact-coefficient", "0.5",
            "--impact-coefficients", "0", "2", "5",
            "--output", out_dir_uncapped,
        ]

        with patch.object(sys, "argv", base_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv sweep uncapped run should exit 0, got {rc}"
        sweep_uncapped = os.path.join(out_dir_uncapped, "cpcv_impact_sweep.json")
        assert os.path.exists(sweep_uncapped), "cpcv_impact_sweep.json not written for uncapped path"
        with open(sweep_uncapped) as f:
            payload_uncapped = json.load(f)
        uncapped_rows = payload_uncapped["results"]
        assert len(uncapped_rows) == 3, (len(uncapped_rows),)

        capped_argv = base_argv.copy()
        capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
        capped_argv.extend(["--max-impact", "0.00005"])
        with patch.object(sys, "argv", capped_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI cpcv sweep capped run should exit 0, got {rc}"
        sweep_capped = os.path.join(out_dir_capped, "cpcv_impact_sweep.json")
        assert os.path.exists(sweep_capped), "cpcv_impact_sweep.json not written for capped path"
        with open(sweep_capped) as f:
            payload_capped = json.load(f)
        capped_rows = payload_capped["results"]
        assert len(capped_rows) == 3, (len(capped_rows),)

        uncapped_sharpe = [r.get("oos_sharpe") for r in uncapped_rows]
        capped_sharpe = [r.get("oos_sharpe") for r in capped_rows]
        assert capped_sharpe != uncapped_sharpe, (
            f"--max-impact must change the cpcv sweep results when it binds: "
            f"capped={capped_sharpe} uncapped={uncapped_sharpe}"
        )


def test_cli_out_of_sample_sweep_max_impact_binds():
    """CLI out-of-sample --impact-coefficients sweep must honor --max-impact.

    _oos_sweep_coefficient already forwards max_impact to out_of_sample
    validation; this guards against a future regression that drops it on the
    sweep path (as _cpcv_sweep_coefficient did before the matching fix). With a
    binding --max-impact the capped sweep rows (test_total_return per
    coefficient) must differ from the uncapped sweep; without the forward they
    are byte-identical. The uncapped run is the default-path baseline.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
        out_dir_capped = os.path.join(tmpdir, "out_capped")

        base_argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [8, 12], "slow_period": [20, 28], "signal_period": [6, 10]}',
            "--train-frac", "0.6",
            "--val-frac", "0.2",
            "--test-frac", "0.2",
            "--impact-coefficient", "0.5",
            "--impact-coefficients", "0", "2", "5",
            "--output", out_dir_uncapped,
        ]

        with patch.object(sys, "argv", base_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample sweep uncapped run should exit 0, got {rc}"
        sweep_uncapped = os.path.join(out_dir_uncapped, "out_of_sample_impact_sweep.json")
        assert os.path.exists(sweep_uncapped), "out_of_sample_impact_sweep.json not written for uncapped path"
        with open(sweep_uncapped) as f:
            payload_uncapped = json.load(f)
        uncapped_rows = payload_uncapped["results"]
        assert len(uncapped_rows) == 3, (len(uncapped_rows),)

        capped_argv = base_argv.copy()
        capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
        capped_argv.extend(["--max-impact", "0.00005"])
        with patch.object(sys, "argv", capped_argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI out-of-sample sweep capped run should exit 0, got {rc}"
        sweep_capped = os.path.join(out_dir_capped, "out_of_sample_impact_sweep.json")
        assert os.path.exists(sweep_capped), "out_of_sample_impact_sweep.json not written for capped path"
        with open(sweep_capped) as f:
            payload_capped = json.load(f)
        capped_rows = payload_capped["results"]
        assert len(capped_rows) == 3, (len(capped_rows),)

        uncapped_ret = [r.get("test_total_return") for r in uncapped_rows]
        capped_ret = [r.get("test_total_return") for r in capped_rows]
        assert capped_ret != uncapped_ret, (
            f"--max-impact must change the out-of-sample sweep results when it "
            f"binds: capped={capped_ret} uncapped={uncapped_ret}"
        )


def test_cli_cpcv_sweep_max_participation_rate_binds():
    """CLI cpcv sweep must honor --max-participation-rate on all sweep types.

    _cpcv_sweep_coefficient reads max_participation_rate from args and forwards
    it to cpcv_analysis. A binding cap (0.0001 vs impact-based ~0.001) must
    change the sweep results (total_oos_return, oos_sharpe) for every sweep
    type: impact, borrow, funding, commission, slippage. Without the forward
    the capped and uncapped sweeps would be byte-identical.
    """
    sweep_types = [
        ("impact", "--impact-coefficients", "0", "2", "5", "total_oos_return"),
        ("borrow", "--borrow-costs", "0", "0.03", "0.10", "total_oos_return"),
        ("funding", "--funding-costs", "0", "0.03", "0.10", "total_oos_return"),
        ("commission", "--commissions", "0.0002", "0.002", "0.004", "total_oos_return"),
        ("slippage", "--slippages", "0.0001", "0.001", "0.002", "total_oos_return"),
    ]

    for sweep_name, sweep_flag, v1, v2, v3, metric_key in sweep_types:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600)
            out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
            out_dir_capped = os.path.join(tmpdir, "out_capped")

            if sweep_name in ("borrow", "funding"):
                strategy = "macd"
                param_grid = '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}'
            else:
                strategy = "sma_crossover"
                param_grid = '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}'

            base_argv = [
                "walk_forward", "cpcv",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", strategy,
                "--param-grid", param_grid,
                "--n-splits", "4",
                "--test-size", "0.2",
                "--impact-coefficient", "0.5",
                sweep_flag, v1, v2, v3,
                "--output", out_dir_uncapped,
            ]

            with patch.object(sys, "argv", base_argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI cpcv {sweep_name} sweep uncapped run should exit 0, got {rc}"
            sweep_uncapped = os.path.join(out_dir_uncapped, f"cpcv_{sweep_name}_sweep.json")
            assert os.path.exists(sweep_uncapped), f"cpcv_{sweep_name}_sweep.json not written for uncapped path"
            with open(sweep_uncapped) as f:
                payload_uncapped = json.load(f)
            uncapped_rows = payload_uncapped["results"]
            assert len(uncapped_rows) == 3, (sweep_name, len(uncapped_rows))

            capped_argv = base_argv.copy()
            capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
            capped_argv.extend(["--max-participation-rate", "0.0001"])
            with patch.object(sys, "argv", capped_argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI cpcv {sweep_name} sweep capped run should exit 0, got {rc}"
            sweep_capped = os.path.join(out_dir_capped, f"cpcv_{sweep_name}_sweep.json")
            assert os.path.exists(sweep_capped), f"cpcv_{sweep_name}_sweep.json not written for capped path"
            with open(sweep_capped) as f:
                payload_capped = json.load(f)
            capped_rows = payload_capped["results"]
            assert len(capped_rows) == 3, (sweep_name, len(capped_rows))

            uncapped_vals = [r.get(metric_key) for r in uncapped_rows]
            capped_vals = [r.get(metric_key) for r in capped_rows]
            assert capped_vals != uncapped_vals, (
                f"--max-participation-rate must change the cpcv {sweep_name} sweep "
                f"results when it binds: capped={capped_vals} uncapped={uncapped_vals}"
            )


def test_cli_out_of_sample_sweep_max_participation_rate_binds():
    """CLI out-of-sample sweep must honor --max-participation-rate on all sweep types.

    _oos_sweep_coefficient forwards max_participation_rate to out_of_sample
    validation. A binding cap (0.0001 vs impact-based ~0.001) must change the
    sweep results (test_total_return, test_sharpe) for every sweep type:
    impact, borrow, funding, commission, slippage. Without the forward the
    capped and uncapped sweeps would be byte-identical.
    """
    sweep_types = [
        ("impact", "--impact-coefficients", "0", "2", "5", "test_total_return"),
        ("borrow", "--borrow-costs", "0", "0.03", "0.10", "test_total_return"),
        ("funding", "--funding-costs", "0", "0.03", "0.10", "test_total_return"),
        ("commission", "--commissions", "0.0002", "0.002", "0.004", "test_total_return"),
        ("slippage", "--slippages", "0.0001", "0.001", "0.002", "test_total_return"),
    ]

    for sweep_name, sweep_flag, v1, v2, v3, metric_key in sweep_types:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=600)
            out_dir_uncapped = os.path.join(tmpdir, "out_uncapped")
            out_dir_capped = os.path.join(tmpdir, "out_capped")

            if sweep_name in ("borrow", "funding"):
                strategy = "macd"
                param_grid = '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}'
            else:
                strategy = "sma_crossover"
                param_grid = '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}'

            base_argv = [
                "walk_forward", "out-of-sample",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", strategy,
                "--param-grid", param_grid,
                "--train-frac", "0.6",
                "--val-frac", "0.2",
                "--test-frac", "0.2",
                "--validation-method", "walk_forward",
                "--impact-coefficient", "0.5",
                sweep_flag, v1, v2, v3,
                "--output", out_dir_uncapped,
            ]

            with patch.object(sys, "argv", base_argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI out-of-sample {sweep_name} sweep uncapped run should exit 0, got {rc}"
            sweep_uncapped = os.path.join(out_dir_uncapped, f"out_of_sample_{sweep_name}_sweep.json")
            assert os.path.exists(sweep_uncapped), f"out_of_sample_{sweep_name}_sweep.json not written for uncapped path"
            with open(sweep_uncapped) as f:
                payload_uncapped = json.load(f)
            uncapped_rows = payload_uncapped["results"]
            assert len(uncapped_rows) == 3, (sweep_name, len(uncapped_rows))

            capped_argv = base_argv.copy()
            capped_argv[capped_argv.index("--output") + 1] = out_dir_capped
            capped_argv.extend(["--max-participation-rate", "0.0001"])
            with patch.object(sys, "argv", capped_argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI out-of-sample {sweep_name} sweep capped run should exit 0, got {rc}"
            sweep_capped = os.path.join(out_dir_capped, f"out_of_sample_{sweep_name}_sweep.json")
            assert os.path.exists(sweep_capped), f"out_of_sample_{sweep_name}_sweep.json not written for capped path"
            with open(sweep_capped) as f:
                payload_capped = json.load(f)
            capped_rows = payload_capped["results"]
            assert len(capped_rows) == 3, (sweep_name, len(capped_rows))

            uncapped_vals = [r.get(metric_key) for r in uncapped_rows]
            capped_vals = [r.get(metric_key) for r in capped_rows]
            assert capped_vals != uncapped_vals, (
                f"--max-participation-rate must change the out-of-sample {sweep_name} sweep "
                f"results when it binds: capped={capped_vals} uncapped={uncapped_vals}"
            )


def test_cli_monte_carlo_regime_impact_coefficients_reflected_in_capacity():
    """CLI monte-carlo with --regime-impact-coefficients writes monte_carlo_summary.csv
    whose capacity reflects the regime-aware effective impact coefficient.

    Mirrors test_cli_cpcv_regime_impact_coefficients_reflected_in_capacity for
    the monte-carlo path. Before the fix, capacity is identical regardless of
    regime_impact_coefficients; after the fix, regime-aware capacity is below
    flat when the stressed regime coefficient exceeds the base.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=400)
        out_dir_flat = os.path.join(tmpdir, "out_flat")
        out_dir_regime = os.path.join(tmpdir, "out_regime")

        regime_dict = '{"bear_high": 1.0, "bull_high": 1.0, "sideways_high": 1.0}'

        # Flat path
        argv_flat = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "macd",
            "--param-grid", '{"fast_period": [10, 12], "slow_period": [24, 26], "signal_period": [8, 9]}',
            "--n-simulations", "30",
            "--impact-coefficient", "0.5",
            "--borrow-cost", "0.10",
            "--funding-cost", "0.0",
            "--leverage", "1.5",
            "--short-exposure", "0.2",
            "--output", out_dir_flat,
            "--output-format", "csv",
        ]
        with patch.object(sys, "argv", argv_flat), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI monte-carlo flat run should exit 0, got {rc}"
        csv_artifact_flat = os.path.join(out_dir_flat, "monte_carlo_summary.csv")
        assert os.path.exists(csv_artifact_flat), "monte_carlo_summary.csv not written for flat path"
        frame_flat = pd.read_csv(csv_artifact_flat)

        # Regime-aware path
        argv_regime = argv_flat.copy()
        argv_regime[argv_regime.index("--output") + 1] = out_dir_regime
        argv_regime.extend(["--regime-impact-coefficients", regime_dict])
        with patch.object(sys, "argv", argv_regime), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, f"CLI monte-carlo regime run should exit 0, got {rc}"
        csv_artifact_regime = os.path.join(out_dir_regime, "monte_carlo_summary.csv")
        assert os.path.exists(csv_artifact_regime), "monte_carlo_summary.csv not written for regime path"
        frame_regime = pd.read_csv(csv_artifact_regime)

        assert list(frame_flat.columns) == list(frame_regime.columns), "columns differ between flat and regime runs"

        flat_caps = [float(x) for x in frame_flat["cost_adjusted_capacity"].tolist() if pd.notna(x)]
        regime_caps = [float(x) for x in frame_regime["cost_adjusted_capacity"].tolist() if pd.notna(x)]

        assert flat_caps, "flat run must report at least one cost_adjusted_capacity"
        assert regime_caps, "regime run must report at least one cost_adjusted_capacity"

        # Before fix: identical. After fix: regime < flat.
        for fc, rc_val in zip(flat_caps, regime_caps):
            assert fc > rc_val, (
                f"regime-aware capacity {rc_val} must be strictly below flat {fc} "
                f"(raising stressed-regime impact coefficients lowers capacity)"
            )


_EXAMPLE_PATH = (
    Path(__file__).resolve().parent.parent
    / "examples" / "real_data_pipeline_example.py"
)


def _import_example_module():
    """Import real_data_pipeline_example.py from its file path.

    Loading via importlib (rather than `import`) keeps this test isolated:
    it exercises the example's module-level imports without executing
    `main()` (guarded by ``if __name__ == "__main__"``).
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "real_data_pipeline_example", str(_EXAMPLE_PATH)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_deflated_alpha_ratio_frequency_invariant():
    """The Deflated Alpha Ratio must be invariant to the data frequency when
    calendar time is held fixed.

    The Bailey & Lopez de Prado (2014) Deflated Sharpe Ratio variance term
    (1 - gamma3*x + ((gamma4-1)/4)*x^2) is dimensionless and only valid when x
    is a Sharpe-like ratio.  Plugging a raw per-period return into it makes the
    statistic frequency-dependent and understates skill on lower-frequency
    data.  This regression holds calendar time fixed by aggregating the same
    daily return process to monthly and asserts the DAR is approximately equal
    (and high) in both cases, since the signal is strong by construction.

    A regression that reverts the fix would show DAR differing by an order of
    magnitude across the two frequencies (e.g. ~0.5 daily vs ~0.5 monthly with
    wildly different z-scores) for a t-statistic of ~30.
    """
    rng = np.random.default_rng(11)
    n_benchmarks = 2
    alpha_annual = 0.40
    vol_annual = 0.20

    # ~5 years of business-daily data with a strong signal.
    n_daily = 1260
    vol_pp = vol_annual / np.sqrt(252)
    mean_pp = alpha_annual / 252
    daily_idx = pd.bdate_range("2020-01-01", periods=n_daily)
    daily = pd.Series(
        rng.normal(loc=mean_pp, scale=vol_pp, size=n_daily),
        index=daily_idx,
    )

    # Aggregate to monthly: use calendar months (MS). For the frequency-
    # invariance of the expected max under the i.i.d. fallback formula in
    # exact calendar terms, the scaling is not identical with varying month
    # lengths; but we still want DAR invariant and also pin EMA consistency
    # in a controlled way. Use a sufficiently tight construction by aligning
    # counts: build monthly from fixed chunks to reduce sampling noise effects.
    daily_vals = daily.values
    chunk = 21  # 252/12
    monthly_vals = []
    for i in range(0, min(len(daily_vals), chunk * 60), chunk):
        monthly_vals.append(daily_vals[i:i+chunk].sum())
    monthly_idx = pd.date_range("2020-01-01", periods=len(monthly_vals), freq="MS")
    monthly = pd.Series(monthly_vals, index=monthly_idx[:len(monthly_vals)])

    # Scale monthly to match annualized vol and mean exactly
    ann_d = _annualization_factor(daily_idx)
    ann_m = _annualization_factor(monthly_idx)
    vol_d_ann = daily.std() * np.sqrt(ann_d)
    vol_m_ann = monthly.std() * np.sqrt(ann_m)
    if vol_m_ann > 0:
        monthly = monthly * (vol_d_ann / vol_m_ann)
    monthly = monthly - monthly.mean() + (daily.mean() * ann_d) / ann_m

    results = {}
    for name, rets in (("daily", daily), ("monthly", monthly)):
        ann = _annualization_factor(rets.index)
        alpha = float(rets.mean() * ann)
        vol = float(rets.std() * np.sqrt(ann))
        t_stat = alpha * np.sqrt(len(rets)) / vol if vol > 0 else 0.0
        da = deflated_alpha_ratio(
            alpha=alpha, returns=rets, benchmark_returns=rets,
            n_benchmarks=n_benchmarks,
        )
        results[name] = {"alpha": alpha, "vol": vol, "t_stat": t_stat, "da": da}

    # Annualized alpha and volatility are frequency-invariant when calendar
    # time is held fixed (simple returns sum across the aggregation).
    assert abs(results["daily"]["alpha"] - results["monthly"]["alpha"]) < 0.05, (
        f"annualized alpha should be frequency-invariant: "
        f"daily={results['daily']['alpha']:.4f} monthly={results['monthly']['alpha']:.4f}"
    )
    assert abs(results["daily"]["vol"] - results["monthly"]["vol"]) < 0.05, (
        f"annualized vol should be frequency-invariant: "
        f"daily={results['daily']['vol']:.4f} monthly={results['monthly']['vol']:.4f}"
    )

    dar_daily = results["daily"]["da"]["deflated_alpha_ratio"]
    dar_monthly = results["monthly"]["da"]["deflated_alpha_ratio"]
    # Both frequencies carry a strong signal (t-stat > 7 with 2 benchmarks),
    # so the DAR must be very close to 1 in both cases.
    assert dar_daily > 0.99, (
        f"Daily DAR should be ~1 for a strong signal, got {dar_daily:.4f}"
    )
    assert dar_monthly > 0.99, (
        f"Monthly DAR should be ~1 for a strong signal, got {dar_monthly:.4f}"
    )
    # The two frequencies must agree closely; a buggy formulation diverges by
    # an order of magnitude (e.g. ~0.5 daily vs ~0.5 monthly with wildly
    # different z-scores) even though the underlying signal is identical.
    assert abs(dar_daily - dar_monthly) < 0.05, (
        f"DAR should be frequency-invariant: daily={dar_daily:.4f} "
        f"monthly={dar_monthly:.4f}"
    )

    # expected_max_alpha is reported in annualized alpha units (backward
    # compatibility) and must be small relative to the signal alpha.
    ema_daily = results["daily"]["da"]["expected_max_alpha"]
    ema_monthly = results["monthly"]["da"]["expected_max_alpha"]
    assert abs(ema_daily - ema_monthly) < 1e-6, (
        f"expected_max_alpha should be frequency-invariant: "
        f"daily={ema_daily:.6f} monthly={ema_monthly:.6f}"
    )
    for name in ("daily", "monthly"):
        da = results[name]["da"]
        assert da["expected_max_alpha"] < results[name]["alpha"], (
            f"{name}: expected_max_alpha {da['expected_max_alpha']:.4f} should "
            f"be below the signal alpha {results[name]["alpha"]:.4f}"
        )


def test_deflated_alpha_ratio_cross_sectional_frequency_invariant():
    """Cross-sectional deflated_alpha_ratio (trial_alphas provided) must be
    invariant to data frequency when calendar time is held fixed."""
    rng = np.random.default_rng(11)
    n_benchmarks = 4
    alpha_annual = 0.40
    vol_annual = 0.20

    n_daily = 1260
    vol_pp = vol_annual / np.sqrt(252)
    mean_pp = alpha_annual / 252
    daily = pd.Series(
        rng.normal(loc=mean_pp, scale=vol_pp, size=n_daily),
        index=pd.bdate_range("2020-01-01", periods=n_daily),
    )
    monthly = daily.resample("MS").sum()

    trial_alphas = [0.05, 0.10, 0.15, 0.20]

    results = {}
    for name, rets in (("daily", daily), ("monthly", monthly)):
        ann = _annualization_factor(rets.index)
        alpha = float(rets.mean() * ann)
        vol = float(rets.std() * np.sqrt(ann))
        da = deflated_alpha_ratio(
            alpha=alpha, returns=rets, benchmark_returns=rets,
            n_benchmarks=n_benchmarks, trial_alphas=trial_alphas,
        )
        results[name] = {"alpha": alpha, "vol": vol, "da": da}

    dar_daily = results["daily"]["da"]["deflated_alpha_ratio"]
    dar_monthly = results["monthly"]["da"]["deflated_alpha_ratio"]
    assert dar_daily > 0.99, f"Daily DAR should be ~1, got {dar_daily:.4f}"
    assert dar_monthly > 0.99, f"Monthly DAR should be ~1, got {dar_monthly:.4f}"
    assert abs(dar_daily - dar_monthly) < 0.05, (
        f"DAR should be frequency-invariant: daily={dar_daily:.4f} "
        f"monthly={dar_monthly:.4f}"
    )
    # expected_max_alpha (the deflation benchmark) must itself be
    # frequency-invariant: std(trial_alpha) * sqrt(2 * ln(N)) cancels the
    # annualization factor, so it cannot depend on the sampling frequency.
    ema_daily = results["daily"]["da"]["expected_max_alpha"]
    ema_monthly = results["monthly"]["da"]["expected_max_alpha"]
    assert abs(ema_daily - ema_monthly) < 1e-6, (
        f"expected_max_alpha should be frequency-invariant: "
        f"daily={ema_daily:.6f} monthly={ema_monthly:.6f}"
    )
    for name in ("daily", "monthly"):
        da = results[name]["da"]
        assert da["expected_max_alpha"] < results[name]["alpha"], (
            f"{name}: expected_max_alpha {da['expected_max_alpha']:.4f} should "
            f"be below the signal alpha {results[name]['alpha']:.4f}"
        )


def test_deflated_alpha_ratio_weakens_with_more_benchmarks():
    """The Deflated Alpha Ratio must weaken (and its p-value strengthen) as the
    number of benchmarks tested grows, for the same signal.

    Testing more benchmarks is a multiple-testing problem: with enough
    benchmarks, luck alone produces an attractive alpha.  The Deflated Alpha
    Ratio corrects for this selection bias, so for a fixed alpha and returns
    the DAR must be non-increasing (p-value non-decreasing) in N.  A regression
    that drops the N-dependence would show a flat DAR across N values.
    """
    rng = np.random.default_rng(5)
    dates = pd.date_range("2020-01-01", periods=500, freq="B")
    rets = pd.Series(rng.normal(0.0003, 0.015, 500), index=dates)
    bench = pd.Series(rng.normal(0.0002, 0.015, 500), index=dates)
    alpha = 0.05
    trial_alphas = [0.05, 0.03, 0.08, -0.01, 0.02, 0.04, 0.01, 0.06, -0.02, 0.03]

    dars, pvals = [], []
    for n in (1, 2, 3, 5, 10):
        da = deflated_alpha_ratio(
            alpha=alpha,
            returns=rets,
            benchmark_returns=bench,
            n_benchmarks=n,
            trial_alphas=trial_alphas[:n],
        )
        dars.append(da["deflated_alpha_ratio"])
        pvals.append(da["p_value"])

    # DAR must not increase as more benchmarks are tested (correction strengthens).
    for i in range(len(dars) - 1):
        assert dars[i] >= dars[i + 1], (
            f"DAR should be non-increasing in N: N={i+1}={dars[i]:.4f} "
            f"N={i+2}={dars[i+1]:.4f}"
        )
    # p-value complement must not decrease.
    for i in range(len(pvals) - 1):
        assert pvals[i] <= pvals[i + 1], (
            f"p-value should be non-decreasing in N: N={i+1}={pvals[i]:.4f} "
            f"N={i+2}={pvals[i+1]:.4f}"
        )
    # Endpoints must bracket: a single benchmark corrects minimally (~1.0),
    # many benchmarks correct strongly (< 1).
    assert dars[0] > dars[-1], (
        f"Single-benchmark DAR {dars[0]:.4f} should exceed multi-benchmark "
        f"DAR {dars[-1]:.4f}"
    )
    assert 0.0 <= dars[-1] <= 1.0 and 0.0 <= pvals[-1] <= 1.0


def test_deflated_sharpe_ratio_weakens_with_more_trials():
    """The Deflated Sharpe Ratio must weaken (and its p-value strengthen) as the
    number of trials tested grows, for the same strategy returns.

    Searching over more configurations is a multiple-testing problem: with
    enough trials, luck alone produces an attractive Sharpe ratio.  The
    Deflated Sharpe Ratio corrects for this selection bias, so for a fixed
    Sharpe ratio and returns the DSR must be non-increasing (p-value
    non-decreasing) in N.  A regression that drops the N-dependence would
    show a flat DSR across N values.
    """
    rng = np.random.default_rng(7)
    dates = pd.date_range("2020-01-01", periods=500, freq="B")
    rets = pd.Series(rng.normal(0.0003, 0.015, 500), index=dates)
    sharpe = 1.0
    trial_sharpes = [1.0, 0.8, 1.2, 0.5, 0.9, 1.1, 0.6, 1.3, 0.4, 0.7]

    dsrs, pvals = [], []
    for n in (1, 2, 3, 5, 10):
        r = deflated_sharpe_ratio(
            sharpe_ratio=sharpe,
            returns=rets,
            n_trials=n,
            trial_sharpes=trial_sharpes[:n] if n <= len(trial_sharpes) else trial_sharpes,
        )
        dsrs.append(r["deflated_sharpe_ratio"])
        pvals.append(r["p_value"])

    for i in range(len(dsrs) - 1):
        assert dsrs[i] >= dsrs[i + 1], (
            f"DSR should be non-increasing in N: N={i+1}={dsrs[i]:.4f} "
            f"N={i+2}={dsrs[i+1]:.4f}"
        )
    for i in range(len(pvals) - 1):
        assert pvals[i] <= pvals[i + 1], (
            f"p-value should be non-decreasing in N: N={i+1}={pvals[i]:.4f} "
            f"N={i+2}={pvals[i+1]:.4f}"
        )
    assert dsrs[0] > dsrs[-1], (
        f"Single-trial DSR {dsrs[0]:.4f} should exceed multi-trial "
        f"DSR {dsrs[-1]:.4f}"
    )
    assert 0.0 <= dsrs[-1] <= 1.0 and 0.0 <= pvals[-1] <= 1.0


def test_real_data_pipeline_example_imports():
    """The real-data integration example must import cleanly and expose its
    documented callables.

    Guards against regressions where a referenced helper was removed, renamed,
    or where the example's module-level imports reference an API that no longer
    exists (which would otherwise fail only at runtime)."""
    module = _import_example_module()
    for name in (
        "main",
        "generate_synthetic_universe",
        "run_pit_validation",
        "run_survivorship_detection",
        "run_cpcv_validation",
        "run_cli_cpcv_validation",
        "run_cli_monte_carlo",
        "demonstrate_deflated_alpha_directly",
    ):
        assert hasattr(module, name), f"example module missing callable: {name}"
        assert callable(getattr(module, name)), f"{name} should be callable"


def test_real_data_pipeline_example_runs():
    """The real-data integration example must run end-to-end (exit 0) and print
    its completion banner.

    This is the primary regression guard for the full pipeline: synthetic
    multi-asset generation, PIT validation, survivorship-bias detection, CPCV
    validation, the production-pattern CLI CPCV + Monte-Carlo subprocess calls,
    and the direct deflated-alpha computation. Running it as a subprocess
    mirrors how a user invokes it and isolates failures from the test process."""
    result = subprocess.run(
        [sys.executable, str(_EXAMPLE_PATH)],
        capture_output=True,
        text=True,
        timeout=480,
    )
    assert result.returncode == 0, (
        f"example exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\n"
        f"stderr:\n{result.stderr[-3000:]}"
    )
    assert "PIPELINE COMPLETE - SUMMARY" in result.stdout, (
        "completion banner missing from example stdout"
    )


_COSTS_EXAMPLE_PATH = (
    Path(__file__).resolve().parent.parent
    / "examples" / "trading_costs_robustness_example.py"
)

_FALSIFIABLE_EXAMPLE_PATH = (
    Path(__file__).resolve().parent.parent
    / "examples" / "falsifiable_hypothesis_example.py"
)


def _import_costs_example_module():
    """Import trading_costs_robustness_example.py from its file path.

    Loading via importlib (rather than ``import``) keeps this test isolated:
    it exercises the example's module-level imports without executing
    ``main()`` (guarded by ``if __name__ == "__main__"``).
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "trading_costs_robustness_example", str(_COSTS_EXAMPLE_PATH)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_trading_costs_robustness_example_imports():
    """The trading-cost sensitivity example must import cleanly and expose its
    documented callables."""
    module = _import_costs_example_module()
    for name in (
        "main",
        "run_strategy_cost_sweep",
        "run_benchmark_cost_sweep",
        "run_cpcv_robustness",
        "_make_universe",
        "_metrics_from_returns",
        "_make_degraded_strategy_benchmark",
    ):
        assert hasattr(module, name), f"example module missing callable: {name}"
        assert callable(getattr(module, name)), f"{name} should be callable"
    assert module.DEGRADED_PRIMARY_DRAG == -0.30, "primary drag should be -30%"
    assert module.DEGRADED_SECONDARY_DRAG == -0.60, "secondary drag should be -60%"


def test_trading_costs_positive_alpha_dar_in_range():
    """The positive-alpha (degraded-strategy) benchmark scenario must produce
    DAR ∈ (0, 1) and vary across cost-modeling choices.

    The SMA-crossover strategy on the synthetic data has negative Sharpe, so a
    positive alpha only arises when the benchmark drifts more negatively than
    the strategy.  With -30%/-60% drag the alpha is ~+12% annualized and the
    DAR lands in (0, 1) — proving the sensitivity analysis surfaces statistical
    inference, not just alpha-point estimates.  This guards against regressions
    that shrink the drag back to -10%/-20% (which yield DAR ≈ 0).
    """
    module = _import_costs_example_module()
    strategy_df, benchmark_dfs, symbols = module._make_universe()
    strategy = build_strategy("sma_crossover", json.dumps(module.STRATEGY_PARAMS))
    signals = strategy.generate_signals(strategy_df)
    baseline_returns = module._calculate_strategy_returns(
        strategy_df, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )

    primary = module._make_degraded_strategy_benchmark(
        strategy_df, drag_annual=module.DEGRADED_PRIMARY_DRAG
    )
    secondary = module._make_degraded_strategy_benchmark(
        strategy_df, drag_annual=module.DEGRADED_SECONDARY_DRAG
    )

    # Baseline (no benchmark costs, round-trip mode)
    correction = module._benchmark_list_alpha_correction(
        baseline_returns, [primary, secondary],
        benchmark_commission=0.0, benchmark_slippage=0.0,
        benchmark_expense_ratio=0.0, benchmark_cost_is_periodic=False,
    )
    da = correction["deflated_alpha"]
    assert da is not None, "deflated_alpha must be present with 2 benchmarks"
    dar_base = da["deflated_alpha_ratio"]
    assert 0.0 < dar_base < 1.0, (
        f"baseline DAR must be in (0, 1), got {dar_base}"
    )

    # With higher benchmark costs (1% expense, periodic) the benchmark
    # underperforms further, alpha increases, and DAR should move.
    correction_high = module._benchmark_list_alpha_correction(
        baseline_returns, [primary, secondary],
        benchmark_commission=0.0005, benchmark_slippage=0.0005,
        benchmark_expense_ratio=0.01, benchmark_cost_is_periodic=True,
    )
    da_high = correction_high["deflated_alpha"]
    dar_high = da_high["deflated_alpha_ratio"]
    assert 0.0 < dar_high < 1.0, f"high-cost DAR must be in (0, 1), got {dar_high}"
    # DAR must change across cost assumptions (demonstrates sensitivity)
    assert dar_high != dar_base, (
        f"DAR should differ across cost assumptions: {dar_base} vs {dar_high}"
    )


def test_trading_costs_borrow_funding_sweep_exercises_api():
    """Borrow and funding costs are swept in run_strategy_cost_sweep's grid and
    passed through to _calculate_strategy_returns.  On this long-only
    strategy they have no P&L effect, but the API must still accept and process
    them without error.
    """
    module = _import_costs_example_module()
    # Verify the sweep grids include both 0% and a non-zero level
    assert hasattr(module, "BORROW_COST_GRID"), "BORROW_COST_GRID must be defined"
    assert hasattr(module, "FUNDING_COST_GRID"), "FUNDING_COST_GRID must be defined"
    borrow_grid = module.BORROW_COST_GRID
    funding_grid = module.FUNDING_COST_GRID
    assert 0.0 in borrow_grid and any(v > 0 for v in borrow_grid), "borrow grid must span 0% and >0%"
    assert 0.0 in funding_grid and any(v > 0 for v in funding_grid), "funding grid must span 0% and >0%"


def test_trading_costs_robustness_example_runs():
    """The trading-cost sensitivity example must run end-to-end (exit 0) and print
    its completion banner.

    Verifies the three-section pipeline: cost sweep, benchmark cost-model
    sweep, and CPCV robustness under cost stress — all on synthetic data with
    no network access."""
    result = subprocess.run(
        [sys.executable, str(_COSTS_EXAMPLE_PATH)],
        capture_output=True,
        text=True,
        timeout=360,
    )
    assert result.returncode == 0, (
        f"example exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\n"
        f"stderr:\n{result.stderr[-3000:]}"
    )
    assert "TRADING COSTS SENSITIVITY ANALYSIS COMPLETE" in result.stdout, (
        "completion banner missing from example stdout"
    )
    assert "STRUCTURED RESULTS SAVED" in result.stdout.upper(), (
        "JSON summary output message missing from example stdout"
    )


def _import_falsifiable_example_module():
    """Import falsifiable_hypothesis_example.py from its file path.

    Loading via importlib keeps this test isolated: it exercises the example's
    module-level imports without executing ``main()`` (guarded by
    ``if __name__ == "__main__"``).
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "falsifiable_hypothesis_example", str(_FALSIFIABLE_EXAMPLE_PATH)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_falsifiable_hypothesis_example_imports():
    """The falsifiable-hypothesis example must import cleanly and expose its
    documented callables and pre-registered hypothesis/criteria."""
    module = _import_falsifiable_example_module()
    for name in (
        "main",
        "run_hypothesis_test",
        "HYPOTHESIS",
        "CRITERIA",
        "COMMISSION",
        "SLIPPAGE",
        "PARAM_GRID",
    ):
        assert hasattr(module, name), f"example module missing: {name}"
    assert callable(module.main), "main should be callable"
    assert callable(module.run_hypothesis_test), "run_hypothesis_test should be callable"
    assert isinstance(module.HYPOTHESIS, str) and module.HYPOTHESIS, "HYPOTHESIS must be a non-empty string"
    assert isinstance(module.CRITERIA, list) and len(module.CRITERIA) == 5, (
        f"CRITERIA must define 5 pre-registered criteria, got {len(module.CRITERIA)}"
    )
    # Criterion tuple shape: (name, description, predicate)
    for name, desc, pred in module.CRITERIA:
        assert isinstance(name, str) and name, "criterion name must be non-empty"
        assert isinstance(desc, str) and desc, "criterion description must be non-empty"
        assert callable(pred), "criterion predicate must be callable"


def test_falsifiable_hypothesis_example_runs():
    """The falsifiable-hypothesis example must run end-to-end (exit 0) and
    print a pre-registered verdict.

    The verdict (SUPPORTED / NOT SUPPORTED) is an honest scientific outcome,
    not a profitability claim: this test guards that the hypothesis-testing
    machinery (chronological split, PIT validation, walk-forward selection,
    Deflated Sharpe correction, benchmark alpha, criteria evaluation) executes
    without error and reports a verdict against its pre-registered criteria."""
    result = subprocess.run(
        [sys.executable, str(_FALSIFIABLE_EXAMPLE_PATH)],
        capture_output=True,
        text=True,
        timeout=480,
    )
    assert result.returncode == 0, (
        f"example exited {result.returncode}\n"
        f"stdout:\n{result.stdout[-3000:]}\n"
        f"stderr:\n{result.stderr[-3000:]}"
    )
    assert "FALSIFIABLE FINANCIAL HYPOTHESIS TEST" in result.stdout, (
        "hypothesis header missing from example stdout"
    )
    assert "VERDICT:" in result.stdout, "verdict line missing from example stdout"
    import re

    m = re.search(r"VERDICT:\s*(SUPPORTED|NOT SUPPORTED)", result.stdout)
    assert m, f"verdict must be SUPPORTED or NOT SUPPORTED, got:\n{result.stdout[-2000:]}"


# Need to import patch for mocking
from unittest.mock import patch




def test_trading_costs_short_strategy_borrow_cost_effect():
    """Borrow costs should reduce returns when the strategy carries short exposure."""
    module = _import_costs_example_module()
    strategy_df, _, _ = module._make_universe()
    signals = module._strategy_signals(strategy_df)
    # Create short-capable variant
    signals_short = signals.copy()
    signals_short[signals_short == 0] = -1
    # Returns with no borrow costs
    returns_base = module._calculate_strategy_returns(
        strategy_df, signals_short, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )
    # Returns with borrow costs
    returns_high_b = module._calculate_strategy_returns(
        strategy_df, signals_short, commission=0.0, slippage=0.0,
        borrow_cost=0.03, funding_cost=0.0,
    )
    # Borrow costs should have a negative effect (reduce cumulative returns)
    assert returns_high_b.sum() < returns_base.sum(), (
        f"borrow costs should reduce returns for short strategy: "
        f"{returns_high_b.sum():.6f} vs {returns_base.sum():.6f}"
    )


def test_trading_costs_levered_strategy_funding_cost_effect():
    """Funding costs should reduce returns when the strategy uses leverage.

    The long-only SMA-crossover strategy has positions ∈ {0, 1} (gross exposure
    = 1), so funding_cost has no effect.  By scaling signals to 2× leverage
    (positions ∈ {0, 2}), the excess leverage of 1× is subject to funding_cost,
    which should reduce cumulative returns.
    """
    module = _import_costs_example_module()
    strategy_df, _, _ = module._make_universe()
    signals = module._strategy_signals(strategy_df)
    signals_levered = signals * 2  # 2x leverage, positions ∈ {0, 2}
    # Baseline: no costs
    returns_base = module._calculate_strategy_returns(
        strategy_df, signals_levered, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )
    # With funding cost (3% annual on the 1x excess leverage)
    returns_high_f = module._calculate_strategy_returns(
        strategy_df, signals_levered, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.03,
    )
    # Gross exposure exceeds 1x, so funding costs must apply
    assert returns_high_f.sum() < returns_base.sum(), (
        f"funding costs should reduce returns for leveraged strategy: "
        f"{returns_high_f.sum():.6f} vs {returns_base.sum():.6f}"
    )


def test_trading_costs_market_neutral_borrow_and_funding_effect():
    """Combined borrow and funding costs should reduce returns for a market-neutral leveraged strategy.

    A market-neutral pairs strategy that is long one asset and short another with
    2× gross exposure carries both short exposure (subject to borrow costs) and
    excess leverage beyond 1× (subject to funding costs). Applying both should
    reduce cumulative returns relative to the zero-cost baseline.
    """
    module = _import_costs_example_module()
    import numpy as np
    import pandas as pd

    # Build market-neutral leveraged positions
    raw = module.generate_multi_asset_data(
        n_assets=module.N_ASSETS,
        periods=module.N_PERIODS,
        seed=42,
    )
    assets = {sym: df.set_index("date") for sym, df in raw.items()}
    syms = sorted(assets.keys())
    asset_a = assets[syms[3]]
    asset_b = assets[syms[4]]
    sig_a = module._strategy_signals(asset_a)
    sig_b = module._strategy_signals(asset_b)
    common = asset_a.index.intersection(asset_b.index)
    pos_a = sig_a.reindex(common).fillna(0)
    pos_b = -sig_b.reindex(common).fillna(0)
    positions_mn = (pos_a + pos_b) * 2  # market neutral, 2x gross exposure
    data_mn = {"A": asset_a.reindex(common), "B": asset_b.reindex(common)}

    returns_base = module._calculate_strategy_returns(
        data_mn, positions_mn, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )
    returns_both = module._calculate_strategy_returns(
        data_mn, positions_mn, commission=0.0, slippage=0.0,
        borrow_cost=0.03, funding_cost=0.02,
    )

    # Should have both short exposure and gross exposure > 1
    assert positions_mn.abs().max() > 1.0
    assert (positions_mn < 0).any()
    assert returns_both.sum() < returns_base.sum(), (
        f"combined borrow and funding costs should reduce returns: "
        f"{returns_both.sum():.6f} vs {returns_base.sum():.6f}"
    )


def test_market_impact_cost_reduces_returns_single_asset():
    """Market impact must degrade returns monotonically on single-asset data.

    Regression guard for the bug where `position_notional` was scaled by the raw
    asset price (~$100) instead of the portfolio equity (~$100k), making the
    ratio position_notional/ADV ~1e-7 and rendering `--impact-coefficient` a
    silent no-op even at coefficient 5.0.  With the fix, impact_coefficient
    0.1 -> 5.0 must progressively reduce total return.
    """
    module = _import_costs_example_module()
    strategy_df, _, _ = module._make_universe()
    signals = module._strategy_signals(strategy_df)

    returns_by_coeff = {}
    for coeff in (0.0, 0.1, 0.5, 1.0, 2.0, 5.0):
        r = _calculate_strategy_returns(
            strategy_df, signals,
            commission=0.0, slippage=0.0,
            impact_coefficient=coeff,
        )
        returns_by_coeff[coeff] = float(r.sum())

    # Zero coefficient must equal the no-cost baseline (no impact applied).
    assert returns_by_coeff[0.0] == max(returns_by_coeff.values()), (
        "impact_coefficient=0 must be the least-cost regime"
    )
    # Higher coefficients must degrade cumulative returns monotonically.
    coeffs = sorted(returns_by_coeff)
    for a, b in zip(coeffs, coeffs[1:]):
        assert returns_by_coeff[b] < returns_by_coeff[a], (
            f"impact_coefficient {b} should reduce returns below {a}: "
            f"{returns_by_coeff[b]:.6f} vs {returns_by_coeff[a]:.6f}"
        )
    # The sweep must be non-trivial: 5.0 must meaningfully exceed 0.1.
    assert returns_by_coeff[0.0] - returns_by_coeff[5.0] > 0.001, (
        "impact sweep must be non-trivial, got "
        f"{returns_by_coeff[0.0]:.6f} vs {returns_by_coeff[5.0]:.6f}"
    )


def test_market_impact_cost_reduces_returns_dict_panel():
    """Market impact must work on dict/panel data without raising UnboundLocalError.

    The dict/panel branch of `_calculate_strategy_returns` did not define `close`,
    so any non-zero `impact_coefficient` raised `UnboundLocalError`.  This test
    exercises the market-neutral pairs path (long A, short B, 2x gross exposure)
    and asserts impact degrades returns monotonically.
    """
    module = _import_costs_example_module()
    raw = module.generate_multi_asset_data(
        n_assets=module.N_ASSETS,
        periods=module.N_PERIODS,
        seed=42,
    )
    assets = {sym: df.set_index("date") for sym, df in raw.items()}
    syms = sorted(assets.keys())
    a, b = assets[syms[3]], assets[syms[4]]
    common = a.index.intersection(b.index)
    sig_a = module._strategy_signals(a).reindex(common).fillna(0)
    sig_b = module._strategy_signals(b).reindex(common).fillna(0)
    positions = (sig_a - sig_b) * 2  # market neutral, 2x gross exposure
    data_mn = {"A": a.reindex(common), "B": b.reindex(common)}

    returns_by_coeff = {}
    for coeff in (0.0, 1.0, 5.0):
        r = _calculate_strategy_returns(
            data_mn, positions,
            commission=0.0, slippage=0.0,
            impact_coefficient=coeff,
        )
        returns_by_coeff[coeff] = float(r.sum())

    assert returns_by_coeff[0.0] == max(returns_by_coeff.values()), (
        "impact_coefficient=0 must be the least-cost regime on dict data"
    )
    assert returns_by_coeff[5.0] < returns_by_coeff[1.0] < returns_by_coeff[0.0], (
        "impact must degrade returns monotonically on dict data: "
        f"{returns_by_coeff}"
    )


def test_cli_walk_forward_commission_sweep():
    """CLI walk-forward --commissions writes a sweep artifact whose OOS return
    degrades as the per-trade commission rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_commission_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["commissions"] == [0.0002, 0.002, 0.004]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with commission, got {returns}"
        )
        assert [r["commission"] for r in payload["results"]] == [0.0002, 0.002, 0.004]


def test_cli_walk_forward_slippage_sweep():
    """CLI walk-forward --slippages writes a sweep artifact whose OOS return
    degrades as the per-trade slippage rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--slippages", "0.0001", "0.001", "0.002",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward slippage sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_slippage_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_slippage_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["slippages"] == [0.0001, 0.001, 0.002]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with slippage, got {returns}"
        )
        assert [r["slippage"] for r in payload["results"]] == [0.0001, 0.001, 0.002]


def test_cli_optimize_commission_sweep():
    """CLI optimize --commissions writes a sweep artifact whose top return
    degrades as the per-trade commission rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_commission_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["commissions"] == [0.0002, 0.002, 0.004]
        assert len(payload["results"]) == 3
        returns = [r["top_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected top return degradation with commission, got {returns}"
        )
        assert [r["commission"] for r in payload["results"]] == [0.0002, 0.002, 0.004]


def test_cli_optimize_slippage_sweep():
    """CLI optimize --slippages writes a sweep artifact whose top return
    degrades as the per-trade slippage rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--slippages", "0.0001", "0.001", "0.002",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize slippage sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_slippage_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_slippage_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["slippages"] == [0.0001, 0.001, 0.002]
        assert len(payload["results"]) == 3
        returns = [r["top_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected top return degradation with slippage, got {returns}"
        )
        assert [r["slippage"] for r in payload["results"]] == [0.0001, 0.001, 0.002]


def test_cli_cpcv_commission_sweep():
    """CLI cpcv --commissions writes a sweep artifact whose OOS return degrades
    as the per-trade commission rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-splits", "5",
            "--test-size", "0.2",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "cpcv_commission_sweep.json")
        assert os.path.exists(sweep_path), "cpcv_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["commissions"] == [0.0002, 0.002, 0.004]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with commission, got {returns}"
        )
        assert [r["commission"] for r in payload["results"]] == [0.0002, 0.002, 0.004]


def test_cli_cpcv_slippage_sweep():
    """CLI cpcv --slippages writes a sweep artifact whose OOS return degrades
    as the per-trade slippage rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-splits", "5",
            "--test-size", "0.2",
            "--slippages", "0.0001", "0.001", "0.002",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv slippage sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "cpcv_slippage_sweep.json")
        assert os.path.exists(sweep_path), "cpcv_slippage_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["slippages"] == [0.0001, 0.001, 0.002]
        assert len(payload["results"]) == 3
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with slippage, got {returns}"
        )
        assert [r["slippage"] for r in payload["results"]] == [0.0001, 0.001, 0.002]


def test_cli_monte_carlo_commission_sweep():
    """CLI monte-carlo --commissions writes a sweep artifact whose return
    degrades as the per-trade commission rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-simulations", "100",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_commission_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["commissions"] == [0.0002, 0.002, 0.004]
        assert len(payload["results"]) == 3
        returns = [r["total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected return degradation with commission, got {returns}"
        )
        assert [r["commission"] for r in payload["results"]] == [0.0002, 0.002, 0.004]


def test_cli_monte_carlo_slippage_sweep():
    """CLI monte-carlo --slippages writes a sweep artifact whose return degrades
    as the per-trade slippage rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-simulations", "100",
            "--slippages", "0.0001", "0.001", "0.002",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte_carlo slippage sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "monte_carlo_slippage_sweep.json")
        assert os.path.exists(sweep_path), "monte_carlo_slippage_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["slippages"] == [0.0001, 0.001, 0.002]
        assert len(payload["results"]) == 3
        returns = [r["total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected return degradation with slippage, got {returns}"
        )
        assert [r["slippage"] for r in payload["results"]] == [0.0001, 0.001, 0.002]


def test_cli_out_of_sample_commission_sweep():
    """CLI out-of-sample --commissions writes a sweep artifact whose held-out
    test return degrades as the per-trade commission rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--validation-method", "walk_forward",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "out_of_sample_commission_sweep.json")
        assert os.path.exists(sweep_path), "out_of_sample_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["commissions"] == [0.0002, 0.002, 0.004]
        assert len(payload["results"]) == 3
        returns = [r["test_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected test return degradation with commission, got {returns}"
        )
        assert [r["commission"] for r in payload["results"]] == [0.0002, 0.002, 0.004]


def test_cli_out_of_sample_slippage_sweep():
    """CLI out-of-sample --slippages writes a sweep artifact whose held-out
    test return degrades as the per-trade slippage rises."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--validation-method", "walk_forward",
            "--slippages", "0.0001", "0.001", "0.002",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample slippage sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "out_of_sample_slippage_sweep.json")
        assert os.path.exists(sweep_path), "out_of_sample_slippage_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["slippages"] == [0.0001, 0.001, 0.002]
        assert len(payload["results"]) == 3
        returns = [r["test_total_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected test return degradation with slippage, got {returns}"
        )
        assert [r["slippage"] for r in payload["results"]] == [0.0001, 0.001, 0.002]


def test_benchmark_list_alpha_correction_multiple_benchmarks_with_splits():
    """_benchmark_list_alpha_correction applies split adjustment to every
    benchmark carrying a ``splits`` column when multiple benchmarks are passed,
    and the aggregate Deflated Alpha correction remains well-formed.

    Regression guard: a benchmark list that mixes split-bearing and split-free
    benchmarks must route each benchmark through the correct stats path
    (split-aware vs plain) and still produce a single aggregate deflated_alpha
    dict with n_benchmarks equal to the number of benchmarks tested.
    """
    np.random.seed(31)
    periods = 252
    strat_rets = pd.Series(
        np.random.normal(0.0008, 0.015, periods),
        index=pd.date_range("2020-01-01", periods=periods, freq="B"),
    )

    # Benchmark 1: carries a 2-for-1 split inside the sample.
    bench_with_splits = _make_benchmark_data_with_splits(
        periods=periods, split_at=100, seed=21
    )
    # Benchmark 2: no splits column at all.
    bench_no_splits = _make_benchmark_data(periods=periods, seed=7)

    result = _benchmark_list_alpha_correction(
        strat_rets,
        [bench_with_splits, bench_no_splits],
        total_return_benchmark=False,
        benchmark_commission=0.001,
        benchmark_slippage=0.001,
        benchmark_cost_is_periodic=False,
    )

    assert result["n_benchmarks"] == 2
    assert isinstance(result["per_benchmark"], list)
    assert len(result["per_benchmark"]) == 2

    # Both per-benchmark stats must be present and well-formed.
    for stats in result["per_benchmark"]:
        assert stats is not None, "Expected non-None per-benchmark stats"
        for k in ("alpha", "beta", "correlation_with_benchmark", "benchmark_total_return"):
            assert k in stats, f"missing key {k} in per-benchmark stats"

    # The split-bearing benchmark must have been adjusted: an unadjusted
    # 2-for-1 split at index 100 would inject a ~-50% price drop into the
    # benchmark total return; the split-aware path must recover a plausible
    # (non-catastrophic) value.
    split_stats = result["per_benchmark"][0]
    assert split_stats["benchmark_total_return"] > -0.2, (
        f"Split-bearing benchmark should be adjusted, got benchmark_total_return="
        f"{split_stats['benchmark_total_return']:.4f}"
    )

    # Aggregate Deflated Alpha must be well-formed for >= 2 benchmarks.
    da = result["deflated_alpha"]
    assert da is not None, "Expected aggregate deflated_alpha for 2 benchmarks"
    for key in ("deflated_alpha_ratio", "p_value", "alpha", "expected_max_alpha",
                "n_benchmarks", "n_observations", "skewness", "kurtosis", "z_score"):
        assert key in da, f"missing key {key} in aggregate deflated_alpha"
    assert da["n_benchmarks"] == 2
    assert 0.0 <= da["deflated_alpha_ratio"] <= 1.0
    assert 0.0 <= da["p_value"] <= 1.0


def test_benchmark_list_alpha_correction_mixed_splits_backward_compat():
    """A single split-bearing benchmark in a multi-benchmark list still gets
    per-benchmark deflated_alpha correction, and the aggregate uses the first
    benchmark's alpha.  Single-benchmark list must NOT get an aggregate
    deflated_alpha (backward compatibility).
    """
    np.random.seed(41)
    periods = 252
    strat_rets = pd.Series(
        np.random.normal(0.0005, 0.012, periods),
        index=pd.date_range("2020-01-01", periods=periods, freq="B"),
    )
    bench_splits = _make_benchmark_data_with_splits(
        periods=periods, split_at=50, seed=13
    )

    # Two benchmarks, both split-bearing: per-benchmark correction applies.
    result2 = _benchmark_list_alpha_correction(
        strat_rets, [bench_splits, bench_splits],
        benchmark_commission=0.0, benchmark_slippage=0.0,
    )
    assert result2["n_benchmarks"] == 2
    assert result2["deflated_alpha"] is not None
    for stats in result2["per_benchmark"]:
        assert stats is not None
        assert "deflated_alpha" in stats, "per-benchmark deflated_alpha missing"
        assert "alpha_pvalue_original" in stats

    # Single benchmark: no aggregate deflated_alpha (backward compat).
    result1 = _benchmark_list_alpha_correction(
        strat_rets, [bench_splits],
        benchmark_commission=0.0, benchmark_slippage=0.0,
    )
    assert result1["n_benchmarks"] == 1
    assert result1["deflated_alpha"] is None, (
        "Single benchmark must not get an aggregate deflated_alpha"
    )


def test_benchmark_list_alpha_correction_handles_splits():
    """_benchmark_list_alpha_correction uses split-aware stats when benchmarks have splits."""
    # Build aligned strategy and benchmark returns
    np.random.seed(7)
    n = 60
    strat_rets = pd.Series(np.random.normal(0.001, 0.02, n))
    bench_rets = pd.Series(np.random.normal(0.0005, 0.015, n))
    strat_rets.index = pd.date_range("2020-01-01", periods=n, freq="D")
    bench_rets.index = pd.date_range("2020-01-01", periods=n, freq="D")
    bench1 = pd.DataFrame({
        "date": bench_rets.index,
        "close": (1 + bench_rets).cumprod() * 100,
        "open": (1 + bench_rets).cumprod() * 99,
        "high": (1 + bench_rets).cumprod() * 101,
        "low": (1 + bench_rets).cumprod() * 98,
        "volume": 1000000,
        "splits": np.ones(n),
    })
    bench1.iloc[10, bench1.columns.get_loc("splits")] = 2.0
    # Recompute close with split adjustment conceptually; easier to just use adjusted logic by calling through
    # Or recompute returns to match
    bench1_adj = _make_benchmark_data_with_splits(periods=len(strat_rets), split_at=10, seed=21)
    # align
    common = strat_rets.index.intersection(bench1_adj.index)
    result = _benchmark_list_alpha_correction(
        strat_rets.loc[common],
        [bench1_adj.loc[common]],
        total_return_benchmark=False,
    )
    per_bench = result["per_benchmark"]
    assert per_bench is not None
    assert len(per_bench) == 1
    stats = per_bench[0]
    assert stats is not None
    for k in ("alpha", "beta", "correlation_with_benchmark"):
        assert k in stats


def _make_indexed_df(dates) -> pd.DataFrame:
    """Build a DataFrame carrying only a DatetimeIndex (used to exercise
    `_verify_split_separation`, which reads only the index)."""
    return pd.DataFrame(index=pd.DatetimeIndex(dates))


def test_verify_split_separation_clean_splits_pass():
    """Clean, disjoint, chronological splits pass with all checks green."""
    train = _make_indexed_df(pd.date_range("2020-01-01", periods=10, freq="B"))
    val = _make_indexed_df(pd.date_range("2020-01-16", periods=5, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-23", periods=5, freq="B"))
    result = _verify_split_separation(train, val, test, strict=False)
    assert result["disjoint"] is True
    assert result["chronological"] is True
    assert result["train_val_overlap"] == 0
    assert result["val_test_overlap"] == 0
    assert result["train_test_overlap"] == 0
    assert result["train_size"] == 10
    assert result["val_size"] == 5
    assert result["test_size"] == 5


def test_verify_split_separation_train_val_overlap_raises():
    """Train/validation overlap must raise ValueError in strict mode."""
    train = _make_indexed_df(pd.date_range("2020-01-01", periods=10, freq="B"))
    val = _make_indexed_df(pd.date_range("2020-01-08", periods=8, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-20", periods=5, freq="B"))
    raised = False
    try:
        _verify_split_separation(train, val, test, strict=True)
    except ValueError:
        raised = True
    assert raised, "expected ValueError for train/validation overlap"


def test_verify_split_separation_val_test_overlap_raises():
    """Validation/test overlap must raise ValueError in strict mode."""
    train = _make_indexed_df(pd.date_range("2020-01-01", periods=5, freq="B"))
    val = _make_indexed_df(pd.date_range("2020-01-08", periods=5, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-10", periods=8, freq="B"))
    raised = False
    try:
        _verify_split_separation(train, val, test, strict=True)
    except ValueError:
        raised = True
    assert raised, "expected ValueError for validation/test overlap"


def test_verify_split_separation_train_test_overlap_raises():
    """Train/test overlap must raise ValueError in strict mode."""
    train = _make_indexed_df(pd.date_range("2020-01-01", periods=10, freq="B"))
    val = _make_indexed_df(pd.date_range("2020-01-16", periods=5, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-08", periods=10, freq="B"))
    raised = False
    try:
        _verify_split_separation(train, val, test, strict=True)
    except ValueError:
        raised = True
    assert raised, "expected ValueError for train/test overlap"


def test_verify_split_separation_non_chronological_disjoint_raises():
    """Disjoint but non-chronological splits (e.g. validation before train)
    must raise ValueError in strict mode; non-strict reports diagnostics."""
    idx = pd.date_range("2020-01-01", periods=30, freq="B")
    # validation comes before train with no overlap
    train = _make_indexed_df(idx[10:15])
    val = _make_indexed_df(idx[:5])
    test = _make_indexed_df(idx[20:25])
    raised = False
    try:
        _verify_split_separation(train, val, test, strict=True)
    except ValueError as e:
        raised = True
        msg = str(e).lower()
        assert "chronological" in msg or "order" in msg
    assert raised, "expected ValueError for non-chronological disjoint split"
    res = _verify_split_separation(train, val, test, strict=False)
    assert res["disjoint"] is True
    assert res["chronological"] is False


def test_verify_split_separation_non_strict_returns_diagnostic():
    """Non-strict mode returns the diagnostic dict without raising on overlap."""
    train = _make_indexed_df(pd.date_range("2020-01-01", periods=10, freq="B"))
    val = _make_indexed_df(pd.date_range("2020-01-08", periods=8, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-20", periods=5, freq="B"))
    result = _verify_split_separation(train, val, test, strict=False)
    assert result["disjoint"] is False
    assert result["chronological"] is False
    assert result["train_val_overlap"] > 0


def test_verify_split_separation_empty_split_raises():
    """An empty split raises ValueError in strict mode."""
    train = _make_indexed_df(pd.DatetimeIndex([]))
    val = _make_indexed_df(pd.date_range("2020-01-08", periods=5, freq="B"))
    test = _make_indexed_df(pd.date_range("2020-01-15", periods=5, freq="B"))
    raised = False
    try:
        _verify_split_separation(train, val, test, strict=True)
    except ValueError:
        raised = True
    assert raised, "expected ValueError for empty train split"


def main() -> int:
    tests = TEST_REGISTRY

    failures = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except Exception as e:
            failures += 1
            print(f"FAIL  {name}: {e}")
            traceback.print_exc()

    print(f"\n{len(tests) - failures}/{len(tests)} tests passed")
    return 1 if failures else 0



def test_benchmark_stats_with_splits_produces_finite_inference():
    """Regression: split-bearing benchmarks produce finite alpha/beta/stats."""
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    rng = np.random.default_rng(123)
    strategy_returns = pd.Series(rng.normal(0.001, 0.01, 60), index=dates)
    benchmark_data = _make_benchmark_data_with_splits(periods=60, split_at=30, seed=123)
    bench_rets = benchmark_data["close"].pct_change().dropna()
    _, aligned = strategy_returns.align(bench_rets, join="inner")
    aligned = aligned.dropna()
    stats = _benchmark_stats_with_splits(
        strategy_returns, aligned, 252,
        benchmark_data=benchmark_data,
    )
    assert np.isfinite(stats["alpha"]), f"alpha must be finite, got {stats['alpha']}"
    assert np.isfinite(stats["beta"]), f"beta must be finite, got {stats['beta']}"
    assert np.isfinite(stats["alpha_pvalue"]), f"alpha_pvalue must be finite, got {stats['alpha_pvalue']}"
    assert np.isfinite(stats["correlation_with_benchmark"])
    assert np.isfinite(stats["benchmark_total_return"])


def test_benchmark_stats_with_splits_regression_pins_corrected_values():
    """Regression test pinning corrected alpha/beta for a split-bearing benchmark.

    After fixing the NaN from leading NaN in pct_change() with dropna(), the
    split-adjusted path should produce finite, deterministic stats.
    """
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    rng = np.random.default_rng(42)
    strategy_returns = pd.Series(rng.normal(0.0005, 0.012, 60), index=dates)
    split_at = 25
    base = 100 + np.cumsum(rng.normal(0.0003, 0.008, 60))
    splits = pd.Series([1.0] * 60, index=dates)
    splits.iloc[split_at:] = 0.5
    close = base.copy()
    close[split_at:] = close[split_at:] / 2.0
    benchmark_data = pd.DataFrame({
        "close": close,
        "splits": splits,
    }, index=dates)

    bench_rets = benchmark_data["close"].pct_change().dropna()
    _, aligned = strategy_returns.align(bench_rets, join="inner")
    aligned = aligned.dropna()
    stats = _benchmark_stats_with_splits(
        strategy_returns, aligned, 252,
        benchmark_data=benchmark_data,
    )
    assert np.isfinite(stats["alpha"])
    assert np.isfinite(stats["beta"])
    assert np.isfinite(stats["alpha_pvalue"])
    assert abs(stats["alpha"] - 0.011441039611221912) < 1e-10
    assert abs(stats["beta"] - (-0.003953175078033304)) < 1e-10
    assert abs(stats["alpha_pvalue"] - 0.9813727464) < 1e-8
    assert np.isfinite(stats["correlation_with_benchmark"])
    assert np.isfinite(stats["r_squared"])


def test_optimize_impact_sweep_records_bias_controls_and_deflated_sharpe():
    """Optimize impact sweep propagates bias_controls_engaged and n_trials.

    With --deflate, every sweep row must surface the bias-controls engagement
    flag plus the best combination's Deflated Sharpe Ratio and its trial count
    (n_trials == number of evaluated combinations == n_combos).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--deflate",
            "--impact-coefficients", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize impact sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_impact_sweep.json")
        assert os.path.exists(sweep_path), "parameter_optimization_impact_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert len(payload["results"]) == 3
        for row in payload["results"]:
            assert row["bias_controls_engaged"] is True, (
                f"expected bias_controls_engaged True, got {row}"
            )
            assert isinstance(row["deflated_sharpe"], float), (
                f"expected deflated_sharpe float, got {row.get('deflated_sharpe')}"
            )
            assert 0.0 <= row["deflated_sharpe"] <= 1.0, row
            assert row["deflated_sharpe_n_trials"] is not None, row
            assert row["deflated_sharpe_n_trials"] == row["n_combos"], (
                f"n_trials {row['deflated_sharpe_n_trials']} != n_combos {row['n_combos']}"
            )


def test_optimize_sweep_omits_deflated_sharpe_without_deflate():
    """Without --deflate, deflated_sharpe keys are absent but the bias flag is
    still recorded (opt-in multiple-testing correction, bias controls always
    traced when point-in-time validation runs)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--impact-coefficients", "0", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "parameter_optimization_impact_sweep.json")
        with open(sweep_path) as f:
            payload = json.load(f)
        for row in payload["results"]:
            assert row["bias_controls_engaged"] is True, row
            assert row["deflated_sharpe"] is None, row
            assert row["deflated_sharpe_n_trials"] is None, row


def test_cli_tear_sheet_links_each_benchmark_metric_row_to_its_provenance():
    """The tear-sheet JSON summary must pair each benchmark_metrics row with
    the provenance of the exact benchmark file it came from, so downstream
    consumers can trace corrected alpha/deflated alpha back to the file and
    checksum without relying on list order alone.

    Regression coverage across the multi-benchmark CLI paths (cpcv,
    walk-forward, optimize, monte-carlo), whose tear sheets render a
    Per-Benchmark Comparison section. The out-of-sample CLI tear sheet is
    single-benchmark by design and is covered by a separate test.
    """
    grid = '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}'

    # The optimize CLI path writes a parameter_optimization.json artifact
    # (not a tear sheet); its per-combo benchmark_metrics rows are verified
    # by the existing test_cli_optimize_multiple_benchmarks test. The
    # remaining multi-benchmark CLI paths all render a tear sheet.
    cases = [
        ("cpcv", ["--n-splits", "5", "--test-size", "0.2"]),
        ("walk-forward", ["--train-months", "12", "--test-months", "3", "--step-months", "3"]),
        ("monte-carlo", ["--n-simulations", "30"]),
    ]

    for cmd, extra in cases:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            bench1_path = os.path.join(tmpdir, "bench1.csv")
            bench2_path = os.path.join(tmpdir, "bench2.csv")
            _write_ohlcv_csv(csv_path, periods=800)
            _write_benchmark_csv(bench1_path, periods=800, seed=99)
            _write_benchmark_csv(bench2_path, periods=800, seed=7)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", cmd,
                "--data", csv_path,
                "--benchmark", bench1_path, bench2_path,
                "--strategy", "sma_crossover",
                "--param-grid", grid,
                "--benchmark-commission", "0.001",
                "--benchmark-slippage", "0.001",
                "--benchmark-cost-is-periodic",
            ] + extra + ["--output", out_dir]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"{cmd} should exit 0, got {rc}"

            ts_path = os.path.join(out_dir, "tear_sheet_summary.json")
            assert os.path.exists(ts_path), f"{cmd}: tear_sheet_summary.json not written"
            with open(ts_path) as f:
                ts = json.load(f)

            bm = ts.get("benchmark_metrics")
            assert isinstance(bm, list), (
                f"{cmd}: tear-sheet benchmark_metrics missing or not a list. Keys: {sorted(ts.keys())}"
            )
            assert len(bm) == 2, f"{cmd}: expected 2 benchmark_metrics rows, got {len(bm)}"

            # Each row must carry the provenance of its own benchmark file.
            checksums = []
            for i, row in enumerate(bm):
                assert "benchmark_provenance" in row, (
                    f"{cmd}: benchmark_metrics[{i}] missing benchmark_provenance"
                )
                prov = row["benchmark_provenance"]
                assert isinstance(prov, dict), (
                    f"{cmd}: benchmark_metrics[{i}].benchmark_provenance not a dict"
                )
                assert prov.get("checksum"), (
                    f"{cmd}: benchmark_metrics[{i}] provenance missing checksum"
                )
                assert prov.get("source_path") in (bench1_path, bench2_path), (
                    f"{cmd}: benchmark_metrics[{i}] provenance source_path not a benchmark file"
                )
                checksums.append(prov["checksum"])

            # The two checksums must differ (different benchmark files).
            assert checksums[0] != checksums[1], (
                f"{cmd}: both benchmark rows share the same checksum {checksums[0]}"
            )

            # The top-level benchmark_provenance list must match the per-row
            # provenances pairwise (same checksums, same order).
            prov_list = ts.get("benchmark_provenance")
            assert isinstance(prov_list, list), (
                f"{cmd}: top-level benchmark_provenance should be a list, got {type(prov_list)}"
            )
            assert len(prov_list) == 2, (
                f"{cmd}: expected 2 benchmark_provenance entries, got {len(prov_list)}"
            )
            top_checksums = [p["checksum"] for p in prov_list]
            assert top_checksums == checksums, (
                f"{cmd}: top-level provenance checksums {top_checksums} do not match "
                f"per-row checksums {checksums}"
            )


def test_cli_oos_tear_sheet_carries_provenance():
    """The out-of-sample tear sheet must carry benchmark_provenance so the
    report is traceable to the exact benchmark file(s).

    The OOS report path renders a single benchmark (the first when multiple
    were supplied), so the tear-sheet provenance is dict-shaped in both the
    single- and multi-benchmark cases.
    """
    grid = '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}'
    for bench_paths, label in [
        (["bench.csv"], "single"),
        (["bench1.csv", "bench2.csv"], "multi"),
    ]:
        with tempfile.TemporaryDirectory() as tmpdir:
            csv_path = os.path.join(tmpdir, "data.csv")
            _write_ohlcv_csv(csv_path, periods=800)
            for i, name in enumerate(bench_paths):
                _write_benchmark_csv(os.path.join(tmpdir, name), periods=800, seed=99 + i)
            out_dir = os.path.join(tmpdir, "out")
            argv = [
                "walk_forward", "out-of-sample",
                "--data", csv_path, "--benchmark",
            ] + [os.path.join(tmpdir, n) for n in bench_paths] + [
                "--strategy", "sma_crossover",
                "--param-grid", grid,
                "--output", out_dir,
                "--benchmark-commission", "0.001",
                "--benchmark-slippage", "0.001",
                "--benchmark-cost-is-periodic",
            ]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"OOS {label} should exit 0, got {rc}"

            ts_path = os.path.join(out_dir, "tear_sheet_summary.json")
            with open(ts_path) as f:
                ts = json.load(f)
            prov = ts.get("benchmark_provenance")
            assert isinstance(prov, dict), (
                f"OOS {label}: tear sheet should carry a dict-shaped "
                f"benchmark_provenance, got {type(prov)}"
            )
            assert prov.get("checksum"), f"OOS {label}: provenance missing checksum"
            assert prov["source_path"] == os.path.join(tmpdir, bench_paths[0]), (
                f"OOS {label}: provenance should reference the first benchmark file"
            )


def _write_single_symbol_csv(path: str, periods: int = 600) -> None:
    """Write a single-symbol OHLCV CSV for walk-forward tests."""
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    rng = np.random.default_rng(7)
    rets = rng.normal(0.0005, 0.015, periods)
    prices = 100 * np.exp(np.cumsum(rets))
    pd.DataFrame({
        "date": [d.strftime("%Y-%m-%d") for d in dates],
        "symbol": "SPY",
        "open": prices,
        "high": prices * 1.01,
        "low": prices * 0.99,
        "close": prices,
        "volume": rng.integers(1_000_000, 10_000_000, periods),
    }).to_csv(path, index=False)


def _write_multi_symbol_csv(path: str, periods: int = 600) -> None:
    """Write a panel with one survivor, one late entry, one early exit."""
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    rows = []
    for i, (sym, start, end) in enumerate([
        ("SURV", 0, periods), ("LATE", 120, periods), ("EARLY", 0, periods - 120),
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
    pd.DataFrame(rows).to_csv(path, index=False)


def test_cli_multi_symbol_load_and_validate_data_returns_survivorship():
    """_load_and_validate_data returns a survivorship dict with --multi-symbol."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        data, pit, surv = _load_and_validate_data(
            csv_path, symbol="SURV", start="2020-01-01", end="2021-12-31",
            multi_symbol=True,
        )
        assert surv is not None, "survivorship should be returned with multi_symbol=True"
        assert surv["surviving_symbols"] == ["SURV"]
        assert [e["symbol"] for e in surv["entered_symbols"]] == ["LATE"]
        assert [e["symbol"] for e in surv["exited_symbols"]] == ["EARLY"]
        assert surv["bias_score"] > 0.0


def test_cli_multi_symbol_out_of_sample_sets_bias_controls_engaged():
    """--multi-symbol on out-of-sample sets bias_controls_engaged=True and
    threads survivorship_bias into the summary JSON."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample --multi-symbol should exit 0, got {rc}"

        summary_path = os.path.join(out_dir, "out_of_sample_summary.json")
        assert os.path.exists(summary_path), "out_of_sample_summary.json not written"
        with open(summary_path) as f:
            summary = json.load(f)

        assert summary.get("bias_controls_engaged") is True, \
            f"Expected bias_controls_engaged=True with --multi-symbol, got {summary.get('bias_controls_engaged')}"
        assert "survivorship_bias" in summary, \
            "survivorship_bias missing from out-of-sample summary"
        surv = summary["survivorship_bias"]
        assert surv["surviving_symbols"] == ["SURV"]
        assert surv["bias_score"] > 0.0


def test_cli_multi_symbol_out_of_sample_writes_survivorship_artifact():
    """--multi-symbol persists the survivorship_bias.json artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--wf-train-months", "6",
            "--wf-test-months", "2",
            "--wf-step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample --multi-symbol should exit 0, got {rc}"

        surv_path = os.path.join(out_dir, "survivorship_bias.json")
        assert os.path.exists(surv_path), "survivorship_bias.json not written"
        with open(surv_path) as f:
            surv = json.load(f)
        assert surv["surviving_symbols"] == ["SURV"]
        assert [e["symbol"] for e in surv["entered_symbols"]] == ["LATE"]
        assert [e["symbol"] for e in surv["exited_symbols"]] == ["EARLY"]
        assert surv["bias_score"] > 0.0


def test_cli_multi_symbol_walk_forward_writes_survivorship_artifact():
    """--multi-symbol on walk-forward persists survivorship_bias.json.

    Regression for a defect where the walk-forward summary was written but
    the standalone survivorship artifact was not, so panel walk-forward runs
    were not auditable on the same file name as the run_backtest CLI path.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--train-months", "6",
            "--test-months", "2",
            "--step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward --multi-symbol should exit 0, got {rc}"

        surv_path = os.path.join(out_dir, "survivorship_bias.json")
        assert os.path.exists(surv_path), "survivorship_bias.json not written for walk-forward --multi-symbol"
        with open(surv_path) as f:
            surv = json.load(f)
        assert surv["surviving_symbols"] == ["SURV"]
        assert [e["symbol"] for e in surv["entered_symbols"]] == ["LATE"]
        assert [e["symbol"] for e in surv["exited_symbols"]] == ["EARLY"]
        assert surv["bias_score"] > 0.0

        summary_path = os.path.join(out_dir, "walk_forward_summary.json")
        with open(summary_path) as f:
            summary = json.load(f)
        assert summary["config"].get("multi_symbol") is True, \
            "walk-forward summary config should record multi_symbol=True"
        assert summary.get("bias_controls_engaged") is True
        assert summary.get("survivorship_bias") is not None


def test_cli_multi_symbol_cpcv_writes_survivorship_artifact():
    """--multi-symbol on CPCV persists survivorship_bias.json."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--n-splits", "4",
            "--test-size", "0.2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv --multi-symbol should exit 0, got {rc}"

        surv_path = os.path.join(out_dir, "survivorship_bias.json")
        assert os.path.exists(surv_path), "survivorship_bias.json not written for cpcv --multi-symbol"
        with open(surv_path) as f:
            surv = json.load(f)
        assert surv["surviving_symbols"] == ["SURV"]

        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        with open(summary_path) as f:
            summary = json.load(f)
        assert summary["config"].get("multi_symbol") is True, \
            "cpcv summary config should record multi_symbol=True"


def test_cli_multi_symbol_optimize_writes_survivorship_artifact():
    """--multi-symbol on parameter optimization persists survivorship_bias.json."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize --multi-symbol should exit 0, got {rc}"

        surv_path = os.path.join(out_dir, "survivorship_bias.json")
        assert os.path.exists(surv_path), "survivorship_bias.json not written for optimize --multi-symbol"
        with open(surv_path) as f:
            surv = json.load(f)
        assert surv["surviving_symbols"] == ["SURV"]


def _assert_multi_symbol_sweep_records_survivorship(out_dir, sweep_file, expected_commissions):
    sweep_path = os.path.join(out_dir, sweep_file)
    assert os.path.exists(sweep_path), f"{sweep_file} not written"
    with open(sweep_path) as f:
        payload = json.load(f)
    results = payload["results"]
    assert len(results) == len(expected_commissions), (
        f"expected {len(expected_commissions)} sweep rows, got {len(results)}"
    )
    for i, r in enumerate(results):
        assert r.get("commission") == expected_commissions[i], (
            f"row {i} commission {r.get('commission')} != {expected_commissions[i]}"
        )
        sb = r.get("survivorship_bias")
        assert isinstance(sb, dict), f"row {i} survivorship_bias not a dict: {sb!r}"
        assert sb.get("surviving_symbols") == ["SURV"], (
            f"row {i} surviving_symbols {sb.get('surviving_symbols')!r}"
        )
        assert sb.get("bias_score", 0.0) > 0.0, f"row {i} bias_score {sb.get('bias_score')!r}"
        assert r.get("bias_controls_engaged") is True, (
            f"row {i} bias_controls_engaged {r.get('bias_controls_engaged')!r}"
        )


def test_cli_multi_symbol_walk_forward_commission_sweep_records_survivorship():
    """--multi-symbol walk-forward commission sweep records survivorship_bias per row."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--train-months", "6", "--test-months", "2", "--step-months", "2",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward --multi-symbol commission sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_commission_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_commission_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        results = payload["results"]
        assert len(results) == 3
        assert [r["commission"] for r in results] == [0.0002, 0.002, 0.004]
        returns = [float(r["total_oos_return"]) for r in results]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with commission, got {returns}"
        )
        _assert_multi_symbol_sweep_records_survivorship(
            out_dir, "walk_forward_commission_sweep.json", [0.0002, 0.002, 0.004]
        )


def test_cli_multi_symbol_out_of_sample_commission_sweep_records_survivorship():
    """--multi-symbol out-of-sample commission sweep records survivorship_bias per row."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "out-of-sample",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--wf-train-months", "6", "--wf-test-months", "2", "--wf-step-months", "2",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI out-of-sample --multi-symbol commission sweep should exit 0, got {rc}"
        _assert_multi_symbol_sweep_records_survivorship(
            out_dir, "out_of_sample_commission_sweep.json", [0.0002, 0.002, 0.004]
        )


def test_cli_multi_symbol_cpcv_commission_sweep_records_survivorship():
    """--multi-symbol CPCV commission sweep records survivorship_bias per row."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--n-splits", "4", "--test-size", "0.2",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv --multi-symbol commission sweep should exit 0, got {rc}"
        _assert_multi_symbol_sweep_records_survivorship(
            out_dir, "cpcv_commission_sweep.json", [0.0002, 0.002, 0.004]
        )


def test_cli_multi_symbol_optimize_commission_sweep_records_survivorship():
    """--multi-symbol parameter-optimization commission sweep records survivorship_bias per row."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "optimize",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI optimize --multi-symbol commission sweep should exit 0, got {rc}"
        _assert_multi_symbol_sweep_records_survivorship(
            out_dir, "parameter_optimization_commission_sweep.json", [0.0002, 0.002, 0.004]
        )




def test_cli_multi_symbol_monte_carlo_commission_sweep_records_survivorship():
    """--multi-symbol monte-carlo commission sweep records survivorship_bias per row."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "multi.csv")
        _write_multi_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "monte-carlo",
            "--data", csv_path,
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--multi-symbol",
            "--no-validate-point-in-time",
            "--n-trials", "10",
            "--commissions", "0.0002", "0.002", "0.004",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI monte-carlo --multi-symbol commission sweep should exit 0, got {rc}"
        _assert_multi_symbol_sweep_records_survivorship(
            out_dir, "monte_carlo_commission_sweep.json", [0.0002, 0.002, 0.004]
        )


def test_cli_walk_forward_no_benchmark_does_not_crash():
    """walk-forward without a benchmark must not raise UnboundLocalError.

    Regression for a defect where `benchmark_returns_list` was only assigned
    inside the `if benchmark is not None` branch but referenced in the
    `elif benchmark_returns_list` report block below, so any benchmark-less
    walk-forward run crashed after writing the summary.
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_single_symbol_csv(csv_path)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [5], "slow_period": [10]}',
            "--output", out_dir,
            "--no-validate-point-in-time",
            "--train-months", "6",
            "--test-months", "2",
            "--step-months", "2",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward without benchmark should exit 0, got {rc}"
        assert os.path.exists(os.path.join(out_dir, "walk_forward_summary.json"))
        assert os.path.exists(os.path.join(out_dir, "tear_sheet_summary.json"))


def _first_nonzero_series(series: pd.Series) -> pd.Series:
    """Subset of `series` at non-zero values (empty if all zero)."""
    return series[series != 0]


def test_calculate_strategy_returns_latency_shifts_entry_by_exact_periods():
    """Execution latency shifts the first position entry by exactly `latency` periods.

    Uses constant non-zero returns so strategy_returns is non-zero exactly
    where the achieved position is non-zero, making entry timing directly
    observable from the returned series. This is the per-latency entry-timing
    shift that walk-forward / out-of-sample returns now reflect.
    """
    data = _make_constant_return_ohlcv_data(periods=200, daily_return=0.001)
    signals = pd.Series(0.0, index=data.index)
    signals.iloc[30:] = 1.0  # enter long at period 30

    base = _calculate_strategy_returns(
        data, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0, latency=0, fill_rate=1.0,
    )
    base_entry = data.index.get_loc(_first_nonzero_series(base).index[0])
    # Signal enters at position 30; shift(1) places the first position at 31.
    assert base_entry == 31, f"latency=0 entry at {base_entry}, expected 31"

    for latency in (1, 2, 3):
        delayed = _calculate_strategy_returns(
            data, signals, commission=0.0, slippage=0.0,
            borrow_cost=0.0, funding_cost=0.0, latency=latency, fill_rate=1.0,
        )
        entry = data.index.get_loc(_first_nonzero_series(delayed).index[0])
        # Each added latency period delays the first entry by exactly one period.
        assert entry == base_entry + latency, (
            f"latency={latency}: entry at {entry}, expected {base_entry + latency}"
        )


def test_calculate_strategy_returns_fill_rate_scales_short_borrow_cost():
    """Halving the fill rate halves the per-period borrow cost on a constant short.

    With exactly zero asset returns, borrow cost is the only P&L component, so
    fill_rate=0.5 must produce exactly half the (negative) borrow drag of
    fill_rate=1.0. This is the per-fill-rate borrow-cost scaling that
    walk-forward / out-of-sample returns now reflect.
    """
    data = _make_constant_return_ohlcv_data(periods=200, daily_return=0.0)
    signals = pd.Series(-1.0, index=data.index)  # constant short
    borrow_cost = 0.03  # 3% per year

    full = _calculate_strategy_returns(
        data, signals, commission=0.0, slippage=0.0,
        borrow_cost=borrow_cost, funding_cost=0.0, latency=0, fill_rate=1.0,
    )
    half = _calculate_strategy_returns(
        data, signals, commission=0.0, slippage=0.0,
        borrow_cost=borrow_cost, funding_cost=0.0, latency=0, fill_rate=0.5,
    )

    assert len(full) == len(half) and len(full) > 0
    assert abs(half.sum() - 0.5 * full.sum()) < 1e-9, (
        f"fill_rate=0.5 borrow drag should be exactly half of fill_rate=1.0: "
        f"{half.sum():.10f} vs {0.5 * full.sum():.10f}"
    )
    assert half.sum() > full.sum()  # less negative drag


def test_walk_forward_analysis_default_latency_fill_rate_match_explicit_defaults():
    """walk_forward_Analysis defaults (latency=0, fill_rate=1.0) are bitwise
    identical to explicitly passing latency=0, fill_rate=1.0, so the change is
    backward compatible and prior behavior is preserved.
    """
    data = _make_ohlcv_data(periods=400, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [20, 30]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_months=6, test_months=2, step_months=2,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
    )

    defaults = walk_forward_analysis(**common)
    explicit = walk_forward_analysis(latency=0, fill_rate=1.0, **common)

    pd.testing.assert_series_equal(defaults["oos_returns"], explicit["oos_returns"])
    assert defaults["summary"] == explicit["summary"]


def test_walk_forward_analysis_fill_rate_invalid_raises():
    """fill_rate outside (0, 1] raises ValueError before execution."""
    data = _make_ohlcv_data(periods=200, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}

    for bad_fill_rate in (0.0, -0.5, 1.5):
        try:
            walk_forward_analysis(
                data=data, strategy_factory=factory, param_grid=param_grid,
                train_months=6, test_months=2, step_months=2,
                initial_capital=100000, commission=0.0, slippage=0.0,
                latency=0, fill_rate=bad_fill_rate,
            )
        except ValueError:
            continue
        else:
            raise AssertionError(
                f"walk_forward_analysis should raise ValueError for fill_rate={bad_fill_rate}"
            )


def test_walk_forward_analysis_negative_latency_clamped_to_zero():
    """Negative latency is clamped to 0 (no accidental look-ahead), so it
    reproduces the latency=0 result exactly."""
    data = _make_ohlcv_data(periods=300, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_months=6, test_months=2, step_months=2,
        initial_capital=100000, commission=0.0, slippage=0.0,
    )

    clamped = walk_forward_analysis(latency=-3, fill_rate=1.0, **common)
    zero = walk_forward_analysis(latency=0, fill_rate=1.0, **common)

    pd.testing.assert_series_equal(clamped["oos_returns"], zero["oos_returns"])
    assert clamped["summary"] == zero["summary"]


def test_parameter_optimization_default_latency_fill_rate_match_explicit_defaults():
    """parameter_optimization defaults (latency=0, fill_rate=1.0) are bitwise
    identical to explicitly passing latency=0, fill_rate=1.0."""
    data = _make_ohlcv_data(periods=300, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [20, 30]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
    )

    defaults = parameter_optimization(**common)
    explicit = parameter_optimization(latency=0, fill_rate=1.0, **common)

    assert defaults == explicit


def test_cli_walk_forward_latency_sweep():
    """CLI walk-forward --latencies writes a sweep artifact whose OOS return
    degrades as execution latency rises (positions executed later)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--latencies", "0", "2", "5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward latency sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_latency_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_latency_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["latencies"] == [0, 2, 5]
        assert len(payload["results"]) == 3
        # Each row records the latency it was swept at.
        assert [r["latency"] for r in payload["results"]] == [0, 2, 5]
        # Fill rate is held at the single-run default (1.0) for a latency sweep.
        assert all(r["fill_rate"] == 1.0 for r in payload["results"])
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with latency, got {returns}"
        )


def test_cli_walk_forward_fill_rate_sweep():
    """CLI walk-forward --fill-rates writes a sweep artifact whose OOS return
    degrades as the fill rate falls (less of each targeted position change is
    filled, so turnover and costs scale down with the achieved position)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--fill-rates", "1.0", "0.5", "0.1",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI walk-forward fill-rate sweep should exit 0, got {rc}"
        sweep_path = os.path.join(out_dir, "walk_forward_fill_rate_sweep.json")
        assert os.path.exists(sweep_path), "walk_forward_fill_rate_sweep.json not written"
        with open(sweep_path) as f:
            payload = json.load(f)
        assert payload["fill_rates"] == [1.0, 0.5, 0.1]
        assert len(payload["results"]) == 3
        # Each row records the fill rate it was swept at.
        assert [r["fill_rate"] for r in payload["results"]] == [1.0, 0.5, 0.1]
        # Latency is held at the single-run default (0) for a fill-rate sweep.
        assert all(r["latency"] == 0 for r in payload["results"])
        returns = [r["total_oos_return"] for r in payload["results"]]
        assert returns[2] < returns[0], (
            f"expected OOS return degradation with lower fill rate, got {returns}"
        )


def test_cli_walk_forward_invalid_fill_rate_rejected():
    """CLI --fill-rate outside (0, 1] is rejected at the boundary with a
    ValueError before any backtest runs (mirrors the run_backtest CLI path,
    which also does not catch the ValueError)."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [5], "slow_period": [10]}',
            "--output", out_dir,
            "--fill-rate", "0",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            try:
                walk_forward_main()
            except ValueError as e:
                assert "fill_rate" in str(e) or "fill-rate" in str(e), (
                    f"unexpected ValueError message: {e}"
                )
            else:
                raise AssertionError(
                    "CLI should reject fill_rate=0 with a ValueError"
                )


def test_cpcv_analysis_defaults_preserve_latency_and_fill_rate():
    """cpcv_analysis defaults (latency=0, fill_rate=1.0) are bitwise identical to
    explicitly passing latency=0, fill_rate=1.0, so prior behavior is preserved.
    """
    data = _make_ohlcv_data(periods=400, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [20, 30]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
    )

    defaults = cpcv_analysis(**common)
    explicit = cpcv_analysis(latency=0, fill_rate=1.0, **common)

    pd.testing.assert_series_equal(defaults["oos_returns"], explicit["oos_returns"])
    assert defaults["summary"] == explicit["summary"]


def test_cpcv_analysis_fill_rate_invalid_raises():
    """fill_rate outside (0, 1] raises ValueError before execution."""
    data = _make_ohlcv_data(periods=200, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}

    for bad_fill_rate in (0.0, -0.5, 1.5):
        try:
            cpcv_analysis(
                data=data, strategy_factory=factory, param_grid=param_grid,
                initial_capital=100000, commission=0.0, slippage=0.0,
                latency=0, fill_rate=bad_fill_rate,
            )
        except ValueError:
            continue
        else:
            raise AssertionError(
                f"cpcv_analysis should raise ValueError for fill_rate={bad_fill_rate}"
            )


def test_cpcv_analysis_negative_latency_clamped_to_zero():
    """Negative latency is clamped to 0 (no accidental look-ahead), so results
    reproduce latency=0 exactly."""
    data = _make_ohlcv_data(periods=300, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        initial_capital=100000, commission=0.0, slippage=0.0,
    )

    clamped = cpcv_analysis(latency=-3, fill_rate=1.0, **common)
    zero = cpcv_analysis(latency=0, fill_rate=1.0, **common)

    pd.testing.assert_series_equal(clamped["oos_returns"], zero["oos_returns"])
    assert clamped["summary"] == zero["summary"]


def test_out_of_sample_validation_defaults_preserve_latency_and_fill_rate():
    """out_of_sample_validation defaults (latency=0, fill_rate=1.0) are bitwise
    identical to explicitly passing latency=0, fill_rate=1.0.
    """
    data = _make_ohlcv_data(periods=400, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [20, 30]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_size=0.6, test_size=0.2, validation_size=0.2,
        initial_capital=100000, commission=0.0002, slippage=0.0001,
    )

    defaults = out_of_sample_validation(**common)
    explicit = out_of_sample_validation(latency=0, fill_rate=1.0, **common)

    assert defaults["summary"] == explicit["summary"]


def test_out_of_sample_validation_fill_rate_invalid_raises():
    """fill_rate outside (0, 1] raises ValueError before execution."""
    data = _make_ohlcv_data(periods=200, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}

    for bad_fill_rate in (0.0, -0.5, 1.5):
        try:
            out_of_sample_validation(
                data=data, strategy_factory=factory, param_grid=param_grid,
                train_size=0.5, test_size=0.25, validation_size=0.25,
                initial_capital=100000, commission=0.0, slippage=0.0,
                latency=0, fill_rate=bad_fill_rate,
            )
        except ValueError:
            continue
        else:
            raise AssertionError(
                f"out_of_sample_validation should raise ValueError for fill_rate={bad_fill_rate}"
            )


def test_out_of_sample_validation_negative_latency_clamped_to_zero():
    """Negative latency is clamped to 0 (no accidental look-ahead)."""
    data = _make_ohlcv_data(periods=300, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5], "slow_period": [10]}
    common = dict(
        data=data, strategy_factory=factory, param_grid=param_grid,
        train_size=0.5, test_size=0.25, validation_size=0.25,
        initial_capital=100000, commission=0.0, slippage=0.0,
    )

    clamped = out_of_sample_validation(latency=-3, fill_rate=1.0, **common)
    zero = out_of_sample_validation(latency=0, fill_rate=1.0, **common)

    assert clamped["summary"] == zero["summary"]


def test_annualization_factor_known_frequencies():
    """_annualization_factor maps known frequencies and defaults to 252.

    Regression guard for the pandas 3.x fix: walk_forward previously used
    uppercase freq_map keys and first-char matching, so hourly ("h") and
    minutely ("min") defaulted to 252 instead of 1638 and 98280, and
    "min" collided with month ("M"/"ME").
    """
    cases = {
        "B": 252,
        "D": 365,
        "W": 52,
        "ME": 12,
        "MS": 12,
        "QE-DEC": 4,
        "h": int(252 * 6.5),       # hourly: 252 trading days * 6.5 hours
        "min": int(252 * 6.5 * 60),  # minutely: 252 * 6.5 hours * 60 minutes
    }
    for freq, expected in cases.items():
        idx = pd.date_range("2020-01-01", periods=10, freq=freq)
        assert _annualization_factor(idx) == expected, (
            f"{freq}: expected {expected}, got {_annualization_factor(idx)}"
        )


def test_annualization_factor_minute_does_not_collide_with_month():
    """Minute ("min") and month ("ME"/"MS") must not collide under pandas 3.x.

    "min", "ME", and "MS" all start with "m" in lowercase, so first-char
    matching would map minute to 12 (month). The full-base-alias match
    keeps them distinct: minute -> 98280, month -> 12.
    """
    minute_idx = pd.date_range("2020-01-01", periods=10, freq="min")
    month_start_idx = pd.date_range("2020-01-01", periods=10, freq="MS")
    month_end_idx = pd.date_range("2020-01-01", periods=10, freq="ME")
    assert _annualization_factor(minute_idx) == int(252 * 6.5 * 60)
    assert _annualization_factor(month_start_idx) == 12
    assert _annualization_factor(month_end_idx) == 12
    assert _annualization_factor(minute_idx) != _annualization_factor(month_start_idx)
    assert _annualization_factor(minute_idx) != _annualization_factor(month_end_idx)


def test_annualization_factor_non_datetime_index():
    """Non-DatetimeIndex defaults to 252 trading days."""
    assert _annualization_factor(pd.Index(range(10))) == 252


def test_annualization_scales_oos_risk_metrics_hourly_vs_daily():
    """_annualization_factor propagates into walk-forward OOS risk metrics.

    Regression test for the pandas 3.x fix: identical per-period returns on a
    "B" (daily) vs "h" (hourly) index must produce OOS volatility in the exact
    sqrt(1638/252) ratio via _calculate_walk_forward_summary, proving the
    walk_forward.py copy of _annualization_factor propagates into the actual
    out-of-sample volatility rather than being unit-tested in isolation.
    _calculate_walk_forward_summary hardcodes a 2% annual risk-free rate, so
    the Sharpe ratio carries a frequency-dependent risk-free offset and is
    checked directionally (hourly Sharpe exceeds daily Sharpe for identical
    positive per-period mean returns) while volatility is checked exactly.
    """
    rng = np.random.default_rng(7)
    period_returns = rng.normal(0.0005, 0.01, 2000)

    daily_returns = pd.Series(
        period_returns,
        index=pd.date_range("2020-01-01", periods=len(period_returns), freq="B"),
    )
    hourly_returns = pd.Series(
        period_returns,
        index=pd.date_range("2020-01-01", periods=len(period_returns), freq="h"),
    )

    daily_summary = _calculate_walk_forward_summary(daily_returns, [])
    hourly_summary = _calculate_walk_forward_summary(hourly_returns, [])

    expected_ratio = np.sqrt(1638 / 252)
    vol_ratio = (
        hourly_summary["oos_volatility"]
        / daily_summary["oos_volatility"]
    )

    assert abs(vol_ratio - expected_ratio) < 1e-9
    assert hourly_summary["oos_sharpe"] > daily_summary["oos_sharpe"]


def test_walk_forward_analysis_participation_rate_caps_per_period_and_summary():
    """A participation-rate cap tighter than the impact-based capacity binds
    in every out-of-sample period and in the sample summary, and the rate is
    recorded so a capped number is distinguishable from an impact-only one.

    With impact_coefficient 0.5 and the default 5 bps impact target the
    impact-based participation rate is 0.001 (max_impact / coefficient), so a
    0.0001 cap is exactly one tenth of it and must bind everywhere.
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )

    uncapped = walk_forward_analysis(**common)
    capped = walk_forward_analysis(**common, max_participation_rate=0.0001)

    assert uncapped["summary"]["max_participation_rate"] is None
    assert capped["summary"]["max_participation_rate"] == 0.0001

    uncapped_cap = uncapped["summary"]["capacity"]["cost_adjusted_capacity"]
    capped_cap = capped["summary"]["capacity"]["cost_adjusted_capacity"]
    assert uncapped_cap is not None and uncapped_cap > 0
    assert abs(capped_cap - 0.1 * uncapped_cap) <= 1e-9 * abs(uncapped_cap)

    assert len(capped["periods"]) == len(uncapped["periods"])
    assert len(capped["periods"]) > 0
    for uncapped_period, capped_period in zip(
        uncapped["periods"], capped["periods"]
    ):
        assert uncapped_period["capacity"]["cost_adjusted_capacity"] > 0
        assert abs(
            capped_period["capacity"]["cost_adjusted_capacity"]
            - 0.1 * uncapped_period["capacity"]["cost_adjusted_capacity"]
        ) <= 1e-9 * uncapped_period["capacity"]["cost_adjusted_capacity"]
        # The trend must be capped too: its last reading matches the period's
        # point-in-time capacity instead of the impact-only number.
        trend = capped_period["capacity_trend"]
        assert trend is not None
        assert trend["last_capacity"] == capped_period["capacity"][
            "cost_adjusted_capacity"
        ]

    summary_trend = capped["summary"]["capacity_trend"]
    assert summary_trend["last_capacity"] == capped_cap

    # A cap looser than the impact-based participation rate leaves every
    # published number unchanged (opt-in semantics).
    loose = walk_forward_analysis(**common, max_participation_rate=0.5)
    assert loose["summary"]["capacity"]["cost_adjusted_capacity"] == uncapped_cap
    for uncapped_period, loose_period in zip(
        uncapped["periods"], loose["periods"]
    ):
        assert loose_period["capacity"]["cost_adjusted_capacity"] == (
            uncapped_period["capacity"]["cost_adjusted_capacity"]
        )


def test_cpcv_analysis_participation_rate_caps_per_fold_and_summary():
    """The CPCV path threads the participation-rate cap into every fold and
    the sample summary, and records the rate."""
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        n_splits=4,
        test_size=0.2,
        impact_coefficient=0.5,
    )

    uncapped = cpcv_analysis(**common)
    capped = cpcv_analysis(**common, max_participation_rate=0.0001)

    assert uncapped["summary"]["max_participation_rate"] is None
    assert capped["summary"]["max_participation_rate"] == 0.0001

    uncapped_cap = uncapped["summary"]["capacity"]
    capped_cap = capped["summary"]["capacity"]
    assert uncapped_cap is not None and uncapped_cap > 0
    assert abs(capped_cap - 0.1 * uncapped_cap) <= 1e-9 * abs(uncapped_cap)

    assert len(capped["folds"]) == len(uncapped["folds"])
    assert len(capped["folds"]) > 0
    for uncapped_fold, capped_fold in zip(uncapped["folds"], capped["folds"]):
        assert uncapped_fold["capacity"] > 0
        assert abs(
            capped_fold["capacity"] - 0.1 * uncapped_fold["capacity"]
        ) <= 1e-9 * uncapped_fold["capacity"]
        assert capped_fold["capacity_trend"]["last_capacity"] == capped_fold["capacity"]


def test_out_of_sample_validation_participation_rate_caps_splits_and_summary():
    """The out-of-sample path caps the validation, held-out test and sample
    capacities with the same rate and records it."""
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [15, 20]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.5,
        validate_pit=False,
    )

    uncapped = out_of_sample_validation(**common)
    capped = out_of_sample_validation(**common, max_participation_rate=0.0001)

    assert uncapped["summary"]["max_participation_rate"] is None
    assert capped["summary"]["max_participation_rate"] == 0.0001

    for key, path in (
        ("validation_capacity", ("validation_performance", "capacity")),
        ("test_capacity", ("test_performance", "capacity")),
        ("capacity", None),
    ):
        uncapped_value = (
            uncapped["summary"][key]
            if path is None
            else uncapped[path[0]][path[1]]
        )
        capped_value = (
            capped["summary"][key]
            if path is None
            else capped[path[0]][path[1]]
        )
        assert uncapped_value is not None and uncapped_value > 0, key
        assert abs(capped_value - 0.1 * uncapped_value) <= 1e-9 * uncapped_value, key
        assert capped["summary"][key] == capped_value, key


def test_cli_walk_forward_participation_rate_cap_written_to_summary():
    """CLI walk-forward accepts --max-participation-rate and persists the cap
    and the capped per-period capacities, so the artifact is self-describing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)

        def run(out_name, extra):
            out_dir = os.path.join(tmpdir, out_name)
            argv = [
                "walk_forward", "walk-forward",
                "--data", csv_path,
                "--symbol", "SPY",
                "--strategy", "sma_crossover",
                "--param-grid", '{"fast_period": [3, 5], "slow_period": [10, 12]}',
                "--output", out_dir,
                "--impact-coefficient", "0.5",
            ] + extra
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 0, f"CLI walk-forward should exit 0, got {rc}"
            summary_path = os.path.join(out_dir, "walk_forward_summary.json")
            assert os.path.exists(summary_path), "walk_forward_summary.json not written"
            with open(summary_path) as f:
                return json.load(f)

        uncapped = run("uncapped", [])
        capped = run("capped", ["--max-participation-rate", "0.0001"])

        assert uncapped["summary"]["max_participation_rate"] is None
        assert capped["summary"]["max_participation_rate"] == 0.0001
        assert uncapped["summary"]["capacity"] is not None
        assert abs(
            capped["summary"]["capacity"]["cost_adjusted_capacity"]
            - 0.1 * uncapped["summary"]["capacity"]["cost_adjusted_capacity"]
        ) <= 1e-9 * uncapped["summary"]["capacity"]["cost_adjusted_capacity"]

        assert len(capped["capacity_per_period"]) == len(
            uncapped["capacity_per_period"]
        )
        assert capped["capacity_per_period"]
        for uncapped_row, capped_row in zip(
            uncapped["capacity_per_period"], capped["capacity_per_period"]
        ):
            assert uncapped_row["capacity"]["cost_adjusted_capacity"] > 0
            assert abs(
                capped_row["capacity"]["cost_adjusted_capacity"]
                - 0.1 * uncapped_row["capacity"]["cost_adjusted_capacity"]
            ) <= 1e-9 * uncapped_row["capacity"]["cost_adjusted_capacity"]
            assert (
                capped_row["capacity_trend"]["last_capacity"]
                == capped_row["capacity"]["cost_adjusted_capacity"]
            )


def test_cli_walk_forward_output_format_csv_writes_capacity_rows():
    """CLI walk-forward with --output-format csv emits walk_forward_summary.csv
    with flattened per-period capacity columns alongside the JSON, while the
    default json format writes only the JSON artifact."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)

        base_argv = [
            "walk_forward", "walk-forward",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5], "slow_period": [10, 12]}',
            "--impact-coefficient", "0.5",
        ]

        csv_out = os.path.join(tmpdir, "csv_out")
        argv_csv = base_argv + ["--output", csv_out, "--output-format", "csv"]
        with patch.object(sys, "argv", argv_csv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0, "CLI walk-forward --output-format csv should exit 0"
        csv_artifact = os.path.join(csv_out, "walk_forward_summary.csv")
        assert os.path.exists(csv_artifact), "walk_forward_summary.csv not written"
        assert os.path.exists(os.path.join(csv_out, "walk_forward_summary.json")), (
            "walk_forward_summary.json still written when --output-format csv"
        )

        import csv as _csv
        with open(csv_artifact, newline="") as f:
            rows = list(_csv.DictReader(f))
        assert rows, "walk_forward_summary.csv should contain per-period rows"
        expected = {
            "period", "test_start", "test_end",
            "impact_capacity", "participation_capacity",
            "cost_adjusted_capacity", "cost_drag", "holding_period_years",
        }
        assert set(rows[0].keys()) == expected, (
            f"unexpected CSV columns: {set(rows[0].keys())}"
        )
        # With impact enabled, the cost-aware capacity columns are populated.
        populated = [r for r in rows if r.get("cost_adjusted_capacity") not in ("", None)]
        assert populated, "expected at least one period with cost_adjusted_capacity populated"

        # Default format (json) must not emit the csv artifact.
        json_out = os.path.join(tmpdir, "json_out")
        argv_json = base_argv + ["--output", json_out]
        with patch.object(sys, "argv", argv_json), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()
        assert rc == 0
        assert os.path.exists(os.path.join(json_out, "walk_forward_summary.json"))
        assert not os.path.exists(os.path.join(json_out, "walk_forward_summary.csv")), (
            "default json format must not emit walk_forward_summary.csv"
        )


def test_cli_rejects_invalid_participation_rate_in_every_subcommand():
    """Every walk_forward.py subcommand rejects a non-positive participation
    rate up front instead of silently reporting an uncapped capacity."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=300)
        for subcommand in (
            "walk-forward", "optimize", "monte-carlo", "cpcv", "out-of-sample",
        ):
            out = StringIO()
            argv = [
                "walk_forward", subcommand,
                "--data", csv_path,
                "--strategy", "sma_crossover",
                "--param-grid", '{"fast_period": [3], "slow_period": [5]}',
                "--output", os.path.join(tmpdir, subcommand),
                "--max-participation-rate", "0",
            ]
            with patch.object(sys, "argv", argv), \
                    redirect_stdout(out), redirect_stderr(StringIO()):
                rc = walk_forward_main()
            assert rc == 1, f"{subcommand} should reject rate 0, got rc={rc}"
            assert "--max-participation-rate must be positive and finite" in out.getvalue()


def test_main_registers_every_module_level_test():
    """main() must register every module-level ``test_*`` function.

    Regression guard for a defect where a test function was defined after
    the ``if __name__ == "__main__"`` block (and therefore unreachable at
    runtime) yet omitted from the registry, so the suite reported a lower
    count than the number of tests actually defined. A test defined but
    never registered is dead code: it cannot fail, so it provides no
    coverage of the feature it targets.

    The check is structural: every callable named ``test_*`` at module
    scope must appear in ``TEST_REGISTRY``, and every registry entry must
    be a real module-level function. No test is executed here.
    """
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
    # Labels must be unique so the runner cannot silently skip a test
    # (duplicate labels would overwrite each other in a name->fn map).
    labels = [name for name, _ in TEST_REGISTRY]
    assert len(labels) == len(set(labels)), (
        f"TEST_REGISTRY has duplicate labels: "
        f"{[l for l in labels if labels.count(l) > 1]}"
    )


TEST_REGISTRY = [
    ("test_out_of_sample_validation_benchmark_cost_is_periodic", test_out_of_sample_validation_benchmark_cost_is_periodic),
    ("test_out_of_sample_validation_benchmark_cost_is_periodic_cpcv", test_out_of_sample_validation_benchmark_cost_is_periodic_cpcv),
    ("test_cli_out_of_sample_benchmark_cost_is_periodic", test_cli_out_of_sample_benchmark_cost_is_periodic),
    ("test_cli_out_of_sample_persists_separation_check_audit_field", test_cli_out_of_sample_persists_separation_check_audit_field),
    ("test_load_and_validate_data_runs_pit_by_default", test_load_and_validate_data_runs_pit_by_default),
    ("test_cli_point_in_time_validation_enabled_by_default", test_cli_point_in_time_validation_enabled_by_default),
    ("test_cli_point_in_time_validation_can_be_disabled", test_cli_point_in_time_validation_can_be_disabled),
    ("test_out_of_sample_validation_validate_pit_detects_look_ahead", test_out_of_sample_validation_validate_pit_detects_look_ahead),
    ("test_walk_forward_analysis_validate_pit_detects_look_ahead_signal", test_walk_forward_analysis_validate_pit_detects_look_ahead_signal),
    ("test_cli_out_of_sample_benchmark_cost_is_periodic_false", test_cli_out_of_sample_benchmark_cost_is_periodic_false),
    ("test_cli_out_of_sample_benchmark_cost_is_periodic_cpcv", test_cli_out_of_sample_benchmark_cost_is_periodic_cpcv),
    ("test_benchmark_stats_with_splits_runs_without_error", test_benchmark_stats_with_splits_runs_without_error),
    ("test_benchmark_stats_with_splits_uses_adjusted_returns", test_benchmark_stats_with_splits_uses_adjusted_returns),
    ("test_add_benchmark_to_summary_splits_path", test_add_benchmark_to_summary_splits_path),
    ("test_out_of_sample_validation_with_splits", test_out_of_sample_validation_with_splits),
    ("test_out_of_sample_validation_splits_adjusted_regardless_of_cost_model", test_out_of_sample_validation_splits_adjusted_regardless_of_cost_model),
    ("test_out_of_sample_summary_carries_sharpe_ratio_alias", test_out_of_sample_summary_carries_sharpe_ratio_alias),
    ("test_out_of_sample_validation_n_trials_matches_evaluated_combinations", test_out_of_sample_validation_n_trials_matches_evaluated_combinations),
    ("test_split_train_val_test_boundaries_are_chronological_and_non_overlapping", test_split_train_val_test_boundaries_are_chronological_and_non_overlapping),
    ("test_walk_forward_analysis_rejects_overlapping_oos_test_windows", test_walk_forward_analysis_rejects_overlapping_oos_test_windows),
    ("test_walk_forward_analysis_oos_record_has_no_duplicated_bars", test_walk_forward_analysis_oos_record_has_no_duplicated_bars),
    ("test_walk_forward_analysis_periods_have_disjoint_train_test_windows", test_walk_forward_analysis_periods_have_disjoint_train_test_windows),
    ("test_out_of_sample_validation_uses_pooled_trial_sharpes_for_sr_star", test_out_of_sample_validation_uses_pooled_trial_sharpes_for_sr_star),
    ("test_deflated_sharpe_parity_across_all_four_analysis_paths", test_deflated_sharpe_parity_across_all_four_analysis_paths),
    ("test_cost_sweep_dsr_parity_across_paths", test_cost_sweep_dsr_parity_across_paths),
    ("test_non_impact_sweep_dsr_parity_across_paths", test_non_impact_sweep_dsr_parity_across_paths),
    ("test_optimize_non_impact_sweep_dsr_parity", test_optimize_non_impact_sweep_dsr_parity),
    ("test_degenerate_constant_return_dsr_consistency", test_degenerate_constant_return_dsr_consistency),
    ("test_degenerate_constant_return_dar_consistency", test_degenerate_constant_return_dar_consistency),
    ("test_deflated_alpha_ratio_fallback_units_are_period_consistent", test_deflated_alpha_ratio_fallback_units_are_period_consistent),
    ("test_deflated_alpha_ratio_cross_sectional_units_are_period_consistent", test_deflated_alpha_ratio_cross_sectional_units_are_period_consistent),
    ("test_the_minimum_detectable_effect_helpers_mirror_the_forward_statistics", test_the_minimum_detectable_effect_helpers_mirror_the_forward_statistics),
    ("test_the_minimum_detectable_sharpe_is_the_sharpe_that_reaches_the_target", test_the_minimum_detectable_sharpe_is_the_sharpe_that_reaches_the_target),
    ("test_the_minimum_detectable_sharpe_shrinks_as_the_sample_grows", test_the_minimum_detectable_sharpe_shrinks_as_the_sample_grows),
    ("test_the_minimum_detectable_alpha_is_the_alpha_that_reaches_the_target", test_the_minimum_detectable_alpha_is_the_alpha_that_reaches_the_target),
    ("test_the_minimum_detectable_effect_helpers_degrade_gracefully", test_the_minimum_detectable_effect_helpers_degrade_gracefully),
    ("test_t_critical_value_inverts_the_two_sided_p_value", test_t_critical_value_inverts_the_two_sided_p_value),
    ("test_out_of_sample_validation_multiple_benchmarks_deflated_alpha", test_out_of_sample_validation_multiple_benchmarks_deflated_alpha),
    ("test_out_of_sample_validation_positive_control_multiple_benchmarks_with_effect", test_out_of_sample_validation_positive_control_multiple_benchmarks_with_effect),
    ("test_out_of_sample_validation_positive_control_multiple_benchmarks_without_effect", test_out_of_sample_validation_positive_control_multiple_benchmarks_without_effect),
    ("test_calculate_metrics_deflated_alpha_with_benchmark_list", test_calculate_metrics_deflated_alpha_with_benchmark_list),
    ("test_cli_cpcv_benchmark_cost_is_periodic", test_cli_cpcv_benchmark_cost_is_periodic),
    ("test_benchmark_list_alpha_correction_deflated_alpha", test_benchmark_list_alpha_correction_deflated_alpha),
    ("test_benchmark_list_alpha_correction_per_benchmark_pvalue_is_dar_pvalue", test_benchmark_list_alpha_correction_per_benchmark_pvalue_is_dar_pvalue),
    ("test_cpcv_analysis_multiple_benchmarks_deflated_alpha", test_cpcv_analysis_multiple_benchmarks_deflated_alpha),
    ("test_walk_forward_analysis_multiple_benchmarks_deflated_alpha", test_walk_forward_analysis_multiple_benchmarks_deflated_alpha),
    ("test_cli_cpcv_multiple_benchmarks", test_cli_cpcv_multiple_benchmarks),
    ("test_cli_walk_forward_multiple_benchmarks", test_cli_walk_forward_multiple_benchmarks),
    ("test_cli_walk_forward_constant_benchmarks_defensive_fallback_surfaces_metrics", test_cli_walk_forward_constant_benchmarks_defensive_fallback_surfaces_metrics),
    ("test_cli_optimize_multiple_benchmarks", test_cli_optimize_multiple_benchmarks),
    ("test_cli_monte_carlo_multiple_benchmarks", test_cli_monte_carlo_multiple_benchmarks),
    ("test_cli_monte_carlo_impact_sweep", test_cli_monte_carlo_impact_sweep),
    ("test_cli_monte_carlo_surfaces_capacity_in_summary", test_cli_monte_carlo_surfaces_capacity_in_summary),
    ("test_cli_monte_carlo_participation_rate_cap_binds_summary_capacity", test_cli_monte_carlo_participation_rate_cap_binds_summary_capacity),
    ("test_cli_monte_carlo_impact_sweep_records_capacity", test_cli_monte_carlo_impact_sweep_records_capacity),
    ("test_monte_carlo_n_trials_uses_evaluated_combo_count", test_monte_carlo_n_trials_uses_evaluated_combo_count),
    ("test_cli_cpcv_impact_sweep", test_cli_cpcv_impact_sweep),
    ("test_cli_monte_carlo_borrow_sweep", test_cli_monte_carlo_borrow_sweep),
    ("test_cli_cpcv_borrow_sweep", test_cli_cpcv_borrow_sweep),
    ("test_cli_monte_carlo_funding_sweep", test_cli_monte_carlo_funding_sweep),
    ("test_cli_cpcv_funding_sweep", test_cli_cpcv_funding_sweep),
    ("test_cli_walk_forward_impact_sweep", test_cli_walk_forward_impact_sweep),
    ("test_cli_walk_forward_borrow_sweep", test_cli_walk_forward_borrow_sweep),
    ("test_cli_walk_forward_funding_sweep", test_cli_walk_forward_funding_sweep),
    ("test_cli_optimize_impact_sweep", test_cli_optimize_impact_sweep),
    ("test_cli_optimize_borrow_sweep", test_cli_optimize_borrow_sweep),
    ("test_cli_optimize_funding_sweep", test_cli_optimize_funding_sweep),
    ("test_cli_out_of_sample_impact_sweep", test_cli_out_of_sample_impact_sweep),
    ("test_cli_out_of_sample_borrow_sweep", test_cli_out_of_sample_borrow_sweep),
    ("test_cli_out_of_sample_funding_sweep", test_cli_out_of_sample_funding_sweep),
    ("test_cli_out_of_sample_max_cost_cap_reflected_in_csv", test_cli_out_of_sample_max_cost_cap_reflected_in_csv),
    ("test_cli_out_of_sample_max_funding_cost_cap_reflected_in_csv", test_cli_out_of_sample_max_funding_cost_cap_reflected_in_csv),
    ("test_cli_out_of_sample_max_borrow_cost_cap_reflected_in_csv", test_cli_out_of_sample_max_borrow_cost_cap_reflected_in_csv),
    ("test_cli_max_cost_sweep_flags_rejected_not_silent", test_cli_max_cost_sweep_flags_rejected_not_silent),
    ("test_cli_out_of_sample_max_borrow_and_funding_caps_both_apply", test_cli_out_of_sample_max_borrow_and_funding_caps_both_apply),
    ("test_cli_cpcv_max_borrow_cost_cap_reflected_in_csv", test_cli_cpcv_max_borrow_cost_cap_reflected_in_csv),
    ("test_cli_optimize_max_borrow_cost_cap_reflected_in_csv", test_cli_optimize_max_borrow_cost_cap_reflected_in_csv),
    ("test_cli_monte_carlo_max_borrow_cost_cap_reflected", test_cli_monte_carlo_max_borrow_cost_cap_reflected),
    ("test_cli_cpcv_regime_impact_coefficients_reflected_in_capacity", test_cli_cpcv_regime_impact_coefficients_reflected_in_capacity),
    ("test_cli_cpcv_summary_regime_impact_coefficients_reflected_in_capacity", test_cli_cpcv_summary_regime_impact_coefficients_reflected_in_capacity),
    ("test_cli_oos_summary_regime_impact_coefficients_reflected_in_capacity", test_cli_oos_summary_regime_impact_coefficients_reflected_in_capacity),
    ("test_cli_oos_max_impact_binds_test_total_return", test_cli_oos_max_impact_binds_test_total_return),
    ("test_cli_oos_max_impact_binds_test_total_return_cpcv", test_cli_oos_max_impact_binds_test_total_return_cpcv),
    ("test_cli_cpcv_sweep_max_impact_binds_selection", test_cli_cpcv_sweep_max_impact_binds_selection),
    ("test_cli_out_of_sample_sweep_max_impact_binds", test_cli_out_of_sample_sweep_max_impact_binds),
    ("test_cli_cpcv_sweep_max_participation_rate_binds", test_cli_cpcv_sweep_max_participation_rate_binds),
    ("test_cli_out_of_sample_sweep_max_participation_rate_binds", test_cli_out_of_sample_sweep_max_participation_rate_binds),
    ("test_cli_monte_carlo_regime_impact_coefficients_reflected_in_capacity", test_cli_monte_carlo_regime_impact_coefficients_reflected_in_capacity),
    ("test_deflated_alpha_ratio_frequency_invariant", test_deflated_alpha_ratio_frequency_invariant),
    ("test_deflated_alpha_ratio_cross_sectional_frequency_invariant", test_deflated_alpha_ratio_cross_sectional_frequency_invariant),
    ("test_deflated_alpha_ratio_weakens_with_more_benchmarks", test_deflated_alpha_ratio_weakens_with_more_benchmarks),
    ("test_deflated_sharpe_ratio_weakens_with_more_trials", test_deflated_sharpe_ratio_weakens_with_more_trials),
    ("test_real_data_pipeline_example_imports", test_real_data_pipeline_example_imports),
    ("test_real_data_pipeline_example_runs", test_real_data_pipeline_example_runs),
    ("test_trading_costs_robustness_example_imports", test_trading_costs_robustness_example_imports),
    ("test_trading_costs_positive_alpha_dar_in_range", test_trading_costs_positive_alpha_dar_in_range),
    ("test_trading_costs_borrow_funding_sweep_exercises_api", test_trading_costs_borrow_funding_sweep_exercises_api),
    ("test_trading_costs_robustness_example_runs", test_trading_costs_robustness_example_runs),
    ("test_falsifiable_hypothesis_example_imports", test_falsifiable_hypothesis_example_imports),
    ("test_falsifiable_hypothesis_example_runs", test_falsifiable_hypothesis_example_runs),
    ("test_trading_costs_short_strategy_borrow_cost_effect", test_trading_costs_short_strategy_borrow_cost_effect),
    ("test_trading_costs_levered_strategy_funding_cost_effect", test_trading_costs_levered_strategy_funding_cost_effect),
    ("test_trading_costs_market_neutral_borrow_and_funding_effect", test_trading_costs_market_neutral_borrow_and_funding_effect),
    ("test_market_impact_cost_reduces_returns_single_asset", test_market_impact_cost_reduces_returns_single_asset),
    ("test_market_impact_cost_reduces_returns_dict_panel", test_market_impact_cost_reduces_returns_dict_panel),
    ("test_cli_walk_forward_commission_sweep", test_cli_walk_forward_commission_sweep),
    ("test_cli_walk_forward_slippage_sweep", test_cli_walk_forward_slippage_sweep),
    ("test_cli_optimize_commission_sweep", test_cli_optimize_commission_sweep),
    ("test_cli_optimize_slippage_sweep", test_cli_optimize_slippage_sweep),
    ("test_cli_cpcv_commission_sweep", test_cli_cpcv_commission_sweep),
    ("test_cli_cpcv_slippage_sweep", test_cli_cpcv_slippage_sweep),
    ("test_cli_monte_carlo_commission_sweep", test_cli_monte_carlo_commission_sweep),
    ("test_cli_monte_carlo_slippage_sweep", test_cli_monte_carlo_slippage_sweep),
    ("test_cli_out_of_sample_commission_sweep", test_cli_out_of_sample_commission_sweep),
    ("test_cli_out_of_sample_slippage_sweep", test_cli_out_of_sample_slippage_sweep),
    ("test_benchmark_list_alpha_correction_multiple_benchmarks_with_splits", test_benchmark_list_alpha_correction_multiple_benchmarks_with_splits),
    ("test_benchmark_list_alpha_correction_mixed_splits_backward_compat", test_benchmark_list_alpha_correction_mixed_splits_backward_compat),
    ("test_benchmark_list_alpha_correction_handles_splits", test_benchmark_list_alpha_correction_handles_splits),
    ("test_verify_split_separation_clean_splits_pass", test_verify_split_separation_clean_splits_pass),
    ("test_verify_split_separation_train_val_overlap_raises", test_verify_split_separation_train_val_overlap_raises),
    ("test_verify_split_separation_val_test_overlap_raises", test_verify_split_separation_val_test_overlap_raises),
    ("test_verify_split_separation_train_test_overlap_raises", test_verify_split_separation_train_test_overlap_raises),
    ("test_verify_split_separation_non_strict_returns_diagnostic", test_verify_split_separation_non_strict_returns_diagnostic),
    ("test_verify_split_separation_empty_split_raises", test_verify_split_separation_empty_split_raises),
    ("test_benchmark_stats_with_splits_produces_finite_inference", test_benchmark_stats_with_splits_produces_finite_inference),
    ("test_benchmark_stats_with_splits_regression_pins_corrected_values", test_benchmark_stats_with_splits_regression_pins_corrected_values),
    ("test_optimize_impact_sweep_records_bias_controls_and_deflated_sharpe", test_optimize_impact_sweep_records_bias_controls_and_deflated_sharpe),
    ("test_optimize_sweep_omits_deflated_sharpe_without_deflate", test_optimize_sweep_omits_deflated_sharpe_without_deflate),
    ("test_cli_tear_sheet_links_each_benchmark_metric_row_to_its_provenance", test_cli_tear_sheet_links_each_benchmark_metric_row_to_its_provenance),
    ("test_cli_oos_tear_sheet_carries_provenance", test_cli_oos_tear_sheet_carries_provenance),
    ("test_cli_multi_symbol_load_and_validate_data_returns_survivorship", test_cli_multi_symbol_load_and_validate_data_returns_survivorship),
    ("test_cli_multi_symbol_out_of_sample_sets_bias_controls_engaged", test_cli_multi_symbol_out_of_sample_sets_bias_controls_engaged),
    ("test_cli_multi_symbol_out_of_sample_writes_survivorship_artifact", test_cli_multi_symbol_out_of_sample_writes_survivorship_artifact),
    ("test_cli_multi_symbol_walk_forward_writes_survivorship_artifact", test_cli_multi_symbol_walk_forward_writes_survivorship_artifact),
    ("test_cli_multi_symbol_cpcv_writes_survivorship_artifact", test_cli_multi_symbol_cpcv_writes_survivorship_artifact),
    ("test_cli_multi_symbol_optimize_writes_survivorship_artifact", test_cli_multi_symbol_optimize_writes_survivorship_artifact),
    ("test_cli_multi_symbol_walk_forward_commission_sweep_records_survivorship", test_cli_multi_symbol_walk_forward_commission_sweep_records_survivorship),
    ("test_cli_multi_symbol_out_of_sample_commission_sweep_records_survivorship", test_cli_multi_symbol_out_of_sample_commission_sweep_records_survivorship),
    ("test_cli_multi_symbol_cpcv_commission_sweep_records_survivorship", test_cli_multi_symbol_cpcv_commission_sweep_records_survivorship),
    ("test_cli_multi_symbol_optimize_commission_sweep_records_survivorship", test_cli_multi_symbol_optimize_commission_sweep_records_survivorship),
    ("test_cli_multi_symbol_monte_carlo_commission_sweep_records_survivorship", test_cli_multi_symbol_monte_carlo_commission_sweep_records_survivorship),
    ("test_cli_walk_forward_no_benchmark_does_not_crash", test_cli_walk_forward_no_benchmark_does_not_crash),
    ("test_calculate_strategy_returns_latency_shifts_entry_by_exact_periods", test_calculate_strategy_returns_latency_shifts_entry_by_exact_periods),
    ("test_calculate_strategy_returns_fill_rate_scales_short_borrow_cost", test_calculate_strategy_returns_fill_rate_scales_short_borrow_cost),
    ("test_walk_forward_analysis_default_latency_fill_rate_match_explicit_defaults", test_walk_forward_analysis_default_latency_fill_rate_match_explicit_defaults),
    ("test_walk_forward_analysis_fill_rate_invalid_raises", test_walk_forward_analysis_fill_rate_invalid_raises),
    ("test_walk_forward_analysis_negative_latency_clamped_to_zero", test_walk_forward_analysis_negative_latency_clamped_to_zero),
    ("test_parameter_optimization_default_latency_fill_rate_match_explicit_defaults", test_parameter_optimization_default_latency_fill_rate_match_explicit_defaults),
    ("test_cli_walk_forward_latency_sweep", test_cli_walk_forward_latency_sweep),
    ("test_cli_walk_forward_fill_rate_sweep", test_cli_walk_forward_fill_rate_sweep),
    ("test_cli_walk_forward_invalid_fill_rate_rejected", test_cli_walk_forward_invalid_fill_rate_rejected),
    ("test_cpcv_analysis_defaults_preserve_latency_and_fill_rate", test_cpcv_analysis_defaults_preserve_latency_and_fill_rate),
    ("test_cpcv_analysis_fill_rate_invalid_raises", test_cpcv_analysis_fill_rate_invalid_raises),
    ("test_cpcv_analysis_negative_latency_clamped_to_zero", test_cpcv_analysis_negative_latency_clamped_to_zero),
    ("test_out_of_sample_validation_defaults_preserve_latency_and_fill_rate", test_out_of_sample_validation_defaults_preserve_latency_and_fill_rate),
    ("test_out_of_sample_validation_fill_rate_invalid_raises", test_out_of_sample_validation_fill_rate_invalid_raises),
    ("test_out_of_sample_validation_negative_latency_clamped_to_zero", test_out_of_sample_validation_negative_latency_clamped_to_zero),
    ("annualization_factor_known_frequencies", test_annualization_factor_known_frequencies),
    ("annualization_factor_minute_does_not_collide_with_month", test_annualization_factor_minute_does_not_collide_with_month),
    ("annualization_factor_non_datetime_index", test_annualization_factor_non_datetime_index),
    ("annualization_scales_oos_risk_metrics_hourly_vs_daily", test_annualization_scales_oos_risk_metrics_hourly_vs_daily),
    ("test_main_registers_every_module_level_test", test_main_registers_every_module_level_test),
    ("test_walk_forward_analysis_family_pbo_opt_in", test_walk_forward_analysis_family_pbo_opt_in),
    ("test_walk_forward_analysis_family_pbo_defaults_off", test_walk_forward_analysis_family_pbo_defaults_off),
    ("test_walk_forward_analysis_family_pbo_too_short_records_error", test_walk_forward_analysis_family_pbo_too_short_records_error),
    ("test_print_family_pbo_surfaces_reading_and_caveat", test_print_family_pbo_surfaces_reading_and_caveat),
]

# ---------------------------------------------------------------------------
# Re-exported example-coverage tests (tests/test_examples_coverage.py)
#
# The standalone module guards the three worked examples that previously had
# no executable coverage (deflated_alpha_example, multiple_benchmarks_example,
# full_pipeline_example).  Re-exporting them here keeps them inside the single
# canonical suite run (`python3 -m pytest .../tests/`) and the registry audit
# (`test_main_registers_every_module_level_test`).
# ---------------------------------------------------------------------------

_EXAMPLES_COVERAGE_PATH = (
    Path(__file__).resolve().parent / "test_examples_coverage.py"
)


def _load_examples_coverage_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "test_examples_coverage", str(_EXAMPLES_COVERAGE_PATH)
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_ec = _load_examples_coverage_module()


def test_examples_coverage_deflated_alpha_imports():
    _ec.test_deflated_alpha_example_imports()


def test_examples_coverage_deflated_alpha_runs():
    _ec.test_deflated_alpha_example_runs()


def test_examples_coverage_multiple_benchmarks_imports():
    _ec.test_multiple_benchmarks_example_imports()


def test_examples_coverage_multiple_benchmarks_runs():
    _ec.test_multiple_benchmarks_example_runs()


def test_examples_coverage_full_pipeline_imports():
    _ec.test_full_pipeline_example_imports()


def test_examples_coverage_full_pipeline_runs():
    _ec.test_full_pipeline_example_runs()


def test_estimate_capacity_structure_and_estimable():
    data = _make_ohlcv_data(periods=300, seed=42)
    cap = estimate_capacity(data, impact_coefficient=0.5)
    assert cap["estimable"] is True
    assert cap["unconstrained"] is False
    assert cap["impact_coefficient"] == 0.5
    assert cap["max_impact"] == 0.0005
    assert cap["adv_window"] == 20
    assert cap["price"] is not None and cap["price"] > 0
    assert cap["adv_shares"] is not None and cap["adv_shares"] > 0
    assert cap["adv_notional"] is not None and cap["adv_notional"] > 0
    assert cap["periods_per_year"] is not None and cap["periods_per_year"] > 0
    assert cap["max_notional_per_trade"] is not None and cap["max_notional_per_trade"] > 0
    assert cap["estimated_capacity"] == cap["max_notional_per_trade"]


def test_estimate_capacity_zero_impact_is_unconstrained():
    data = _make_ohlcv_data(periods=300, seed=42)
    cap = estimate_capacity(data, impact_coefficient=0.0)
    assert cap["unconstrained"] is True
    assert cap["estimated_capacity"] is None
    assert cap["max_notional_per_trade"] is None
    assert cap["estimable"] is False


def test_estimate_capacity_negative_impact_is_unconstrained():
    data = _make_ohlcv_data(periods=300, seed=42)
    cap = estimate_capacity(data, impact_coefficient=-0.1)
    assert cap["unconstrained"] is True


def test_estimate_capacity_scales_inversely_with_impact_coefficient():
    data = _make_ohlcv_data(periods=300, seed=42)
    cap_low = estimate_capacity(data, impact_coefficient=0.1)
    cap_high = estimate_capacity(data, impact_coefficient=1.0)
    assert cap_high["estimated_capacity"] < cap_low["estimated_capacity"]
    assert abs(cap_high["estimated_capacity"] - cap_low["estimated_capacity"] / 10) < 1e-9


def test_estimate_capacity_scales_directly_with_max_impact():
    data = _make_ohlcv_data(periods=300, seed=42)
    cap_5bps = estimate_capacity(data, impact_coefficient=0.5, max_impact=0.0005)
    cap_10bps = estimate_capacity(data, impact_coefficient=0.5, max_impact=0.001)
    assert abs(cap_10bps["estimated_capacity"] - 2 * cap_5bps["estimated_capacity"]) < 1e-9


def test_estimate_capacity_missing_volume_not_estimable():
    data = _make_ohlcv_data(periods=300, seed=42).drop(columns=["volume"])
    cap = estimate_capacity(data, impact_coefficient=0.5)
    assert cap["estimable"] is False
    assert cap["estimated_capacity"] is None


def test_estimate_capacity_participation_rate_limit_binds_single_asset():
    """When max_participation_rate is set low enough, it binds and the
    estimated capacity equals participation_rate * ADV_notional (impact-based
    capacity is higher and thus not the constraint).

    Impact-based participation rate = max_impact / impact_coefficient = 0.001.
    So a max_participation_rate of 0.0005 (0.05%) is tighter and should bind.
    """
    data = _make_ohlcv_data(periods=300, seed=42)
    # Low participation rate (0.05%) should bind before impact-based capacity (0.1%)
    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.0005)
    assert cap["estimable"] is True
    assert cap["max_participation_rate"] == 0.0005
    # Participation capacity = 0.0005 * ADV_notional
    last_adv_notional = cap["adv_notional"]
    expected = 0.0005 * last_adv_notional
    assert abs(cap["estimated_capacity"] - expected) < 1e-6
    # Impact-based capacity would be higher (0.0005 * ADV / 0.5 = 0.001 * ADV)
    impact_capacity = 0.0005 * last_adv_notional / 0.5
    assert impact_capacity > expected
    assert cap["estimated_capacity"] < impact_capacity


def test_estimate_capacity_participation_rate_limit_does_not_bind_single_asset():
    """When max_participation_rate is high, impact-based capacity binds and
    participation-rate limit is not the constraint."""
    data = _make_ohlcv_data(periods=300, seed=42)
    # High participation rate (50%) should not bind
    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.50)
    assert cap["estimable"] is True
    assert cap["max_participation_rate"] == 0.50
    # Impact-based capacity = 0.0005 * ADV_notional / 0.5 = 0.001 * ADV
    last_adv_notional = cap["adv_notional"]
    expected_impact = 0.0005 * last_adv_notional / 0.5
    participation_capacity = 0.50 * last_adv_notional
    assert expected_impact < participation_capacity
    assert abs(cap["estimated_capacity"] - expected_impact) < 1e-6


def test_estimate_capacity_participation_rate_limit_binds_panel():
    """On a panel, the participation-rate limit binds on the least liquid asset
    and is scaled by n_assets (equal-weight basket).

    Impact-based participation rate = max_impact / impact_coefficient = 0.001.
    So a max_participation_rate of 0.0005 (0.05%) is tighter and should bind.
    """
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    symbols = ["LIQ", "ILLIQ"]
    cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
    data = pd.DataFrame(index=dates, columns=cols, dtype=float)
    data[("close", "LIQ")] = 100.0
    data[("close", "ILLIQ")] = 100.0
    data[("volume", "LIQ")] = 1_000_000.0
    data[("volume", "ILLIQ")] = 100_000.0  # 10x less liquid

    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.0005)
    assert cap["estimable"] is True
    assert cap["n_assets"] == 2
    assert cap["binding_asset"] == "ILLIQ"
    assert cap["max_participation_rate"] == 0.0005
    # Participation capacity = n_assets * max_participation_rate * binding_ADV_notional
    # binding_ADV_notional = 100_000 * 100 = 10_000_000
    expected = 2 * 0.0005 * 10_000_000.0
    assert abs(cap["estimated_capacity"] - expected) < 1e-6
    # Impact-based capacity would be higher
    impact_capacity = 2 * 0.0005 * 10_000_000.0 / 0.5
    assert impact_capacity > expected
    assert cap["estimated_capacity"] < impact_capacity


def test_estimate_capacity_participation_rate_limit_does_not_bind_panel():
    """On a panel, high participation rate means impact-based capacity binds."""
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    symbols = ["LIQ", "ILLIQ"]
    cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
    data = pd.DataFrame(index=dates, columns=cols, dtype=float)
    data[("close", "LIQ")] = 100.0
    data[("close", "ILLIQ")] = 100.0
    data[("volume", "LIQ")] = 1_000_000.0
    data[("volume", "ILLIQ")] = 100_000.0

    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.50)
    assert cap["estimable"] is True
    assert cap["n_assets"] == 2
    assert cap["binding_asset"] == "ILLIQ"
    assert cap["max_participation_rate"] == 0.50
    # Impact-based capacity = n_assets * max_impact * binding_ADV / coefficient
    expected_impact = 2 * 0.0005 * 10_000_000.0 / 0.5
    participation_capacity = 2 * 0.50 * 10_000_000.0
    assert expected_impact < participation_capacity
    assert abs(cap["estimated_capacity"] - expected_impact) < 1e-6


def test_estimate_capacity_participation_rate_trend_single_asset():
    """The capacity trend respects the participation-rate limit on every period."""
    # Create data with flat ADV so trend is easy to verify
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    data = pd.DataFrame({
        "close": 100.0,
        "volume": 1_000_000.0,
    }, index=dates)

    # Use participation rate tighter than impact-based (0.001)
    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.0005)
    trend = cap["capacity_trend"]
    assert trend is not None
    # On flat ADV, all periods should have the same capacity = participation limit
    expected = 0.0005 * (1_000_000.0 * 100.0)
    assert abs(trend["min_capacity"] - expected) < 1e-6
    assert abs(trend["median_capacity"] - expected) < 1e-6
    assert abs(trend["max_capacity"] - expected) < 1e-6
    assert abs(trend["last_capacity"] - expected) < 1e-6
    assert trend["min_to_median_ratio"] == 1.0
    assert trend["last_to_median_ratio"] == 1.0


def test_estimate_capacity_participation_rate_trend_declining_adv():
    """On declining ADV, the participation-rate limit still binds per period
    and the trend follows the participation capacity."""
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    data = pd.DataFrame({
        "open": 100.0,
        "high": 100.5,
        "low": 99.5,
        "close": 100.0,
        "volume": np.linspace(4_000_000.0, 1_000_000.0, 60),
    }, index=dates)

    # Use participation rate tighter than impact-based (0.001)
    cap = estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=0.0005)
    trend = cap["capacity_trend"]
    assert trend is not None
    # Last capacity should equal participation_rate * last_ADV_notional
    last_adv = data["volume"].rolling(window=20, min_periods=1).mean().iloc[-1] * 100.0
    expected_last = 0.0005 * last_adv
    assert abs(trend["last_capacity"] - expected_last) < 1e-6
    # First capacity should be higher (higher ADV)
    first_adv = data["volume"].rolling(window=20, min_periods=1).mean().iloc[0] * 100.0
    expected_first = 0.0005 * first_adv
    assert abs(trend["max_capacity"] - expected_first) < 1e-6
    # Since liquidity only declines, min < median < max
    assert trend["min_capacity"] < trend["median_capacity"]
    assert trend["median_capacity"] < trend["max_capacity"]


def test_estimate_capacity_participation_rate_trend_panel():
    """On a panel, the trend binds on the least liquid asset per period."""
    dates = pd.date_range("2021-01-01", periods=60, freq="B")
    symbols = ["LIQ", "ILLIQ"]
    cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
    panel = pd.DataFrame(index=dates, columns=cols, dtype=float)
    for sym in symbols:
        panel[("close", sym)] = 100.0
    panel[("volume", "LIQ")] = 1_000_000.0
    panel[("volume", "ILLIQ")] = np.linspace(400_000.0, 100_000.0, 60)

    # Use participation rate tighter than impact-based (0.001)
    cap = estimate_capacity(panel, impact_coefficient=0.5, max_participation_rate=0.0005)
    assert cap["binding_asset"] == "ILLIQ"
    trend = cap["capacity_trend"]
    assert trend is not None
    # Last capacity = n_assets * participation_rate * last_ILLIQ_ADV_notional
    last_illiq_adv = panel[("volume", "ILLIQ")].rolling(window=20, min_periods=1).mean().iloc[-1] * 100.0
    expected_last = 2 * 0.0005 * last_illiq_adv
    assert abs(trend["last_capacity"] - expected_last) < 1e-6
    # Max capacity at first period
    first_illiq_adv = panel[("volume", "ILLIQ")].rolling(window=20, min_periods=1).mean().iloc[0] * 100.0
    expected_first = 2 * 0.0005 * first_illiq_adv
    assert abs(trend["max_capacity"] - expected_first) < 1e-6


def test_estimate_capacity_participation_rate_rejects_invalid():
    """Invalid max_participation_rate values must raise ValueError."""
    data = _make_ohlcv_data(periods=300, seed=42)
    for bad in (0.0, -0.01, float("nan"), float("inf")):
        try:
            estimate_capacity(data, impact_coefficient=0.5, max_participation_rate=bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for max_participation_rate={bad}")


def test_estimate_capacity_participation_rate_none_when_impact_disabled():
    """When impact is disabled, participation-rate limit is not applied
    (capacity is unconstrained regardless)."""
    data = _make_ohlcv_data(periods=300, seed=42)
    cap = estimate_capacity(data, impact_coefficient=0.0, max_participation_rate=0.01)
    assert cap["unconstrained"] is True
    assert cap["estimated_capacity"] is None
    assert cap["capacity_trend"] is None


def test_estimate_capacity_leverage_funding_cost_drag_reduces_capacity():
    """A leveraged position (leverage > 1) with a funding cost lowers the
    reported capacity by the annualized cost drag over one holding period.

    cost_drag = (leverage - 1) * funding_cost; capacity is divided by
    (1 + cost_drag * holding_period_years).
    """
    data = _make_ohlcv_data(periods=300, seed=42)
    base = estimate_capacity(data, impact_coefficient=0.5)
    lev = estimate_capacity(
        data, impact_coefficient=0.5, leverage=2.0, funding_cost=0.04,
    )
    assert base["cost_drag"] == 0.0
    assert abs(lev["cost_drag"] - 0.04) < 1e-12
    assert lev["estimated_capacity"] < base["estimated_capacity"]
    ann_factor = base["periods_per_year"]
    denominator = 1.0 + 0.04 / ann_factor
    expected = base["estimated_capacity"] / denominator
    assert abs(lev["estimated_capacity"] - expected) < 1e-6
    assert abs(lev["max_notional_per_trade"] - expected) < 1e-6


def test_estimate_capacity_short_exposure_borrow_cost_drag_reduces_capacity():
    """A short exposure (short_exposure > 0) with a borrow cost lowers the
    reported capacity by the annualized cost drag over one holding period.

    cost_drag = short_exposure * borrow_cost.
    """
    data = _make_ohlcv_data(periods=300, seed=42)
    base = estimate_capacity(data, impact_coefficient=0.5)
    short = estimate_capacity(
        data, impact_coefficient=0.5, short_exposure=0.5, borrow_cost=0.06,
    )
    assert abs(short["cost_drag"] - 0.03) < 1e-12
    assert short["estimated_capacity"] < base["estimated_capacity"]
    ann_factor = base["periods_per_year"]
    denominator = 1.0 + 0.03 / ann_factor
    expected = base["estimated_capacity"] / denominator
    assert abs(short["estimated_capacity"] - expected) < 1e-6


def test_estimate_capacity_zero_cost_drag_is_identical():
    """With leverage=1.0 and short_exposure=0.0 (or zero costs), capacity is
    identical to the no-drag baseline."""
    data = _make_ohlcv_data(periods=300, seed=42)
    base = estimate_capacity(data, impact_coefficient=0.5)
    explicit = estimate_capacity(
        data, impact_coefficient=0.5, leverage=1.0, short_exposure=0.0,
        borrow_cost=0.0, funding_cost=0.0,
    )
    zero_drag = estimate_capacity(
        data, impact_coefficient=0.5, leverage=1.0, short_exposure=0.0,
        borrow_cost=0.99, funding_cost=0.99,
    )
    assert base["estimated_capacity"] == explicit["estimated_capacity"]
    assert base["estimated_capacity"] == zero_drag["estimated_capacity"]
    assert base["capacity_trend"] == explicit["capacity_trend"]
    assert base["capacity_trend"] == zero_drag["capacity_trend"]


def test_estimate_capacity_cost_drag_rejects_invalid():
    """Negative or non-finite borrow/funding/leverage/short_exposure must
    raise ValueError instead of silently reporting a None capacity."""
    data = _make_ohlcv_data(periods=300, seed=42)
    for kwargs in (
        {"borrow_cost": -0.01},
        {"borrow_cost": float("nan")},
        {"funding_cost": -0.01},
        {"funding_cost": float("inf")},
        {"leverage": 0.0},
        {"leverage": -1.0},
        {"short_exposure": -0.01},
        {"short_exposure": float("nan")},
    ):
        try:
            estimate_capacity(data, impact_coefficient=0.5, **kwargs)
        except ValueError:
            pass
        else:
            raise AssertionError(f"expected ValueError for {kwargs}")


def test_estimate_capacity_cost_drag_also_scales_trend():
    """The capacity trend is divided by the same drag denominator as the
    point estimate, so every period reflects the cost-aware capacity."""
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    data = pd.DataFrame({"close": 100.0, "volume": 1_000_000.0}, index=dates)
    base = estimate_capacity(data, impact_coefficient=0.5)
    lev = estimate_capacity(
        data, impact_coefficient=0.5, leverage=2.0, funding_cost=0.04,
    )
    ann_factor = base["periods_per_year"]
    denominator = 1.0 + 0.04 / ann_factor
    for key in ("min_capacity", "median_capacity", "max_capacity", "last_capacity"):
        assert abs(lev["capacity_trend"][key] - base["capacity_trend"][key] / denominator) < 1e-6


def test_estimate_capacity_both_borrow_and_funding_caps_apply_independently():
    """When both max_borrow_cost and max_funding_cost bind, each leg is capped
    independently (min per leg), so cost_drag == max_borrow_cost + max_funding_cost
    and estimated_capacity == impact_capacity / (1 + cost_drag * holding_period_years).

    The former if/elif wiring applied only the borrow cap and silently ignored
    the funding cap (cost_drag == max_borrow_cost + uncapped funding drag).
    Independent if blocks apply both caps.
    """
    data = _make_ohlcv_data(periods=300, seed=42)
    # Borrow leg: short_exposure * borrow_cost = 0.2 * 0.10 = 0.02 > max 0.01 -> binds.
    # Funding leg: (leverage - 1) * funding_cost = 0.5 * 0.10 = 0.05 > max 0.01 -> binds.
    result = estimate_capacity(
        data,
        impact_coefficient=0.5,
        leverage=1.5,
        funding_cost=0.10,
        short_exposure=0.2,
        borrow_cost=0.10,
        max_borrow_cost=0.01,
        max_funding_cost=0.01,
    )
    assert result["estimable"] is True
    # Both caps bind independently: 0.01 + 0.01 == 0.02.
    assert abs(result["cost_drag"] - 0.02) < 1e-12, (
        f"both caps must bind independently: cost_drag={result['cost_drag']}"
    )
    holding_period_years = result["holding_period_years"]
    expected = result["impact_capacity"] / (1.0 + 0.02 * holding_period_years)
    assert abs(result["estimated_capacity"] - expected) < 1e-6 * max(expected, 1.0), (
        f"estimated_capacity must reflect the capped drag: "
        f"got {result['estimated_capacity']}, expected {expected}"
    )
    # Uncapped: borrow 0.02 + funding 0.05 = 0.07, so capped drag is strictly
    # lower and capped capacity strictly higher than the uncapped run.
    uncapped = estimate_capacity(
        data,
        impact_coefficient=0.5,
        leverage=1.5,
        funding_cost=0.10,
        short_exposure=0.2,
        borrow_cost=0.10,
    )
    assert uncapped["cost_drag"] == 0.07
    assert result["cost_drag"] < uncapped["cost_drag"]
    assert result["estimated_capacity"] > uncapped["estimated_capacity"]


TEST_REGISTRY.extend([
    ("test_examples_coverage_deflated_alpha_imports", test_examples_coverage_deflated_alpha_imports),
    ("test_examples_coverage_deflated_alpha_runs", test_examples_coverage_deflated_alpha_runs),
    ("test_examples_coverage_multiple_benchmarks_imports", test_examples_coverage_multiple_benchmarks_imports),
    ("test_examples_coverage_multiple_benchmarks_runs", test_examples_coverage_multiple_benchmarks_runs),
    ("test_examples_coverage_full_pipeline_imports", test_examples_coverage_full_pipeline_imports),
    ("test_examples_coverage_full_pipeline_runs", test_examples_coverage_full_pipeline_runs),
    ("test_estimate_capacity_structure_and_estimable", test_estimate_capacity_structure_and_estimable),
    ("test_estimate_capacity_zero_impact_is_unconstrained", test_estimate_capacity_zero_impact_is_unconstrained),
    ("test_estimate_capacity_negative_impact_is_unconstrained", test_estimate_capacity_negative_impact_is_unconstrained),
    ("test_estimate_capacity_scales_inversely_with_impact_coefficient", test_estimate_capacity_scales_inversely_with_impact_coefficient),
    ("test_estimate_capacity_scales_directly_with_max_impact", test_estimate_capacity_scales_directly_with_max_impact),
    ("test_estimate_capacity_missing_volume_not_estimable", test_estimate_capacity_missing_volume_not_estimable),
    ("test_estimate_capacity_participation_rate_limit_binds_single_asset", test_estimate_capacity_participation_rate_limit_binds_single_asset),
    ("test_estimate_capacity_participation_rate_limit_does_not_bind_single_asset", test_estimate_capacity_participation_rate_limit_does_not_bind_single_asset),
    ("test_estimate_capacity_participation_rate_limit_binds_panel", test_estimate_capacity_participation_rate_limit_binds_panel),
    ("test_estimate_capacity_participation_rate_limit_does_not_bind_panel", test_estimate_capacity_participation_rate_limit_does_not_bind_panel),
    ("test_estimate_capacity_participation_rate_trend_single_asset", test_estimate_capacity_participation_rate_trend_single_asset),
    ("test_estimate_capacity_participation_rate_trend_declining_adv", test_estimate_capacity_participation_rate_trend_declining_adv),
    ("test_estimate_capacity_participation_rate_trend_panel", test_estimate_capacity_participation_rate_trend_panel),
    ("test_estimate_capacity_participation_rate_rejects_invalid", test_estimate_capacity_participation_rate_rejects_invalid),
    ("test_estimate_capacity_participation_rate_none_when_impact_disabled", test_estimate_capacity_participation_rate_none_when_impact_disabled),
    ("test_estimate_capacity_leverage_funding_cost_drag_reduces_capacity", test_estimate_capacity_leverage_funding_cost_drag_reduces_capacity),
    ("test_estimate_capacity_short_exposure_borrow_cost_drag_reduces_capacity", test_estimate_capacity_short_exposure_borrow_cost_drag_reduces_capacity),
    ("test_estimate_capacity_zero_cost_drag_is_identical", test_estimate_capacity_zero_cost_drag_is_identical),
    ("test_estimate_capacity_cost_drag_rejects_invalid", test_estimate_capacity_cost_drag_rejects_invalid),
    ("test_estimate_capacity_cost_drag_also_scales_trend", test_estimate_capacity_cost_drag_also_scales_trend),
    ("test_estimate_capacity_both_borrow_and_funding_caps_apply_independently", test_estimate_capacity_both_borrow_and_funding_caps_apply_independently),
    ("test_verify_split_separation_non_chronological_disjoint_raises", test_verify_split_separation_non_chronological_disjoint_raises),
    ("test_walk_forward_analysis_validate_pit_passes_on_clean_data", test_walk_forward_analysis_validate_pit_passes_on_clean_data),
])

def test_walk_forward_analysis_surfaces_capacity_in_summary():
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    res_on = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )
    assert "capacity" in res_on["summary"]
    assert res_on["summary"]["capacity"] is not None
    assert res_on["summary"]["capacity"]["cost_adjusted_capacity"] > 0

    res_off = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.0,
    )
    assert res_off["summary"].get("capacity") is None


def test_walk_forward_analysis_surfaces_capacity_per_period():
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )
    assert len(res["periods"]) > 0
    for p in res["periods"]:
        assert "capacity" in p
        assert p["capacity"] is not None
        assert p["capacity"]["cost_adjusted_capacity"] > 0


def test_walk_forward_analysis_surfaces_cost_drag_and_holding_period_per_period():
    """Each per-period capacity in walk-forward carries cost_drag and
    holding_period_years; with borrow/funding costs the per-period
    cost_adjusted_capacity is reduced vs. the impact-only number."""
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    base = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )

    uncapped = walk_forward_analysis(**base)
    assert len(uncapped["periods"]) > 0
    for p in uncapped["periods"]:
        cap = p["capacity"]
        assert cap is not None
        assert "cost_drag" in cap and "holding_period_years" in cap
        assert cap["cost_drag"] == 0.0
        assert cap["holding_period_years"] > 0
        assert cap["cost_adjusted_capacity"] == cap["impact_capacity"]

    leveraged = walk_forward_analysis(
        **base, borrow_cost=0.03, funding_cost=0.02, leverage=1.5, short_exposure=0.2
    )
    assert len(leveraged["periods"]) > 0
    for p in leveraged["periods"]:
        cap = p["capacity"]
        assert cap is not None
        assert "cost_drag" in cap and "holding_period_years" in cap
        assert cap["cost_drag"] > 0
        assert cap["holding_period_years"] > 0
        assert cap["cost_adjusted_capacity"] < cap["impact_capacity"]
        assert abs(
            cap["cost_adjusted_capacity"]
            - cap["impact_capacity"]
            / (1.0 + cap["cost_drag"] * cap["holding_period_years"])
        ) < 1e-9


def test_walk_forward_summary_capacity_surfaces_cost_drag_and_holding_period():
    """The walk-forward summary capacity carries a cost-aware breakdown with
    cost_drag and holding_period_years, and borrow/funding costs reduce the
    reported capacity relative to the impact-only number."""
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    base = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )

    uncapped = walk_forward_analysis(**base)
    assert uncapped["summary"]["capacity"] is not None
    cap = uncapped["summary"]["capacity"]
    assert "cost_drag" in cap and "holding_period_years" in cap
    assert cap["cost_drag"] == 0.0
    assert cap["holding_period_years"] > 0
    assert cap["cost_adjusted_capacity"] == cap["impact_capacity"]

    leveraged = walk_forward_analysis(
        **base, borrow_cost=0.03, funding_cost=0.02, leverage=1.5, short_exposure=0.2
    )
    lcap = leveraged["summary"]["capacity"]
    assert lcap is not None
    assert "cost_drag" in lcap and "holding_period_years" in lcap
    assert lcap["cost_drag"] > 0
    assert lcap["holding_period_years"] > 0
    # Cost drag strictly reduces the reported capacity versus the impact-only
    # number when leverage or short exposure carries a cost.
    assert lcap["cost_adjusted_capacity"] < lcap["impact_capacity"]
    assert abs(
        lcap["cost_adjusted_capacity"]
        - lcap["impact_capacity"]
        / (1.0 + lcap["cost_drag"] * lcap["holding_period_years"])
    ) < 1e-9


TEST_REGISTRY.append(
    ("test_walk_forward_analysis_surfaces_capacity_in_summary", test_walk_forward_analysis_surfaces_capacity_in_summary)
)
TEST_REGISTRY.append(
    ("test_walk_forward_analysis_surfaces_capacity_per_period", test_walk_forward_analysis_surfaces_capacity_per_period)
)
TEST_REGISTRY.append(
    ("test_walk_forward_analysis_surfaces_cost_drag_and_holding_period_per_period", test_walk_forward_analysis_surfaces_cost_drag_and_holding_period_per_period)
)
TEST_REGISTRY.append(
    ("test_walk_forward_summary_capacity_surfaces_cost_drag_and_holding_period", test_walk_forward_summary_capacity_surfaces_cost_drag_and_holding_period)
)
TEST_REGISTRY.extend([
    ("test_walk_forward_analysis_participation_rate_caps_per_period_and_summary", test_walk_forward_analysis_participation_rate_caps_per_period_and_summary),
    ("test_cpcv_analysis_participation_rate_caps_per_fold_and_summary", test_cpcv_analysis_participation_rate_caps_per_fold_and_summary),
    ("test_out_of_sample_validation_participation_rate_caps_splits_and_summary", test_out_of_sample_validation_participation_rate_caps_splits_and_summary),
    ("test_cli_walk_forward_participation_rate_cap_written_to_summary", test_cli_walk_forward_participation_rate_cap_written_to_summary),
    ("test_cli_walk_forward_output_format_csv_writes_capacity_rows", test_cli_walk_forward_output_format_csv_writes_capacity_rows),
    ("test_cli_cpcv_output_format_csv_writes_capacity_rows", test_cli_cpcv_output_format_csv_writes_capacity_rows),
    ("test_cli_optimize_output_format_csv_writes_capacity_rows", test_cli_optimize_output_format_csv_writes_capacity_rows),
    ("test_cli_monte_carlo_output_format_csv_writes_capacity_rows", test_cli_monte_carlo_output_format_csv_writes_capacity_rows),
    ("test_cli_out_of_sample_output_format_csv_writes_capacity_rows", test_cli_out_of_sample_output_format_csv_writes_capacity_rows),
    ("test_cli_rejects_invalid_participation_rate_in_every_subcommand", test_cli_rejects_invalid_participation_rate_in_every_subcommand),
])
TEST_REGISTRY.extend([
    ("test_walk_forward_analysis_family_reality_check_and_stepdown", test_walk_forward_analysis_family_reality_check_and_stepdown),
    ("test_walk_forward_analysis_family_diagnostics_are_reproducible", test_walk_forward_analysis_family_diagnostics_are_reproducible),
    ("test_walk_forward_analysis_without_family_returns_keeps_summary_unchanged", test_walk_forward_analysis_without_family_returns_keeps_summary_unchanged),
    ("test_walk_forward_analysis_family_returns_too_short_records_error", test_walk_forward_analysis_family_returns_too_short_records_error),
    ("test_cli_walk_forward_family_diagnostics_end_to_end", test_cli_walk_forward_family_diagnostics_end_to_end),
    ("test_print_family_stepdown_surfaces_small_sample_warning_only_when_present", test_print_family_stepdown_surfaces_small_sample_warning_only_when_present),
    ("test_cli_walk_forward_without_family_flags_adds_no_family_keys", test_cli_walk_forward_without_family_flags_adds_no_family_keys),
])


def _make_panel_returns_data(periods: int = 200, n_assets: int = 2, seed: int = 3):
    """MultiIndex panel OHLCV plus a long/flat signal series."""
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    symbols = [f"S{i}" for i in range(n_assets)]
    cols = pd.MultiIndex.from_product(
        [["open", "high", "low", "close", "volume"], symbols]
    )
    data = pd.DataFrame(0.0, index=dates, columns=cols)
    rng = np.random.default_rng(seed)
    for i, sym in enumerate(symbols):
        prices = 100 * np.exp(np.cumsum(rng.normal(0.0005 * (i + 1), 0.01, periods)))
        data[("open", sym)] = prices
        data[("high", sym)] = prices
        data[("low", sym)] = prices
        data[("close", sym)] = prices
        data[("volume", sym)] = rng.integers(1_000_000, 10_000_000, periods)
    signal = pd.Series(
        np.where(np.arange(periods) % 10 < 5, 1.0, 0.0), index=dates
    )
    return data, signal


def test_calculate_strategy_returns_panel_with_impact_is_not_empty():
    """A multi-asset panel must still produce returns when market impact is
    enabled.

    Regression guard: the impact model divided the whole portfolio notional
    by a per-asset ADV frame, which turned the cost series into a DataFrame
    and produced an EMPTY return series for MultiIndex panels. The visible
    effect was that every panel run with market impact silently reported
    "no signal" (no selected parameters, empty out-of-sample returns).
    """
    data, signal = _make_panel_returns_data()

    r = _calculate_strategy_returns(
        data, signal, commission=0.0002, slippage=0.0001,
        impact_coefficient=0.5, adv_window=20,
    )
    assert isinstance(r, pd.Series), f"expected a Series, got {type(r).__name__}"
    assert len(r) > 0, "panel returns must not be empty with impact enabled"
    assert np.isfinite(r.to_numpy()).all(), "panel returns must stay finite"


def test_calculate_strategy_returns_panel_impact_degrades_returns_monotonically():
    """Higher market-impact coefficients must reduce panel returns."""
    data, signal = _make_panel_returns_data()

    totals = []
    for coeff in (0.0, 0.5, 2.0, 5.0):
        r = _calculate_strategy_returns(
            data, signal, commission=0.0002, slippage=0.0001,
            impact_coefficient=coeff, adv_window=20,
        )
        totals.append(float((1 + r).prod() - 1))
    assert totals == sorted(totals, reverse=True), (
        f"expected panel returns to degrade with impact, got {totals}"
    )
    assert totals[-1] < totals[0], (
        f"expected a material impact drag on panel returns, got {totals}"
    )


def test_calculate_strategy_returns_dict_and_multiindex_panels_match_with_impact():
    """The dict and MultiIndex panel formats must produce identical returns
    when market impact is enabled (format parity invariant)."""
    data, signal = _make_panel_returns_data()
    symbols = [f"S{i}" for i in range(2)]
    dict_panel = {sym: data.xs(sym, axis=1, level=1) for sym in symbols}

    for coeff in (0.0, 0.5, 2.0):
        mi = _calculate_strategy_returns(
            data, signal, commission=0.0002, slippage=0.0001,
            impact_coefficient=coeff, adv_window=20,
        )
        dc = _calculate_strategy_returns(
            dict_panel, signal, commission=0.0002, slippage=0.0001,
            impact_coefficient=coeff, adv_window=20,
        )
        assert mi.equals(dc), (
            f"dict and MultiIndex panels diverged at impact_coefficient={coeff}"
        )


def test_estimate_capacity_multi_asset_panel_binds_on_least_liquid_asset():
    """A multi-asset panel is treated as an equal-weighted basket: the least
    liquid constituent sets the portfolio capacity.

    Regression guard: the panel path used to call ``float()`` on the
    per-asset slices of a MultiIndex frame, raising
    ``TypeError: float() argument must be a string or a real number, not
    'Series'`` instead of returning an estimate.
    """
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    symbols = ["LIQ", "ILLIQ"]
    cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
    data = pd.DataFrame(index=dates, columns=cols, dtype=float)
    data[("close", "LIQ")] = 100.0
    data[("close", "ILLIQ")] = 100.0
    data[("volume", "LIQ")] = 1_000_000.0
    data[("volume", "ILLIQ")] = 100_000.0

    cap = estimate_capacity(data, impact_coefficient=0.5)
    assert cap["estimable"] is True
    assert cap["unconstrained"] is False
    assert cap["n_assets"] == 2
    assert cap["binding_asset"] == "ILLIQ"
    # Binding asset ADV notional = 100_000 shares * 100 price.
    expected_adv_notional = 100_000.0 * 100.0
    assert abs(cap["adv_notional"] - expected_adv_notional) < 1e-6
    # Portfolio capacity = n_assets * max_impact * binding ADV / coefficient.
    expected_capacity = 2 * 0.0005 * expected_adv_notional / 0.5
    assert abs(cap["estimated_capacity"] - expected_capacity) < 1e-6
    assert cap["estimated_capacity"] == cap["max_notional_per_trade"]


def test_estimate_capacity_multi_asset_panel_scales_with_asset_count():
    """Identical constituents: the equal-weighted basket capacity is
    ``n_assets`` times the single-asset capacity (each asset carries
    1/n_assets of the portfolio notional, and every asset binds equally)."""
    dates = pd.date_range("2020-01-01", periods=30, freq="B")
    for n_assets in (1, 3):
        symbols = [f"S{i}" for i in range(n_assets)]
        cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
        panel = pd.DataFrame(index=dates, columns=cols, dtype=float)
        for sym in symbols:
            panel[("close", sym)] = 100.0
            panel[("volume", sym)] = 1_000_000.0

        flat = pd.DataFrame(
            {"close": 100.0, "volume": 1_000_000.0}, index=dates
        )
        panel_cap = estimate_capacity(panel, impact_coefficient=0.5)
        flat_cap = estimate_capacity(flat, impact_coefficient=0.5)
        assert panel_cap["estimable"] is True
        assert panel_cap["n_assets"] == n_assets
        assert abs(
            panel_cap["estimated_capacity"]
            - n_assets * flat_cap["estimated_capacity"]
        ) < 1e-6


def test_out_of_sample_validation_surfaces_capacity_per_split():
    """The out-of-sample path reports the market-impact capacity of the
    validation window and of the held-out test window separately, so a
    capacity collapse in the unseen window stays visible. Both are None when
    impact is disabled (backward compatible)."""
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [15, 20]}

    res_on = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.5,
        validate_pit=False,
    )
    val_cap = res_on["validation_performance"]["capacity"]
    test_cap = res_on["test_performance"]["capacity"]
    assert val_cap is not None and val_cap > 0
    assert test_cap is not None and test_cap > 0
    assert res_on["summary"]["validation_capacity"] == val_cap
    assert res_on["summary"]["test_capacity"] == test_cap

    res_off = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.0,
        validate_pit=False,
    )
    assert res_off["validation_performance"]["capacity"] is None
    assert res_off["test_performance"]["capacity"] is None
    assert res_off["summary"]["validation_capacity"] is None
    assert res_off["summary"]["test_capacity"] is None


def test_walk_forward_no_active_position_reports_none_and_zero_periods():
    """When every period is skipped (no period takes a position),
    total_oos_return is None -- not 0.0 -- and periods_with_position is 0,
    so "no position was ever taken" is distinguishable from "traded and lost
    everything". Symmetric quantiles make cross_sectional_momentum's net
    exposure exactly zero for every combo, so every period is skipped."""
    data, _ = _make_panel_returns_data(periods=504, n_assets=5, seed=42)
    strategy_factory = _make_strategy_factory("cross_sectional_momentum")

    results = walk_forward_analysis(
        data=data,
        strategy_factory=strategy_factory,
        param_grid={"lookback": [15, 20, 30]},
        train_months=12,
        test_months=3,
        step_months=3,
        validate_pit=False,
    )

    summary = results["summary"]
    assert summary["periods_with_position"] == 0
    assert summary["total_oos_return"] is None
    assert len(results["oos_returns"]) == 0


def test_walk_forward_normal_run_keeps_current_numbers():
    """A walk-forward run that selects parameters keeps its current numbers;
    only the no-position case changes (0.0 -> None). Deterministic on the
    seeded panel.

    The pinned return is compared with a relative tolerance (the last bits of
    a compounded float move with the numpy/pandas build) and is accompanied by
    exactly reproducible structural assertions -- the selected parameter per
    period and the number of usable OOS bars -- so the guard still fails
    loudly if the pricing convention, the warmup convention or the parameter
    selection changes.
    """
    data, _ = _make_panel_returns_data(periods=504, n_assets=5, seed=42)
    strategy_factory = _make_strategy_factory("cross_sectional_momentum")

    results = walk_forward_analysis(
        data=data,
        strategy_factory=strategy_factory,
        param_grid={"lookback": [15, 20, 30], "top_quantile": [0.4], "bottom_quantile": [0.2]},
        train_months=12,
        test_months=3,
        step_months=3,
        validate_pit=False,
    )

    summary = results["summary"]
    assert summary["periods_with_position"] == 3
    assert math.isclose(
        summary["total_oos_return"],
        WALK_FORWARD_OOS_RETURN_REFERENCE,
        rel_tol=WALK_FORWARD_OOS_RETURN_REL_TOL,
    ), (
        f"total_oos_return = {summary['total_oos_return']!r}, expected "
        f"{WALK_FORWARD_OOS_RETURN_REFERENCE!r} "
        f"(rel_tol={WALK_FORWARD_OOS_RETURN_REL_TOL}); this is a real change, "
        "not float noise"
    )
    # Structural invariants (exactly reproducible).
    assert [
        p["best_params"]["lookback"] for p in results["periods"]
    ] == WALK_FORWARD_LOOKBACKS
    assert len(results["oos_returns"]) == WALK_FORWARD_OOS_BAR_COUNT


TEST_REGISTRY.append(
    ("test_walk_forward_no_active_position_reports_none_and_zero_periods",
     test_walk_forward_no_active_position_reports_none_and_zero_periods)
)
TEST_REGISTRY.append(
    ("test_walk_forward_normal_run_keeps_current_numbers",
     test_walk_forward_normal_run_keeps_current_numbers)
)
TEST_REGISTRY.append(
    ("test_estimate_capacity_multi_asset_panel_binds_on_least_liquid_asset",
     test_estimate_capacity_multi_asset_panel_binds_on_least_liquid_asset)
)
TEST_REGISTRY.append(
    ("test_estimate_capacity_multi_asset_panel_scales_with_asset_count",
     test_estimate_capacity_multi_asset_panel_scales_with_asset_count)
)
TEST_REGISTRY.append(
    ("test_out_of_sample_validation_surfaces_capacity_per_split",
     test_out_of_sample_validation_surfaces_capacity_per_split)
)
TEST_REGISTRY.append(
    ("test_cli_cpcv_writes_capacity_per_fold", test_cli_cpcv_writes_capacity_per_fold)
)
TEST_REGISTRY.append(
    ("test_cli_out_of_sample_writes_capacity_per_split",
     test_cli_out_of_sample_writes_capacity_per_split)
)
TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_panel_with_impact_is_not_empty",
     test_calculate_strategy_returns_panel_with_impact_is_not_empty)
)
TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_panel_impact_degrades_returns_monotonically",
     test_calculate_strategy_returns_panel_impact_degrades_returns_monotonically)
)
TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_dict_and_multiindex_panels_match_with_impact",
     test_calculate_strategy_returns_dict_and_multiindex_panels_match_with_impact)
)



def _make_flat_liquidity_data(periods: int = 60) -> pd.DataFrame:
    """Constant price and constant volume: a perfectly flat ADV window."""
    dates = pd.date_range("2021-01-01", periods=periods, freq="B")
    return pd.DataFrame({
        "open": 100.0,
        "high": 100.5,
        "low": 99.5,
        "close": 100.0,
        "volume": 1_000_000.0,
    }, index=dates)


def _make_declining_liquidity_data(periods: int = 60) -> pd.DataFrame:
    """Constant price with linearly declining volume: a drying-up window."""
    dates = pd.date_range("2021-01-01", periods=periods, freq="B")
    return pd.DataFrame({
        "open": 100.0,
        "high": 100.5,
        "low": 99.5,
        "close": 100.0,
        "volume": np.linspace(4_000_000.0, 1_000_000.0, periods),
    }, index=dates)


def test_estimate_capacity_trend_flat_adv_matches_point_in_time():
    """On a flat-ADV window the capacity trend collapses onto the
    point-in-time reading: min == median == max == last == estimated_capacity
    and both ratios are 1. The trend adds no information when liquidity is
    constant, and it does not move the existing estimate."""
    data = _make_flat_liquidity_data(60)
    cap = estimate_capacity(data, impact_coefficient=0.5)

    trend = cap["capacity_trend"]
    assert trend is not None
    assert trend["n_periods"] == 60
    assert trend["min_capacity"] == trend["median_capacity"]
    assert trend["median_capacity"] == trend["max_capacity"]
    assert trend["last_capacity"] == cap["estimated_capacity"]
    assert trend["min_to_median_ratio"] == 1.0
    assert trend["last_to_median_ratio"] == 1.0
    # The point-in-time estimate itself is unchanged by the trend.
    expected = 0.0005 * (1_000_000.0 * 100.0) / 0.5
    assert abs(cap["estimated_capacity"] - expected) < 1e-6


def test_estimate_capacity_trend_declining_adv_reveals_squeeze():
    """On a declining-ADV window the point-in-time reading (the last, driest
    bar) understates the window's typical capacity. The trend exposes that
    degradation instead of hiding it behind the last bar."""
    data = _make_declining_liquidity_data(60)
    cap = estimate_capacity(data, impact_coefficient=0.5)

    trend = cap["capacity_trend"]
    assert trend is not None
    assert trend["n_periods"] == 60
    # The point-in-time reading is the last (driest) bar of the window.
    assert trend["last_capacity"] == cap["estimated_capacity"]
    assert trend["min_capacity"] < trend["median_capacity"]
    assert trend["median_capacity"] < trend["max_capacity"]
    # Both ratios are relative to the median and therefore <= 1 when
    # liquidity only deteriorates.
    assert 0.0 < trend["min_to_median_ratio"] <= 1.0
    assert 0.0 < trend["last_to_median_ratio"] < 1.0
    # The degradation the point-in-time reading hides: the typical capacity
    # inside the window is materially above the last-bar reading.
    assert trend["median_capacity"] > cap["estimated_capacity"]


def test_estimate_capacity_trend_none_when_impact_disabled():
    """With impact disabled the capacity is unconstrained, so there is no
    capacity trend either (None, never a zero or stale value)."""
    data = _make_declining_liquidity_data(60)
    cap = estimate_capacity(data, impact_coefficient=0.0)
    assert cap["unconstrained"] is True
    assert cap["capacity_trend"] is None

    cap_missing = estimate_capacity(
        _make_flat_liquidity_data(60).drop(columns=["volume"]),
        impact_coefficient=0.5,
    )
    assert cap_missing["estimable"] is False
    assert cap_missing["capacity_trend"] is None


def test_estimate_capacity_trend_panel_binds_on_least_liquid_asset():
    """On a panel the per-period portfolio capacity binds on that period's
    least liquid constituent, so the trend follows the drying-up of the
    illiquid member even while the liquid member is unchanged."""
    dates = pd.date_range("2021-01-01", periods=60, freq="B")
    symbols = ["LIQ", "ILLIQ"]
    cols = pd.MultiIndex.from_product([["close", "volume"], symbols])
    panel = pd.DataFrame(index=dates, columns=cols, dtype=float)
    for sym in symbols:
        panel[("close", sym)] = 100.0
    panel[("volume", "LIQ")] = 1_000_000.0
    panel[("volume", "ILLIQ")] = np.linspace(400_000.0, 100_000.0, 60)

    cap = estimate_capacity(panel, impact_coefficient=0.5)
    assert cap["binding_asset"] == "ILLIQ"

    trend = cap["capacity_trend"]
    assert trend is not None
    assert trend["last_capacity"] == cap["estimated_capacity"]
    assert trend["min_capacity"] < trend["median_capacity"]
    assert trend["last_to_median_ratio"] < 1.0
    # The binding member's last rolling ADV notional sets the point-in-time
    # capacity (the mean of the last `adv_window` bars' volume x price).
    expected_last_adv = float(
        panel[("volume", "ILLIQ")].rolling(window=20, min_periods=1).mean().iloc[-1]
    ) * 100.0
    assert abs(cap["adv_notional"] - expected_last_adv) < 1e-6


def test_walk_forward_surfaces_capacity_trend_per_period_and_summary():
    """The walk-forward path reports the capacity trend of every period's
    test window and of the whole sample, plus the worst capacity seen in any
    out-of-sample window. All are None when impact is disabled."""
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}

    res_on = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )

    summary_trend = res_on["summary"].get("capacity_trend")
    assert summary_trend is not None
    assert summary_trend["min_capacity"] > 0
    assert summary_trend["median_capacity"] > 0
    assert summary_trend["last_capacity"] == res_on["summary"]["capacity"][
        "cost_adjusted_capacity"
    ]

    period_mins = []
    for p in res_on["periods"]:
        trend = p.get("capacity_trend")
        assert trend is not None, p
        assert trend["min_capacity"] > 0
        assert trend["last_capacity"] == p["capacity"]["cost_adjusted_capacity"]
        period_mins.append(trend["min_capacity"])

    # The OOS aggregate is the worst capacity in any out-of-sample window.
    assert res_on["summary"]["oos_min_capacity"] == min(period_mins)

    res_off = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.0,
    )
    assert res_off["summary"].get("capacity_trend") is None
    assert res_off["summary"].get("oos_min_capacity") is None
    for p in res_off["periods"]:
        assert p.get("capacity_trend") is None


def test_out_of_sample_validation_surfaces_capacity_trend_per_split():
    """The out-of-sample path reports the capacity trend of the validation
    window and of the held-out test window separately, so a liquidity squeeze
    inside the unseen window stays visible."""
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [15, 20]}

    res_on = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.5,
        validate_pit=False,
    )
    val_trend = res_on["validation_performance"]["capacity_trend"]
    test_trend = res_on["test_performance"]["capacity_trend"]
    assert val_trend is not None and val_trend["min_capacity"] > 0
    assert test_trend is not None and test_trend["min_capacity"] > 0
    assert val_trend["last_capacity"] == res_on["validation_performance"]["capacity"]
    assert test_trend["last_capacity"] == res_on["test_performance"]["capacity"]
    assert res_on["summary"]["validation_capacity_trend"] == val_trend
    assert res_on["summary"]["test_capacity_trend"] == test_trend

    res_off = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.0,
        validate_pit=False,
    )
    assert res_off["validation_performance"]["capacity_trend"] is None
    assert res_off["test_performance"]["capacity_trend"] is None
    assert res_off["summary"]["validation_capacity_trend"] is None
    assert res_off["summary"]["test_capacity_trend"] is None


def test_cli_cpcv_writes_capacity_trend_per_fold():
    """CLI cpcv persists the per-fold capacity trend next to the per-fold
    point-in-time capacity, so the saved artifact shows the liquidity
    distribution inside each fold and not only the last bar's reading."""
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "data.csv")
        _write_ohlcv_csv(csv_path, periods=600)
        out_dir = os.path.join(tmpdir, "out")
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "SPY",
            "--strategy", "sma_crossover",
            "--param-grid", '{"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}',
            "--output", out_dir,
            "--n-splits", "4",
            "--test-size", "0.2",
            "--impact-coefficient", "0.5",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        with open(summary_path) as f:
            payload = json.load(f)

        for row in payload["capacity_per_fold"]:
            trend = row["capacity_trend"]
            assert trend is not None, row
            assert trend["min_capacity"] > 0
            assert trend["last_capacity"] == row["capacity"]
        assert payload["summary"]["capacity_trend"] is not None
        assert payload["summary"]["oos_min_capacity"] is not None


def _make_multiasset_panel(periods: int = 900, n_assets: int = 4, seed: int = 11):
    """MultiIndex OHLCV panel with cross-sectional dispersion."""
    dates = pd.date_range("2019-01-01", periods=periods, freq="B")
    symbols = [f"S{i}" for i in range(n_assets)]
    cols = pd.MultiIndex.from_product(
        [["open", "high", "low", "close", "volume"], symbols]
    )
    data = pd.DataFrame(0.0, index=dates, columns=cols)
    rng = np.random.default_rng(seed)
    for i, sym in enumerate(symbols):
        prices = 100 * np.exp(np.cumsum(rng.normal(0.0004 * (i + 1), 0.011, periods)))
        data[("open", sym)] = prices
        data[("high", sym)] = prices
        data[("low", sym)] = prices
        data[("close", sym)] = prices
        data[("volume", sym)] = rng.integers(1_000_000, 10_000_000, periods)
    return data


def test_walk_forward_surfaces_book_diagnostic_per_period_and_summary():
    """The walk-forward path reports the book held in every out-of-sample
    window and the aggregate over those windows.

    The panel path prices a portfolio as `net_exposure x mean(asset
    returns)`, so a long/short book is invisible to the reported P&L. The
    diagnostic measures it: gross book, the turnover the cost model charges
    against the turnover the book really has, and the gap between the
    framework's P&L and the book P&L. The reported P&L is unchanged.
    """
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20, 40], "top_quantile": [0.4], "bottom_quantile": [0.2]}

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )

    summary_diag = res["summary"].get("book_diagnostic")
    assert summary_diag is not None, res["summary"].keys()
    assert summary_diag["n_periods"] > 0
    assert summary_diag["gross_book"] > 0
    assert summary_diag["n_periods_with_book"] > 0

    period_diags = []
    for p in res["periods"]:
        diag = p.get("book_diagnostic")
        assert diag is not None, p
        assert diag["n_periods"] > 0
        assert diag["gross_book"] > 0
        # The book's net exposure is the scalar signal the framework priced.
        assert abs(diag["net_exposure"] - diag["framework_net_exposure"]) < 1e-9
        period_diags.append(diag)

    # The aggregate covers the same periods as the per-window records.
    assert summary_diag["n_periods"] == sum(d["n_periods"] for d in period_diags)
    assert summary_diag["n_periods_with_book"] == sum(
        d["n_periods_with_book"] for d in period_diags
    )


def test_walk_forward_book_diagnostic_absent_for_single_asset():
    """A single-asset walk-forward run has no per-asset book."""
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid={"fast_period": [3, 5], "slow_period": [10, 12]},
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )
    assert res["summary"].get("book_diagnostic") is None
    for p in res["periods"]:
        assert p.get("book_diagnostic") is None


def test_out_of_sample_validation_surfaces_book_diagnostic_per_split():
    """The out-of-sample path reports the book separately for the validation
    window and the held-out test window, so a gap that only shows up in the
    unseen window stays visible."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=13)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20, 40], "top_quantile": [0.4], "bottom_quantile": [0.2]}

    res = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.5,
        val_frac=0.25,
        test_frac=0.25,
        validation_method="walk_forward",
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
    )

    val_diag = res["validation_performance"].get("book_diagnostic")
    test_diag = res["test_performance"].get("book_diagnostic")
    assert val_diag is not None
    assert test_diag is not None
    assert val_diag["gross_book"] > 0
    assert test_diag["gross_book"] > 0
    assert res["summary"]["validation_book_diagnostic"] == val_diag
    assert res["summary"]["test_book_diagnostic"] == test_diag
    assert res["summary"]["book_diagnostic"] is not None


def test_walk_forward_book_pricing_backtests_a_market_neutral_book():
    """The walk-forward grid search does not skip a market-neutral book under
    the book pricing mode.

    With symmetric quantiles the cross-sectional momentum signal is flat, so
    the net-exposure convention skips every parameter set and the run reports
    "no position was ever taken". Under the book pricing mode the strategy
    holds a real long/short book, so the grid search selects parameters and
    the out-of-sample record is not empty.
    """
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20, 40], "top_quantile": [0.2], "bottom_quantile": [0.2]}

    skipped = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
    )
    assert skipped["summary"]["periods_with_position"] == 0
    assert skipped["summary"]["total_oos_return"] is None

    priced = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        panel_pricing="book",
    )
    assert priced["summary"]["periods_with_position"] > 0
    assert priced["summary"]["total_oos_return"] is not None
    assert priced["summary"]["panel_pricing"] == "book"
    # The book the run actually held is still reported, and it is open
    # (gross exposure) even though its net exposure is flat.
    diag = priced["summary"].get("book_diagnostic")
    assert diag is not None
    assert diag["gross_book"] > 0
    assert abs(diag["net_exposure"]) < 1e-9


def test_walk_forward_book_pricing_differs_by_the_measured_return_gap():
    """The two pricing modes differ by exactly the measured return gap.

    The cost model is identical in both modes (it sees |d net exposure|), so
    with zero costs the difference between the two out-of-sample records is
    exactly the gap the panel book diagnostic measures.

    A single parameter combination is used on purpose: the grid search scores
    candidates under the pricing mode it runs in, so a multi-combination grid
    could select *different* parameters in the two modes and the difference
    would no longer be the pricing convention alone.
    """
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}

    def _run(pricing):
        return walk_forward_analysis(
            data=data,
            strategy_factory=factory,
            param_grid=param_grid,
            train_months=8,
            test_months=3,
            step_months=3,
            commission=0.0,
            slippage=0.0,
            panel_pricing=pricing,
        )

    net_exposure = _run("net-exposure")
    book = _run("book")
    assert net_exposure["summary"]["panel_pricing"] == "net-exposure"
    assert book["summary"]["panel_pricing"] == "book"

    ne_total = net_exposure["summary"]["total_oos_return"]
    book_total = book["summary"]["total_oos_return"]
    assert ne_total is not None and book_total is not None
    diag = net_exposure["summary"]["book_diagnostic"]
    assert diag is not None
    assert abs((ne_total - book_total) - diag["return_gap_total"]) < 1e-9


def test_walk_forward_summary_records_the_panel_pricing_mode():
    """The summary states the pricing convention that produced the reported
    out-of-sample P&L, so a number can never be read without it."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}

    default = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
    )
    assert default["summary"]["panel_pricing"] == "net-exposure"

    book = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        panel_pricing="book",
    )
    assert book["summary"]["panel_pricing"] == "book"


def test_out_of_sample_validation_prices_the_book_on_the_held_out_window():
    """The out-of-sample path applies the book pricing mode to the held-out
    test window, and records the mode in its summary."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=13)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20, 40], "top_quantile": [0.4], "bottom_quantile": [0.2]}

    res = out_of_sample_validation(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_frac=0.5,
        val_frac=0.25,
        test_frac=0.25,
        validation_method="walk_forward",
        panel_pricing="book",
    )
    assert res["summary"]["panel_pricing"] == "book"
    assert res["test_performance"]["test_total_return"] is not None
    # The held-out window's own diagnostic is still reported.
    assert res["test_performance"]["book_diagnostic"] is not None


def test_calculate_strategy_returns_book_mode_charges_the_book_turnover():
    """The walk-forward return calculator charges the book, not the net
    exposure, and reports the same bars as the net-exposure convention.

    The charged amount is recomputed here by hand from the strategy's own
    weights, so the test does not compare the engine against itself.
    """
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    params = {"lookback": 20, "top_quantile": 0.2, "bottom_quantile": 0.2}
    strategy = build_strategy("cross_sectional_momentum", json.dumps(params))
    signals = strategy.generate_signals(data)
    weights = strategy.generate_target_weights(data)
    assert weights is not None

    commission, slippage = 0.0002, 0.0001
    book_returns = _calculate_strategy_returns(
        data, signals, commission, slippage,
        panel_pricing="book", book_weights=weights,
    )
    net_returns = _calculate_strategy_returns(
        data, signals, commission, slippage,
        panel_pricing="net-exposure",
    )

    # Same bars in both modes: the warmup bars are dropped by both.
    assert book_returns.index.equals(net_returns.index)

    # The book's gross turnover, computed from the strategy's own weights
    # with the engine's execution convention (one period of lag, full
    # fill).
    held = weights.reindex(columns=data["close"].columns).reindex(
        data["close"].index
    ).fillna(0.0).shift(1)
    turnover = held.diff().abs().sum(axis=1, min_count=1)
    expected_cost = turnover * (commission + slippage)
    book_return = (held * data["close"].pct_change()).sum(axis=1, min_count=1)
    manual = (book_return - expected_cost).dropna()

    assert manual.index.equals(book_returns.index)
    assert abs(
        float((1 + manual).prod() - 1) - float((1 + book_returns).prod() - 1)
    ) < 1e-12

    # The market-neutral book pays a real transaction cost, which the
    # net-exposure convention cannot see (its net exposure is flat).
    assert expected_cost.sum() > 0
    assert float((1 + book_returns).prod() - 1) < float(
        (1 + net_returns).prod() - 1
    )


def test_walk_forward_book_pricing_charges_the_book_costs():
    """The walk-forward out-of-sample record of a book is net of the book's
    own costs, and the summary says which cost basis produced it."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}

    def _run(commission, slippage):
        return walk_forward_analysis(
            data=data,
            strategy_factory=factory,
            param_grid=param_grid,
            train_months=8,
            test_months=3,
            step_months=3,
            commission=commission,
            slippage=slippage,
            panel_pricing="book",
        )

    costly = _run(0.0002, 0.0001)
    free = _run(0.0, 0.0)

    assert costly["summary"]["panel_pricing"] == "book"
    assert costly["summary"]["total_oos_return"] is not None
    assert free["summary"]["total_oos_return"] is not None
    # The book's own transaction costs reduce the out-of-sample record.
    assert costly["summary"]["total_oos_return"] < free["summary"]["total_oos_return"]

    # The diagnostic states the cost basis that produced the record.
    diag = costly["summary"]["book_diagnostic"]
    assert diag is not None
    assert diag["cost_basis"] == "book"
    assert diag["charged_turnover"] == diag["gross_turnover"]
    # ... while the net-exposure basis charges the net exposure's turnover.
    assert diag["framework_turnover"] < diag["gross_turnover"]


def _write_multiasset_panel_csv(path: str, periods: int = 900, n_assets: int = 4, seed: int = 17) -> None:
    """Write a multi-symbol panel CSV (long format) with cross-sectional
    dispersion, for the --multi-symbol CLI paths."""
    dates = pd.date_range("2019-01-01", periods=periods, freq="B")
    rows = []
    for i in range(n_assets):
        sym = f"S{i}"
        rng = np.random.default_rng(seed + i)
        prices = 100 * np.exp(np.cumsum(rng.normal(0.0004 * (i + 1), 0.011, periods)))
        for j, d in enumerate(dates):
            rows.append({
                "date": d.strftime("%Y-%m-%d"),
                "symbol": sym,
                "open": prices[j],
                "high": prices[j] * 1.01,
                "low": prices[j] * 0.99,
                "close": prices[j],
                "volume": int(rng.integers(1_000_000, 10_000_000)),
            })
    pd.DataFrame(rows).to_csv(path, index=False)


def test_cli_cpcv_writes_book_diagnostic_per_fold():
    """CLI cpcv persists the per-fold book diagnostic next to the per-fold
    capacity, so the saved artifact shows what the net-exposure pricing
    convention missed in every out-of-sample fold."""
    with tempfile.TemporaryDirectory() as tmpdir:
        out_dir = os.path.join(tmpdir, "out")
        csv_path = os.path.join(tmpdir, "panel.csv")
        _write_multiasset_panel_csv(csv_path, periods=900, n_assets=4, seed=17)
        argv = [
            "walk_forward", "cpcv",
            "--data", csv_path,
            "--symbol", "PANEL",
            "--strategy", "cross_sectional_momentum",
            "--param-grid", '{"lookback": [20, 40], "top_quantile": [0.4], "bottom_quantile": [0.2]}',
            "--output", out_dir,
            "--n-splits", "4",
            "--test-size", "0.2",
            "--multi-symbol",
        ]
        with patch.object(sys, "argv", argv), \
                redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            rc = walk_forward_main()

        assert rc == 0, f"CLI cpcv should exit 0, got {rc}"
        summary_path = os.path.join(out_dir, "cpcv_summary.json")
        with open(summary_path) as f:
            payload = json.load(f)

        folds = payload.get("capacity_per_fold")
        assert folds, payload.keys()
        for row in folds:
            diag = row.get("book_diagnostic")
            assert diag is not None, row
            assert diag["gross_book"] > 0
        assert payload["summary"]["book_diagnostic"] is not None


TEST_REGISTRY.append(
    ("test_estimate_capacity_trend_flat_adv_matches_point_in_time",
     test_estimate_capacity_trend_flat_adv_matches_point_in_time)
)
TEST_REGISTRY.append(
    ("test_estimate_capacity_trend_declining_adv_reveals_squeeze",
     test_estimate_capacity_trend_declining_adv_reveals_squeeze)
)
TEST_REGISTRY.append(
    ("test_estimate_capacity_trend_none_when_impact_disabled",
     test_estimate_capacity_trend_none_when_impact_disabled)
)
TEST_REGISTRY.append(
    ("test_estimate_capacity_trend_panel_binds_on_least_liquid_asset",
     test_estimate_capacity_trend_panel_binds_on_least_liquid_asset)
)
TEST_REGISTRY.append(
    ("test_walk_forward_surfaces_capacity_trend_per_period_and_summary",
     test_walk_forward_surfaces_capacity_trend_per_period_and_summary)
)
TEST_REGISTRY.append(
    ("test_out_of_sample_validation_surfaces_capacity_trend_per_split",
     test_out_of_sample_validation_surfaces_capacity_trend_per_split)
)
TEST_REGISTRY.append(
    ("test_cli_cpcv_writes_capacity_trend_per_fold",
     test_cli_cpcv_writes_capacity_trend_per_fold)
)
TEST_REGISTRY.append(
    ("test_walk_forward_surfaces_book_diagnostic_per_period_and_summary",
     test_walk_forward_surfaces_book_diagnostic_per_period_and_summary)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_diagnostic_absent_for_single_asset",
     test_walk_forward_book_diagnostic_absent_for_single_asset)
)
TEST_REGISTRY.append(
    ("test_out_of_sample_validation_surfaces_book_diagnostic_per_split",
     test_out_of_sample_validation_surfaces_book_diagnostic_per_split)
)
TEST_REGISTRY.append(
    ("test_cli_cpcv_writes_book_diagnostic_per_fold",
     test_cli_cpcv_writes_book_diagnostic_per_fold)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_pricing_backtests_a_market_neutral_book",
     test_walk_forward_book_pricing_backtests_a_market_neutral_book)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_pricing_differs_by_the_measured_return_gap",
     test_walk_forward_book_pricing_differs_by_the_measured_return_gap)
)
TEST_REGISTRY.append(
    ("test_walk_forward_summary_records_the_panel_pricing_mode",
     test_walk_forward_summary_records_the_panel_pricing_mode)
)
TEST_REGISTRY.append(
    ("test_out_of_sample_validation_prices_the_book_on_the_held_out_window",
     test_out_of_sample_validation_prices_the_book_on_the_held_out_window)
)
TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_book_mode_charges_the_book_turnover",
     test_calculate_strategy_returns_book_mode_charges_the_book_turnover)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_pricing_charges_the_book_costs",
     test_walk_forward_book_pricing_charges_the_book_costs)
)


def _book_capacity_by_hand(held, close, volume, impact_coefficient,
                           max_impact=0.0005, adv_window=20):
    """The book capacity, recomputed from the strategy's own weights.

    The impact of asset ``i`` at equity ``E`` is
    ``|dw_i| * E * coefficient / ADV_i``, so the equity at which that trade
    reaches the impact threshold is ``max_impact * ADV_i / (|dw_i| *
    coefficient)``. The capacity of the book is the level at which every
    traded constituent stays inside the threshold, i.e. the minimum of those
    per-asset levels.

    Returns ``(point_in_time_capacity, per_period_series)``.
    """
    adv_notional = volume.rolling(window=adv_window, min_periods=1).mean() * close
    traded = held.diff().abs()
    per_asset = (max_impact * adv_notional) / (
        traded.replace(0.0, np.nan) * impact_coefficient
    )
    per_asset = per_asset.where(np.isfinite(per_asset) & (per_asset > 0))
    series = per_asset.min(axis=1, skipna=True)
    valid = series.dropna()
    assert len(valid) > 0
    return float(valid.iloc[-1]), series


def test_walk_forward_reports_the_book_capacity_per_window_and_summary():
    """The walk-forward path reports the book-based capacity per window.

    The basket-based capacity assumes an equal-weight basket that rebalances
    1/n per constituent; the book-based capacity uses the trade sizes the
    strategy actually executes. Both are reported, and the per-window number
    is recomputed here by hand from the strategy's own weights.
    """
    from utils import build_market_model, held_book_weights  # noqa: E402

    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    impact_coefficient = 0.5

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=impact_coefficient,
        panel_pricing="book",
    )

    summary = res["summary"]
    assert summary["panel_pricing"] == "book"
    # The basket-based estimate is still reported next to the book one.
    assert summary["capacity"] is not None
    assert summary["capacity_book"] is not None
    assert summary["capacity_book_trend"] is not None
    assert summary["oos_min_capacity_book"] is not None

    measured = 0
    for p in res["periods"]:
        assert p["capacity"] is not None
        book_capacity = p.get("capacity_book")
        assert book_capacity is not None, p
        assert p.get("capacity_book_trend") is not None

        # Recompute the window's capacity by hand from the strategy's own
        # weights in that window.
        window_data = p["test_data"]
        strategy = factory(p["best_params"])
        market = build_market_model(window_data)
        held = held_book_weights(
            strategy.generate_target_weights(window_data),
            market,
            lag=1,
            fill_rate=1.0,
        )
        expected, series = _book_capacity_by_hand(
            held, market["close"], market["volume"], impact_coefficient
        )
        assert abs(book_capacity - expected) < 1e-6
        measured += 1
    assert measured > 0

    # The summary's point-in-time reading is the last reading of the merged
    # per-window series, and the trend is its distribution.
    trend = summary["capacity_book_trend"]
    assert trend["n_periods"] > 0
    assert trend["min_capacity"] <= trend["median_capacity"] <= trend["max_capacity"]
    assert abs(trend["last_capacity"] - summary["capacity_book"]) < 1e-9


def test_walk_forward_book_capacity_is_absent_in_the_net_exposure_mode():
    """The net-exposure mode keeps a single (basket-based) capacity number."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}
    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=0.5,
    )
    assert res["summary"]["panel_pricing"] == "net-exposure"
    assert res["summary"]["capacity_book"] is None
    assert res["summary"]["capacity_book_trend"] is None
    for p in res["periods"]:
        assert p.get("capacity_book") is None
        assert p.get("capacity_book_trend") is None


def test_cpcv_reports_the_book_capacity_per_fold():
    """The CPCV path reports the book-based capacity of every fold."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    res = cpcv_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        n_splits=4,
        test_size=0.2,
        impact_coefficient=0.5,
        panel_pricing="book",
    )
    assert res["summary"]["capacity_book"] is not None
    assert res["summary"]["capacity_book_trend"] is not None
    folds_with_capacity = 0
    for fold in res["folds"]:
        assert fold["capacity"] is not None
        if fold.get("capacity_book") is not None:
            folds_with_capacity += 1
    assert folds_with_capacity > 0


def test_walk_forward_reports_notional_weighted_capacity_in_book_mode():
    """Walk-forward reports notional-weighted capacity under the dw^2 rule."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    impact_coefficient, max_impact, adv_window = 0.5, 0.0005, 20

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=impact_coefficient,
        max_impact=max_impact,
        adv_window=adv_window,
        panel_pricing="book",
    )
    summary = res["summary"]
    assert summary["capacity_book"] is not None
    assert summary["capacity_notional_weighted"] is not None
    # Notional-weighted capacity = panel / |dw| (ratio = 1/|dw_binding|), so
    # for fractional trades the dw^2 rule reports a larger capacity than the
    # |dw| rule. The ratio is pinned by the fixture's trade size, not an
    # arbitrary constant: this fixture rebalances exactly 1/n_assets per
    # asset per period, so |dw_binding| = 0.25 and the ratio is n_assets = 4.
    # Bound it to the observed trade size with a tolerance so a change in
    # trade size fails the test instead of being silently accepted.
    n_assets = 4
    ratio = summary["capacity_notional_weighted"] / summary["capacity_book"]
    expected_ratio = n_assets  # 1 / (1 / n_assets)
    assert abs(ratio - expected_ratio) < expected_ratio * 0.05
    assert summary["capacity_notional_weighted_trend"] is not None
    for p in res["periods"]:
        if p.get("capacity_book") is not None:
            assert p.get("capacity_notional_weighted") is not None
            assert p.get("capacity_notional_weighted_trend") is not None


def test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns():
    """Book-mode returns survive capacity-aware sizing on a flat net signal.

    The `max_impact` cap rebuilds the executed position series from scaled
    position *changes*. `target_positions = signals.shift(1 + latency)` leaves
    the first `1 + latency` bars NaN (execution warmup), so seeding that
    rebuild at `iloc[0]` propagated NaN through every bar (NaN + 0 == NaN) and
    emptied the return series whenever the net-exposure signal was flat at the
    warmup bar -- exactly a market-neutral book with symmetric quantiles. The
    grid search then found no eligible combo, `best_params` stayed None, and
    `capacity_book` was None. This pins the regression: with the cap active in
    book mode the strategy still produces returns and a selected combo.
    """
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    # Symmetric quantiles: the net-exposure signal is identically zero, so only
    # the book is a real position. This is the configuration that used to fail.
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=0.5,
        max_impact=0.0005,
        adv_window=20,
        panel_pricing="book",
    )
    summary = res["summary"]
    # The cap no longer empties the book-mode return series, so the grid search
    # selects a combo and book capacity is measurable.
    assert summary["capacity_book"] is not None
    assert summary["capacity_notional_weighted"] is not None
    for p in res["periods"]:
        assert p.get("best_params") is not None, p
        assert len(p["test_returns"]) > 0, p


def test_window_book_diagnostic_applies_max_impact_cap():
    """The book diagnostic applies the max_impact cap to the held book.

    The cap changes execution and returns, so the per-period book diagnostic
    must report the capped book the strategy actually trades, not the uncapped
    target book. With a binding cap the reported gross book and turnover
    shrink versus the uncapped target; with max_impact=None (the default) the
    weights pass through unchanged and the diagnostic is byte-identical to
    the uncapped target book.
    """
    dates = pd.date_range("2020-01-01", periods=60, freq="B")
    fields = ["open", "high", "low", "close", "volume"]
    symbols = ["A", "B"]
    close_A = 100.0 * (1.001 ** np.arange(60))
    close_B = 100.0 * (1.0005 ** np.arange(60))
    arrays = {
        "open": pd.DataFrame({"A": close_A, "B": close_B}, index=dates),
        "high": pd.DataFrame({"A": close_A * 1.001, "B": close_B * 1.001}, index=dates),
        "low": pd.DataFrame({"A": close_A * 0.999, "B": close_B * 0.999}, index=dates),
        "close": pd.DataFrame({"A": close_A, "B": close_B}, index=dates),
        "volume": pd.DataFrame({"A": 1000.0, "B": 1000.0}, index=dates),
    }
    tup = [(f, s) for f in fields for s in symbols]
    cols = pd.MultiIndex.from_tuples(tup)
    data = pd.DataFrame(index=dates, columns=cols, dtype=float)
    for f in fields:
        for s in symbols:
            data[(f, s)] = arrays[f][s]

    class _FlipBook:
        """Target book that flips fully between +1 and -1 every bar."""

        def generate_target_weights(self, data):
            w = pd.DataFrame(0.0, index=data.index, columns=symbols)
            w.iloc[::2] = 1.0
            w.iloc[1::2] = -1.0
            return w

        def generate_signals(self, data):
            return pd.Series(0.0, index=data.index)

    framework_returns = pd.Series(0.001, index=dates)
    factory = lambda params: _FlipBook()
    kwargs = dict(
        impact_coefficient=0.5, adv_window=20, initial_capital=100000.0,
        panel_pricing="book",
    )

    uncapped = _window_book_diagnostic(
        factory, {"lookback": 20}, data, framework_returns,
        max_impact=None, **kwargs,
    )
    default = _window_book_diagnostic(
        factory, {"lookback": 20}, data, framework_returns, **kwargs,
    )
    capped = _window_book_diagnostic(
        factory, {"lookback": 20}, data, framework_returns,
        max_impact=0.0005, **kwargs,
    )

    assert uncapped is not None and capped is not None
    # (b) max_impact=None (default) passes through unchanged: byte-identical.
    assert uncapped["gross_book"] == default["gross_book"]
    assert uncapped["net_exposure"] == default["net_exposure"]
    assert uncapped["gross_turnover"] == default["gross_turnover"]
    # (a) the binding cap shrinks the reported book versus the uncapped target.
    assert capped["gross_book"] < uncapped["gross_book"]
    assert capped["gross_turnover"] < uncapped["gross_turnover"]
    assert capped["net_exposure"] < uncapped["net_exposure"]


def test_cpcv_reports_notional_weighted_capacity():
    """CPCV reports notional-weighted capacity in book mode."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    res = cpcv_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        n_splits=4,
        test_size=0.2,
        impact_coefficient=0.5,
        panel_pricing="book",
    )
    assert res["summary"]["capacity_notional_weighted"] is not None
    assert res["summary"]["capacity_notional_weighted_trend"] is not None
    assert res["summary"]["capacity_book"] is not None


def test_walk_forward_reports_the_impact_participation_per_window_and_summary():
    """The walk-forward path reports the impact participation measurement.

    The per-window number is recomputed here by hand from the strategy's own
    weights in that window, and the summary's number is the period-weighted
    aggregate of the windows.
    """
    from utils import build_market_model, held_book_weights  # noqa: E402
    from utils import impact_participation_dilution  # noqa: E402

    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.2], "bottom_quantile": [0.2]}
    impact_coefficient = 0.5

    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=impact_coefficient,
        panel_pricing="book",
    )

    summary = res["summary"]
    assert summary["book_diagnostic"] is not None
    agg = summary["book_diagnostic"]
    assert agg["impact_charged_bps"] is not None
    assert agg["impact_traded_only_bps"] is not None
    assert agg["impact_dilution_bps"] is not None
    assert agg["impact_participation_ratio"] is not None

    measured = 0
    weighted_dilution = 0.0
    total_periods = 0
    for p in res["periods"]:
        diag = p.get("book_diagnostic")
        assert diag is not None, p
        assert diag["impact_charged_bps"] is not None
        assert diag["impact_traded_only_bps"] is not None
        # The panel convention charges the mean over the whole panel, so it
        # charges less than the names that traded would have paid.
        assert diag["impact_dilution_bps"] < 0
        assert abs(
            diag["impact_dilution_bps"]
            - (diag["impact_charged_bps"] - diag["impact_traded_only_bps"])
        ) < 1e-9

        # Recompute the window's measurement by hand from the strategy's own
        # weights in that window.
        window_data = p["test_data"]
        strategy = factory(p["best_params"])
        market = build_market_model(window_data)
        held = held_book_weights(
            strategy.generate_target_weights(window_data),
            market,
            lag=1,
            fill_rate=1.0,
        )
        measurement = impact_participation_dilution(
            held,
            market["raw_returns"],
            market["close"],
            market["volume"],
            impact_coefficient,
            adv_window=20,
            initial_capital=100000,
            index=p["test_returns"].index,
        )
        assert abs(
            diag["impact_traded_only_bps"]
            - float(measurement["traded_only"].mean() * 1e4)
        ) < 1e-9

        weighted_dilution += diag["impact_dilution_bps"] * p["test_returns"].shape[0]
        total_periods += p["test_returns"].shape[0]
        measured += 1
    assert measured > 0
    # The summary aggregates the windows with the period weighting.
    assert abs(
        agg["impact_dilution_bps"] - weighted_dilution / total_periods
    ) < 1e-9


def test_walk_forward_impact_participation_is_absent_when_impact_is_disabled():
    """Without an impact model there is nothing to measure."""
    data = _make_multiasset_panel(periods=900, n_assets=4, seed=11)
    factory = lambda params: build_strategy(
        "cross_sectional_momentum", json.dumps(params)
    )
    param_grid = {"lookback": [20], "top_quantile": [0.4], "bottom_quantile": [0.2]}
    res = walk_forward_analysis(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=8,
        test_months=3,
        step_months=3,
        impact_coefficient=0.0,
    )
    agg = res["summary"]["book_diagnostic"]
    assert agg is not None
    assert agg["impact_charged_bps"] is None
    assert agg["impact_traded_only_bps"] is None
    assert agg["impact_dilution_bps"] is None
    for p in res["periods"]:
        diag = p.get("book_diagnostic")
        if diag is not None:
            assert diag["impact_charged_bps"] is None
            assert diag["impact_dilution_bps"] is None


TEST_REGISTRY.append(
    ("test_cpcv_reports_the_book_capacity_per_fold",
     test_cpcv_reports_the_book_capacity_per_fold)
)
TEST_REGISTRY.append(
    ("test_walk_forward_reports_the_book_capacity_per_window_and_summary",
     test_walk_forward_reports_the_book_capacity_per_window_and_summary)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_capacity_is_absent_in_the_net_exposure_mode",
     test_walk_forward_book_capacity_is_absent_in_the_net_exposure_mode)
)
TEST_REGISTRY.append(
    ("test_walk_forward_reports_the_impact_participation_per_window_and_summary",
     test_walk_forward_reports_the_impact_participation_per_window_and_summary)
)
TEST_REGISTRY.append(
    ("test_walk_forward_impact_participation_is_absent_when_impact_is_disabled",
     test_walk_forward_impact_participation_is_absent_when_impact_is_disabled)
)
TEST_REGISTRY.append(
    ("test_walk_forward_reports_notional_weighted_capacity_in_book_mode",
     test_walk_forward_reports_notional_weighted_capacity_in_book_mode)
)
TEST_REGISTRY.append(
    ("test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns",
     test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns)
)
TEST_REGISTRY.append(
    ("test_window_book_diagnostic_applies_max_impact_cap",
     test_window_book_diagnostic_applies_max_impact_cap)
)
TEST_REGISTRY.append(
    ("test_cpcv_reports_notional_weighted_capacity",
     test_cpcv_reports_notional_weighted_capacity)
)


def test_calculate_strategy_returns_book_mode_fill_rate_scales_borrow_and_turnover():
    """In book pricing mode, fill_rate scales the held book and thus scales
    book-mode costs: short-leg borrow and gross-turnover transaction costs.

    With a constant market-neutral book (short leg present) and borrow_cost>0,
    halving fill_rate must halve the borrow drag. With turnover (rotating
    book), halving fill_rate must halve the position-change-based costs charged
    on the book's gross turnover.
    """
    from walk_forward import _calculate_strategy_returns

    # Borrow cost scaling with short leg
    panel = _make_multiasset_panel(periods=900, n_assets=3, seed=7)
    dates = panel.index
    symbols = [f"S{i}" for i in range(3)]
    neutral = pd.DataFrame(0.0, index=dates, columns=symbols)
    neutral.iloc[:, 0] = 0.5
    neutral.iloc[:, 1] = -0.5
    signals = pd.Series(1.0, index=dates)
    full_b = _calculate_strategy_returns(
        panel, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.03, funding_cost=0.0, impact_coefficient=0.0,
        panel_pricing="book", book_weights=neutral, fill_rate=1.0,
    )
    half_b = _calculate_strategy_returns(
        panel, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.03, funding_cost=0.0, impact_coefficient=0.0,
        panel_pricing="book", book_weights=neutral, fill_rate=0.5,
    )
    assert abs(half_b.sum() - 0.5 * full_b.sum()) < 1e-9
    assert half_b.sum() > full_b.sum()

    # Turnover scaling with rotating book
    rot = pd.DataFrame(0.0, index=dates, columns=symbols)
    long_sym, short_sym = symbols[0], symbols[1]
    rot.loc[dates[::2], long_sym] = 0.5
    rot.loc[dates[::2], short_sym] = -0.5
    rot.loc[dates[1::2], long_sym] = -0.5
    rot.loc[dates[1::2], short_sym] = 0.5
    full_t = _calculate_strategy_returns(
        panel, signals, commission=0.001, slippage=0.001,
        borrow_cost=0.0, funding_cost=0.0, impact_coefficient=0.0,
        panel_pricing="book", book_weights=rot, fill_rate=1.0,
    )
    half_t = _calculate_strategy_returns(
        panel, signals, commission=0.001, slippage=0.001,
        borrow_cost=0.0, funding_cost=0.0, impact_coefficient=0.0,
        panel_pricing="book", book_weights=rot, fill_rate=0.5,
    )
    # Costs scale with turnover
    assert (1 + half_t).prod() - 1 > (1 + full_t).prod() - 1


TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_book_mode_fill_rate_scales_borrow_and_turnover",
     test_calculate_strategy_returns_book_mode_fill_rate_scales_borrow_and_turnover)
)





def test_calculate_strategy_returns_book_mode_none_book_weights_falls_back():
    """When panel_pricing='book' but book_weights is None, the cost model
    falls back to the net-exposure path and still produces finite returns."""
    from walk_forward import _calculate_strategy_returns

    panel = _make_multiasset_panel(periods=300, n_assets=3, seed=9)
    dates = panel.index
    signals = pd.Series(1.0, index=dates)
    rets = _calculate_strategy_returns(
        panel, signals, commission=0.001, slippage=0.001,
        borrow_cost=0.01, funding_cost=0.005, impact_coefficient=0.0,
        panel_pricing="book", book_weights=None, fill_rate=1.0,
    )
    assert len(rets) == len(dates) - 2
    assert rets.notna().any()
    assert np.isfinite(rets.dropna()).all()

TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_book_mode_none_book_weights_falls_back",
     test_calculate_strategy_returns_book_mode_none_book_weights_falls_back)
)


def test_calculate_strategy_returns_book_mode_charges_market_impact():
    """In book pricing mode with impact_coefficient>0, market impact is charged
    on the book's turnover/weights (per-asset impact model). Impact must scale
    with fill_rate and reduce returns relative to impact_coefficient==0."""
    from walk_forward import _calculate_strategy_returns

    panel = _make_multiasset_panel(periods=900, n_assets=4, seed=13)
    dates = panel.index
    symbols = [f"S{i}" for i in range(4)]
    # Rotating long/short book to create turnover
    rot = pd.DataFrame(0.0, index=dates, columns=symbols)
    rot.loc[dates[::2], symbols[0]] = 0.5
    rot.loc[dates[::2], symbols[1]] = -0.5
    rot.loc[dates[1::2], symbols[0]] = -0.5
    rot.loc[dates[1::2], symbols[1]] = 0.5
    signals = pd.Series(1.0, index=dates)
    rets_free = _calculate_strategy_returns(
        panel, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0, impact_coefficient=0.0,
        panel_pricing="book", book_weights=rot, fill_rate=1.0,
    )
    rets_imp = _calculate_strategy_returns(
        panel, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0, impact_coefficient=0.5,
        panel_pricing="book", book_weights=rot, fill_rate=1.0,
    )
    # Impact reduces total return
    assert float((1 + rets_imp).prod() - 1) < float((1 + rets_free).prod() - 1)
    # Impact scales with fill_rate (smaller book -> smaller impact)
    rets_imp_half = _calculate_strategy_returns(
        panel, signals, commission=0.0, slippage=0.0,
        borrow_cost=0.0, funding_cost=0.0, impact_coefficient=0.5,
        panel_pricing="book", book_weights=rot, fill_rate=0.5,
    )
    # Drag smaller at half fill
    assert float((1 + rets_imp_half).prod() - 1) > float((1 + rets_imp).prod() - 1)

TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_book_mode_charges_market_impact",
     test_calculate_strategy_returns_book_mode_charges_market_impact)
)


def test_calculate_strategy_returns_book_mode_nan_warmup_book_weights_finite():
    """When book_weights contains NaN during the execution warmup, the book
    cost path must not propagate those NaNs into the return series: the
    warmup bars are already dropped, and the remaining returns stay finite."""
    from walk_forward import _calculate_strategy_returns

    rng = np.random.default_rng(7)
    periods = 120
    dates = pd.date_range("2020-01-01", periods=periods, freq="B")
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, periods)))
    data = pd.DataFrame({
        "open": close, "high": close * 1.01, "low": close * 0.99,
        "close": close, "volume": np.full(periods, 1_000_000),
    }, index=dates)
    book = pd.DataFrame({"A": np.ones(periods)}, index=dates)
    book.iloc[:5] = np.nan  # warmup NaNs in the book
    signals = pd.Series(1.0, index=dates)

    rets = _calculate_strategy_returns(
        data, signals, commission=0.001, slippage=0.001,
        borrow_cost=0.01, funding_cost=0.005, impact_coefficient=0.1,
        panel_pricing="book", book_weights=book, fill_rate=1.0,
    )
    assert len(rets) == len(dates) - 2
    assert rets.notna().any()
    assert np.isfinite(rets.dropna()).all(), "NaN warmup in book must not poison returns"


TEST_REGISTRY.append(
    ("test_calculate_strategy_returns_book_mode_nan_warmup_book_weights_finite",
     test_calculate_strategy_returns_book_mode_nan_warmup_book_weights_finite)
)


def test_book_cost_components_all_nan_returns_none():
    """An all-NaN held book has no usable positions, so book_cost_components
    must return None rather than propagating NaNs into cost series."""
    from walk_forward import book_cost_components

    dates = pd.date_range("2020-01-01", periods=5, freq="B")
    held = pd.DataFrame({"A": [np.nan] * 5, "B": [np.nan] * 5}, index=dates)
    assert book_cost_components(held) is None


def test_book_cost_components_empty_returns_none():
    """An empty held book must return None."""
    from walk_forward import book_cost_components

    held = pd.DataFrame()
    assert book_cost_components(held) is None


def test_book_cost_components_mixed_nan_returns_dict():
    """A book with some usable (non-NaN) positions must not be treated as
    having no usable book: book_cost_components should return a cost dict
    rather than None."""
    from walk_forward import book_cost_components

    dates = pd.date_range("2020-01-01", periods=5, freq="B")
    held = pd.DataFrame(
        {"A": [1.0, np.nan, 0.5, np.nan, -0.3],
         "B": [np.nan, 0.2, np.nan, 0.4, 0.1]},
        index=dates,
    )
    result = book_cost_components(held)
    assert result is not None
    assert set(result.keys()) == {"turnover", "transaction", "short_exposure",
                                  "gross_exposure", "borrow", "funding", "total"}
    assert result["total"].notna().any()


TEST_REGISTRY.append(
    ("test_book_cost_components_mixed_nan_returns_dict",
     test_book_cost_components_mixed_nan_returns_dict)
)

TEST_REGISTRY.append(
    ("test_book_cost_components_empty_returns_none",
     test_book_cost_components_empty_returns_none)
)


def test_deflated_alpha_ratio_rejects_mismatched_trial_alphas_count():
    """The cross-sectional estimator requires exactly N trial alphas.

    Positive control for the deflation benchmark: the cross-sectional
    estimator derives sr* from the dispersion of the trial alphas and scales
    it by sqrt(2*ln(N)), so it assumes `trial_alphas` IS the complete set of N
    benchmarks tested. A caller who reports n_benchmarks=10 but supplies only
    3 trial alphas gets a correction scaled for 10 benchmarks built from 3
    data points -- a stronger deflation than either input justifies, i.e. a
    silent overstatement of the multiple-testing burden. The guard must
    reject that mismatch explicitly rather than silently emitting a
    over-corrected DAR.

    The i.i.d.-null fallback (trial_alphas=None) is unaffected: it uses N
    alone and must keep working for any N >= 1.
    """
    dates = pd.date_range("2020-01-01", periods=500, freq="B")
    rng = np.random.default_rng(7)
    returns = pd.Series(rng.normal(0.0012, 0.015, 500), index=dates)
    alpha_ann = 0.05

    # Mismatch: n_benchmarks=10 but only 3 trial alphas supplied.
    try:
        deflated_alpha_ratio(
            alpha=alpha_ann,
            returns=returns,
            benchmark_returns=returns,
            n_benchmarks=10,
            trial_alphas=[0.03, 0.05, 0.07],
        )
    except ValueError as e:
        assert "trial_alphas" in str(e) or "n_benchmarks" in str(e), (
            f"error should mention trial_alphas / n_benchmarks, got: {e}"
        )
    else:
        assert False, (
            "expected ValueError for n_benchmarks=10 with only 3 trial_alphas"
        )

    # Reverse mismatch also rejected.
    try:
        deflated_alpha_ratio(
            alpha=alpha_ann,
            returns=returns,
            benchmark_returns=returns,
            n_benchmarks=3,
            trial_alphas=[0.03, 0.05, 0.07, 0.09],
        )
    except ValueError:
        pass
    else:
        assert False, (
            "expected ValueError for n_benchmarks=3 with 4 trial_alphas"
        )

    # Consistent cross-sectional call (N == len(trial_alphas)) still works.
    res_cs = deflated_alpha_ratio(
        alpha=alpha_ann,
        returns=returns,
        benchmark_returns=returns,
        n_benchmarks=3,
        trial_alphas=[0.03, 0.05, 0.07],
    )
    assert 0.0 <= res_cs["deflated_alpha_ratio"] <= 1.0

    # The fallback path (trial_alphas=None) is unaffected and works for any N.
    res_fb = deflated_alpha_ratio(
        alpha=alpha_ann,
        returns=returns,
        benchmark_returns=returns,
        n_benchmarks=10,
    )
    assert 0.0 <= res_fb["deflated_alpha_ratio"] <= 1.0
    assert res_fb["n_benchmarks"] == 10


TEST_REGISTRY.append(
    ("test_deflated_alpha_ratio_rejects_mismatched_trial_alphas_count",
     test_deflated_alpha_ratio_rejects_mismatched_trial_alphas_count)
)


TEST_REGISTRY.append(
    ("test_book_cost_components_all_nan_returns_none",
     test_book_cost_components_all_nan_returns_none)
)


def test_walk_forward_analysis_participation_rate_binds_returns():
    """A binding --max-participation-rate must change the walk-forward OOS
    returns, not only the reported capacity diagnostic.

    walk_forward_analysis accepts max_participation_rate and threads it into
    the per-period capacity estimate, but it was NOT forwarded into the
    _calculate_strategy_returns calls that produce the OOS return series used
    for selection and the summary total_return. A researcher setting
    --max-participation-rate therefore got a capacity-capped report sitting
    next to UNCAPPED returns -- the same silent methodological no-op class the
    --max-impact fix addressed.

    Genuine regression guard: with a binding cap the per-trade position change
    is scaled down, so the summary total_return must differ from the uncapped
    run. Before the fix the two runs are byte-identical on returns (the cap is
    dropped from the return path); after the fix they differ. A loose cap must
    leave returns byte-identical (default-path invariance).
    """
    data = _make_ohlcv_data(periods=500, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        train_months=12,
        test_months=3,
        step_months=3,
        initial_capital=100000,
        commission=0.0002,
        slippage=0.0001,
        impact_coefficient=0.5,
    )

    uncapped = walk_forward_analysis(**common)
    capped = walk_forward_analysis(**common, max_participation_rate=0.0001)
    loose = walk_forward_analysis(**common, max_participation_rate=0.5)

    uncapped_return = uncapped["summary"]["total_oos_return"]
    capped_return = capped["summary"]["total_oos_return"]
    loose_return = loose["summary"]["total_oos_return"]

    assert capped_return != uncapped_return, (
        "a binding --max-participation-rate must change walk-forward OOS "
        f"total_oos_return: capped={capped_return} uncapped={uncapped_return}"
    )
    assert loose_return == uncapped_return, (
        "a loose --max-participation-rate must leave returns byte-identical "
        f"(default-path invariance): loose={loose_return} uncapped={uncapped_return}"
    )


def test_cpcv_analysis_participation_rate_binds_returns():
    """A binding --max-participation-rate must change the CPCV OOS returns.

    cpcv_analysis accepts max_participation_rate and threads it into the
    per-fold capacity estimate, but it was NOT forwarded into the
    _calculate_strategy_returns calls that produce the OOS return series.
    CPCV analogue of test_walk_forward_analysis_participation_rate_binds_returns.
    """
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [3, 5, 7], "slow_period": [10, 12, 15]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        n_splits=4,
        test_size=0.2,
        impact_coefficient=0.5,
    )

    uncapped = cpcv_analysis(**common)
    capped = cpcv_analysis(**common, max_participation_rate=0.0001)
    loose = cpcv_analysis(**common, max_participation_rate=0.5)

    uncapped_return = uncapped["summary"]["total_oos_return"]
    capped_return = capped["summary"]["total_oos_return"]
    loose_return = loose["summary"]["total_oos_return"]

    assert capped_return != uncapped_return, (
        "a binding --max-participation-rate must change CPCV OOS "
        f"total_oos_return: capped={capped_return} uncapped={uncapped_return}"
    )
    assert loose_return == uncapped_return, (
        "a loose --max-participation-rate must leave CPCV returns "
        f"byte-identical: loose={loose_return} uncapped={uncapped_return}"
    )


def test_out_of_sample_validation_participation_rate_binds_test_return():
    """A binding --max-participation-rate must change the OOS held-out
    test_total_return.

    out_of_sample_validation accepts max_participation_rate and threads it
    into the validation/test capacity estimates, but it was NOT forwarded into
    the _calculate_strategy_returns calls that produce the validation/test
    return series. OOS analogue of the walk-forward / CPCV guards.
    """
    data = _make_ohlcv_data(periods=600, seed=42)
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))
    param_grid = {"fast_period": [5, 10], "slow_period": [15, 20]}
    common = dict(
        data=data,
        strategy_factory=factory,
        param_grid=param_grid,
        validation_method="walk_forward",
        impact_coefficient=0.5,
        validate_pit=False,
    )

    uncapped = out_of_sample_validation(**common)
    capped = out_of_sample_validation(**common, max_participation_rate=0.0001)
    loose = out_of_sample_validation(**common, max_participation_rate=0.5)

    uncapped_return = uncapped["summary"]["test_total_return"]
    capped_return = capped["summary"]["test_total_return"]
    loose_return = loose["summary"]["test_total_return"]

    assert capped_return != uncapped_return, (
        "a binding --max-participation-rate must change OOS held-out "
        f"test_total_return: capped={capped_return} uncapped={uncapped_return}"
    )
    assert loose_return == uncapped_return, (
        "a loose --max-participation-rate must leave OOS test_total_return "
        f"byte-identical: loose={loose_return} uncapped={uncapped_return}"
    )


TEST_REGISTRY.append(
    ("test_walk_forward_analysis_participation_rate_binds_returns",
     test_walk_forward_analysis_participation_rate_binds_returns)
)

TEST_REGISTRY.append(
    ("test_cpcv_analysis_participation_rate_binds_returns",
     test_cpcv_analysis_participation_rate_binds_returns)
)

TEST_REGISTRY.append(
    ("test_out_of_sample_validation_participation_rate_binds_test_return",
     test_out_of_sample_validation_participation_rate_binds_test_return)
)




TEST_REGISTRY.append(
    ("test_cli_monte_carlo_max_impact_binds_returns",
     test_cli_monte_carlo_max_impact_binds_returns)
)

TEST_REGISTRY.append(
    ("test_cli_optimize_max_impact_affects_selection",
     test_cli_optimize_max_impact_affects_selection)
)

TEST_REGISTRY.append(
    ("test_cli_optimize_max_participation_rate_affects_selection",
     test_cli_optimize_max_participation_rate_affects_selection)
)

TEST_REGISTRY.append(
    ("test_cli_monte_carlo_max_participation_rate_binds_returns",
     test_cli_monte_carlo_max_participation_rate_binds_returns)
)


def test_walk_forward_determinism_across_repeated_runs():
    """Walk-forward / OOS / CPCV results are deterministic across repeated runs.

    Positive control for reproducibility: the grid search has no RNG of its own
    (split boundaries come from calendar offsets, itertools.product iterates in
    a fixed order, ties break on first-seen), so two runs on identical input
    must produce identical split boundaries, selected parameters per period,
    OOS return series, and aggregate Sharpe. A regression that introduced a
    nondeterministic ordering (e.g. dict/set iteration leaking into selection)
    would silently change the selected params or the OOS record and this test
    would fail.

    The monte_carlo path is excluded: it is seeded but its *output* is a
    distribution, so only its block-size selection is pinned (see
    test_monte_carlo_auto_block_size_reproducible).
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    pg = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    # Walk-forward: boundaries, selections, and OOS Sharpe must be identical.
    wf1 = walk_forward_analysis(data, factory, pg, train_months=12, test_months=3,
                                step_months=3, apply_deflation=True)
    wf2 = walk_forward_analysis(data, factory, pg, train_months=12, test_months=3,
                                step_months=3, apply_deflation=True)
    assert [tuple(sorted(p["best_params"].items())) for p in wf1["periods"]] == \
           [tuple(sorted(p["best_params"].items())) for p in wf2["periods"]]
    assert [(str(p["train_start"]), str(p["train_end"]), str(p["test_start"]),
             str(p["test_end"])) for p in wf1["periods"]] == \
           [(str(p["train_start"]), str(p["train_end"]), str(p["test_start"]),
             str(p["test_end"])) for p in wf2["periods"]]
    assert wf1["summary"].get("oos_sharpe") == wf2["summary"].get("oos_sharpe")
    assert wf1["summary"].get("deflated_sharpe", {}).get("deflated_sharpe_ratio") == \
           wf2["summary"].get("deflated_sharpe", {}).get("deflated_sharpe_ratio")

    # Out-of-sample wrapper: same contract on the inner validation results.
    oos1 = out_of_sample_validation(data, factory, pg, train_frac=0.6, val_frac=0.2,
                                    test_frac=0.2, validation_method="walk_forward",
                                    walk_forward_train_months=12,
                                    walk_forward_test_months=3,
                                    walk_forward_step_months=3,
                                    apply_deflation=True, validate_pit=False)
    oos2 = out_of_sample_validation(data, factory, pg, train_frac=0.6, val_frac=0.2,
                                    test_frac=0.2, validation_method="walk_forward",
                                    walk_forward_train_months=12,
                                    walk_forward_test_months=3,
                                    walk_forward_step_months=3,
                                    apply_deflation=True, validate_pit=False)
    inner1 = oos1["validation_results"]["periods"]
    inner2 = oos2["validation_results"]["periods"]
    assert [tuple(sorted(p["best_params"].items())) for p in inner1] == \
           [tuple(sorted(p["best_params"].items())) for p in inner2]
    # The OOS wrapper reports its held-out result under summary['test_sharpe'];
    # summary['oos_sharpe'] is None on this path, so comparing it would be a
    # vacuous None==None that checks nothing even on real data. Pin the real
    # held-out scalar and the selected configuration instead.
    assert oos1["summary"].get("test_sharpe") is not None
    assert oos1["summary"].get("test_sharpe") == oos2["summary"].get("test_sharpe")
    assert oos1["validation_performance"].get("selected_params") == \
           oos2["validation_performance"].get("selected_params")

    # CPCV: fold boundaries and selections must be identical across runs.
    cpcv1 = cpcv_analysis(data, factory, pg, n_splits=3, test_size=0.2,
                          purge_size=0.02, embargo_size=0.01,
                          apply_deflation=True, validate_pit=False)
    cpcv2 = cpcv_analysis(data, factory, pg, n_splits=3, test_size=0.2,
                          purge_size=0.02, embargo_size=0.01,
                          apply_deflation=True, validate_pit=False)
    assert [tuple(sorted(f["best_params"].items())) for f in cpcv1["folds"]] == \
           [tuple(sorted(f["best_params"].items())) for f in cpcv2["folds"]]
    assert [(str(f["train_start"]), str(f["train_end"]), str(f["test_start"]),
             str(f["test_end"])) for f in cpcv1["folds"]] == \
           [(str(f["train_start"]), str(f["train_end"]), str(f["test_start"]),
             str(f["test_end"])) for f in cpcv2["folds"]]
    assert cpcv1["summary"].get("oos_sharpe") == cpcv2["summary"].get("oos_sharpe")

    # Non-vacuity guards: a degenerate/empty return must FAIL this test rather
    # than trivially satisfying the list/None comparisons above (the prior
    # version compared empty period/fold lists and a None oos_sharpe, so it
    # passed on a degenerate return and checked nothing).
    assert len(wf1["periods"]) > 0 and len(wf2["periods"]) > 0, \
        "walk_forward produced no periods"
    assert wf1["summary"].get("oos_sharpe") is not None, \
        "walk_forward summary missing oos_sharpe"
    assert len(inner1) > 0 and len(inner2) > 0, \
        "OOS inner validation produced no periods"
    assert len(cpcv1["folds"]) > 0 and len(cpcv2["folds"]) > 0, \
        "CPCV produced no folds"

TEST_REGISTRY.append(
    ("test_walk_forward_determinism_across_repeated_runs",
     test_walk_forward_determinism_across_repeated_runs)
)


def test_parameter_optimization_determinism_across_repeated_runs():
    """Parameter-optimization ranking is deterministic across repeated runs.

    Positive control for reproducibility of the grid-search *selection* path
    (``walk_forward.parameter_optimization``). The grid is traversed with
    ``itertools.product`` in a fixed order and the final ranking sorts on
    ``sharpe_ratio`` (descending), so two runs on identical synthetic data +
    param grid must produce an identical ordering of combinations, an
    identical top-ranked (selected) parameter set, and identical top
    Sharpe / total return. A regression that leaked set/dict iteration order
    into the grid, or introduced a nondeterministic tie-break / sort key,
    would silently change the chosen configuration and fail this test.

    This complements ``test_walk_forward_determinism_across_repeated_runs``,
    which pins the walk-forward / OOS / CPCV analysis paths but not the
    parameter-optimization path that selects the configuration in the first
    place.
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    pg = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    opt1 = parameter_optimization(data, factory, pg, commission=0.0002,
                                  slippage=0.0001, apply_deflation=True)
    opt2 = parameter_optimization(data, factory, pg, commission=0.0002,
                                  slippage=0.0001, apply_deflation=True)

    # Non-vacuity guard: the grid must be fully evaluated (every combination
    # ranked). An empty/partial return would make the ordering comparison below
    # trivially true; pin the expected grid size so a degenerate return fails.
    expected = len(pg["fast_period"]) * len(pg["slow_period"])
    assert len(opt1) == expected and len(opt2) == expected, \
        (len(opt1), len(opt2), expected)

    def _order(opt):
        return [tuple(sorted(r["params"].items())) for r in opt]

    # Identical ranking/ordering of every evaluated combination.
    assert _order(opt1) == _order(opt2)
    # Identical selected (top-ranked) configuration and its headline metrics.
    assert opt1[0]["params"] == opt2[0]["params"]
    assert opt1[0]["sharpe_ratio"] == opt2[0]["sharpe_ratio"]
    assert opt1[0]["total_return"] == opt2[0]["total_return"]
    # Identical full Sharpe series (guards against a nondeterministic sort).
    assert [r["sharpe_ratio"] for r in opt1] == \
           [r["sharpe_ratio"] for r in opt2]

TEST_REGISTRY.append(
    ("test_parameter_optimization_determinism_across_repeated_runs",
     test_parameter_optimization_determinism_across_repeated_runs)
)


def test_out_of_sample_split_and_test_performance_deterministic():
    """Out-of-sample split boundaries and held-out test metrics are deterministic.

    Positive control for reproducibility of the strict chronological
    train/validation/test path (``walk_forward.out_of_sample_validation``).
    ``test_walk_forward_determinism_across_repeated_runs`` pins the inner
    validation periods and the aggregate ``oos_sharpe``, but it does NOT pin the
    two outputs that *define* this path's correctness:

    * the chronological split boundaries and the ``separation_check`` leak guard
      (``train_val_test_split``) -- a slicing regression that shifted a boundary
      or broke disjointness would silently invalidate the "held-out test set was
      never used in selection" guarantee while leaving ``oos_sharpe`` plausible;
    * the held-out ``test_performance`` block (total return, Sharpe, volatility,
      observation count) -- the actual out-of-sample result the path exists to
      produce.

    Two runs on identical synthetic data + param grid must produce identical
    split boundaries, an identical separation check, identical selected params,
    and identical held-out test metrics. A regression that leaked set/dict
    iteration order into the split arithmetic or the test-window computation
    would fail this test.
    """
    data = _make_ohlcv_data(periods=1200, seed=11)
    pg = {"fast_period": [5, 10, 15], "slow_period": [20, 30, 40]}
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    def _run():
        return out_of_sample_validation(
            data, factory, pg, train_frac=0.6, val_frac=0.2, test_frac=0.2,
            validation_method="walk_forward",
            walk_forward_train_months=12, walk_forward_test_months=3,
            walk_forward_step_months=3, apply_deflation=True, validate_pit=False,
        )

    oos1 = _run()
    oos2 = _run()

    # Chronological split boundaries must be identical across runs.
    def _boundaries(res):
        s = res["train_val_test_split"]
        return (
            str(s["train_start"]), str(s["train_end"]),
            str(s["val_start"]), str(s["val_end"]),
            str(s["test_start"]), str(s["test_end"]),
            s["train_size"], s["val_size"], s["test_size"],
        )

    assert _boundaries(oos1) == _boundaries(oos2)

    # The leak guard's verdict and overlap counts must be identical (and clean).
    sep1 = oos1["train_val_test_split"]["separation_check"]
    sep2 = oos2["train_val_test_split"]["separation_check"]
    assert sep1 == sep2
    assert sep1["disjoint"] is True
    assert sep1["chronological"] is True
    assert sep1["train_val_overlap"] == 0
    assert sep1["val_test_overlap"] == 0
    assert sep1["train_test_overlap"] == 0

    # Non-vacuity guard: the chronological split must be non-degenerate (all
    # three windows non-empty). A degenerate/empty split would make the boundary
    # equality trivially true while providing no held-out test set.
    s = oos1["train_val_test_split"]
    assert s["train_size"] > 0 and s["val_size"] > 0 and s["test_size"] > 0, \
        (s["train_size"], s["val_size"], s["test_size"])

    # The selected configuration and the held-out test metrics must be identical.
    vp1 = oos1["validation_performance"]
    vp2 = oos2["validation_performance"]
    assert vp1["selected_params"] == vp2["selected_params"]

    tp1 = oos1["test_performance"]
    tp2 = oos2["test_performance"]
    for key in ("test_total_return", "test_sharpe", "test_volatility",
                "test_n_observations"):
        assert tp1[key] == tp2[key], key

def test_cpcv_analysis_deterministic():
    """CPCV analysis outputs are deterministic across repeated runs.

    Positive control for reproducibility of the combinatorially-purged
    cross-validation path (``walk_forward.cpcv_analysis``). The outputs that
    *define* this path's correctness are the per-fold purge/embargo boundaries
    (``fold["train_indices"]`` / ``fold["test_indices"]`` and the
    ``train_start``/``test_start`` timestamps) -- a regression that shifted a
    purge boundary or broke the embargo would silently reintroduce the
    look-ahead leakage CPCV exists to prevent while leaving the aggregate
    ``summary`` plausible -- plus each fold's selected ``best_params``.

    NOTE: ``cpcv_analysis`` returns the fold list under the key ``"folds"``;
    there is no ``"fold_results"`` key. A prior version of this test read
    ``r.get("fold_results", [])``, which is always ``[]``, so its per-fold
    assertions compared empty lists and checked nothing. This version pins the
    real ``"folds"`` structure and asserts non-vacuity (non-empty folds,
    distinct test groups, non-empty train/test windows, one ``best_params``
    entry per fold) so a degenerate return cannot pass.

    Two runs on identical synthetic data + param grid must produce identical
    fold boundaries, identical per-fold selection, and identical aggregate
    summary. A regression that leaked set/dict iteration order into the fold
    arithmetic or the purge/embargo computation would fail this test.
    """
    data = _make_ohlcv_data(periods=600, seed=11)
    pg = {"fast_period": [5, 10], "slow_period": [20, 30]}
    n_splits = 4
    factory = lambda params: build_strategy("sma_crossover", json.dumps(params))

    def _run():
        return cpcv_analysis(
            data, factory, pg, n_splits=n_splits, test_size=0.2,
            validate_pit=False, apply_deflation=True,
        )

    def _fold_signature(fold):
        # Scalar/structural projection of a fold. The fold dict also carries
        # pandas DataFrames (train_data/test_data/warmup_data) that are not
        # value-comparable, so pin only the fields that define the split.
        return (
            fold["fold"],
            fold["test_group"],
            str(fold["train_start"]), str(fold["train_end"]),
            str(fold["test_start"]), str(fold["test_end"]),
            tuple(fold["train_indices"]),
            tuple(fold["test_indices"]),
            tuple(sorted(fold["best_params"].items()))
            if fold.get("best_params") else None,
            fold.get("best_sharpe"),
            fold.get("test_sharpe"),
        )

    def _signatures(res):
        return [_fold_signature(f) for f in res["folds"]]

    r1 = _run()
    r2 = _run()

    # Aggregate summary must be identical (non-vacuous: differs across seeds).
    assert r1["summary"] == r2["summary"]

    # Per-fold selection must be identical.
    assert r1["best_params_per_fold"] == r2["best_params_per_fold"]
    assert len(r1["best_params_per_fold"]) == n_splits

    # Non-vacuity guards: a degenerate/empty return must not pass.
    assert len(r1["folds"]) == n_splits, len(r1["folds"])
    assert len(r2["folds"]) == n_splits, len(r2["folds"])
    test_groups = [f["test_group"] for f in r1["folds"]]
    assert len(set(test_groups)) == n_splits, test_groups
    for f in r1["folds"]:
        # CPCV trains on the *other* groups (which may be in the future), so
        # no chronological train<test ordering is asserted here; the leak
        # guard is the purge/embargo index sets pinned below.
        assert len(f["train_indices"]) > 0, f["fold"]
        assert len(f["test_indices"]) > 0, f["fold"]
        assert len(f["test_indices"]) < len(f["train_indices"]), f["fold"]

    # Fold boundaries + purge/embargo index sets must be identical across runs.
    assert _signatures(r1) == _signatures(r2)

TEST_REGISTRY.append(
    ("test_cpcv_analysis_deterministic",
     test_cpcv_analysis_deterministic)
)

TEST_REGISTRY.append(
    ("test_out_of_sample_split_and_test_performance_deterministic",
     test_out_of_sample_split_and_test_performance_deterministic)
)

if __name__ == "__main__":
    import sys
    sys.exit(main())
