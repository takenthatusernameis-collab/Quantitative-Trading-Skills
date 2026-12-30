# Panel Warmup Protocol Sweep — Pre-Registration

## Objective
Bounded, read-only sensitivity report of `panel_warmup=False` vs `True` across 4 strategy
families and 6 protocols. No default change, no pinned-result edit, no threshold tuning.

## Families
1. `sma_crossover` — grid `{fast_period:[20], slow_period:[50]}`
2. `time_series_momentum` — grid `{lookback:[126,189,252]}`
3. `dual_momentum` — grid `{lookback:[189,252], top_quantile:[0.5], risk_free_rate:[0.0]}`
4. `multi_pair_zscore_mean_reversion` — grid `{period:[20], entry_z:[2.0], exit_z:[0.5]}`

## Protocols (train_months/test_months/step_months)
- (24,12,12), (36,12,12), (18,12,12), (30,12,12)
- (12,12,12) dual_momentum baseline
- (24,12,12) dual_momentum baseline (already in above)

Total cells: 4 families × 6 protocols × 2 warmup settings. Note dual_momentum runs both
(12,12,12) and (24,12,12); other families run the four probe protocols plus (24,12,12)
deduped → four protocols each (24/12/12 included once).

## Data & config
- Committed `assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv`
- panel_pricing="book", commission=2bps, slippage=1bps
- apply_deflation=True, validate_pit=True
- panel_warmup=False vs True

## Metrics
OOS Sharpe, total OOS return, periods_with_position, panel_warmup flag recorded.

## Decision rule
Report every cell; flag sign flips and any protocol where warmup lowers portfolio Sharpe.
No post-hoc grid/pin changes; no dropping cells. Default stays False unless a consistent,
sign-safe effect is shown (then separate pre-reg + re-pin required).
""" filePath">
/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/PANEL_WARMUP_PROTOCOL_SWEEP_PREREG.md