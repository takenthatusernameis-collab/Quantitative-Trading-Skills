# Handoff — session 452: cross-asset TSMOM impact-model sensitivity executed and guarded (ROBUST)

## What changed

- Fixed a deterministic runner defect in
  `skills/quantitative-backtesting/examples/cross_asset_tsmom_impact_sensitivity.py:584`:
  `_run_grid` now computes the committed-base walk-forward once per class and passes
  it to `_run_arm`. Previously `_run_arm` was called without the required `wf`
  argument, so every arm-run raised `TypeError`.
- Ran the full pre-registered grid: 9 impact arms x 3 asset classes = 27 arm-runs,
  each with a 5-level participation sweep (5/10/15/20%).
- Generated:
  - `results/cross_asset_tsmom_impact_sensitivity/record.json` (338,391 bytes)
  - `results/cross_asset_tsmom_impact_sensitivity/summary.md` (11,439 bytes)
- Added
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_sensitivity_artifacts_regression.py`
  (6 tests, 81.45s standalone).
- Added gate evidence `results/gate_serial_452/` (`manifest.tsv`, `SUMMARY.md`,
  `junit/gate452.xml`).
- No committed result JSON, threshold, grid, fixture, engine, example default, or
  CLI default was modified. No commit was made (no commit authorization).

## What was actually verified

| Check | Result | Time |
|---|---|---|
| New sensitivity guard (standalone) | 6 passed, 0 failed/errors/skipped | 81.45s |
| New sensitivity guard (combined gate) | 6 passed | 80.772s |
| Cross-asset capacity base-artifact guard | 5 passed | 13.237s |
| Guard set 1 (2025 held-out SMA, held-out durable verdicts, held-out training precondition, benchmark alpha sign) | 67 passed | 0.882s |
| Guard set 2 (commodity fold3 pin, commodity fold3 only, 2 capacity regressions, 2026 OOS impact, 2026 OOS SMA) | 38 passed | 59.812s |
| Combined gate (12 files) | 116 passed, 0 failed/errors/skipped | 155.545s |
| Independent full re-run into `/tmp` | `record.json` and `summary.md` byte-identical (`cmp` rc=0) | — |
| A5 base reproduction | `c1_baseline_reproduces_base_json == True` and exact metric equality for all three classes | — |
| Monotonicity | 12 adjacent pairs per class; non-increasing in coefficient, non-decreasing in max impact | — |
| `git diff --check` | exit 0 | — |

JUnit: 116 tests, 0 failures, 0 errors, 0 skipped.

## Result (pre-registered decision rule)

Overall verdict: **ROBUST**; `overall_first_failure = None`.

Per class, all four checks pass: A5 reproduces the committed JSON; impact binds in
every arm; no arm would support the hypothesis; monotonicity holds. Committed
`NOT SUPPORTED` is unchanged.

Representative A5 base values (exact reproduction):

| Class | final capacity | oos_min capacity | binding | trend | book final / book oos_min |
|---|---|---|---|---|---|
| sector_etf | 18,944,128.66339919 | 11,040,227.833068822 | XLB | 0.7904602608446366 | 17,743,166.508083723 / 4,498,262.74579525 |
| index_etf | 9,848,204.526100246 | 9,333,752.540032282 | VNQ | 0.6916010905697475 | 30,270,154.404035572 / 5,727,831.299454117 |
| largecap | 79,523,076.40587622 | 28,619,168.707373656 | PG | 0.6026379112281315 | 56,258,625.74301147 / 14,629,562.288227078 |

Grid extremes:

- Tightest arm A7 (0.20 / 3 bps): sector final $5,683,238.60, oos_min
  $3,312,068.35; index final $2,954,461.36, oos_min $2,800,125.76; largecap final
  $23,856,922.92, oos_min $8,585,750.61.
- Loosest 10 bps max-impact arms: sector A3/A6/A9 final $75,776,514.65 /
  $37,888,257.33 / $18,944,128.66; index A3/A6/A9 $39,392,818.10 /
  $19,696,409.05 / $9,848,204.53; largecap A3/A6/A9 $318,092,305.62 /
  $159,046,152.81 / $79,523,076.41.
- No arm clears all five committed criteria (`c8_would_support_all_five` false
  everywhere). Largecap A3/A6/A9 exceed the $100M final threshold, but the
  book-based/oos_min criteria still fail; sector/index remain below their absolute
  thresholds even at 10 bps.

Scientific status: capacity/liquidity robustness only. No held-out evaluation
(`QUANT_ALLOW_HELDOUT` unset), no new data, no carry proxy or fabricated data, no
V-number. A ROBUST capacity label is not a profitability, capacity-threshold-
adequacy, or production-readiness result.

## Unresolved / open

- The sensitivity holds the walk-forward backtest at the committed base impact
  parameters, so the isolation assumption is not tested.
- Capacity-threshold adequacy is out of scope by pre-registration.
- No commit was made.

## One precise next task (next agent)

**Pre-register, then run, a full backtest-impact-isolation sensitivity** for the
same three panels and 9 impact arms, recomputing the walk-forward and book capacity
at each arm's impact parameters instead of holding the backtest fixed, then compare
against the completed fixed-backtest record.

1. Before any run, write and freeze a new pre-registration (e.g.
   `PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md`) with the arm
   grid, classes, cost/borrow/funding/participation parameters, comparison metrics
   (OOS Sharpe, final/oos_min book capacity, committed criteria), pre-registered
   tolerances/decision rule, and the A5 base-reproduction contract. Do not measure
   first and tune later.
2. Implement a runner reusing the sensitivity example's helpers
   (`_run_tsmom_walkforward`, `_estimate_capacity_for_period`,
   `_run_participation_sweep`) or the engine directly, with the walk-forward run per
   arm at that arm's impact parameters. Write only under a new
   `results/cross_asset_tsmom_backtest_impact_isolation/` (record.json + summary.md);
   do not modify the committed base JSON or the completed sensitivity record.
3. Pre-commit the decision rule, e.g. overall ISOLATION ROBUST only if A5 reproduces
   the committed base JSON, every arm's OOS Sharpe/book capacity/criteria match the
   fixed-backtest record within pre-registered tolerances, and the capacity ROBUST
   label still holds; otherwise report SENSITIVE with the first failure. Do not
   retroactively change the committed NOT SUPPORTED verdict.
4. Add a guard pinning the isolation comparison, A5 base reproduction, grid/params,
   recomputed criteria, and CLI byte-for-byte reproducibility in a temp cwd.
5. Verify: runner re-run matches committed output; new guard passes; existing
   sensitivity guard and guard sets 1/2 still pass; `git diff --check` exit 0;
   `git status --short` shows only intended new/modified files. Record the measured
   comparison, any first failure, and the ISOLATION ROBUST/SENSITIVE label. Do not
   commit unless explicitly authorized.

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no change to committed verdicts/artifacts; P2/P3
outcomes are results, not errors; do not tune tolerances/grid after seeing results.

Evidence/constraints: committed base JSON is bit-reproducible in ~13s; the fixed
backtest sensitivity is byte-reproducible in ~81s; the new guard is 6 tests/81s.

## Approaches already failed / avoided

- The first runner execution failed with `TypeError: _run_arm() missing 1 required
  positional argument: 'wf'`; fixed by computing the fixed-base walk-forward once
  per class. The identical call was not retried unchanged after the failure.
- No re-measurement to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults; no commits (not authorized).