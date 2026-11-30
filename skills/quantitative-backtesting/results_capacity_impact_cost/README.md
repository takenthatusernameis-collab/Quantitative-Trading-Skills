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
`--impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low_vol":0.5,
"bear_high_vol":1.0}'`. Also non-binding at these coefficients (impact already
negligible), so results equal the baseline to 4 decimals.
Dirs: `*_regimeimpact/`.

## Headline numbers (identical to baseline in every case)
| Strategy | OOS return | OOS Sharpe | Deflated Sharpe (p) | Book capacity | Worst OOS window |
|---|---:|---:|---:|---:|---:|
| cross_sectional_momentum | -1.84% | -1.4631 | 0.0000 (p=1.0000) | $11,200,065 | $2,983,344 |
| dual_momentum | -3.97% | -0.3519 | 0.0006 (p=0.9994) | $4,989,708 | $1,761,972 |
| time_series_momentum | +77.20% | +1.0883 | 0.2617 (p=0.7383) | $3,182,491 | $1,352,134 |

## Key conclusions
- **No real impact cost is incurred** at coefficient ~1.0 for this liquid universe;
  the "does edge survive realistic impact?" question is not answered by a binding cost
  here — impact never binds. This is a property of the (high-ADV, small-$100k) setup,
  not a claim that impact is universally negligible.
- **No strategy has a statistically confirmed edge** (all Deflated Sharpe p > 0.10;
  all below min-detectable / plausibility bound). Unchanged by impact modelling.
- **Two methodological findings** (full evidence in `comparison.md` and
  `REGIME_AWARE_IMPACT_AUDIT.md`):
  1. **Label scheme (corrected Session 192):** `detect_combined_regime` emits
     **non-`_vol`** names (`bull_low`, `bear_high`, …); its docstring showing
     `*_vol` is misleading. The `_vol` dict used for the `*_regimeimpact/`
     artifacts therefore matches no label and is a no-op. (The earlier
     "`bull_low` invalid / `_vol` required" claim was backwards.)
  2. **Regime-aware impact is inert at 6-month windows (corrected Session 192):**
     `detect_combined_regime` needs >200 trading days; the `--test-months 6`
     test windows are all-`unknown`, so the regime dict changes neither
     `capacity_book` nor returns — only the full-series basket capacity moves.
     The `*_regimeimpact/` artifacts are baseline duplicates. The fix (detect
     regimes on the full point-in-time history for the book/returns paths) is
     specified in `REGIME_AWARE_IMPACT_AUDIT.md`; not yet implemented.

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
# Part (b) (NOTE the *_vol regime names):
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low_vol":0.5,"bear_high_vol":1.0}' \
  --output results_capacity_impact_cost/time_series_momentum_regimeimpact
```

## Caveats / unresolved
- Small sample (9 OOS periods, 3 symbols); worst-window capacity is a 1-period min.
- `capacity_book` not regime-aware (finding 2) — a dedicated fix + repin is the natural
  next task; do not change it casually.
- No defaults or pinned tests were changed. Artifacts are untracked/uncommitted.