# Pre-registration — borrow/funding cost sensitivity for cross-sectional low volatility

Status: FROZEN before any run. Date: 2026-12-30. This file contains no results and must
not be edited after a run except to append a dated completion record.

## 1. Why this study

The cross-sectional low-volatility (CSLV) family now has a fold x lookback
multiplicity-control study (BH-FDR, Bonferroni, Romano-Wolf) on the committed triple
panel, and its honest verdict is NOT SUPPORTED. What it does not yet have is the
cost-realism counterpart that the cross-sectional momentum family has: a borrow/funding
sweep. CSLV is long the lowest-volatility names and short the highest-volatility names,
so its short leg can carry borrow and its gross book can carry funding. The shipped
default is 2 bps commission + 1 bps slippage with zero borrow/funding. Whether that
default is adequate, and whether higher exposure-based costs ever improve net OOS
performance, is a bounded, offline, committed-fixture question.

This is a sensitivity study on the committed sample. It is not evidence about any market,
not a profitability claim, and not a capacity or impact claim.

## 2. Fixed design (frozen before any run)

- Signal: `cross_sectional_low_volatility`, book-priced (`panel_pricing="book"`).
- Panel: committed AAPL / MSFT / GOOGL triple (`assets/example_data/real_market_data/`).
- Lookbacks: `[20, 60, 126]`.
- Quantiles / rebalance: `long_quantile=0.2`, `short_quantile=0.35`, `rebalance_freq="M"`
  (strategy defaults).
- Walk-forward: train 12 / test 12 / step 12 months, 4 chronological folds, identical to
  the multiplicity-control test.
- Base costs: commission 2 bps + slippage 1 bps per trade, plus annualized
  `borrow_cost` on short exposure and `funding_cost` on gross exposure above 1x.
- Borrow/funding ladder (annualized decimals, ascending, mirrors the CSM sweep):
  `(0.0, 0.0)`, `(0.01, 0.01)`, `(0.03, 0.03)`, `(0.05, 0.05)`.
- No default, threshold, grid, fixture, pin, or CLI value is changed.

## 3. What is computed

For each rung:

1. For each fold and each lookback, compute strategy returns with the rung's borrow/funding
   (reusing the multiplicity test's `_build_panel`, `_walk_forward_periods`, and
   `_strategy_and_benchmark_excess`, extended to pass `borrow_cost`/`funding_cost` to the
   book-priced return calculator).
2. Collapse the 3 lookbacks within a fold to one fold return series by equal-weight
   averaging (primary aggregate). The 4 folds are concatenated; they are non-overlapping.
3. Compute annualized Sharpe and total return of the concatenated OOS series, net of all
   costs.
4. Measure drag as `return(rung 0/0) - return(rung)` on the identical fold/lookback setup.
5. Report per-lookback secondary metrics and the engine's own cost breakdown if exposed;
   otherwise the drag in (4) is the reported borrow/funding contribution.

No bootstrap is used in this sweep, so reruns must be deterministic (byte-identical metrics
JSON; any numeric difference above 1e-12 is a failure).

## 4. Pre-registered criteria (applied at every rung)

- **K1 — Non-vacuity.** Sharpe, total return, and positioned-period count are finite and
  positioned periods > 0 at every rung. A NaN or zero-position rung fails K1.
- **K2 — Discriminating power.** At least one rung has nonzero measured borrow/funding drag
  (equivalently, at least one period with short exposure or gross exposure > 1x). If every
  rung has zero drag, the sweep is **NOT DISCRIMINATING**, not SUPPORTED: a flat ladder
  cannot test the cost-realism claim.
- **K3 — Directional non-improvement.** Sharpe and total return are non-increasing as
  borrow/funding rise (tolerance 1e-12). Higher cost must never improve net OOS performance.
- **K4 — Advertised-level sign.** At the base rung (0 borrow / 0 funding, 2 bps / 1 bps),
  Sharpe > 0 and total return > 0. This is a falsification-style sign check, not a
  profitability or robustness claim.

## 5. Decision rules

- **SUPPORTED** iff K1, K2, K3, and K4 all pass at every rung. The claim tested is:
  "higher borrow/funding never improves net OOS performance, the sweep actually bites, and
  the advertised-cost run is net positive."
- **NOT SUPPORTED** iff K2 passes but any of K1/K3/K4 fails at some rung; report the first
  failing rung and criterion. This is a recorded falsification outcome, not an error and
  not a reason to tune anything.
- **NOT DISCRIMINATING** iff K2 fails (zero drag at every rung). Report K1/K3/K4 anyway,
  label the sweep non-discriminating, and do not describe the flat result as evidence of
  cost robustness.

A NOT SUPPORTED or NOT DISCRIMINATING outcome is a result. It is not suppressed and not
converted to SUPPORTED by changing the ladder, thresholds, or fixtures.

## 6. Known limitations (pre-registered, not discovered after the fact)

- Three assets is a thin cross-section; borrow/funding behavior on 3 names need not
  generalize. The sweep is a mechanics/robustness check, not a universe estimate.
- If the CSLV book is effectively net-flat or never shorts in the test folds, K2 will fail;
  that is the expected way this study can be non-discriminating, and it will be reported as
  such rather than silently passing.
- Per-rung multiplicity/bootstrap re-testing is out of scope (a separate pre-registration
  would be required). This sweep changes cost exposure, not the lookback/fold family.
- No impact/market-model coefficient is swept here; that is a separate study.

## 7. Deliverables (next agent)

1. This pre-registration (already frozen).
2. `run_cslv_borrow_funding_cost_sweep.py` implementing §3–§5, writing only to
   `results/cslv_borrow_funding_cost_sweep/` (`record.json`, `summary.md`), never to
   `results/2026_oos/*` or any committed artifact.
3. A guard test mirroring
   `test_cross_sectional_momentum_borrow_funding_cost_sweep_real_triple_aapl_msft_googl.py`,
   adding K2 (non-discrimination) and K3 (monotonicity) checks and a no-vacuity check.
4. A fresh gate manifest row for the new guard (e.g. `results/gate_serial_450/`).
5. A completion record with the measured rungs, K1–K4 statuses, the verdict label, and
   reproduction commands. No commit unless explicitly authorized.

## 8. Verification commands (for the implementing agent)

```
/tmp/quant_venv/bin/python run_cslv_borrow_funding_cost_sweep.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py \
  -q -p no:cacheprovider --tb=short
git diff --check
git status --short
```

Expected invariants independent of the outcome: ladder is ascending and starts at
`(0,0)`; every rung has finite metrics and >0 positioned periods; K3 holds by construction
of the cost model unless a bug exists; a rerun reproduces the metrics JSON; the new guard
passes; no tracked fixture/metric/threshold/grid/pin/CLI default is modified.

## 9. Standing constraints

Offline, committed fixtures only; no live network; no new data. Carry sourcing remains
blocked offline. Held-out remains gated. V69/V70 remain frozen/authorization-gated.