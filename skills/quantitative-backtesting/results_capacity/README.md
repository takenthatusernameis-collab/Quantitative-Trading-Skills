# Capacity / Market-Impact Sensitivity — Three Panel Strategies

Durable artifact for the task assigned in the prior handoff: *run capacity/impact
sensitivity sweeps for all three strategies with `impact_coefficient > 0` to obtain
market-impact participation measurements and capacity estimates.*

All numbers below were produced in this session and are reproducible from the
commands at the bottom. Nothing here is a profitability claim: **impact is
measurement-only** in this model (it does not reduce returns), so the capacity
figures are *reported bounds*, not a return drag.

## Data & method (identical for all three strategies)

- Data: `assets/example_data/real_market_data/triple_panel.csv`
  (AAPL / GOOGL / MSFT, 1507 daily bars each, 2020-01-02 .. 2025-07-02).
- Walk-forward: `--multi-symbol --panel-pricing book --train-months 12
  --test-months 6 --step-months 6 --commission 0.0002 --slippage 0.0001
  --adv-window 20 --deflate` (9 OOS periods).
- Param grids (unchanged from the baseline configs):
  - cross_sectional_momentum: `{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}`
  - dual_momentum: `{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}`
  - time_series_momentum: `{"lookback":[20,60,120],"allow_short":[true,false]}`
- `--impact-coefficient` swept over `0.5, 1.0, 2.0, 5.0`. Each point is an
  independent full walk-forward run (per-coefficient summaries in
  `capacity_sensitivity.json`; the coeff=1.0 run is kept in full under
  `<strategy>/`).

## Headline capacity at impact_coefficient = 1.0 (book pricing)

| Strategy | Book capacity | Worst OOS window | Basket (impact-only) | Participation | OOS return | OOS Sharpe | Deflated Sharpe |
|----------|--------------:|-----------------:|---------------------:|--------------:|-----------:|-----------:|----------------:|
| cross_sectional_momentum | $11,200,065 | $2,983,344 | $14,609,278 | 98.2% | -1.84% | -1.4631 | 0.0000 |
| dual_momentum            |  $4,989,708 | $1,761,972 | $14,609,278 | 33.3% | -3.97% | -0.3519 | 0.0006 |
| time_series_momentum     |  $9,547,472 | $4,056,402 | $14,609,278 | 74.8% | +22.5385% | +0.898909 | 0.180550 | (current — pre-normalization was +77.20% / 1.0883 / $3,182,491; see note below) [STALE — see REGENERATION_PLAN.md]

> **Current vs historical (normalization).** The committed `results_capacity/time_series_momentum/` artifact was re-normalized to gross book exposure 1.0 (per-period max gross_book 0.157203), so TSMOM's headline figures changed from the pre-normalization +77.20% / Sharpe 1.0883 / book capacity $3,182,491 to the current +22.5385% / Sharpe 0.898909 / book capacity $9,547,472 (worst window $4,056,402; DSR 0.180550, p=0.819450; min detectable Sharpe ~2.3537). CSMOM and dual momentum are unchanged because they already ran at ~1× gross exposure. The basket impact-only capacity ($14.61M) and participation (74.8%) are unaffected. The c=1.0 capacity row now reads $19,094,944 / $9,547,472 / $4,773,736 / $1,909,494 across c = 0.5/1/2/5, matching `results_capacity/capacity_sensitivity.json`. All remaining figures below reflect the current committed artifacts.

- **Book capacity** = equity level at which the strategy's *own* rebalances reach
  the impact threshold (the binding, strategy-specific number).
- **Worst OOS window** = minimum book capacity across the 9 out-of-sample windows
  (the liquidity that actually bound the strategy).
- **Basket (impact-only)** is identical across strategies ($14.61M) because it
  assumes an equal-weight 1/n basket and depends only on ADV, not on the
  strategy's actual trade sizes.
- `cost_drag = 0` for all three because borrow/funding costs are 0 in this run.

## Capacity scales as 1 / impact_coefficient (verified)

Book capacity is inversely proportional to the assumed impact coefficient, so the
table above is a lookup: halve the assumed coefficient → double the capacity.

| Strategy | c=0.5 | c=1.0 | c=2.0 | c=5.0 |
|----------|------:|------:|------:|------:|
| cross_sectional_momentum | 22,400,130 | 11,200,065 | 5,600,032 | 2,240,013 | [STALE — see REGENERATION_PLAN.md]
| dual_momentum            |  9,979,415 |  4,989,708 | 2,494,854 |   997,942 |
| time_series_momentum     | 19,094,944 |  9,547,472 | 4,773,736 | 1,909,494 | (current — pre-normalization $3,182,491 at c=1.0; see note below)

