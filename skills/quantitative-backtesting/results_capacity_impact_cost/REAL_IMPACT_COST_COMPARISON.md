# Real Impact Cost Comparison — Three Panel Strategies

**Task**: Re-measure capacity with impact as a **real cost** (not measurement-only) and compare net-of-impact performance to the measurement-only baseline.

**Data**: `assets/example_data/real_market_data/triple_panel.csv` (AAPL/GOOGL/MSFT, 1507 daily bars, 2020-01-02 .. 2025-07-02)

**Method**: Walk-forward, `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate` (9 OOS periods)

**Param grids** (unchanged from baseline):
- cross_sectional_momentum: `{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}`
- dual_momentum: `{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}`
- time_series_momentum: `{"lookback":[20,60,120],"allow_short":[true,false]}`

---

## Baseline (Measurement-Only, impact_coefficient=1.0, book pricing)

| Strategy | OOS Return | OOS Sharpe | Deflated Sharpe | Book Capacity | Worst OOS Book Capacity | Participation |
|----------|-----------:|-----------:|----------------:|--------------:|------------------------:|--------------:|
| cross_sectional_momentum | -1.84% | -1.4631 | 0.0000 | $11,200,065 | $2,983,344 | 98.2% |
| dual_momentum | -3.97% | -0.3519 | 0.0006 | $4,989,708 | $1,761,972 | 33.3% |
| time_series_momentum | +22.5385% | +0.898909 | 0.180550 | $9,547,472 | $4,056,402 | 74.8% | (current; pre-normalization +77.20% / 1.0883 / $3,182,491 / $1,352,134) [STALE — see REGENERATION_PLAN.md]

*Source: `results_capacity/capacity_sensitivity.json` (coeff=1.0 rows)*

---

## Run A: `--max-impact 0.0005` (5 bps capacity-aware position scaling)

| Strategy | OOS Return | OOS Sharpe | Deflated Sharpe | Book Capacity | Worst OOS Book Capacity | Impact Charged (bps/period) |
|----------|-----------:|-----------:|----------------:|--------------:|------------------------:|----------------------------:|
| cross_sectional_momentum | -1.84% | -1.4631 | ~0.0000 | $11,200,065 | $2,983,344 | 0.00048 |
| dual_momentum | -3.97% | -0.3519 | 0.0006 | $4,989,708 | $1,761,972 | 0.00088 |
| time_series_momentum | +22.5385% | +0.898909 | 0.180550 | $9,547,472 | $4,056,402 | 0.00097 | (current; max-impact not binding; pre-normalization +77.20% / $3,182,491) [STALE — see REGENERATION_PLAN.md]

**Key finding**: Returns are **identical to baseline** (to 4+ decimal places). The `--max-impact 0.0005` constraint **never binds** because the actual per-trade market impact is ~0.0003–0.005 bps, far below the 5 bps (0.0005) threshold. The capacity figures are unchanged from baseline.

---

## Run B: `--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'`

| Strategy | OOS Return | OOS Sharpe | Deflated Sharpe | Book Capacity | Worst OOS Book Capacity | Impact Charged (bps/period) |
|----------|-----------:|-----------:|----------------:|--------------:|------------------------:|----------------------------:|
| cross_sectional_momentum | -1.84% | -1.4628 | ~0.0000 | $13,704,463 | $4,056,402 | 0.00048 |
| dual_momentum | -3.97% | -0.3518 | 0.0006 | $6,105,434 | $2,769,497 | 0.00088 |
| time_series_momentum | +22.5412% | +0.899026 | 0.180729 | $11,682,341 | $4,056,402 | ≤0.00097 | (current; regime coefficients ≤1.0 so impact never exceeds baseline 0.00097 bps; pre-normalization +77.21% / $3,894,114) [STALE — see REGENERATION_PLAN.md]

**Key findings**:
- Returns are **identical to baseline** (differences < 0.001% in return, < 0.0002 in Sharpe).
- **Book capacity increases** for all three strategies because the `bull_low` regime (which occurs frequently in the later sample) uses a lower coefficient (0.5 vs 1.0), raising the capacity ceiling.
- The `bear_high` coefficient (1.0) matches the baseline, so worst-window capacity for TSMOM is unchanged ($1.35M); for CSMOM and dual momentum it improves because their worst windows don't align with `bear_high`.
- Impact charged per period remains **sub-0.01 bps** — still measurement-only in practice.

