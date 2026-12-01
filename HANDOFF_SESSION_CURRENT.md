# Handoff — Session — Capacity/impact-as-real-cost sweep completed

## Prior assignment executed
Re-measured capacity with impact as a **real cost** (not measurement-only) for all three panel strategies (cross-sectional momentum, dual momentum, time-series momentum) under `--panel-pricing book` with two configurations:
1. `--max-impact 0.0005` (5 bps capacity-aware position scaling)
2. `--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'` (regime-dependent impact for capacity measurement)

## What changed
- **New durable artifacts** under `skills/quantitative-backtesting/results_capacity_impact_cost/`:
  - 6 run directories (3 strategies × 2 configs) with full walk-forward artifacts.
  - `README.md` — method, comparison tables, key findings, reproduction commands, next task.

## Verified (exact numbers, coeff=1.0, book pricing, triple_panel AAPL/GOOGL/MSFT)

### Returns/Sharpe: UNCHANGED from measurement-only baseline
| Strategy | Baseline | max-impact 5bps | regime-impact |
|----------|---------:|----------------:|--------------:|
| time_series_momentum | +77.20% / +1.0883 / 0.2617 | +77.20% / +1.0883 / 0.2617 | +77.21% / +1.0884 / 0.2619 |
| dual_momentum | -3.97% / -0.3519 / 0.0006 | -3.97% / -0.3519 / 0.0006 | -3.97% / -0.3518 / 0.0006 |
| cross_sectional_momentum | -1.84% / -1.4631 / 0.0000 | -1.84% / -1.4631 / 0.0000 | -1.84% / -1.4628 / 0.0000 |

### Capacity: CHANGED for regime-impact only
| Strategy | Baseline book cap | max-impact 5bps | regime-impact book cap |
|----------|------------------:|----------------:|----------------------:|
| time_series_momentum | $3,182,491 | $3,182,491 | $3,894,114 |
| dual_momentum | $4,989,708 | $4,989,708 | $6,105,434 |
| cross_sectional_momentum | $11,200,065 | $11,200,065 | $13,704,463 |

- `--max-impact 0.0005` was **not binding** at $100K capital (actual impact ~0.003 bps vs 5 bps threshold).
- `--regime-impact-coefficients` increases capacity (lower bull_low coefficient) but **does not charge impact as a cost** — returns unchanged.

## What remains unresolved
- **Impact never charged as a real cost** at default $100K capital. The central question — *whether any strategy's edge survives realistic impact* — is unanswered because neither flag binds at this capital level.
- **Baseline pricing inconsistency** persists: cross-sectional baseline in `results/` uses `net-exposure` (+0.536 Sharpe) while this sweep uses `book` (-1.4631 Sharpe) for all three.
- Small sample (9 OOS periods, 3 symbols); no strategy has significant Deflated Sharpe (all p>0.10).

## Approaches already failed / cautions (do not repeat)
- `--max-impact` only scales positions if estimated impact exceeds threshold. At $100K, it never does. Do not expect return changes unless running at/near capacity.
- `--regime-impact-coefficients` affects capacity *measurement only*, not the cost model. Returns are invariant.
- `background_process` runs in separate FS namespace — use foreground `python3`.
- Clean working tree: new result dirs are untracked; do not commit them unless explicitly asked.

## One precise next task for the next agent
**Run the three strategies AT their reported book capacity** (or with a higher `impact_coefficient`) so that market impact is actually charged as a cost, and measure net-of-impact OOS returns. Concretely:

1. Re-run with `--initial-capital` set to each strategy's book capacity:
   - TSMOM: `--initial-capital 3182491`
   - Dual: `--initial-capital 4989708`
   - Cross-sectional: `--initial-capital 11200065`
   Keep `--impact-coefficient 1.0 --max-impact 0.0005 --panel-pricing book`.

2. Alternatively, run at $100K with a higher `impact_coefficient` (e.g., 10.0 or 100.0) to model worse liquidity.

3. Record OOS return/Sharpe/DSR and state whether TSMOM's +77% edge survives. Write results to a new `results_capacity_at_scale/` dir; do not change defaults or pinned tests; keep a clean working tree.

Evidence: `results_capacity_impact_cost/README.md` and the six run directories.

(End of file)