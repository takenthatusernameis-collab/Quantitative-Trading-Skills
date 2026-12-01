# Impact-as-real-cost — capacity re-measurement (Parts a & b)

Durable artifact for the handoff task: *re-measure capacity with impact as a REAL
cost (not measurement-only) and state whether any strategy's edge survives realistic
impact.* Two parts, both under `--panel-pricing book` on the committed
`assets/example_data/real_market_data/triple_panel.csv` (AAPL/GOOGL/MSFT,
2020-01-02 .. 2025-07-02), `--train-months 12 --test-months 6 --step-months 6
--commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate` (9 OOS periods) —
identical to the measurement-only baseline in `../results_capacity/`.

## Part (a) — `--max-impact 0.0005` (5 bps capacity-aware position cap)
`--impact-coefficient 1.0 --max-impact 0.0005`. The cap is **non-binding**: estimated
per-trade impact never approached 5 bps (charged < 0.003 bps/period), so no position
scaling triggered and net-of-impact results equal the baseline exactly.
Dirs: `*_maximpact_0005/`.

## Part (b) — regime-aware impact (`--regime-impact-coefficients`)
`--impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,
"bear_high":1.0}'` (**non-`_vol`** names — the scheme `detect_combined_regime`
actually emits). **Regenerated Session 194** under the Session 193 full-history
regime fix: `capacity_book` now moves off the baseline (+22.4% for all three) and
`total_oos_return` changes in the 4th–5th decimal. The charged impact is still
negligible (returns barely move), but the capacity estimate responds materially.
Dirs: `*_regimeimpact/`.

## Headline numbers
| Strategy | OOS return | OOS Sharpe | Deflated Sharpe (p) | Book capacity (regime) | Worst OOS window |
|---|---:|---:|---:|---:|---:|
| cross_sectional_momentum | -1.84% | -1.4628 | 0.0000 (p=1.0000) | $13,704,463 | $4,056,402 |
| dual_momentum | -3.97% | -0.3518 | 0.0006 (p=0.9994) | $6,105,434 | $2,769,497 |
| time_series_momentum | +77.21% | +1.0884 | 0.2619 (p=0.7381) | $3,894,114 | $1,352,134 |

(Part (a) / measurement-only baseline `capacity_book`: $11,200,065 / $4,989,708 /
$3,182,491 — the regime dict raises all three by +22.4%. Returns and Sharpe are
unchanged to ~4 decimals; the default path with the dict omitted is byte-identical
to the baseline.)

## Key conclusions
- **No real impact cost is incurred** at coefficient ~1.0 for this liquid universe;
  the "does edge survive realistic impact?" question is not answered by a binding cost
  here — impact never binds. This is a property of the (high-ADV, small-$100k) setup,
  not a claim that impact is universally negligible.
- **No strategy has a statistically confirmed edge** (all Deflated Sharpe p > 0.10;
  all below min-detectable / plausibility bound). Unchanged by impact modelling.
- **Two methodological findings** (full evidence in `comparison.md` and
  `REGIME_AWARE_IMPACT_AUDIT.md`):
  1. **Label scheme:** `detect_combined_regime` emits **non-`_vol`** names
     (`bull_low`, `bear_high`, …); its docstring showing `*_vol` is misleading.
     The original `_vol` dict used for the first `*_regimeimpact/` artifacts
     matched no label and was a no-op. Session 194 regenerated the artifacts
     with the correct non-`_vol` dict.
  2. **Regime-aware impact at 6-month windows (fixed Session 193, regenerated
     Session 194):** `detect_combined_regime` needs >200 trading days; the
     `--test-months 6` test windows are all-`unknown`, so re-detecting inside a
     fold was a no-op. The fix (detect regimes on the full point-in-time history
     for the book/returns paths) is implemented; a non-`_vol` dict now moves
     `capacity_book` (+22.4%) and returns at the 6-month config. The default
     (dict omitted) path is byte-identical.

## Reproduction
```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 \
  --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
# Part (a):
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 --max-impact 0.0005 --output results_capacity_impact_cost/time_series_momentum_maximpact_0005
# Part (b) (regenerated Session 194 — non-_vol regime names):
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/time_series_momentum_regimeimpact
# (cross_sectional_momentum: --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}'
#  dual_momentum:          --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}')
# Omit --regime-impact-coefficients to reproduce the byte-identical baseline.
```

## Caveats / unresolved
- Small sample (9 OOS periods, 3 symbols); worst-window capacity is a 1-period min.
- The regime dict moves `capacity_book` (+22.4%) but **not** charged impact (returns
  move only ~1e-4): at coefficient ~1.0 impact is negligible for this high-ADV triple,
  so "does edge survive a binding real cost?" is still not answered here.
- No strategy shows a confirmed edge (all Deflated Sharpe p > 0.10).
- No defaults or pinned tests were changed. The `*_regimeimpact/` artifacts are
  regenerated (uncommitted); the default path is byte-identical.