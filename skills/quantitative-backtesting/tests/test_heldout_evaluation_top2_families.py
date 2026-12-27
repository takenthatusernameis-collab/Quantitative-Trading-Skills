#!/usr/bin/env python3
"""Genuinely out-of-sample held-out evaluation for the top-2 strategy families
by OOS Sharpe from the walk-forward benchmark-aware suite.

Top-2 families (from consolidated runner; values below are the walk-forward pooled
OOS Sharpes pinned in the source benchmark-aware triple tests, NOT held-out results):
1. Dual Momentum: OOS Sharpe ≈ 0.948 (lookback=252, top_quantile=0.5, risk_free_rate=0.0)
   Pin: test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
   (oos_sharpe 0.948056...). Unaffected by the multi-pair normalization fix.
2. Z-Score Mean Reversion (grid): OOS Sharpe ≈ 0.263 post-normalization
   (period in {15,20}, entry_z in {1.5,2.0,2.5}, exit_z=0.5; was ≈ 0.490 pre-normalization)
   Pin: test_walk_forward_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
   (oos_sharpe 0.263412... after the multi-pair book was divided by n_pairs so gross <= 1).

NOTE: These Sharpe values are training/walk-forward grid-selection values from the
source tests above. They are NOT recomputed from held-out data, and no held-out
evaluation has been run (the held-out period remains gated below because no
SUPPORTED verdict exists in the training window).

Held-out period: Jan 2025 - Dec 2025 (excluded from all prior walk-forward windows).
Training period: Jan 2020 - Dec 2024 (full history prior to held-out).

Pre-registered evaluation criteria (same as walk-forward tests):
- OOS Sharpe > 0
- Deflated Sharpe Ratio p-value < 0.10 (multiple-testing corrected)
- Benchmark alpha > 0 and p-value < 0.05 (vs MSFT buy-and-hold)
- Total OOS return > benchmark total return
- All criteria must pass for SUPPORTED verdict; honest NOT SUPPORTED otherwise.

No tuning allowed; grids are the pre-registered ones from the walk-forward tests.
Costs: 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing.
Benchmark: MSFT buy-and-hold.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

GATE: This test is gated by the environment variable QUANT_ALLOW_HELDOUT=1.
It MUST NOT run in standard pytest suites (blanket `pytest tests/`).
QUANT_ALLOW_HELDOUT=1 is an explicit diagnostic override only: it permits running
the held-out evaluation on genuine held-out data (Jan 2025 - Dec 2025) even
though no SUPPORTED verdict exists in the training window (Jan 2020 - Dec 2024).
The expected honest outcome when no training-window SUPPORTED verdict exists is
NOT SUPPORTED; the durable artifacts
(skills/quantitative-backtesting/results/heldout_<family>.json) record that
outcome and must not be reinterpreted as a SUPPORTED verdict.

### Addendum (2026-12-27, non-retroactive)
Gate semantics corrected to match the implementation: _check_heldout_gate()
admits evaluation solely on QUANT_ALLOW_HELDOUT=1 and does not itself require a
training-window SUPPORTED verdict. No code, metric, threshold, grid, CLI-default,
or artifact change was made; both durable artifacts remain NOT SUPPORTED.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

SKILLS_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILLS_DIR / "scripts"))

from walk_forward import _calculate_strategy_returns, deflated_sharpe_ratio
from strategy_builder import build_strategy

SRC = SKILLS_DIR / "assets" / "example_data" / "real_market_data"

COMMISSION = 0.0002   # 2 bps per trade
SLIPPAGE = 0.0001     # 1 bps per trade

# Held-out period (pre-registered): Jan 2025 - Dec 2025
HELDOUT_START = pd.Timestamp("2025-01-01")
HELDOUT_END = pd.Timestamp("2025-12-31")

# Falsification thresholds (same as walk-forward tests, pre-registered)
DSR_PVALUE_THRESHOLD = 0.10
ALPHA_PVALUE_THRESHOLD = 0.05

# Gate: require explicit opt-in to run held-out evaluation
HELDOUT_GATE_ENV = "QUANT_ALLOW_HELDOUT"
HELDOUT_SKIP_REASON = (
    "Held-out evaluation gated: set QUANT_ALLOW_HELDOUT=1 to run. "
    "No SUPPORTED verdict exists in training window; held-out must not be evaluated casually."
)

# Durable verdict recording (mirrors the audit_*.py results/ artifact convention).
# Only written when the held-out gate is on; never in standard pytest suites.
# Records contain no wall-clock fields so re-runs are byte-identical.
HELDOUT_RESULTS_DIR = SKILLS_DIR / "results"


def _clean_metrics(metrics):
    """Cast numeric metric values to native Python types for stable JSON."""
    cleaned = {}
    for key, value in metrics.items():
        if isinstance(value, (np.integer,)):
            cleaned[key] = int(value)
        elif isinstance(value, (np.floating,)):
            cleaned[key] = float(value)
        else:
            cleaned[key] = value
    return cleaned


def _record_result(family, params, metrics, verdict, criteria):
    """Record the held-out verdict durably (deterministic, no timestamps)."""
    record = {
        "family": family,
        "params": params,
        "verdict": verdict,
        "criteria": {key: bool(value) for key, value in criteria.items()},
        "metrics": _clean_metrics(metrics),
    }
    path = HELDOUT_RESULTS_DIR / f"heldout_{family}.json"
    path.write_text(json.dumps(record, indent=2, default=str, sort_keys=True) + "\n")


# No module-level skip: keep test functions collectible (anti-vacuous guard).
# Each test function gates itself via _check_heldout_gate() above.

def _check_heldout_gate():
    """Check if held-out evaluation is allowed. Returns skip reason if not allowed, None if allowed."""
    if os.environ.get(HELDOUT_GATE_ENV) != "1":
        return HELDOUT_SKIP_REASON
    return None


def _build_panel():
    panel = {}
    for name in ("AAPL.csv", "MSFT.csv", "GOOGL.csv"):
        df = pd.read_csv(SRC / name)
        df["date"] = pd.to_datetime(df["date"])
        panel[Path(name).stem] = df.set_index("date").sort_index()
    return panel


def _build_benchmark():
    msft = pd.read_csv(SRC / "MSFT.csv")
    msft["date"] = pd.to_datetime(msft["date"])
    return msft.set_index("date").sort_index()


def _split_train_heldout(panel, heldout_start):
    """Split panel data into training (before heldout_start) and held-out (heldout_start onward)."""
    train_panel = {}
    heldout_panel = {}
    for sym, df in panel.items():
        train_panel[sym] = df[df.index < heldout_start]
        heldout_panel[sym] = df[df.index >= heldout_start]
    return train_panel, heldout_panel


def _run_grid_search_on_train(train_panel, strategy_name, param_grid, factory_fn):
    """Run grid search on training data, return best params and all trial sharpes."""
    best_sharpe = -np.inf
    best_params = None
    best_train_returns = None
    all_trial_sharpes = []

    param_names = list(param_grid.keys())
    param_values = list(param_grid.values())

    from itertools import product

    for combo in product(*param_values):
        params = dict(zip(param_names, combo))

        try:
            strategy = factory_fn(params)

            # Generate signals on training data
            if strategy_name == "dual_momentum":
                train_signals = strategy.generate_signals(train_panel)
                train_book_weights = strategy.generate_target_weights(train_panel)
            elif strategy_name == "multi_pair_zscore_mean_reversion":
                train_signals = strategy.generate_signals(train_panel)
                train_book_weights = strategy.generate_target_weights(train_panel)
            else:
                raise ValueError(f"Unknown strategy: {strategy_name}")

            # Calculate returns on training data
            train_returns = _calculate_strategy_returns(
                train_panel, train_signals, COMMISSION, SLIPPAGE,
                impact_coefficient=0.0, adv_window=20, borrow_cost=0.0, funding_cost=0.0,
                latency=0, fill_rate=1.0,
                initial_capital=100000,
                panel_pricing="book",
                impact_aggregation="notional_weighted",
                impact_model="linear",
                book_weights=train_book_weights,
            )

            # Evaluate training Sharpe
            if len(train_returns) > 1:
                ann_factor = 252.0  # daily data
                excess = train_returns - 0.02 / ann_factor
                sharpe = excess.mean() / excess.std() * np.sqrt(ann_factor) if excess.std() > 0 else -np.inf

                if np.isfinite(sharpe):
                    all_trial_sharpes.append(float(sharpe))
                    if sharpe > best_sharpe:
                        best_sharpe = sharpe
                        best_params = params
                        best_train_returns = train_returns

        except Exception:
            continue

    return best_params, best_train_returns, all_trial_sharpes


def _evaluate_on_heldout(heldout_panel, heldout_benchmark, strategy_name, best_params, factory_fn):
    """Evaluate best params on held-out data."""
    strategy = factory_fn(best_params)

    if strategy_name == "dual_momentum":
        test_signals = strategy.generate_signals(heldout_panel)
        test_book_weights = strategy.generate_target_weights(heldout_panel)
    elif strategy_name == "multi_pair_zscore_mean_reversion":
        test_signals = strategy.generate_signals(heldout_panel)
        test_book_weights = strategy.generate_target_weights(heldout_panel)
    else:
        raise ValueError(f"Unknown strategy: {strategy_name}")

    test_returns = _calculate_strategy_returns(
        heldout_panel, test_signals, COMMISSION, SLIPPAGE,
        impact_coefficient=0.0, adv_window=20, borrow_cost=0.0, funding_cost=0.0,
        latency=0, fill_rate=1.0,
        initial_capital=100000,
        panel_pricing="book",
        impact_aggregation="notional_weighted",
        impact_model="linear",
        book_weights=test_book_weights,
    )

    # Benchmark returns on held-out period
    benchmark_returns = _compute_benchmark_returns(heldout_benchmark, test_returns, total_return_benchmark=False)

    return test_returns, benchmark_returns


def _compute_benchmark_returns(benchmark_data, strategy_returns, total_return_benchmark=False):
    """Compute benchmark returns aligned to strategy returns."""
    # Align benchmark to strategy dates
    bench_aligned = benchmark_data.reindex(strategy_returns.index)
    if "close" not in bench_aligned.columns:
        return None
    bench_close = bench_aligned["close"]
    bench_returns = bench_close.pct_change().fillna(0.0)
    return bench_returns


def _benchmark_alpha_criterion_passes(metrics):
    """Signed benchmark-alpha criterion: positive alpha AND significant p-value."""
    alpha = metrics.get("alpha")
    pvalue = metrics.get("alpha_pvalue")
    return (
        alpha is not None
        and pvalue is not None
        and float(alpha) > 0.0
        and float(pvalue) < ALPHA_PVALUE_THRESHOLD
    )


def _compute_metrics(test_returns, benchmark_returns, all_trial_sharpes):
    """Compute all evaluation metrics on held-out returns."""
    ann_factor = 252.0

    # Strategy metrics
    total_return = (1 + test_returns).prod() - 1
    excess = test_returns - 0.02 / ann_factor
    oos_sharpe = excess.mean() / excess.std() * np.sqrt(ann_factor) if excess.std() > 0 else 0.0

    # Benchmark metrics
    benchmark_total_return = (1 + benchmark_returns).prod() - 1
    benchmark_annualized = (1 + benchmark_total_return) ** (ann_factor / len(benchmark_returns)) - 1

    # Alpha / Beta
    if len(test_returns) > 1 and len(benchmark_returns) > 1:
        cov_matrix = np.cov(test_returns, benchmark_returns)
        beta = cov_matrix[0, 1] / cov_matrix[1, 1] if cov_matrix[1, 1] > 0 else 0.0
        alpha = test_returns.mean() - beta * benchmark_returns.mean()
        alpha_annualized = alpha * ann_factor

        # Alpha t-test
        residuals = test_returns - beta * benchmark_returns
        alpha_se = residuals.std() / np.sqrt(len(residuals)) if len(residuals) > 1 else 0.0
        t_stat = alpha_annualized / (alpha_se * np.sqrt(ann_factor)) if alpha_se > 0 else 0.0
        from scipy import stats
        alpha_pvalue = 2 * (1 - stats.t.cdf(abs(t_stat), len(residuals) - 1)) if len(residuals) > 1 else 1.0

        correlation = np.corrcoef(test_returns, benchmark_returns)[0, 1]
        r_squared = correlation ** 2
    else:
        beta = alpha = alpha_annualized = alpha_pvalue = correlation = r_squared = 0.0

    # Deflated Sharpe Ratio
    n_trials = len(all_trial_sharpes) if all_trial_sharpes else 1
    dsr_result = deflated_sharpe_ratio(
        sharpe_ratio=oos_sharpe,
        returns=test_returns,
        n_trials=n_trials,
        trial_sharpes=all_trial_sharpes if all_trial_sharpes else None,
    )

    return {
        "oos_sharpe": oos_sharpe,
        "total_oos_return": total_return,
        "benchmark_total_return": benchmark_total_return,
        "benchmark_annualized_return": benchmark_annualized,
        "alpha": alpha_annualized,
        "alpha_pvalue": alpha_pvalue,
        "correlation_with_benchmark": correlation,
        "beta": beta,
        "r_squared": r_squared,
        "deflated_sharpe_ratio": dsr_result.get("deflated_sharpe_ratio"),
        "deflated_sharpe_pvalue": dsr_result.get("p_value"),
        "expected_max_sharpe": dsr_result.get("expected_max_sharpe"),
        "n_trials": n_trials,
        "n_observations": len(test_returns),
    }


def _factory_dual_momentum(params):
    return build_strategy("dual_momentum", json.dumps(params))


def _factory_zscore_mean_reversion(params):
    return build_strategy("multi_pair_zscore_mean_reversion", json.dumps(params))


def test_heldout_dual_momentum():
    """Held-out evaluation for Dual Momentum (top-1 by OOS Sharpe)."""
    skip_reason = _check_heldout_gate()
    if skip_reason:
        pytest.skip(skip_reason)
    # Pre-registered grid from walk-forward test
    PARAM_GRID = {
        "lookback": [189, 252],
        "top_quantile": [0.5],
        "risk_free_rate": [0.0],
    }

    # Load data
    panel = _build_panel()
    benchmark = _build_benchmark()

    # Split into train (through Dec 2024) and held-out (Jan-Dec 2025)
    train_panel, heldout_panel = _split_train_heldout(panel, HELDOUT_START)
    heldout_benchmark = benchmark[benchmark.index >= HELDOUT_START]

    print(f"Train bars per asset: {len(train_panel['AAPL'])}")
    print(f"Held-out bars per asset: {len(heldout_panel['AAPL'])}")
    print(f"Held-out benchmark bars: {len(heldout_benchmark)}")

    # Grid search on training data
    best_params, best_train_returns, all_trial_sharpes = _run_grid_search_on_train(
        train_panel, "dual_momentum", PARAM_GRID, _factory_dual_momentum
    )

    print(f"Best params: {best_params}")
    print(f"Best train Sharpe: {all_trial_sharpes[0] if all_trial_sharpes else 'N/A'}")
    print(f"Total trials: {len(all_trial_sharpes)}")

    assert best_params is not None, "No valid params found in grid search"

    # Evaluate on held-out
    test_returns, benchmark_returns = _evaluate_on_heldout(
        heldout_panel, heldout_benchmark, "dual_momentum", best_params, _factory_dual_momentum
    )

    # Compute metrics
    metrics = _compute_metrics(test_returns, benchmark_returns, all_trial_sharpes)

    print("\n=== DUAL MOMENTUM HELD-OUT RESULTS ===")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    # Falsification criteria
    criteria = {
        "oos_sharpe_gt_zero": metrics["oos_sharpe"] > 0.0,
        "oos_total_return_gt_benchmark": metrics["total_oos_return"] > metrics["benchmark_total_return"],
        "deflated_sharpe_pvalue_lt_0.10": metrics["deflated_sharpe_pvalue"] < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(metrics),
    }

    print("\nFalsification criteria:")
    for k, v in criteria.items():
        print(f"  {k}: {v}")

    verdict = "SUPPORTED" if all(criteria.values()) else "NOT SUPPORTED"
    print(f"\nVERDICT: {verdict}")

    # Assertions for test framework
    assert isinstance(metrics["oos_sharpe"], float)
    assert isinstance(metrics["total_oos_return"], float)
    assert metrics["n_observations"] > 0
    assert metrics["deflated_sharpe_pvalue"] is not None

    _record_result("dual_momentum", PARAM_GRID, metrics, verdict, criteria)
    if verdict == "NOT SUPPORTED":
        print("Honest verdict recorded: NOT SUPPORTED")
    else:
        print("WARNING: All criteria passed - SUPPORTED (unexpected)")


def test_heldout_zscore_mean_reversion():
    """Held-out evaluation for Z-Score Mean Reversion grid (top-2 by OOS Sharpe)."""
    skip_reason = _check_heldout_gate()
    if skip_reason:
        pytest.skip(skip_reason)
    # Pre-registered grid from walk-forward test
    PARAM_GRID = {
        "period": [15, 20],
        "entry_z": [1.5, 2.0, 2.5],
        "exit_z": [0.5],
    }

    # Load data
    panel = _build_panel()
    benchmark = _build_benchmark()

    # Split into train (through Dec 2024) and held-out (Jan-Dec 2025)
    train_panel, heldout_panel = _split_train_heldout(panel, HELDOUT_START)
    heldout_benchmark = benchmark[benchmark.index >= HELDOUT_START]

    print(f"Train bars per asset: {len(train_panel['AAPL'])}")
    print(f"Held-out bars per asset: {len(heldout_panel['AAPL'])}")
    print(f"Held-out benchmark bars: {len(heldout_benchmark)}")

    # Grid search on training data
    best_params, best_train_returns, all_trial_sharpes = _run_grid_search_on_train(
        train_panel, "multi_pair_zscore_mean_reversion", PARAM_GRID, _factory_zscore_mean_reversion
    )

    print(f"Best params: {best_params}")
    print(f"Total trials: {len(all_trial_sharpes)}")

    assert best_params is not None, "No valid params found in grid search"

    # Evaluate on held-out
    test_returns, benchmark_returns = _evaluate_on_heldout(
        heldout_panel, heldout_benchmark, "multi_pair_zscore_mean_reversion", best_params, _factory_zscore_mean_reversion
    )

    # Compute metrics
    metrics = _compute_metrics(test_returns, benchmark_returns, all_trial_sharpes)

    print("\n=== Z-SCORE MEAN REVERSION HELD-OUT RESULTS ===")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    # Falsification criteria
    criteria = {
        "oos_sharpe_gt_zero": metrics["oos_sharpe"] > 0.0,
        "oos_total_return_gt_benchmark": metrics["total_oos_return"] > metrics["benchmark_total_return"],
        "deflated_sharpe_pvalue_lt_0.10": metrics["deflated_sharpe_pvalue"] < DSR_PVALUE_THRESHOLD,
        "benchmark_alpha_pvalue_lt_0.05": _benchmark_alpha_criterion_passes(metrics),
    }

    print("\nFalsification criteria:")
    for k, v in criteria.items():
        print(f"  {k}: {v}")

    verdict = "SUPPORTED" if all(criteria.values()) else "NOT SUPPORTED"
    print(f"\nVERDICT: {verdict}")

    # Assertions for test framework
    assert isinstance(metrics["oos_sharpe"], float)
    assert isinstance(metrics["total_oos_return"], float)
    assert metrics["n_observations"] > 0
    assert metrics["deflated_sharpe_pvalue"] is not None

    _record_result("zscore_mean_reversion", PARAM_GRID, metrics, verdict, criteria)

    # Record honest verdict
    if verdict == "NOT SUPPORTED":
        print("Honest verdict recorded: NOT SUPPORTED")
    else:
        print("WARNING: All criteria passed - SUPPORTED (unexpected)")


if __name__ == "__main__":
    print("=" * 60)
    print("HELD-OUT EVALUATION: TOP-2 FAMILIES (Jan 2025 - Dec 2025)")
    print("=" * 60)

    # Check gate
    skip_reason = _check_heldout_gate()
    if skip_reason:
        print(f"\nGATED: {skip_reason}")
        print("Exiting without evaluation (exit code 0).")
        sys.exit(0)

    # Run both evaluations (each records its results JSON durably)
    test_heldout_dual_momentum()
    print("\n" + "=" * 60)
    test_heldout_zscore_mean_reversion()

    # Summary from durable artifacts
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for family in ("dual_momentum", "zscore_mean_reversion"):
        record = json.loads((HELDOUT_RESULTS_DIR / f"heldout_{family}.json").read_text())
        m = record["metrics"]
        print(f"{family:32s} {record['verdict']}")
        print(f"  OOS Sharpe: {m['oos_sharpe']:.4f}, Total Return: {m['total_oos_return']:.4f}, Benchmark Return: {m['benchmark_total_return']:.4f}")
        print(f"  DSR p-value: {m['deflated_sharpe_pvalue']:.4f}, Alpha p-value: {m['alpha_pvalue']:.4f}")

    dm_record = json.loads((HELDOUT_RESULTS_DIR / "heldout_dual_momentum.json").read_text())
    zs_record = json.loads((HELDOUT_RESULTS_DIR / "heldout_zscore_mean_reversion.json").read_text())
    if dm_record["verdict"] == "NOT SUPPORTED" and zs_record["verdict"] == "NOT SUPPORTED":
        print("\nBOTH FAMILIES: NOT SUPPORTED on held-out period.")
        sys.exit(0)
    else:
        print("\nUNEXPECTED: One or more families SUPPORTED.")
        sys.exit(1)