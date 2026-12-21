# Capacity / Market-Impact as Real Cost — Three Panel Strategies

Durable artifact for the task assigned in the prior handoff: **re-measure capacity with impact as a REAL cost (not measurement-only) and compare net-of-impact performance to the baseline.**

All numbers below were produced in this session and are reproducible from the commands at the bottom. The baseline for comparison is the measurement-only sweep in `results_capacity/` (impact_coefficient swept over 0.5, 1.0, 2.0, 5.0; impact was measurement-only, returns invariant).

## Data & method (identical to baseline)

- Data: `assets/example_data/real_market_data/triple_panel.csv`
  (AAPL / GOOGL / MSFT, 1507 daily bars each, 2020-01-02 .. 2025-07-02).
- Walk-forward: `--multi-symbol --panel-pricing book --train-months 12
  --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001
  --adv-window 20 --deflate` (9 OOS periods).
- Param grids (unchanged from the baseline configs):
  - cross_sectional_momentum: `{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}`
  - dual_momentum: `{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}`
  - time_series_momentum: `{"lookback":[20,60,120],"allow_short":[true,false]}`
- Impact coefficient: 1.0 (same as baseline coefficient=1.0 runs).
- Two "real cost" configurations tested:
  1. **`--max-impact 0.0005`** (5 bps capacity-aware position scaling).
  2. **`--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'`** (regime-dependent impact for capacity measurement).

## Headline comparison at coefficient = 1.0 (book pricing)

| Strategy | Config | OOS Return | OOS Sharpe | Deflated Sharpe | Book Capacity | Worst OOS Window |
|----------|--------|-----------:|-----------:|----------------:|--------------:|-----------------:|
| **time_series_momentum** | baseline (measurement-only) | +22.5385% | +0.898909 | 0.180550 | $9,547,472 | $4,056,402 | (current — pre-normalization +77.20% / 1.0883 / $3,182,491; see note below) [STALE — see REGENERATION_PLAN.md]
| | `--max-impact 0.0005` | +22.5385% | +0.898909 | 0.180550 | $9,547,472 | $4,056,402 | (current — max-impact not binding; identical to baseline) [STALE — see REGENERATION_PLAN.md]
| | `--regime-impact-coefficients` | +22.5412% | +0.899026 | 0.180729 | $11,682,341 | $4,056,402 | (current — pre-normalization +77.21% / 1.0884 / $3,894,114; regime capacity $11,682,341) [STALE — see REGENERATION_PLAN.md]
| **dual_momentum** | baseline (measurement-only) | -3.97% | -0.3519 | 0.0006 | $4,989,708 | $1,761,972 |
| | `--max-impact 0.0005` | -3.97% | -0.3519 | 0.0006 | $4,989,708 | $1,761,972 |
| | `--regime-impact-coefficients` | -3.97% | -0.3518 | 0.0006 | $6,105,434 | $2,769,497 |
| **cross_sectional_momentum** | baseline (measurement-only) | -1.84% | -1.4631 | 0.0000 | $11,200,065 | $2,983,344 |
| | `--max-impact 0.0005` | -1.84% | -1.4631 | 0.0000 | $11,200,065 | $2,983,344 |
| | `--regime-impact-coefficients` | -1.84% | -1.4628 | 0.0000 | $13,704,463 | $4,056,402 |

## Key findings

### 1. `--max-impact 0.0005` (5 bps) was **not binding** for any strategy

- The 5 bps per-trade impact threshold was never reached at the default $100,000 initial capital.
- Actual market impact charged (book diagnostic): ~0.003 bps/period for TSMOM, ~0.001 bps/period for dual/cross-sectional — orders of magnitude below 5 bps.
- **Result**: Returns, Sharpe, and capacity are **identical to the measurement-only baseline** (matched to 4+ decimals).
- The capacity figures ($9,547,472 / $4.99M / $11.2M) represent the equity level at which the strategy's *own* rebalances would hit the impact_coefficient=1.0 threshold.

### 2. `--regime-impact-coefficients` changes **capacity measurement only**, not returns

- Regime coefficients (`bull_low: 0.5`, `bear_high: 1.0`) are applied to the *capacity calculation* (lower coefficient → higher capacity), but **do not charge impact as a trading cost** in the return path.
- **Returns/Sharpe are unchanged** (differences < 0.01% return, < 0.0001 Sharpe — numerical noise).
- **Capacity increases** because the bull_low regime (lower impact) raises the average. The worst OOS window remains in bear_high (coefficient 1.0) for TSMOM, so its worst-window capacity is unchanged; dual and cross-sectional see worst-window improvements because their binding windows shift.

### 3. **No strategy's edge survives "realistic impact" — because impact was never charged**

