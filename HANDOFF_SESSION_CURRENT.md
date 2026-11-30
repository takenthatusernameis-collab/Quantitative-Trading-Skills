# Handoff — Session Current — Capacity/impact sweep done; `_print_capacity` crash fixed

## Prior assignment executed
Ran the capacity / market-impact sensitivity sweep assigned by the previous
handoff for all three panel strategies (cross-sectional momentum, dual momentum,
time-series momentum) under `--panel-pricing book` with
`--impact-coefficient {0.5,1.0,2.0,5.0}`. Captured capacity, worst-OOS-window
capacity, participation, and return/Sharpe/DSR per point.

## What changed
- **Fixed a deterministic crash** in `_print_capacity()` (`scripts/walk_forward.py`):
  `TypeError: unsupported format string passed to dict.__format__` whenever
  `impact_coefficient > 0` under `--panel-pricing book`. The summary-level
  `capacity` is a dict in the walk-forward path, but the printer formatted it as a
  float; the crash aborted the run *before* the summary JSON was written. Now
  handles the dict (cost-adjusted / impact-only / participation lines); legacy
  float path unchanged. Impact=0 skipped the branch, which is why baselines never
  hit it.
- **New durable artifacts** under `skills/quantitative-backtesting/results_capacity/`:
  - `capacity_sensitivity.json` — capacity vs coefficient for all 3 strategies.
  - `<strategy>/` — full coeff=1.0 book run artifacts (3 dirs).
  - `README.md` — method, tables, bug note, baseline-pricing inconsistency, caveats,
    reproduction commands, next task.

## Verified (exact numbers, coeff=1.0, book pricing, triple_panel AAPL/GOOGL/MSFT)
| Strategy | Book capacity | Worst OOS window | Basket(impact) | Participation | OOS ret | Sharpe | DSR |
|----------|--------------:|-----------------:|---------------:|--------------:|--------:|-------:|----:|
| cross_sectional_momentum | $11,200,065 | $2,983,344 | $14,609,278 | 98.2% | -1.84% | -1.4631 | 0.0000 |
| dual_momentum            |  $4,989,708 | $1,761,972 | $14,609,278 | 33.3% | -3.97% | -0.3519 | 0.0006 |
| time_series_momentum     |  $3,182,491 | $1,352,134 | $14,609,278 | 74.8% | +77.20% | +1.0883 | 0.2617 |
- Capacity scales exactly as 1/coefficient (verified: 22.4M→11.2M→5.6M→2.24M etc.).
- Impact is **measurement-only**: c=0.0 vs c=1.0 returns matched to 4 decimals.
- Baseline reproduced exactly: tsmom book (1.0886/77.23%), dual book (-0.3519/-3.97%),
  cross-sectional **net-exposure** (0.536/25.8%).
- Tests: `test_panel_reference_pinned.py` + both `*_capacity_*_real_triple_*` files
  (5 passed) and `test_walk_forward.py -k "capacity or impact or print"` (78 passed).
  Warnings seen are pre-existing (symmetric-quantile flat-signal), unrelated to fix.

## What remains unresolved
- **Baseline pricing inconsistency**: committed `results/` (cross-sectional) is
  `net-exposure` while `results_dual_momentum/` and `results_tsmom/` are `book`.
  The three baselines are NOT on a common convention; cross-sectional under book is
  -1.84%/-1.4631, not +0.536. Any cross-strategy comparison mixing them is invalid.
- **Impact never charged**: returns are impact-invariant, so these are capacity
  *bounds*, not net-of-impact performance. Whether any edge survives real impact is
  still unanswered.
- Small sample (9 OOS periods, 3 symbols); worst-window capacity is a 1-period min,
  not a confidence bound. No strategy has significant Deflated Sharpe (all p>0.10).

## Approaches already failed / cautions (do not repeat)
- Do NOT use the built-in `--impact-coefficients` sweep for capacity: it writes
  `walk_forward_impact_sweep.json` with only return/Sharpe/DSR/resolution — it
  drops the capacity fields. Use individual single-coefficient runs (as done here).
- `--panel-pricing book` is REQUIRED to match the tsmom/dual baselines and to get
  book-based capacity; default `net-exposure` gives `capacity_book = None`.
- `background_process` runs in a separate FS namespace — run foreground `python3`.
- Impact is measurement-only by default; `--max-impact` / `--regime-impact-coefficients`
  are needed to make it a real cost.

## One precise next task for the next agent
**Re-measure capacity with impact as a REAL cost** (not measurement-only) and
compare net-of-impact performance to the baseline above. Concretely, under
`--panel-pricing book` and the same data/windows/costs, re-run all three strategies
with (a) `--max-impact 0.0005` (5 bps capacity-aware scaling) and (b)
`--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'`; record OOS
return/Sharpe/DSR and the (now cost-reduced) capacity, and state whether any
strategy's edge survives realistic impact. Write results to a new
`results_capacity_impact_cost/` dir; do not change defaults or pinned tests; keep a
clean working tree. Evidence: `results_capacity/README.md` and
`results_capacity/capacity_sensitivity.json`.

(End of file)