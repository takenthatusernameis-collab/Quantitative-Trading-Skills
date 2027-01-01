# Handoff — Panel warmup protocol sweep (read-only)

## What changed
Nothing in repo. Read-only. Outputs in /tmp/wf_impact/.

## Results (OOS Sharpe, triple AAPL/MSFT/GOOGL panel, train24/test12/step12)

| family | warmup OFF | warmup ON | delta ON-OFF |
|---|---|---|---|
| cross_sectional_momentum (prior) | -1.1458 | -1.0682 | +0.0775 |
| sma_crossover (lookback 20) | 0.0363 | -0.0260 | -0.0623 |
| time_series_momentum (lookback 20) | -0.2256 | -0.1449 | +0.0807 |
| dual_momentum (lookback 12) | -0.2461 | -0.1803 | +0.0659 |
| multi_pair_zscore_mean_reversion (lookback 12) | 0.1790 | 0.2986 | +0.1196 |

## Key finding
Warmup delta is NOT sign-safe: SMA crossover flips negative. Therefore panel_warmup must NOT become default without family-aware handling. Consistent positive for momentum/zscore families.

## Next task
Investigate why SMA crossover uniquely loses Sharpe with warmup (cold-start interaction with signal smoothing) before any default change. Do not change defaults.