# Handoff — session 481: stale committed trading-costs example artifact repaired

## Task executed

Executed the bounded task left in `HANDOFF_SESSION_480.md`: regenerate the single
committed synthetic example JSON with the documented interpreter and verify it.
No research was started and no research artifact, verdict, threshold, pin,
fixture, grid, or CLI default was changed.

## What changed

- `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
  — regenerated with the documented interpreter.
  - Old SHA-256: `ae2a5495e9babdfbf9ef11e5f2513d2ff9aedc2aefa545cb6ccf0580ab9acb36`
  - New SHA-256: `58e818d6f137ff52d2c21917ecf0118f961a72e4c239aac12e7f8103a6eaa97f`
  - Diff: 453 numeric leaves changed; 0 key/path, list-length, type, or structural
    differences; max absolute difference 6.661338147750939e-15; max relative
    difference 6.258059519239073e-11; zero differences > 1e-9.
- `results/gate_serial_460/SUMMARY.md` and `results/gate_serial_460/manifest.tsv` —
  pre/post evidence, hashes, diff metrics, and baseline counts.
- This handoff note (`HANDOFF_SESSION_481.md`), left uncommitted.

## What was actually verified (system `python3` 3.14.4, numpy 2.6.0, scipy 1.18.1,
pandas 3.1.2; offline/committed fixtures only; `QUANT_ALLOW_HELDOUT` unset;
`/tmp/quant_venv/bin/python` absent)

Pre-change (defect reproduced):
1. `test_trading_costs_sensitivity_json_reproducible.py` — **1 failed, 1 passed**
   (1.56 s); Monte Carlo block differs at ~1e-15 relative (e.g.
   `-0.1747691090623409` vs `-0.17476910906234214`).
2. `test_trading_costs_sensitivity_json_whole_artifact_determinism.py` — **1 failed**
   in 72.79 s; full regeneration differs from the committed file.

Root cause:
3. The committed artifact was generated under a different numeric environment.
   Fresh regeneration is deterministic (two runs byte-identical, same SHA under
   1/4/4 threads), but differs in 453 numeric leaves with zero structural changes.
   The file has no toolchain/version metadata, so the original environment cannot
   be recovered locally.

Post-change (after replacement):
4. Fast guard — **2 passed** in 1.51 s.
5. Whole-artifact guard — **1 passed** in 71.94 s (full production-grid
   regeneration, byte-identity and deep equality).
6. Four-guard baseline — **36 passed** in 4.13 s.
7. Regression + 2026 OOS baseline — **24 passed** in 38.97 s.
8. Power-curve sensitivity guard — **15 passed** in 0.33 s.
9. Carry prerequisite: `python3 results/carry_data_gap_356/probe.py` →
   `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with
   carry; 52 synthetic, 27 admissible with carry; manifest unmodified).
10. `git diff --check`: exit 0. Diff: 1 file, 453 insertions(+), 453 deletions(-).

Standing state (unchanged): isolation `ISOLATION_SENSITIVE` with
`overall_first_failure = c3_no_class_arm_would_support`; base capacity hypothesis
`NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated
alpha ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded,
not re-opened). The Largecap A3 "would support" label remains a joint
reparameterization / threshold-proximity artifact, not a backtest response,
profitability, or production-readiness claim.

## Remaining unresolved / precise next task (next agent)

**No bounded research task is available under current constraints.** The next
concrete step is administrative:

1. When commit authorization is available, commit together: the regenerated
   example JSON (SHA `58e818d6...`), `results/gate_serial_460/SUMMARY.md`,
   `results/gate_serial_460/manifest.tsv`, and `HANDOFF_SESSION_481.md`.
2. Lower priority: if the gate-459 write-watcher problem recurs (a full ~3 h
   suite previously modified four tracked example-output artifacts, but the
   modification was not reproduced in focused runs), identify the writer with a
   pre/post `git status` watcher and redirect that test to a temp copy. Do not
   weaken assertions. Current candidate files are clean.
3. New research becomes available only if: carry sourcing is resolved with real
   carry data (offline/committed fixtures only); `QUANT_ALLOW_HELDOUT` is set
   with a SUPPORTED verdict under a fresh pre-registration for the held-out
   2024-12-31..2025-12-31 window; V65/V66 are explicitly authorized; or a full
   clone plus explicit authorization enables a `resolution_floor` bisect.

## Approaches already failed / avoided (do not repeat)

- Editing committed research JSON, thresholds, pins, fixtures, engine, CLI
  defaults, or verdicts to make a guard pass.
- Weakening the whole-artifact byte-identity determinism guard with tolerances;
  the correct fix is regenerating the artifact with the documented interpreter.
- Re-running backtests or re-measuring grids to seek a different label
  (violates pre-registration; unnecessary).
- Re-running the `resolution_floor` bisect or re-opening the closed 64/64
  falsifications or the completed descriptive power-curve analysis.
- Treating ULP-level differences or low power as evidence of zero/non-zero
  effects or profitability.
- Committing substantive changes without explicit authorization.

## Commit status

No commit made, per the prior handoff constraint ("do not commit without explicit
authorization"). Working tree: 1 modified example JSON plus untracked
`results/gate_serial_460/{SUMMARY.md,manifest.tsv}` and this handoff. If the next
session commits, commit only those four files and leave all other tracked changes
untouched.