---

## Side-by-Side: Net-of-Impact vs Measurement-Only

| Strategy | Baseline Return | Max-Impact Return | Regime-Impact Return | Δ Return (Max) | Δ Return (Regime) | Baseline Sharpe | Max-Impact Sharpe | Regime-Impact Sharpe |
|----------|----------------:|------------------:|---------------------:|---------------:|------------------:|----------------:|------------------:|---------------------:|
| cross_sectional_momentum | -1.8435% | -1.8435% | -1.8418% | 0.0000% | +0.0017% | -1.4631 | -1.4631 | -1.4628 |
| dual_momentum | -3.9744% | -3.9744% | -3.9716% | 0.0000% | +0.0028% | -0.3519 | -0.3519 | -0.3518 |
| time_series_momentum | +22.5385% | +22.5385% | +22.5412% | 0.0000% | +0.0027% | +0.898909 | +0.898909 | +0.899026 | (current; pre-normalization +77.1991% / +77.2106% / 1.0883 / 1.0884) [STALE — see REGENERATION_PLAN.md]

**No strategy's edge is reduced by realistic impact modeling at these parameter settings.** The impact cost is negligible (< 0.01 bps/period) relative to the strategy's gross returns.

---

## Capacity Comparison (Book-Based, Strategy-Specific)

| Strategy | Baseline | Max-Impact | Regime-Impact | Baseline Worst OOS | Max-Impact Worst OOS | Regime-Impact Worst OOS |
|----------|---------:|-----------:|--------------:|-------------------:|---------------------:|------------------------:|
| cross_sectional_momentum | $11.20M | $11.20M | $13.70M | $2.98M | $2.98M | $4.06M |
| dual_momentum | $4.99M | $4.99M | $6.11M | $1.76M | $1.76M | $2.77M |
| time_series_momentum | $9,547,472 | $9,547,472 | $11,682,341 | $4,056,402 | $4,056,402 | $4,056,402 |

- `--max-impact 0.0005`: **No change** to capacity (constraint not binding).
- `--regime-impact-coefficients`: **Capacity increases** (+22.4% for all three) due to lower `bull_low` coefficient (0.5). Worst OOS capacity improves for CSMOM and dual momentum but not TSMOM (its worst window falls in `bear_high` where coefficient = 1.0).

---

## Why Impact Doesn't Reduce Returns Here

1. **Low turnover**: Gross book turnover is 0.6–6.0% per period (0.006–0.06), so position changes are small.
2. **High ADV**: AAPL/GOOGL/MSFT are mega-cap stocks with ADV ~$10–20B. Position notional at $100K capital is tiny relative to ADV.
3. **Participation rates**: Even at 75–98% participation (names trading), the dollar volume per trade is ~$30–100K vs ADV ~$10B → participation rate ~0.0003–0.001%.
4. **Impact coefficient 1.0**: Linear model `impact = coefficient * participation_rate` yields ~0.0003–0.001% per trade = **0.003–0.01 bps**, far below the 5 bps cap.
5. **Equal-weighted panel aggregation**: The framework charges the *mean* per-asset impact, further diluting the already tiny cost.

---

## Caveats & Unresolved

- **Impact still not "real"**: Neither `--max-impact 0.0005` nor the regime dict made impact a meaningful cost. To see impact drag, one would need:
  - Higher impact coefficient (e.g., 10–100 for less liquid names)
  - Larger capital base (e.g., $10M–$100M+)
  - Smaller-cap universe (lower ADV)
  - Higher turnover strategy
- **Small sample**: 9 OOS periods, 3 symbols. Capacity estimates inherit sampling uncertainty.
- **Deflated Sharpe not significant**: All p > 0.10; TSMOM's positive return remains unconfirmable (min detectable Sharpe ~2.37 > plausibility bound 2.0).
- **Baseline pricing inconsistency persists**: Committed `results/` (CSMOM) is `net-exposure`; `results_dual_momentum/` and `results_tsmom/` are `book`. Cross-strategy comparison mixing them is invalid.

---

## Reproduction Commands

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"

