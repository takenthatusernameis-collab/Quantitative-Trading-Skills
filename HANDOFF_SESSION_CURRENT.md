# Handoff — CURRENT: cross-asset TSMOM impact sensitivity completed; next task is a backtest-impact-isolation check

## What changed
- Fixed a deterministic blocker in
  `skills/quantitative-backtesting/examples/cross_asset_tsmom_impact_sensitivity.py:584`:
  `_run_grid` now computes the committed-base walk-forward once per class and
  passes it into `_run_arm` (the prior code omitted the required `wf` argument,
  so every arm-run raised `TypeError`).
- Ran the full pre-registered 9-arm x 3-class grid (27 arm-runs) and generated
  `results/cross_asset_tsmom_impact_sensitivity/record.json` + `summary.md`.
- Added
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_sensitivity_artifacts_regression.py`
  (6 tests): pins the grid/parameters, all 27 arm metrics, A5 reproduction of
  the committed base JSON, recomputed criteria, monotonicity, the locked
  participation sweep, and byte-for-byte CLI reproducibility.
- Added gate evidence `results/gate_serial_452/{manifest.tsv,SUMMARY.md,junit/gate452.xml}`.
- No committed result JSON, threshold, grid, fixture, engine, or CLI default was modified.

## What was actually verified
- New sensitivity guard: **6 passed** (standalone 81.45s; 80.772s inside the combined gate).
- Relevant guard set: **116 passed**, 0 failed/errors/skipped, 155.545s across 12 files
  (new guard 6, base capacity guard 5, held-out/benchmark guards 67, commodity/capacity/2026 OOS guards 38).
- Independent full re-run into `/tmp`: `record.json` and `summary.md` **byte-identical**.
- A5 baseline reproduction: `c1_baseline_reproduces_base_json == True` for all three classes;
  A5 metrics equal `results/cross_asset_tsmom_capacity_hypothesis.json` exactly.
- Monotonicity: 12 adjacent pairs per class, all valid; impact binds in every arm; no arm would support.
- `git diff --check` exit 0.

## Result (pre-registered decision rule)
Overall **ROBUST**, `overall_first_failure = None`. All three classes ROBUST:
A5 reproduces the committed JSON, impact binds every arm, no arm would support, and
monotonicity holds. Committed verdict remains **NOT SUPPORTED**; a ROBUST capacity
label is not profitability, capacity-threshold adequacy, or production readiness.

## Unresolved / open
- The sensitivity deliberately held the walk-forward backtest at the committed base
  impact parameters to isolate the capacity estimate. That isolation assumption is
  not itself tested.
- Capacity-threshold adequacy is out of scope by pre-registration; no held-out
  evaluation, no new data, no profitability/production claim.

## One precise next task (next agent)
**Pre-register, then run, a full backtest-impact-isolation sensitivity** for the same
three panels and 9 impact arms (0.05/0.10/0.20 coefficient x 3/5/10 bps max impact),
but this time recompute the walk-forward and book capacity at each arm's impact
parameters (rather than holding the backtest fixed), then compare against the
completed fixed-backtest record.

1. Before any run, write and freeze a new pre-registration (e.g.
   `PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md`) with the arm grid,
   classes, cost/borrow/funding/participation parameters, the comparison metrics
   (OOS Sharpe, final/oos_min book capacity, committed criteria), pre-registered
   tolerances/decision rule, and the A5 base-reproduction contract. Do not measure
   first and tune later.
2. Implement a runner that reuses
   `skills/quantitative-backtesting/examples/cross_asset_tsmom_impact_sensitivity.py`
   helpers (`_run_tsmom_walkforward`, `_estimate_capacity_for_period`,
   `_run_participation_sweep`) or the engine directly, with the walk-forward run per
   arm at that arm's impact parameters. Write only under a new
   `results/cross_asset_tsmom_backtest_impact_isolation/` (record.json + summary.md);
   do not modify the committed base JSON or the completed sensitivity record.
3. Pre-commit the decision rule, e.g. overall ISOLATION ROBUST only if A5 reproduces
   the committed base JSON, every arm's OOS Sharpe/book capacity/criteria match the
   fixed-backtest record within pre-registered tolerances, and the capacity ROBUST
   label still holds; otherwise report SENSITIVE with the first failure. Do not
   retroactively change the committed NOT SUPPORTED verdict.
4. Add a guard pinning the isolation comparison, A5 base reproduction, the grid/params,
   recomputed criteria, and CLI byte-for-byte reproducibility in a temp cwd.
5. Verify: runner re-run matches committed output; new guard passes; the existing
   sensitivity guard and guard sets 1/2 still pass; `git diff --check` exit 0;
   `git status --short` shows only intended new/modified files. Record the measured
   comparison, any first failure, and the ISOLATION ROBUST/SENSITIVE label. Do not
   commit unless explicitly authorized.

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no change to committed verdicts or artifacts;
P2/P3 outcomes are results, not errors; do not tune tolerances/grid after seeing results.

Evidence/constraints: committed base JSON is bit-reproducible in ~13s; the fixed
backtest sensitivity is byte-reproducible in ~81s; the new guard is 6 tests/81s.

## Approaches already failed / avoided
- The first runner execution failed with `TypeError: _run_arm() missing 1 required
  positional argument: 'wf'`; fixed by computing the fixed-base walk-forward once per
  class. The identical call was not retried unchanged after the failure.
- No re-measurement to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults; no commits (not authorized).