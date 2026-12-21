# Common-Convention Baseline Comparison — Three Panel Strategies

**Purpose**: Resolve the documented baseline pricing/protocol inconsistency. The committed baselines were not on a common convention (`results/` cross-sectional used train24/test12/step12 while `results_dual_momentum/` and `results_tsmom/` used train12/test6/step6), which invalidated any cross-strategy comparison. This session establishes a `book`-priced `cross_sectional_momentum` baseline under the same protocol as dual/tsmom (train12/test6/step6), so all three strategies share a common pricing convention and walk-forward protocol.

**Data**: Triple panel (AAPL/GOOGL/MSFT, 1507 daily bars, 2020-01-02 .. 2025-07-02), `assets/example_data/real_market_data/triple_panel.csv`.
**Method**: `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1.0` (9 OOS periods).
**Impact**: measurement-only (returns invariant to coefficient), consistent with `results_capacity/`.

## Baselines on a common convention

| Strategy | OOS Return | OOS Sharpe | DSR (p-value) | Book Capacity | Worst OOS Window Capacity | Param grid |
|---|---:|---:|---:|---:|---:|---|
| cross_sectional_momentum | -1.8435% | -1.4631 | 6.25e-07 (p=1.0000) | $11,200,065 | $2,983,344 | lookback[20,60,120], top_q[0.4], bottom_q[0.2] |
| dual_momentum | -3.9651% | -0.3516 | 0.00063 (p=0.9994) | $4,989,708 | $1,761,972 | lookback[20,60,120], top_q[0.2,0.3], rf[0.0] |
| time_series_momentum | +22.5385% | +0.898909 | 0.180550 (p=0.819450) | $9,547,472 | $4,056,402 | lookback[20,60,120], allow_short[true,false] | (current; pre-normalization +77.2315% / 1.0886 / $3,182,491 / $1,352,134) [STALE — see REGENERATION_PLAN.md]

Exact cross_sectional_momentum values:
- `total_oos_return`: -0.018434935888151482
- `oos_sharpe`: -1.4630620843342712
- `oos_volatility`: 0.016464705272926733
- `deflated_sharpe_ratio`: 6.247465252906537e-07 (p=0.9999993752534747)
- `n_periods`: 9

## Reproduction

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy cross_sectional_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' \
  --impact-coefficient 1.0 --output results_cross_sectional_book
```

Reproduces `-1.84% / Sharpe -1.4631`, matching the `results_capacity/` book-priced cross-sectional sweep exactly.

## Interpretation

- All three strategies now share the `book` pricing convention and the train12/test6/step6 protocol, so cross-strategy comparison is valid for the first time.
- Only **time_series_momentum** has a positive OOS return (+22.54%, Sharpe +0.90), but its Deflated Sharpe is not significant (p=0.8195, min detectable Sharpe ~2.3537 > observed 0.898909); the edge remains unconfirmed at this sample size.
- **cross_sectional_momentum** and **dual_momentum** are negative under book pricing (Sharpe -1.46 and -0.35 respectively); neither has a defensible edge.
- All verdicts remain **NOT SUPPORTED** (no Deflated Sharpe is significant; all p > 0.10).
- Impact is negligible (<0.003 bps per trade) on this liquid triple panel; capacity figures ($5.0M–$11.2M book) are theoretical bounds, not net-of-impact performance. See `results_capacity_impact_cost/`.

## Artifact location

`skills/quantitative-backtesting/results_cross_sectional_book/` — `walk_forward_summary.json`, `metrics.json`, `report.txt`, `tear_sheet.html`, plus equity/returns plots.

Additive only: no existing committed files or pinned tests were modified.
