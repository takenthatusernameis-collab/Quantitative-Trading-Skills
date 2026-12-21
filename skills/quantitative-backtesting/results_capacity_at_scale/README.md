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
| time_series_momentum | 9,547,472 | +22.5385% | 0.898909 | 0.180550 (0.819450) | 0.00 bps | (current — pre-normalization $3,182,491 / +77.20% / 1.0883; see note below) [STALE — see REGENERATION_PLAN.md]
| dual_momentum | 4,989,708 | -3.97% | -0.3519 | 0.0006 (0.9994) | 0.00 bps |
| cross_sectional_momentum | 11,200,065 | -1.84% | -1.4631 | 0.0000 (1.0000) | 0.00 bps |

### B. Impact charged as a real cost via higher `impact_coefficient` (worse liquidity), `$100K`, no `--max-impact` cap
| Strategy | `--impact-coefficient` | OOS Return | OOS Sharpe | Deflated Sharpe (p) | Impact charged |
|----------|-----------------------:|-----------:|-----------:|--------------------:|---------------:|
| time_series_momentum | 1.0 (baseline) | +22.5385% | 0.898909 | 0.180550 (0.819450) | 0.0010 bps | (current — pre-normalization +77.20% / 1.0883 / 0.2617; see note below) [STALE — see REGENERATION_PLAN.md]
| time_series_momentum | 100 | +21.7944% | 0.866211 | 0.130904 (0.869104) | 0.0975 bps | (current — pre-normalization +74.02% / 1.0560 / 0.1990; see note below) [STALE — see REGENERATION_PLAN.md]
| time_series_momentum | 1000 | +2.8824% | -0.105426 | 0.0000 (1.0000) | 0.6903 bps | (current — pre-normalization +7.52% / 0.1325 / 0.0000; see note below) [STALE — see REGENERATION_PLAN.md]

## Key findings

### 1. Running at book capacity does NOT charge impact as a real cost
At each strategy's reported book capacity (TSMOM $9,547,472, dual $4,989,708, cross-sec $11,200,065) with `--impact-coefficient 1.0 --max-impact 0.0005`, OOS return/Sharpe/DSR are **identical to the $100K baseline** (matched to 4+ decimals) and `impact_charged` is `0.00 bps/period` for all three.

Reason: position notionals are a tiny fraction of ADV for these liquid large-caps (gross book exposure 0.157203 / 0.103604 / 0.035135 of capital). Impact = (notional / ADV) × coefficient ≈ 0 regardless of capital. The capacity-aware scaler (`--max-impact 5 bps`) never binds because estimated impact never approaches 5 bps. [STALE — see REGENERATION_PLAN.md]

The capacity figures themselves confirm this: raising `impact_coefficient` from 1.0 to 1000 collapses reported book capacity from $9,547,472 to $14,969 (~$15K) for TSMOM (capacity ∝ 1/coefficient), yet the *actual* strategy deploys notional far below even the ~$15K capacity at coeff=1000.

### 2. Impact must be charged via a higher `impact_coefficient`, not via capital
TSMOM (the only positive-return strategy) sensitivity:
- coeff=1.0: +22.5385%, Sharpe 0.898909, impact 0.0010 bps — edge intact (current; pre-normalization +77.20% / 1.0883) [STALE — see REGENERATION_PLAN.md]
- coeff=100 (100× worse liquidity): +21.7944%, Sharpe 0.866211, impact 0.0975 bps — edge barely dented (current; pre-normalization +74.02% / 1.0560) [STALE — see REGENERATION_PLAN.md]
- coeff=1000 (1000× worse liquidity): +2.8824%, Sharpe -0.105426, impact 0.6903 bps — edge destroyed (DSR 0.0000) (current; pre-normalization +7.52% / 0.1325) [STALE — see REGENERATION_PLAN.md]
The strategy self-deleverages as impact rises (gross book 0.157 → 0.056 at coeff=1000), but cost drag still overwhelms the edge at coeff=1000.

### 3. TSMOM's edge survives realistic impact but is not statistically significant
For liquid large-caps, realistic impact is well under 1 bp/trade (coeff=100 → 0.0975 bps charged). At that level TSMOM's +22.54% edge is essentially unchanged. However, no significance threshold is met: the best Deflated Sharpe p-value is 0.819450 (coeff=1.0), far above the 0.10 target. The sample (9 OOS periods, 3 symbols, 52 trials) cannot confirm an annualized Sharpe above ~2.3537.
 [STALE — see REGENERATION_PLAN.md]
### 4. Dual and cross-sectional momentum are negative under every impact assumption
Dual (-3.97%) and cross-sectional (-1.84%) remain loss-making at baseline and at capacity; higher impact only worsens them. No strategy's edge survives in a statistically defensible sense.

## Conclusion

The central question — *whether any strategy's edge survives realistic market impact* — is now answerable:
- **At realistic impact for liquid large-caps (<1 bp/trade): TSMOM's edge survives cost-wise (+22.54% → +21.79%), but it is not statistically significant (DSR p=0.819450).** (current; pre-normalization +77% → +74%, DSR p=0.7383)
- **At extreme impact (1000×, ~0.69 bps/trade): TSMOM's edge collapses (+22.54% → +2.88%, Sharpe 0.90 → -0.11).** (current; pre-normalization +77% → +7.5%, Sharpe 1.09 → 0.13) [STALE — see REGENERATION_PLAN.md]
- Running at reported book capacity does not meaningfully charge impact because the strategy's deployed notional is a small fraction of ADV; capital scaling alone cannot make impact a real cost here. [STALE — see REGENERATION_PLAN.md]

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
  --output results_capacity_at_scale/tsmom_coeff100_at_100k
 [STALE — see REGENERATION_PLAN.md]
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  --multi-symbol --panel-pricing book --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate --impact-coefficient 1000.0 \
  --initial-capital 100000 --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --output results_capacity_at_scale/tsmom_coeff1000_at_100k
``` [STALE — see REGENERATION_PLAN.md]

## Constraints honored
- No modifications to `walk_forward.py`, any `test_*`, committed `results/*.json`, or pinned test expectations.
- No commits made; new result directories are untracked, working tree otherwise clean.
- Offline; committed fixtures only; direct foreground `python3` execution.
- No profitability claim: verdicts remain NOT SUPPORTED (all DSR p > 0.10).

## Next task for the next agent

The break-even for TSMOM is now located in the committed sweep: return remains positive through coeff 1000 (+2.8824%), but Sharpe turns negative between coeff 600 (+0.522862) and coeff 800 (−0.105426); no coefficient is significant (all DSR p > 0.10). The earlier bisect follow-up (200, 400, 800) is superseded by the current normalized sweep (coeff200 Sharpe 0.686326 and coeff800 Sharpe −0.105426 verified against committed artifacts).

(End of file)
