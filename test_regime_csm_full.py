#!/usr/bin/env python3
"""
Full backtest of regime-conditional cross-sectional momentum on the triple panel.
Tests whether gating entries on trend/volatility regimes rescues the NOT SUPPORTED verdict.
"""

import tempfile
import pandas as pd
import numpy as np
import sys
import json
import subprocess
from pathlib import Path

sys.path.insert(0, 'skills/quantitative-backtesting/scripts')
from regime_detection import detect_trend_regime, detect_volatility_regime, detect_combined_regime
from strategy_builder import CrossSectionalMomentum, StrategyConfig

# Load data
SRC = Path('skills/quantitative-backtesting/assets/example_data/real_market_data')
frames = []
for name in ('AAPL.csv', 'MSFT.csv', 'GOOGL.csv'):
    frame = pd.read_csv(SRC / name)
    frame['symbol'] = Path(name).stem
    frames.append(frame)

combined = pd.concat(frames, ignore_index=True)
pivot = combined.pivot(index='date', columns='symbol', values='close')
ew_close = pivot.mean(axis=1)

# Detect regimes on equal-weighted portfolio (point-in-time)
combined_regime = detect_combined_regime(ew_close)

# Build data dict for the strategy
data_dict = {}
for sym in ['AAPL', 'MSFT', 'GOOGL']:
    df = combined[combined['symbol'] == sym].set_index('date')[['open', 'high', 'low', 'close', 'volume']]
    data_dict[sym] = df

# Common backtest parameters
params = {"lookback": 20, "top_quantile": 0.5, "bottom_quantile": 0.5}
config = StrategyConfig(name="regime_csm", parameters=params)
commission = 0.0002
slippage = 0.0001

# Generate baseline weights first to get the correct split
baseline_strategy = CrossSectionalMomentum(config)
baseline_weights = baseline_strategy.generate_target_weights(data_dict)
n_dates = len(baseline_weights.index)
test_start_idx = int(n_dates * 0.8)

print("=" * 80)
print("REGIME-CONDITIONAL CROSS-SECTIONAL MOMENTUM FULL BACKTEST")
print("=" * 80)
print(f"Data: AAPL/MSFT/GOOGL triple panel (committed fixtures)")
print(f"Train/Val/Test: 0.6/0.2/0.2 split (test only, {n_dates - test_start_idx} periods)")
print(f"Strategy: cross_sectional_momentum {params}")
print(f"Costs: {commission*10000:.0f}bp comm + {slippage*10000:.0f}bp slip")
print(f"Panel pricing: book")
print()

# Test different regime filters
regime_filters = {
    'all_regimes': None,
    'bull_only': lambda r: r.str.startswith('bull'),
    'bull_low_only': lambda r: r == 'bull_low',
    'not_bear_high': lambda r: r != 'bear_high',
    'low_vol_only': lambda r: r.str.endswith('_low'),
    'bull_or_sideways_low': lambda r: (r.str.startswith('bull')) | (r.str.startswith('sideways_low')),
}

# Regime-filtered strategy class
class RegimeFilteredCSM(CrossSectionalMomentum):
    def __init__(self, config, active_mask):
        super().__init__(config)
        self.active_mask = active_mask

    def generate_target_weights(self, data):
        weights = super().generate_target_weights(data)
        if weights is not None and self.active_mask is not None:
            common_idx = weights.index.intersection(self.active_mask.index)
            if len(common_idx) > 0:
                aligned_mask = self.active_mask.loc[common_idx]
                weights.loc[common_idx] = weights.loc[common_idx].multiply(aligned_mask.astype(float), axis=0)
        return weights

    def generate_signals(self, data):
        signals = super().generate_signals(data)
        if self.active_mask is not None:
            common_idx = signals.index.intersection(self.active_mask.index)
            if len(common_idx) > 0:
                aligned_mask = self.active_mask.loc[common_idx].astype(float)
                signals.loc[common_idx] = signals.loc[common_idx] * aligned_mask
        return signals

# For each filter, run a simplified backtest using the book pricing convention
results = {}

