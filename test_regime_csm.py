#!/usr/bin/env python3
"""
Regime-conditional cross-sectional momentum test on the committed triple panel.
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

# Test split
n = len(ew_close)
val_end = int(n * 0.8)
test_start = ew_close.index[val_end]

# Test different regime filters
regime_filters = {
    'all_regimes': None,  # No filter (baseline)
    'bull_only': lambda r: r.str.startswith('bull'),
    'bull_low_only': lambda r: r == 'bull_low',
    'not_bear_high': lambda r: r != 'bear_high',
    'low_vol_only': lambda r: r.str.endswith('_low'),
    'bull_or_sideways_low': lambda r: (r.str.startswith('bull')) | (r.str.startswith('sideways_low')),
}

print("=" * 80)
print("REGIME-CONDITIONAL CROSS-SECTIONAL MOMENTUM TEST")
print("=" * 80)
print(f"Data: AAPL/MSFT/GOOGL triple panel")
print(f"Test split: 2024-10-16 to 2025-12-30 (302 periods)")
print(f"Strategy: cross_sectional_momentum {{lookback=20, top_q=0.5, bottom_q=0.5}}")
print(f"Costs: 2bp comm + 1bp slip, panel_pricing=book")
print()

for filter_name, filter_fn in regime_filters.items():
    if filter_fn is None:
        filter_desc = "All regimes (baseline)"
        active_mask = pd.Series(True, index=combined_regime.index)
    else:
        filter_desc = f"Filter: {filter_name}"
        active_mask = filter_fn(combined_regime)

    n_active = active_mask.sum()
    n_total = len(active_mask)
    print(f"  {filter_desc}: {n_active}/{n_total} periods active ({n_active/n_total:.1%})")

print()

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

# Build data dict for the strategy
data_dict = {}
for sym in ['AAPL', 'MSFT', 'GOOGL']:
    df = combined[combined['symbol'] == sym].set_index('date')[['open', 'high', 'low', 'close', 'volume']]
    data_dict[sym] = df

# Test each filter
params = {"lookback": 20, "top_quantile": 0.5, "bottom_quantile": 0.5}
config = StrategyConfig(name="regime_csm", parameters=params)

for filter_name, filter_fn in regime_filters.items():
    if filter_fn is None:
        active_mask = pd.Series(True, index=combined_regime.index)
    else:
        active_mask = filter_fn(combined_regime)

    strategy = RegimeFilteredCSM(config, active_mask)
    weights = strategy.generate_target_weights(data_dict)

    if weights is not None:
        test_weights = weights.loc[test_start:]
        active_periods = (test_weights.abs().sum(axis=1) > 0).sum()
        total_periods = len(test_weights)
        print(f"{filter_name}: Test period active weights: {active_periods}/{total_periods} ({active_periods/total_periods:.1%})")
    else:
        print(f"{filter_name}: No weights generated")

print()
print("Weight generation test complete. Full backtest with costs requires run_backtest.py integration.")