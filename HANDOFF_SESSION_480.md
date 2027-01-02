# Handoff — session 480 (baseline re-confirmed; found stale committed example artifact; no research task started)

## Task executed

1. Executed the assignment in `HANDOFF_SESSION_479.md`: re-confirmed the green
   baseline on the final tree. No research started; no verdict, threshold, pin,
   fixture, grid, CLI default, or research JSON changed.
2. Investigated the open next task from `results/gate_serial_459/SUMMARY.md`
   ("which tests write the 4 tracked example-output artifacts; make them write
   to temp paths").
3. Investigated the two slow example-artifact determinism guards under the
   documented system interpreter and quantified why they fail.

## What changed

No tracked file was modified and no commit was made. The only new artifact is
this handoff note (`HANDOFF_SESSION_480.md`), left uncommitted. The working tree
was restored to clean after a temporary, reversible verification (see below).

## What was actually verified (system `python3` 3.14.4, numpy 2.6.0,
scipy 1.18.1, pandas 3.1.2; offline/committed fixtures only,
`QUANT_ALLOW_HELDOUT` unset; `/tmp/quant_venv/bin/python` confirmed absent)

1. Assigned baseline sets:
   - Four-guard set — **36 passed** (3.33 s).
   - Regression + 2026 OOS set — **24 passed** (39.19 s).
   - Power-curve sensitivity guard — **15 passed** (0.13 s).
2. Carry prerequisite: `python3 results/carry_data_gap_356/probe.py` →
   `gap_confirmed: true`, `real_carry_paths: []` (as recorded in 479).
3. `git diff --check` exit 0; `git status --short` clean before this handoff
   write (only this untracked file after it).
4. **New finding — two slow guards fail under the documented interpreter:**
   - `test_trading_costs_sensitivity_json_reproducible.py`: **1 failed, 1 passed**
     (the Monte Carlo block differs at ~1e-15 relative, e.g.
     `-0.1747691090623409` vs `-0.17476910906234214`).
   - `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`:
     **1 failed in 73 s** (full regeneration differs from the committed file).
5. **Root cause quantified:** the committed synthetic example artifact
   `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
   (SHA-256 `ae2a5495e9babdfbf9ef11e5f2513d2ff9aedc2aefa545cb6ccf0580ab9acb36`)
   was generated under a different numeric environment. A fresh regeneration with
   the documented interpreter is deterministic (two runs byte-identical,
   SHA-256 `58e818d6f137ff52d2c21917ecf0118f961a72e4c239aac12e7f8103a6eaa97f`)
   but differs in **453 numeric leaves**, max relative difference
   **6.258059518847439e-11**, with **zero** key/set, list-length, type, or
   structural differences and no difference > 1e-9. Thread count does not
   explain it (1/4/4 threads give the same diff). The file carries no
   toolchain/version metadata, so the original environment cannot be recovered
   locally.
6. **Reversible proof of the fix:** temporarily replacing the committed artifact
   with the fresh regeneration made both slow guards pass
   (`2 passed` and `1 passed in 71.98s`) while the fast baseline stayed
   green (36/24/15). The original committed file was then restored (SHA back to
   `ae2a5495...`), so no committed artifact was left edited.
7. **Gate-459 write-watcher task not reproduced:** every example-related test
   file (`test_examples_coverage.py`, `test_performance_metrics_reproducibility.py`,
   `test_reproducible_backtest_example.py`, `test_strategy_cost_model.py`,
   `test_trading_costs_robustness_example.py`,
   `test_trading_costs_sensitivity_json_reproducible.py`,
   `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`) was run
   with a `git status --porcelain` watcher on
   `examples/example_output/` and `examples/example_reproducible_output/`; all
   finished clean. `test_walk_forward.py` timed out at 600 s but was clean. The
   gate-459 four-file modification was not reproduced; a full 3 h suite with the
   watcher would be needed to confirm it if it recurs.

## Standing state (unchanged)

- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity
  hypothesis `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on
  criterion 3 (deflated alpha ratio 0.2597 < 0.5); falsification tally
  64/64 NOT SUPPORTED (recorded, not re-opened).
- Largecap A3 "would support" label remains a joint reparameterization /
  threshold-proximity artifact, not a backtest response, profitability, or
  production-readiness claim.
- Carry data still blocked offline; held-out 2024-12-31..2025-12-31 still gated
  (`QUANT_ALLOW_HELDOUT` unset); no V65/V66 authorization; `resolution_floor`
  bisect appears complete per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry
  without new evidence.

## Remaining unresolved / precise next task (next agent)

**One bounded task (requires authorization because it edits one committed
synthetic example output; this is not market evidence and not a research
verdict):**

Regenerate the single committed example JSON with the documented interpreter,
then verify:

```bash
python3 skills/quantitative-backtesting/examples/trading_costs_robustness_example.py \
  --output skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json
```

Expected: regenerated SHA-256 `58e818d6f137ff52d2c21917ecf0118f961a72e4c239aac12e7f8103a6eaa97f`;
both slow guards pass; fast baseline stays 36/24/15; the diff is 453 numeric
leaves with max relative 6.26e-11 and zero structural changes; record the new
SHA and a one-line note in `results/gate_serial_460/` (or update the next gate
manifest). Constraints: do not weaken the whole-artifact byte-identity guard
with tolerances (regenerate the artifact instead); do not touch research JSONs,
verdicts, thresholds, pins, fixtures, grids, or CLI defaults; do not commit
without explicit authorization.

**Alternative if the original toolchain can be restored:** recreate
`/tmp/quant_venv` (Python 3.14.4, numpy 2.6.0, scipy 1.18.1, pandas 3.1.2) and
re-run the two guards under it; the committed artifact then matches that
interpreter and no regeneration is needed.

**Still open from gate 459 (lower priority):** if the four tracked example
artifacts are modified in a full-suite run, identify the writer with a
pre/post `git status` watcher and redirect that test to a temp copy. Do not
weaken assertions; the current candidate files are clean.

## Approaches already failed / avoided (do not repeat)

- Re-running any backtest or re-measuring a grid to seek a different label
  (violates pre-registration; unnecessary).
- Editing committed research JSON, thresholds, pins, fixtures, engine, CLI
  defaults, or verdicts; committing without authorization.
- Weakening the whole-artifact byte-identity determinism guard to a tolerance
  to make the stale artifact pass; the correct fix is regenerating the artifact
  with the documented interpreter.
- Re-running the `resolution_floor` bisect; re-opening the closed 64/64
  falsifications; re-opening the completed power-curve analysis.
- Treating low power or ULP differences as evidence of zero/non-zero effects or
  profitability.
- Starting new research without new data/evidence/authorization.

## Commit status

No commit made in this session. `HANDOFF_SESSION_480.md` is the only new
untracked file; the working tree is otherwise clean. The durable handoff
convention is a commit of this file only, if the next session elects to commit
it; do not commit research artifacts or example outputs as a substitute for
authorization.