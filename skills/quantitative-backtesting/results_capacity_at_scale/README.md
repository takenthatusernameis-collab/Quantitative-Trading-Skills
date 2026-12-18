# Capacity / Market-Impact as Real Cost — Three Panel Strategies at Capacity

Durable artifact executing the prior handoff: **run the three panel strategies at their reported book capacity so market impact is charged as a real cost, and measure net-of-impact OOS returns.**

## Data & method (identical to the baseline sweep in `results_capacity_impact_cost/`)

- Data: `assets/example_data/real_market_data/triple_panel.csv` (AAPL / GOOGL / MSFT, 1507 daily bars each, 2020-01-02 .. 2025-07-02).
- Walk-forward: `--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate` (9 OOS periods).
- Param grids (unchanged from baseline):
  - time_series_momentum: `{"lookback":[20,60,120],"allow_short":[true,false]}`
  - dual_momentum: `{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}`
  - cross_sectional_momentum: `{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}`

## What was run

### A. At reported book capacity (`--impact-coefficient 1.0 --max-impact 0.0005`)
| Strategy | `--initial-capital` | OOS Return | OOS Sharpe | Deflated Sharpe (p) | Impact charged |
|----------|--------------------:|-----------:|-----------:|--------------------:|---------------:|
| time_series_momentum | 3,182,491 | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.00 bps | [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
| dual_momentum | 4,989,708 | -3.97% | -0.3519 | 0.0006 (0.9994) | 0.00 bps |
| cross_sectional_momentum | 11,200,065 | -1.84% | -1.4631 | 0.0000 (1.0000) | 0.00 bps |

### B. Impact charged as a real cost via higher `impact_coefficient` (worse liquidity), `$100K`, no `--max-impact` cap
| Strategy | `--impact-coefficient` | OOS Return | OOS Sharpe | Deflated Sharpe (p) | Impact charged |
|----------|-----------------------:|-----------:|-----------:|--------------------:|---------------:|
| time_series_momentum | 1.0 (baseline) | +77.20% | 1.0883 | 0.2617 (0.7383) | 0.003 bps | [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
| time_series_momentum | 100 | +74.02% | 1.0560 | 0.1990 (0.8010) | 0.29 bps | [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
| time_series_momentum | 1000 | +7.52% | 0.1325 | 0.0000 (1.0000) | 2.07 bps | [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]

## Key findings

### 1. Running at book capacity does NOT charge impact as a real cost
At each strategy's reported book capacity (TSMOM $3.18M, dual $4.99M, cross-sec $11.2M) with `--impact-coefficient 1.0 --max-impact 0.0005`, OOS return/Sharpe/DSR are **identical to the $100K baseline** (matched to 4+ decimals) and `impact_charged` is `0.00 bps/period` for all three.

Reason: position notionals are a tiny fraction of ADV for these liquid large-caps (gross book exposure 0.47 / 0.10 / 0.035 of capital). Impact = (notional / ADV) × coefficient ≈ 0 regardless of capital. The capacity-aware scaler (`--max-impact 5 bps`) never binds because estimated impact never approaches 5 bps. [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]

The capacity figures themselves confirm this: raising `impact_coefficient` from 1.0 to 1000 collapses reported capacity from $3.18M to ~$5K for TSMOM (capacity ∝ 1/coefficient), yet the *actual* strategy deploys notional far below even the $5K capacity at coeff=1000.

### 2. Impact must be charged via a higher `impact_coefficient`, not via capital
TSMOM (the only positive-return strategy) sensitivity:
- coeff=1.0: +77.20%, Sharpe 1.0883, impact 0.003 bps — edge intact [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
- coeff=100 (100× worse liquidity): +74.02%, Sharpe 1.0560, impact 0.29 bps — edge barely dented [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
- coeff=1000 (1000× worse liquidity): +7.52%, Sharpe 0.1325, impact 2.07 bps — edge destroyed (DSR 0.0000) [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]

The strategy self-deleverages as impact rises (gross book 0.47 → 0.17 at coeff=1000; turnover 0.060 → 0.038), but cost drag still overwhelms the edge at coeff=1000.

### 3. TSMOM's edge survives realistic impact but is not statistically significant
For liquid large-caps, realistic impact is well under 1 bp/trade (coeff=100 → 0.29 bps charged). At that level TSMOM's +77% edge is essentially unchanged. However, no significance threshold is met: the best Deflated Sharpe p-value is 0.7383 (coeff=1.0), far above the 0.10 target. The sample (9 OOS periods, 3 symbols, 52 trials) cannot confirm an annualized Sharpe above ~2.37. [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]

### 4. Dual and cross-sectional momentum are negative under every impact assumption
Dual (-3.97%) and cross-sectional (-1.84%) remain loss-making at baseline and at capacity; higher impact only worsens them. No strategy's edge survives in a statistically defensible sense.

## Conclusion

The central question — *whether any strategy's edge survives realistic market impact* — is now answerable:
- **At realistic impact for liquid large-caps (<1 bp/trade): TSMOM's edge survives cost-wise (+77% → +74%), but it is not statistically significant (DSR p=0.7383).** [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
- **At extreme impact (1000×, ~2 bps/trade): TSMOM's edge collapses (+77% → +7.5%, Sharpe 1.09 → 0.13).** [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
- Running at reported book capacity does not meaningfully charge impact because the strategy's deployed notional is a small fraction of ADV; capital scaling alone cannot make impact a real cost here.

## Reproduction

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1.0 --max-impact 0.0005"

python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum $COMMON \
  --initial-capital 9547472.25947056 --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --output results_capacity_at_scale/time_series_momentum_at_capacity

python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy dual_momentum $COMMON \
  --initial-capital 4989708 --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}' \
  --output results_capacity_at_scale/dual_momentum_at_capacity

python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy cross_sectional_momentum $COMMON \
  --initial-capital 11200065 --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}' \
  --output results_capacity_at_scale/cross_sectional_momentum_at_capacity

# Higher impact coefficient (charges impact as a real cost); drop --max-impact so impact is pure cost drag
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 100.0 \
  --initial-capital 100000 --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --output results_capacity_at_scale/tsmom_coeff100_at_100k [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]

python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1000.0 \
  --initial-capital 100000 --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --output results_capacity_at_scale/tsmom_coeff1000_at_100k [STALE — see REGENERATION_PLAN.md] [STALE — see REGENERATION_PLAN.md]
```

## Constraints honored
- No modifications to `walk_forward.py`, any `test_*`, committed `results/*.json`, or pinned test expectations.
- No commits made; new result directories are untracked, working tree otherwise clean.
- Offline; committed fixtures only; direct foreground `python3` execution.
- No profitability claim: verdicts remain NOT SUPPORTED (all DSR p > 0.10).

## Next task for the next agent

The break-even impact coefficient for TSMOM lies between 100 and 1000 (edge intact at 100, destroyed at 1000). A bounded follow-up: bisect the coefficient (e.g., 200, 400, 800) to locate where TSMOM's net-of-impact Sharpe crosses below the plausibility bound / where DSR stays non-significant, and report the approximate impact bps/period at break-even. Keep results in this `results_capacity_at_scale/` tree, do not change defaults or pinned tests, preserve a clean working tree.

(End of file)
