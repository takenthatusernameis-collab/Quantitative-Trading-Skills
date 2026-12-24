#!/usr/bin/env python3
"""run_backtest path: an invalid benchmark must not corrupt the multiple-testing family.

WHAT THIS IS
    A machinery check on calculate_metrics' multi-benchmark (list) branch, not
    on any strategy, security or market. Offline, synthetic, deterministic,
    committed-fixture-free panel; no live network. No profitability claim and
    no real-data verdict.

BUG THIS PINS
    With two valid benchmarks plus one invalid benchmark (no aligned dates),
    ``calculate_metrics`` used to (a) force the aggregate Deflated Alpha back
    to the i.i.d. null because ``trial_alphas`` and ``n_benchmarks`` disagreed,
    and (b) count the invalid benchmark as p=1.0 in the Benjamini-Hochberg FDR
    family, inflating m and corrupting the valid benchmarks' q-values. Both
    defects are fixed by correcting over the valid-benchmark set only, mirroring
    ``_benchmark_list_alpha_correction`` in walk_forward.py.

    The test drives run_backtest with two valid benchmarks and one invalid
    benchmark (disjoint dates -> no aligned returns) and asserts the aggregate
    deflated_alpha equals the finite-count cross-sectional DAR (n_benchmarks
    == 2), and that the BH family reports n_tests == 2 with q-values computed
    over the valid benchmarks only.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from run_backtest import run_backtest  # noqa: E402
from strategy_builder import build_strategy  # noqa: E402
from performance import calculate_metrics  # noqa: E402
from utils import benjamini_hochberg  # noqa: E402
from walk_forward import deflated_alpha_ratio  # noqa: E402

COMMISSION = 0.0002
SLIPPAGE = 0.0001
CONTROL_PERIODS = 1000
CONTROL_DRIFT = 0.002          # small injected drift: moderate, discriminating p-values
CONTROL_VOLATILITY = 0.01
CONTROL_START_DATE = "2000-01-03"
CONTROL_INITIAL_PRICE = 100.0


class _Args:
    commission = COMMISSION
    slippage = SLIPPAGE
    initial_capital = 100000
    strategy = "sma_crossover"
    symbol = "TEST"
    n_trials = 4
    impact_coefficient = 0.0
    adv_window = 20
    borrow_cost = 0.0
    funding_cost = 0.0
    validate_point_in_time = False
    point_in_time_strict = False
    multi_symbol = False
    benchmark = None
    risk_free_rate = None
    fill_rate = 1.0
    latency = 0
    panel_pricing = "net-exposure"
    impact_aggregation = "panel"
    train_frac = None
    val_frac = None
    test_frac = None
    run_split = None
    max_impact = None
    regime_impact_coefficients = None
    max_participation_rate = None
    leverage = 1.0
    short_exposure = 0.0


def _make_series(periods, drift, volatility, seed, inject_effect):
    dates = pd.date_range(CONTROL_START_DATE, periods=periods, freq="B")
    half = periods // 2
    regime_drift = np.concatenate([
        np.full(half, drift if inject_effect else 0.0),
        np.full(periods - half, -drift if inject_effect else 0.0),
    ])
    rng = np.random.default_rng(seed)
    log_returns = regime_drift + rng.normal(0.0, float(volatility), periods)
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(log_returns))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    rng_micro = np.random.default_rng(seed + 1)
    high = np.maximum(open_, close) * rng_micro.uniform(1.001, 1.010, periods)
    low = np.minimum(open_, close) * rng_micro.uniform(0.990, 0.999, periods)
    volume = rng_micro.integers(1_000_000, 10_000_000, periods)
    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close, "volume": volume,
    }, index=dates)


def _bench_aligned(data, seed):
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.0, CONTROL_VOLATILITY, len(data))
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(rets))
    open_ = np.concatenate([[float(CONTROL_INITIAL_PRICE)], close[:-1]])
    return pd.DataFrame({
        "open": open_, "high": open_, "low": open_, "close": close, "volume": 1_000_000,
    }, index=data.index)


def _bench_disjoint(data, seed):
    # Same length, dates far in the future: no aligned returns with the
    # strategy, so run_backtest records None for this benchmark.
    dates = pd.date_range("2030-01-03", periods=len(data), freq="B")
    rng = np.random.default_rng(seed)
    close = float(CONTROL_INITIAL_PRICE) * np.exp(np.cumsum(rng.normal(0.0, CONTROL_VOLATILITY, len(data))))
    return pd.DataFrame({
        "close": close, "volume": 1_000_000,
    }, index=dates)


def _run():
    data = _make_series(CONTROL_PERIODS, CONTROL_DRIFT, CONTROL_VOLATILITY, seed=42, inject_effect=True)
    strategy = build_strategy("sma_crossover", '{"fast_period": 10, "slow_period": 30}')
    args = _Args()
    bench1 = _bench_aligned(data, seed=7)
    bench2 = _bench_aligned(data, seed=99)
    bench3 = _bench_disjoint(data, seed=5)  # invalid: no aligned dates
    results = run_backtest(data, strategy, args, benchmark=[bench1, bench2, bench3])
    metrics = calculate_metrics(results)
    return results, metrics, bench1


def _close(a, b, rel_tol=1e-9, abs_tol=1e-12):
    if isinstance(a, float) and isinstance(b, float):
        return abs(a - b) <= abs_tol + rel_tol * abs(b)
    return a == b


def test_run_backtest_invalid_benchmark_excluded_from_multiple_testing_family():
    results, metrics, bench1 = _run()

    # The invalid benchmark is present as None in the list but contributes no stats.
    benchmark_list = results.get("benchmark_list")
    assert isinstance(benchmark_list, list) and len(benchmark_list) == 3
    assert benchmark_list[2] is None, "expected the disjoint benchmark to be None"
    assert "benchmark_0_alpha" in metrics and "benchmark_1_alpha" in metrics
    assert not any(k.startswith("benchmark_2_") for k in metrics), "invalid benchmark must emit no metric keys"

    alpha0 = metrics["benchmark_0_alpha"]
    alpha1 = metrics["benchmark_1_alpha"]
    assert np.isfinite(alpha0) and np.isfinite(alpha1)
    p0 = metrics["benchmark_0_alpha_pvalue"]
    p1 = metrics["benchmark_1_alpha_pvalue"]
    assert 0.0 < p0 <= 1.0 and 0.0 < p1 <= 1.0

    # Aggregate Deflated Alpha: finite-count cross-sectional DAR over the two
    # valid benchmarks (n_benchmarks == 2), not the i.i.d. null.
    da = metrics.get("deflated_alpha")
    assert isinstance(da, dict), "aggregate deflated_alpha must be present with an invalid benchmark in the list"
    assert da["n_benchmarks"] == 2, "aggregate must use the valid-benchmark count, not the 3 inputs"
    rets, bench1_rets = results["returns"].align(bench1["close"].pct_change(), join="inner")
    independent = deflated_alpha_ratio(
        alpha=alpha0,
        returns=rets,
        benchmark_returns=bench1_rets,
        n_benchmarks=2,
        trial_alphas=[alpha0, alpha1],
    )
    assert _close(da["deflated_alpha_ratio"], independent["deflated_alpha_ratio"]), (
        "aggregate deflated alpha must equal the finite-count cross-sectional DAR"
    )
    assert _close(da["p_value"], independent["p_value"]), (
        "aggregate deflated alpha p-value must equal the finite-count cross-sectional p-value"
    )
    assert metrics["benchmark_0_deflated_alpha"] == da["deflated_alpha_ratio"]
    assert metrics["benchmark_0_alpha_pvalue"] == da["p_value"]

    # BH FDR family: valid benchmarks only, n_tests == 2; the invalid benchmark
    # is not a hypothesis and carries no q-value/rejection keys.
    expected = benjamini_hochberg([p0, p1])
    assert expected["n_tests"] == 2
    assert _close(metrics["benchmark_0_alpha_qvalue_fdr_bh"], expected["q_values"][0])
    assert _close(metrics["benchmark_1_alpha_qvalue_fdr_bh"], expected["q_values"][1])
    assert metrics["benchmark_0_alpha_fdr_bh_rejected"] is expected["rejected"][0]
    assert metrics["benchmark_1_alpha_fdr_bh_rejected"] is expected["rejected"][1]
    assert "benchmark_2_alpha_qvalue_fdr_bh" not in metrics
    assert "benchmark_2_alpha_fdr_bh_rejected" not in metrics


if __name__ == "__main__":
    test_run_backtest_invalid_benchmark_excluded_from_multiple_testing_family()
    print("PASS  test_run_backtest_invalid_benchmark_excluded_from_multiple_testing_family")
    print("OK")
