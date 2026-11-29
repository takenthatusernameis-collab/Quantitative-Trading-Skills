# Single-Asset Walk-Forward Statistical Power Assessment

## Summary

For every one of the 14 runnable single-asset walk-forward files, the observed
pooled OOS Sharpe (|value| <= 0.70) is below the run's `min_detectable_sharpe`
(0.77-1.83). None exceeds the plausible bound (2.0). Conclusion: the persistent
NOT SUPPORTED verdicts are an **underpower** problem, not a demonstrated
absence of edge — the held-out samples could not have detected an effect of the
observed (or any plausible) size.

## Table

| File | OOS Sharpe | min detectable Sharpe | n obs | Underpowered? |
|---|---|---|---|---|
| sma_crossover | 0.4564 | 1.8299 | 997 | yes |
| tsmom (AAPL) | -0.3885 | 1.5667 | 747 | yes |
| bollinger | -0.3303 | 1.0565 | 997 | yes |
| donchian | 0.3655 | 0.9202 | 997 | yes |
| ema_crossover | 0.5276 | 1.4464 | 997 | yes |
| kelly_criterion | 0.6950 | 1.3620 | 745 | yes |
| macd | 0.4033 | 0.7672 | 997 | yes |
| rsi | -0.5059 | 0.8832 | 997 | yes |
| rsi_mean_reversion | -0.5059 | 0.8832 | 997 | yes |
| simple_momentum | 0.4969 | 1.2100 | 997 | yes |
| volatility_targeting | 0.0446 | 1.4300 | 745 | yes |
| zscore_mean_reversion | -0.2402 | 0.9706 | 997 | yes |
| tsmom (GOOGL) | -0.1162 | 1.0675 | 498 | yes |
| tsmom (MSFT) | -0.4138 | 1.3636 | 747 | yes |

zscore (pair) file excluded — no `_run` helper; pair-based, not single-asset.

## Regeneration

Run `python3 /tmp/scratchpad/assess.py` from `skills/quantitative-backtesting/`
(offline, committed fixtures only).
