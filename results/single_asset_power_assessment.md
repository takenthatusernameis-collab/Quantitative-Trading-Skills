# Single-asset walk-forward power assessment

Measurement beside the verdict: no threshold, cost, fixture or engine
number is changed; nothing is tuned to force SUPPORTED; no assertion is
weakened or skipped. Offline, committed fixtures only.

## Classification

- **(a) near-zero/negative edge:** observed OOS Sharpe or return <= 0 --
  nothing for the test to detect.
- **(b) underpowered:** edge positive but below `min_detectable_sharpe` --
  the held-out sample could never have confirmed it.
- **(c) genuinely not supported (multiple testing):** edge positive and
  above the resolution floor, yet Deflated Sharpe p >= 0.10 -- luck /
  data mining, not a power problem.

## Results

| file | oos_sharpe | total_oos_return | DSR p-value | min_detectable_sharpe | n_obs | n_trials | sharpe_status | class |
|---|---|---|---|---|---|---|---|---|
| sma_crossover (AAPL) | 0.456365 | 0.378408 | 0.924026 | 1.829877 | 997 | 4 | resolvable | underpowered |
| time_series_momentum (AAPL) | -0.388511 | -0.059843 | 0.974551 | 1.566659 | 747 | 5 | resolvable | near_zero_or_negative_edge |
| bollinger (AAPL) | -0.330267 | -0.222201 | 0.927389 | 1.056504 | 997 | 4 | resolvable | near_zero_or_negative_edge |
| donchian (AAPL) | 0.365510 | 0.345150 | 0.431054 | 0.920229 | 997 | 4 | resolvable | underpowered |
| ema_crossover (AAPL) | 0.527597 | 0.467122 | 0.706882 | 1.446440 | 997 | 4 | resolvable | underpowered |
| kelly_criterion (AAPL) | 0.695035 | 0.799361 | 0.445590 | 1.361998 | 745 | 4 | resolvable | underpowered |
| macd (AAPL) | 0.403339 | 0.432379 | 0.286803 | 0.767206 | 997 | 4 | resolvable | underpowered |
| rsi (AAPL) | -0.505944 | -0.350918 | 0.929680 | 0.883204 | 997 | 4 | resolvable | near_zero_or_negative_edge |
| rsi_mean_reversion (AAPL) | -0.505944 | -0.350918 | 0.929680 | 0.883204 | 997 | 4 | resolvable | near_zero_or_negative_edge |
| simple_momentum (AAPL) | 0.496859 | 0.426762 | 0.567069 | 1.210024 | 997 | 4 | resolvable | underpowered |
| volatility_targeting (AAPL) | 0.044617 | 0.045772 | 0.860613 | 1.429951 | 745 | 4 | resolvable | underpowered |
| zscore_mean_reversion (AAPL) | -0.240173 | -0.137054 | 0.867251 | 0.970550 | 997 | 4 | resolvable | near_zero_or_negative_edge |
| time_series_momentum (GOOGL) | -0.116217 | -0.024470 | 0.622331 | 1.067540 | 498 | 4 | resolvable | near_zero_or_negative_edge |
| time_series_momentum (MSFT) | -0.413811 | -0.101820 | 0.956907 | 1.363565 | 747 | 5 | resolvable | near_zero_or_negative_edge |
| zscore_mean_reversion pair (AAPL/MSFT) | 0.518497 | 0.389859 | n/a | n/a | n/a | n/a | not_applicable | resolution_not_computable |

## Conclusion

- near_zero_or_negative_edge: 7
- resolution_not_computable: 1
- underpowered: 7

`test_resolution` is read straight from each summary's
`summary["test_resolution"]` block (built by `_build_test_resolution` in
`scripts/walk_forward.py`); it is not re-derived here.
