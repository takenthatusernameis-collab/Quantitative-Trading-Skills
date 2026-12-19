# Handoff — Session 309: fixed-selection diagnostic defect found and corrected; resolution_floor disposition closed

**Date:** 2026-12-19
**Status:** The task assigned in `HANDOFF_SESSION_308.md` (decide the final
disposition of the `resolution_floor/` measurements) is complete. In addition,
verification of the previously committed fixed-selection diagnostic (`df8dace3`)
found and corrected a real framework defect that had contaminated every
"fixed" row. No locked result, threshold, pin, fixture, CLI default, or
64/64 chain artifact was changed. All changes are uncommitted (standing
constraint: no commits unless explicitly asked). Working tree is dirty by
design; do not revert `skills/quantitative-backtesting/scripts/walk_forward.py`.

## What changed

1. **Fixed-selection diagnostic defect found and fixed.**
   - The original diagnostic passed per-period parameters via
     `fixed_params_per_period`, but `walk_forward.py` had a separate fixed-params
     code path that produced different test returns than the grid search for
     identical parameters. Concrete pre-fix evidence (futures, 0.00):
     free Sharpe `0.40328169456269536` / 6 of 6 periods with position vs fixed
     Sharpe `0.3873448405180377` / 5 of 6, with identical per-period params
     `[63,63,126,126,126,126]`.
   - `skills/quantitative-backtesting/scripts/walk_forward.py` now routes a
     pinned combination through the same grid-search code path (single-element
     combo iterator), including flat/degenerate guards, deflation trial
     tracking, and test-return computation. The divergent branch was removed.
   - `audit_fixed_selection_all_classes.py` now asserts that the fixed 0.00 run
     reproduces the free 0.00 run exactly on eight fields
     (`_assert_fixed_baseline_matches_free`) and records
     `fixed_baseline_matches_free` per class.
   - `results/fixed_selection_all_classes.json` was regenerated with the
     corrected path. Commodity fixed Sharpe is now
     `[-0.283425, -0.319151, -0.390592, -0.462018]` (monotone); the five
     selection-stable classes have fixed == free exactly. The classification
     is unchanged: commodity c1 flips false→true under frozen selection; all
     other classes robust; c2 robust everywhere; no significance claim.
   - New `test_root_fixed_selection_all_classes.py` (5 guards) encodes the
     baseline equivalence, the commodity flip, other-class robustness, c2/no
     significance, and the locked grid/pre-registration sha.
   - `FIXED_SELECTION_ALL_CLASSES.md` documents the defect, the patch, the
     corrected table, classification, limitations, and reproduction.

2. **Resolution_floor disposition closed** in
   `RESOLUTION_FLOOR_DISPOSITION.md`: committed October artifacts remain the
   historical reference; HEAD recaptures are the current measurement; no
   regeneration/overwrite. The note also corrects the record that
   `deflated_alpha_ratio` had "0 changed lines": its estimator formula is
   identical, but an input-validation guard was added (did not trigger in the
   capture). Capture-script and measure-script changes are metadata/bps-only
   and do not affect the capture grids. Environment (python 3.12.3/numpy 2.5.4/
   pandas 3.1.0 → 3.14.4/2.5.5/3.1.2) remains the residual candidate; the
   note states the limitation and the re-run that would isolate it.

## What was actually verified (evidence)

- **Defect reproduced before the fix:** futures 0.00 free vs fixed with
  identical params — Sharpe `0.40328169456269536` vs `0.3873448405180377`,
  positions `6/6` vs `5/6`.
- **Patch verified:** after the patch, futures 0.00 fixed == free exactly on
  Sharpe, total return, per-period params, position counts, PIT status, and
  exposure counts; all six classes pass the new baseline guard.
- **Determinism:** a second full run to `/tmp/fs_all_fixed2.json` is identical
  to the committed JSON excluding per-row `elapsed_s`.
- **New tests:** `test_root_fixed_selection_all_classes.py` → **5 passed**.
- **Core walk-forward regression after the framework patch:**
  `test_walk_forward.py`, `test_walk_forward_benchmark_common_window.py`,
  `test_walk_forward_cold_start_dilution.py`,
  `test_point_in_time_strict_cli_walk_forward.py` → **306 passed** (483
  pre-existing warnings, unchanged in kind).
- **Focused reporting/strict JSON:** `test_capacity_frontier_reporting.py` +
  `test_committed_json_artifacts_strict.py` + the new test → **26 passed** in
  1.02 s.
- **Artifact validity:** `results/fixed_selection_all_classes.json` is strict
  JSON (no `Infinity`/`NaN`) and all floats are finite; `git diff --check` clean.
- **Classification (corrected):** commodity free Sharpe
  `[-0.283425, -0.275137, -0.343533, -0.411919]`; fixed
  `[-0.283425, -0.319151, -0.390592, -0.462018]`. The 0.00→0.01 uptick is
  gone under frozen selection. Minimum DSR p across all 48 rows `0.502839`;
  minimum alpha p `0.089973`; no row meets c4/c5.
- **Resolution_floor:** determinism PASS (both HEAD capture pairs byte-identical
  excluding `measured_at_utc`); committed HEAD capture reproduces at current
  HEAD; Oct commits `42e7ebda`/`6415fba1`/`40c48c2b` are ancestors of HEAD;
  estimator formulas identical (with the `deflated_alpha_ratio` guard caveat);
  capture/measure script changes metadata-only. No regeneration performed.

