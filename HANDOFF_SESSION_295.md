# Handoff — resolution_floor HEAD recapture executed; both DIVERGED, root cause next

**Status:** The pre-registered `resolution_floor/` HEAD recapture
(`NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`, HEAD
`da90510`) was executed for both artifacts. The pre-registered binary gate is
**DIVERGED for both**. Full evidence and tables are in
`RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md`.

## What changed

- New untracked captures:
  - `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json`
  - `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json`
- New untracked outcome note:
  `RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md`.
- No tracked code, thresholds, pins, fixtures, CLI defaults, or committed
  captures were modified. Nothing committed. `git status` shows only those two
  untracked paths.

## What was actually verified (evidence)

- WF sweep: 7 locked configs; **0/5 measurable configs pass all four**
  pre-registered metrics (need ≥95%). 6:1 is null at HEAD (0 positions) vs 14
  positions in the October capture; 24:2 is null in both. Ad hoc leaf count
  38/63 differing (excluding schema/provenance/source).
- Cost sweep: 108 records each, 324 measurable rung-paths; **13/324 = 4.01%
  pass all four** (need ≥95%); metric-level 420/1296 = 32.41%. By series:
  `no_effect` 13/162, `effect` 0/162; by path: OOS 8/108, WF 0/108, CPCV 5/108.
- Systematic root-cause evidence: new `n_parameter_trials` is **0.250–0.354×**
  original (median 0.327) across all 324 rung-paths (e.g. effect 2500 OOS
  189→62; no_effect 2500 OOS 233→78). This mechanically lowers the Deflated
  Sharpe/Alpha floors. The capture does not record the strategy/grid or OOS
  validation windows; original script commits are absent from history.
- Static inference for 6:1: 1-month test window ~21 bars < `sma_crossover`
  `slow_period` max 40, and `panel_warmup` defaults False, so the test-window-
  only signal is flat → 0 positions. This is code/window-size inference, not a
  new backtest.
- Pre-registration §3's "time-series momentum lookbacks {20,60,120}" description
  does **not** match the current tool, which uses `sma_crossover`
  (`fast_period` [10,20] × `slow_period` [30,40]). Do not use that line as the
  current grid.
- New WF provenance bug: `measured.draws_per_configuration` is **0** for a
  real-data `--data`/`--wf-windows` capture; should be 1. Cost sweep
  `measured`/`fixture_construction`/`plausibility_bounds` equal the original
  exactly. Environment drift: new Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2
  vs original 3.12.3 / 2.5.4 / 3.0.6–3.1.0 (skill pins 2.5.4 / 3.1.1).
- Focused regression: 2/2 window-sweep logic tests pass
  (`test_the_window_sweep_measures_the_walk_forward_path_only`,
  `test_the_window_sweep_steps_with_the_test_window`; 77 deselected). The full
  79-test file is heavy and was not run to completion.

## Approaches already failed / avoided (do not repeat unchanged)

- Re-running the WF capture expecting the October metrics: it is DIVERGED by
  construction of the current HEAD; the documented 2026-12-11 rerun already
  predicted 187 differing leaves.
- Treating the new captures as replacements or overwriting
  `results/resolution_floor/`: prohibited by the pre-registration and the
  repo's dated-snapshot convention.
- Re-running the full multi-hour cost sweep before isolating the ~3× trial-count
  change: wasteful and would not answer the cause.
- Using the pre-registration's tsm grid description as the current strategy:
  inaccurate; the current tool uses `sma_crossover`.
- Mutating the last full-series date to test a gate: outside the common window
  and silently passes (prior-session warning, still true).

## One precise next task

**Isolate the cause of the systematic ~3× `n_parameter_trials` reduction and the
6:1 warmup/grid difference** between the original captures (script commits
absent from history) and HEAD, via a small follow-up pre-registration for a
minimal diagnostic (e.g. 2500 bars / `shipped` / seed 7 / both series / OOS-only)
or a full locked-command rerun under the original pinned environment
(Python 3.12.3 / numpy 2.5.4 / pandas 3.1.0) if available. Compare
`n_parameter_trials` and floors with the committed values, inspect the current
OOS validation-window default and strategy/param grid, then fix
`capture_resolution_floor.py:_measured_block`'s `draws_per_configuration` for
real-data WF captures and re-capture that artifact. Do not overwrite the October
captures, do not re-run the full cost sweep until the cause is isolated, and do
not change the locked grid/warmup/defaults without a separate pre-registration.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only;
no V65; tally unchanged (no new evaluation); no validation weakening; no
`panel_warmup` flip; no threshold/pin/fixture/CLI default changes; real data
only for evaluations; no commits unless explicitly asked; no profitability
claims.