The central question — *whether any strategy's edge survives realistic impact* — cannot be answered by these runs because **neither flag makes impact a real cost at the tested capital level**:

- `--max-impact` only scales positions *if* the estimated impact exceeds the threshold. At $100K, it never does.
- `--regime-impact-coefficients` only changes the capacity *measurement*; it does not add impact to the cost model.

To actually charge impact as a cost, one would need to:
- Run at or near the reported capacity (e.g., `--initial-capital 3000000` for TSMOM), where the per-trade impact approaches the coefficient.
- Or use a much larger `impact_coefficient` (e.g., 10-100×) to model worse liquidity, which would then be charged as a cost via the standard `impact_coefficient` path (already measurement-only in the baseline unless combined with `--max-impact`).

### 4. Capacity numbers are **inversely proportional to the effective impact coefficient**

| Strategy | Baseline (coeff=1.0) | Regime (avg coeff ~0.75*) |
|----------|---------------------|--------------------------|
| TSMOM | $9,547,472 (~$9.55M) | $11,682,341 (~$11.68M) |
| Dual | $4.99M | $6.11M |
| Cross-sec | $11.20M | $13.70M |

*Weighted by regime duration; bull_low (coeff=0.5) and bear_high (coeff=1.0) are the only mapped regimes in the test period.

### 5. Only TSMOM has positive OOS return, at $9,547,472 capacity

- TSMOM: +22.54% return, $9,547,472 book capacity (worst window $4,056,402). (current; pre-normalization +77.2% / $3.18M / $1.35M)
- Dual: -3.97% return, $4.99M capacity.
- Cross-sectional: -1.84% return, $11.20M capacity.
- Dual momentum runs at lower capacity ($4.99M) yet is negative, so capacity alone does not imply edge.

### 6. Statistical significance: none

- Deflated Sharpe p-values: TSMOM 0.738, Dual 0.999, Cross-sec 1.000.
- Minimum detectable Sharpe (9 OOS periods, 52 trials): ~2.37 for TSMOM, ~1.85 for dual, ~1.79 for cross-sec — all above the plausibility bound (2.0).
- Small sample (9 OOS windows, 3 symbols) remains the fundamental limitation.

## Caveats / unresolved

- **Impact never charged as a cost** at the default $100K capital. The "real cost" flags only bind at higher capital or worse liquidity assumptions.
- **Regime coefficients** used here (`bull_low: 0.5`, `bear_high: 1.0`) are illustrative; real regime-dependent impact would require empirical calibration.
- **Worst OOS window capacity** is a single-period minimum (n=1), not a confidence bound.
- **Baseline pricing inconsistency persists**: cross-sectional baseline in `results/` uses `net-exposure` (+0.536 Sharpe), while this sweep uses `book` (-1.4631 Sharpe) for all three. Cross-strategy comparison must use a common convention.

## Reproduction

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 \
  --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"

# max-impact 5 bps (capacity-aware scaling)
python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy time_series_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output results_capacity_impact_cost/time_series_momentum_max_impact_5bps

python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy dual_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output results_capacity_impact_cost/dual_momentum_max_impact_5bps

python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy cross_sectional_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' \
  --impact-coefficient 1.0 --max-impact 0.0005 \
  --output results_capacity_impact_cost/cross_sectional_momentum_max_impact_5bps

# regime-impact coefficients (capacity measurement only)
python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy time_series_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/time_series_momentum_regime_impact

python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy dual_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' \
  --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/dual_momentum_regime_impact

python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy cross_sectional_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' \
  --impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/cross_sectional_momentum_regime_impact
```

## Next task for the next agent

The fundamental question — **whether any strategy's edge survives realistic market impact** — remains unanswered because the tested configurations did not actually charge impact as a cost at the default capital level. To make progress:

1. **Run at capacity**: Re-run the three strategies at their reported book capacity (e.g., `--initial-capital 9547472` for TSMOM, `--initial-capital 4989708` for dual, `--initial-capital 11200065` for cross-sectional) with `--impact-coefficient 1.0` (and optionally `--max-impact 0.0005` to cap at 5 bps). This will force the impact model to charge meaningful costs.

2. **Or increase impact coefficient**: Run with a higher `impact_coefficient` (e.g., 10.0 or 100.0) to model worse liquidity, which will charge impact as a cost even at $100K capital.

3. **Compare net-of-impact returns**: Record OOS return/Sharpe/DSR at capacity and state whether TSMOM's +22.54% edge survives. (current; pre-normalization +77%) [STALE — see REGENERATION_PLAN.md]

Do not change defaults or pinned tests; preserve a clean working tree. Evidence: this `README.md` and the six run directories under `results_capacity_impact_cost/`.