## Cross-strategy reading (capacity is not profitability)

- Only **time_series_momentum** has a positive OOS return, at $9,547,472 book capacity (worst window $4,056,402) — dual momentum runs at lower capacity ($4,989,708), so capacity alone does not imply edge.
- **cross_sectional_momentum** has the **highest** book capacity ($11.2M) but a
  negative OOS return under book pricing. High capacity alone does not imply edge.
- **dual_momentum** sits in between on capacity ($4.99M) with a negative return.
- Participation (fraction of the 3 names actually trading per period) is highest
  for cross-sectional (98.2%) and lowest for dual momentum (33.3%); TSMOM 74.8%.

## Bug fixed this session (blocker for this task)

`_print_capacity()` in `scripts/walk_forward.py` crashed with
`TypeError: unsupported format string passed to dict.__format__` whenever
`impact_coefficient > 0` under `--panel-pricing book`. The summary-level
`capacity` is a **dict** (`impact_capacity`, `participation_capacity`,
`cost_adjusted_capacity`, `cost_drag`, `holding_period_years`) in the walk-forward
path, but the printer formatted it as a float. The crash aborted the run *after*
the capacity was computed but *before* the summary JSON was written, so no
capacity artifact could be saved. Impact = 0 skipped the branch (capacity was
`None`) which is why the baseline runs never hit it.

Fix: `_print_capacity` now handles the dict form (prints cost-adjusted, impact-only
and participation-capacity lines) and keeps the legacy float path unchanged.
No test pinned the printed string; the capacity-focused suites still pass
(`test_panel_reference_pinned.py`, the two `*_capacity_*_real_triple_*` files,
and `test_walk_forward.py -k "capacity or impact or print"`: 78 passed).

## Baseline pricing inconsistency found (methodological note)

The three committed baseline result dirs are **not** on a common pricing
convention:

- `results/` (cross_sectional_momentum): `panel_pricing = net-exposure`
  (OOS Sharpe +0.536, return +25.8% — reproduced exactly this session).
- `results_dual_momentum/`: `panel_pricing = book` (Sharpe -0.352, return -3.97%).
- `results_tsmom/`: `panel_pricing = book` (Sharpe +0.899237, return +22.5460%).

This capacity sweep uses **book for all three** so the capacity comparison is
apples-to-apples. Under book pricing cross-sectional momentum is -1.84% / -1.4631,
not the +0.536 net-exposure figure. Any cross-strategy comparison that mixes the
committed baselines is comparing two different pricing conventions.

## Caveats / unresolved

- **Small sample**: 9 OOS periods, 3 symbols, test windows 2021-2025. Capacity
  estimates inherit this sampling uncertainty; the worst-window figure is a
  single-period minimum, not a confidence bound.
- **Impact is measurement-only here** (returns invariant to the coefficient:
  c=0.0 and c=1.0 matched to 4 decimals). To model impact as a *real* cost,
  re-run with `--max-impact` (capacity-aware position scaling) or
  `--regime-impact-coefficients` (regime-dependent impact). Neither was done here.
- **Absolute capacity depends on the assumed coefficient and on ADV** of the
  traded universe (triple_panel volumes). The $ figures are "at coefficient 1.0".
- **Deflated Sharpe is not significant** for any strategy (all p > 0.10); TSMOM's
  positive return remains unconfirmable at this sample size (min detectable Sharpe
  ~2.3537 > plausibility bound 2.0), consistent with the prior handoff.

## Reproduction

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 \
  --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
# one strategy, one coefficient (writes full artifacts incl. capacity):
python3 scripts/walk_forward.py walk-forward --data "$DATA" \
  --strategy time_series_momentum $COMMON \
  --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 --output results_capacity/time_series_momentum
# capacity_sensitivity.json aggregates coeffs 0.5/1/2/5 for all three strategies.
```

## Next task for the next agent

Model impact as a **real cost** (not measurement-only) and re-measure capacity:
re-run the three strategies with `--max-impact 0.0005` (5 bps) and/or
`--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'` under
`--panel-pricing book`, then compare the *net-of-impact* OOS Sharpe/return against
the measurement-only baseline above. This tells us whether any strategy's edge
survives realistic impact, which the current measurement-only runs cannot answer.
Do not change defaults or pinned tests; preserve a clean working tree.