for filter_name, filter_fn in regime_filters.items():
    if filter_fn is None:
        active_mask = pd.Series(True, index=combined_regime.index)
    else:
        active_mask = filter_fn(combined_regime)

    strategy = RegimeFilteredCSM(config, active_mask)
    weights = strategy.generate_target_weights(data_dict)

    if weights is None:
        print(f"{filter_name}: No weights generated")
        continue

    # Get test period data
    test_weights = weights.iloc[test_start_idx:]
    test_dates = test_weights.index

    # Align prices to test period
    test_prices = {sym: data_dict[sym].loc[test_dates, 'close'] for sym in data_dict}
    test_returns = pd.DataFrame({sym: test_prices[sym].pct_change() for sym in test_prices})

    # Compute book returns
    common_idx = test_weights.index.intersection(test_returns.index)
    test_weights_aligned = test_weights.loc[common_idx]
    test_returns_aligned = test_returns.loc[common_idx]

    if len(test_weights_aligned) == 0:
        print(f"{filter_name}: No test periods with weights")
        continue

    # Gross book return per period
    gross_book_returns = (test_weights_aligned * test_returns_aligned).sum(axis=1)

    # Compute turnover for cost charging
    weight_changes = test_weights_aligned.diff().abs().sum(axis=1)
    weight_changes.iloc[0] = test_weights_aligned.iloc[0].abs().sum()  # Initial position

    # Costs charged on book turnover
    round_trip_cost = commission + slippage
    cost_drag = weight_changes * round_trip_cost

    # Net book returns
    net_book_returns = gross_book_returns - cost_drag

    # Performance metrics
    total_return = (1 + net_book_returns).prod() - 1
    ann_return = (1 + total_return) ** (252 / len(net_book_returns)) - 1
    ann_vol = net_book_returns.std() * np.sqrt(252)
    sharpe = ann_return / ann_vol if ann_vol > 0 else 0.0

    # Max drawdown
    equity = (1 + net_book_returns).cumprod()
    running_max = equity.expanding().max()
    drawdown = (equity - running_max) / running_max
    max_dd = drawdown.min()

    # Falsification criteria
    sharpe_pass = sharpe > 0
    return_pass = total_return > 0
    verdict = "SUPPORTED" if (sharpe_pass and return_pass) else "NOT SUPPORTED"

    results[filter_name] = {
        'total_return': total_return,
        'ann_return': ann_return,
        'sharpe': sharpe,
        'max_dd': max_dd,
        'sharpe_pass': sharpe_pass,
        'return_pass': return_pass,
        'verdict': verdict,
        'active_periods': (test_weights_aligned.abs().sum(axis=1) > 0).sum(),
        'total_periods': len(test_weights_aligned),
    }

    print(f"{filter_name}:")
    print(f"  Active periods: {results[filter_name]['active_periods']}/{results[filter_name]['total_periods']}")
    print(f"  Total Return: {total_return:.4f} ({total_return:.2%})")
    print(f"  Ann. Return: {ann_return:.4f} ({ann_return:.2%})")
    print(f"  Sharpe: {sharpe:.4f}")
    print(f"  Max DD: {max_dd:.4f} ({max_dd:.2%})")
    print(f"  Sharpe>0: {'PASS' if sharpe_pass else 'FAIL'}, Return>0: {'PASS' if return_pass else 'FAIL'}")
    print(f"  VERDICT: {verdict}")
    print()

# Summary table
print("=" * 80)
print("SUMMARY")
print("=" * 80)
print(f"{'Filter':<25} {'Sharpe':>8} {'Return':>8} {'MaxDD':>8} {'Active':>6} {'Verdict':>12}")
print("-" * 80)
for filter_name, r in results.items():
    print(f"{filter_name:<25} {r['sharpe']:>8.4f} {r['total_return']:>8.4f} {r['max_dd']:>8.4f} "
          f"{r['active_periods']}/{r['total_periods']:>5} {r['verdict']:>12}")

print()
print("Note: This is a simplified book-pricing backtest. Full engine includes borrow/funding costs,")
print("execution warmup, and point-in-time validation. Results are directional only.")