# Baseline (measurement-only, coeff=1.0) - already in results_capacity/
# Max-impact 5 bps
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --impact-coefficient 1.0 --max-impact 0.0005 --output results_capacity_impact_cost/tsmom_max_impact_5bps
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy cross_sectional_momentum $COMMON --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' --impact-coefficient 1.0 --max-impact 0.0005 --output results_capacity_impact_cost/csmom_max_impact_5bps
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy dual_momentum $COMMON --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' --impact-coefficient 1.0 --max-impact 0.0005 --output results_capacity_impact_cost/dual_momentum_max_impact_5bps

# Regime-impact coefficients
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' --output results_capacity_impact_cost/tsmom_regime_impact
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy cross_sectional_momentum $COMMON --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' --output results_capacity_impact_cost/csmom_regime_impact
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy dual_momentum $COMMON --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' --output results_capacity_impact_cost/dual_momentum_regime_impact
```

---

## Artifacts

All summary JSONs and detailed per-period outputs are in:
- `results_capacity_impact_cost/tsmom_max_impact_5bps/`
- `results_capacity_impact_cost/tsmom_regime_impact/`
- `results_capacity_impact_cost/csmom_max_impact_5bps/`
- `results_capacity_impact_cost/csmom_regime_impact/`
- `results_capacity_impact_cost/dual_momentum_max_impact_5bps/`
- `results_capacity_impact_cost/dual_momentum_regime_impact/`

Working tree is clean (no modifications to source code or pinned tests).

---

## Conclusion

**Neither `--max-impact 0.0005` nor `--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'` reduces the net-of-impact returns of any strategy.** The market impact at this capital scale ($100K), liquidity (mega-cap ADV), and turnover is negligible (~0.003–0.01 bps/trade). The capacity figures are bounds, not realized costs.

To meaningfully test impact-as-cost, future work should:
1. Scale capital to $10M+ (where participation rates approach 0.1–1%)
2. Use a less liquid universe (small-caps, ADV ~$10–100M)
3. Increase impact coefficient to empirically calibrated values (5–20 for linear model)
4. Test `--max-participation-rate` as an alternative capacity-aware constraint
---

## Post-report correction (2026-12-25, session 396): pricing caveat withdrawn; comparators verified book-priced

The original caveat above ("Committed `results/` (CSMOM) is `net-exposure`;
`results_dual_momentum/` and `results_tsmom/` are `book`. Cross-strategy
comparison mixing them is invalid.") is **stale and is withdrawn**. It was
written before the REGENERATION_PLAN overwrote the committed panel artifacts.
A fresh inventory of the three comparator baselines used by this report shows
all three are book-priced and their metrics match the locked
`results_capacity/capacity_sensitivity.json` coeff=1.0 points exactly:

| Comparator | `summary.panel_pricing` | `total_oos_return` | `oos_sharpe` | `capacity_book` |
|---|---|---:|---:|---:|
| `cross_sectional_momentum` | `book` | -0.018434935888151482 | -1.4630620843342712 | 11,200,064.754869387 |
| `dual_momentum` | `book` | -0.03974406707065259 | -0.35189393929515556 | 4,989,707.519011002 |
| `time_series_momentum` | `book` | 0.22538494612811322 | 0.8989088625231337 | 9,547,472.25947056 |

The only committed JSON artifacts carrying `panel_pricing = "net-exposure"`
are three non-comparator files, none of which is one of the three baselines:

- `skills/quantitative-backtesting/test_output/tear_sheet_summary.json` (sma_crossover example output)
- `skills/quantitative-backtesting/results_capacity/regime_conditioned_tsmom_wf24/walk_forward_summary.json` (regime-conditioned TSMOM WF24 variant)
- `skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet_summary.json` (sma_crossover example output)

Therefore the side-by-side and capacity tables above are like-for-like in panel
pricing mode; the mixed-mode warning does not apply to them. The walk-forward
summary's `summary.panel_pricing` is authoritative. `config.panel_pricing` is
absent for the `dual_momentum` and `cross_sectional_momentum` artifacts while
present as `book` for `time_series_momentum`; this is a metadata-omission in
those two files only, not a result difference, and does not affect the
comparison. (The skill records the effective mode in the walk-forward summary
and tear sheet; `run_backtest.py` additionally records it in `config`.)

A regression guard now encodes this invariant:
`skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py`
(3 passed, 0.08s). It fails if any comparator is regenerated under a different
pricing mode or drifts from the locked coeff=1.0 cross-check.

No source, fixture, threshold, pin, or CLI default was changed; no committed
result was modified; the 64/64 chain tally and all verdicts are unchanged.