## What remains unresolved

1. **Fold-3-only mechanism** — the all-classes diagnostic freezes all periods.
   A fold-3-only variant would confirm whether the period-index-3 switch alone
   removes the uptick (next task below).
2. **Resolution_floor root cause** — environment drift vs unrecorded
   capture-time working-tree/upstream input difference. The October environment
   (python 3.12.3/numpy 2.5.4/pandas 3.1.0) is not provisioned here; the repo
   flake only provides nodejs. The disposition is made; the causal isolation
   is a secondary follow-up.
3. **Audit report addendum** — a short non-retroactive addendum to
   `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 referencing the corrected
   diagnostic, without altering its historical table. Not done; the standalone
   report is the durable record.
4. **Seven stale TSMOM documentation files** from session 287 still carry
   pre-normalization figures and `[STALE]` markers. Use the normalized 18-directory
   table in `HANDOFF_SESSION_287.md` (c=1 baseline: +22.5385% / Sharpe 0.898909
   / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.
5. **Uncommitted work** — the framework patch, corrected JSON/script, new test,
   and both reports/handoff are uncommitted. Decide whether to commit per the
   project convention; if committing, include the defect-fix message and do not
   revert `walk_forward.py`.

## Approaches already failed / do not repeat

- Do **not** re-run the original fixed-selection diagnostic and expect the old
  "fixed" numbers: they were contaminated by the non-equivalent framework
  branch. Use the corrected JSON and patched framework.
- Do **not** compare DSR p-values across free/fixed modes: freezing changes the
  effective trial count and therefore the deflation correction. Alpha p matched
  at 0.00; DSR p did not (futures 0.00: free 0.9632688989396954 vs fixed
  0.9227377953015685). c1/c2 use only Sharpe/total return.
- Do **not** "fix" commodity's c1 failure by changing the locked grid,
  thresholds, or selection after seeing results; the diagnostic is a sensitivity
  annotation and the locked historical result still fails c1 under free
  selection.
- Do **not** regenerate/overwrite `results/resolution_floor/`; do not re-open
  the 64/64 tally or author V65; do not run held-out evaluation
  (`QUANT_ALLOW_HELDOUT` unset); do not re-run the identical 24-run cross-asset
  grid as new evidence; do not touch the labelled dead-vintage provenance files.
- Do not revert `skills/quantitative-backtesting/scripts/walk_forward.py`; the
  corrected diagnostic depends on the fixed-params path reusing the grid-search
  code.

## One precise next task

**Pre-register, then run, a fold-3-only frozen commodity diagnostic.**

Proposed design (the next agent must write a dated pre-registration before any
measurement, e.g. `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FOLD3_FIXED.md`):

- Commodity fixtures only (`skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real`, 6 symbols);
  locked grid: TSMOM, `allow_short=true`, lookback `[63,126,252]`, 24/12/12
  train/test/step, commission 2 bp, slippage 1 bp, borrow=funding levels
  `{0.00,0.01,0.03,0.05}`, `panel_pricing=book`, deflation on, PIT on,
  `panel_warmup=false`, `held_out_start=null`.
- Arms: (A) free selection baseline; (B) freeze **only period index 3** at its
  frictionless lookback 126, all other periods free; (C) freeze only period
  index 3 at lookback 63 (the free 0.01+ selected value), all other periods
  free; optionally (D) all-periods frozen as the existing reference. Use the
  patched `fixed_params_per_period` (0-based keys). For arm B at 0.00, freezing
  period 3 at 126 is a no-op and must equal the free 0.00 run; enforce that
  with the same baseline-equality guard (adapt it for partial freezing).
- Pre-registered criteria: (1) arm B removes the 0.00→0.01 Sharpe uptick
  (`Sharpe_0.01 <= Sharpe_0.00`) and the sequence is monotone non-increasing;
  (2) arm C shows whether the 63 parameters themselves reproduce the uptick or
  whether the switch is the cause; (3) c2 (total return) is monotone in all
  arms; (4) classify: B removes + C reproduces → the fold-3 switch to 63 is
  the mechanism; B does not remove → other periods/selection effects contribute;
  neither → the all-classes result is not fold-3-specific.
- Deliver the pre-registration, results table, and an honest classification.
  Do not alter the locked audit grid/results; this is a separate diagnostic.
  No profitability claim; do not author V65 or alter the 64/64 tally.

Constraints: committed commodity fixtures only; offline; no held-out evaluation;
no changes to locked results, thresholds, pins, fixtures, or CLI defaults; no
validation weakening; no commits unless explicitly asked. If the next agent
prefers to close the reproducibility question instead, the secondary task is
the resolution_floor environment isolation described in
`RESOLUTION_FLOOR_DISPOSITION.md` (provision python 3.12.3/numpy 2.5.4/
pandas 3.1.0, re-run the Oct-era captures at `42e7ebda`/`6415fba1` under it and
the HEAD captures under HEAD, compare per-rung metrics, and report whether
environment drift is confirmed; do not regenerate either way).

## Constraints preserved

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.
- No V65; falsification tally 64/64 unchanged.
- No validation weakened; `panel_warmup` not flipped; thresholds/pins/fixtures/
  CLI defaults unchanged.
- All focused capacity + broader reporting regression slices green (26 passed;
  core walk-forward 306 passed).
- Real/committed fixtures only; no profitability claims; no fabricated results.
- No commits unless explicitly asked.