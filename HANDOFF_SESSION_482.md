# Handoff — session 482: reproducible example artifact coverage hardened

## Task executed

Inspected the prior handoff (481) and the committed state, then executed a new
bounded reproducibility task found by inspection: the committed
`example_reproducible_output` artifacts were only fully verifiable by a
metrics-only test that ran in a scratch copy still containing the committed
output directory. Strengthened that test to regenerate the full 7-file artifact
set from a clean output directory, added a committed-artifact self-consistency
guard, and verified it with and without matplotlib. No research, strategy,
engine, threshold, pin, fixture, grid, CLI default, or verdict was changed.

## What changed

- `skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py`
  - Runs the example from a scratch copy with the output directory removed
    before each run, so stale committed files cannot mask missing/extra outputs.
  - New `test_full_committed_artifact_set_is_reproducible`: with matplotlib,
    compares all 7 committed artifacts; `metrics.json`, `report.txt`, and both
    PNGs must be byte-identical, and the three provenance/HTML documents must
    match after normalizing only `source_path` and `load_timestamp`.
  - New `test_committed_example_artifacts_are_self_consistent`: committed
    `plot_files` must equal the committed PNGs and the HTML must reference each.
  - Without matplotlib, the full-artifact test raises a clear skip; the
    deterministic core (two fresh runs, byte-identical `metrics.json`,
    byte-identical `report.txt`, PIT pass) still runs.
  - The direct `main()` runner now handles skips and reports `N passed, M
    skipped` instead of crashing on pytest's skip exception.
- `results/gate_serial_462/SUMMARY.md` and `manifest.tsv` — evidence, hashes,
  and counts.
- `HANDOFF_SESSION_482.md` (this file), uncommitted.

## What was actually verified (system python3 3.14.4, numpy 2.6.0,
## scipy 1.18.1, pandas 3.1.2, matplotlib 3.11.2 installed for verification;
## requirements.txt already pins matplotlib; offline/committed fixtures only;
## `QUANT_ALLOW_HELDOUT` unset)

- New test with matplotlib: **3/3 passed**.
- New test without matplotlib: **2/3 passed, 1 skipped** with a clear reason.
- New test under pytest: **3 passed in 8.57 s**.
- Negative control: injecting `missing_plot.png` into committed `plot_files`
  and removing `equity_curve.png` made **2 of 3 new tests fail** with the
  intended messages; both committed files were restored from backup, and
  `git status` showed only the test file modified afterward.
- Example-heavy subset with a pre/post SHA-256 watcher on both example output
  dirs: **75 passed, 264 deselected in 675.82 s**; `git status --porcelain` for
  the dirs was clean before/after and **all file hashes were identical**.
  This includes the new full-artifact and self-consistency tests.
- `test_examples_coverage.py` alone: **65 passed in 588.32 s**.
- `test_trading_costs_sensitivity_json_reproducible.py`: **2 passed in 1.49 s**.
- `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`:
  **1 passed in 73.06 s**.
- Four-guard set: **36 passed in 3.70 s**.
- Regression + `test_2026_oos_sma_crossover`: **24 passed in 43.17 s**.
- Power-curve sensitivity guard: **15 passed in 0.14 s**.
- `py_compile` and `git diff --check`: clean.

## Standing state (unchanged)

- Isolation `ISOLATION_SENSITIVE` with `overall_first_failure =
  c3_no_class_arm_would_support`; base capacity hypothesis `NOT SUPPORTED`;
  2026 OOS SMA crossover `NOT SUPPORTED` on criterion 3 (deflated alpha ratio
  0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not
  re-opened).
- The Largecap A3 "would support" label remains a joint
  reparameterization/threshold-proximity artifact, not a backtest response,
  profitability, or production-readiness claim.
- Carry data still blocked offline; held-out 2024-12-31..2025-12-31 still gated
  (`QUANT_ALLOW_HELDOUT` unset); no V65/V66 authorization; `resolution_floor`
  bisect complete per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without
  new evidence.

## Remaining unresolved / precise next task (next agent)

**Primary next task:** run the full broad suite (or the remaining
example-touching tests not covered by the 75-test subset) with a pre/post
SHA-256 watcher on the two example output directories. If clean, close the
gate-459 write-watcher item as not reproduced post-fix. If not, identify the
writer with the watcher and redirect that test to a temp copy; do not weaken
assertions.

- Broad suite command shape from gate 459: `pytest
  skills/quantitative-backtesting/tests -q -p no:cacheprovider --tb=short`
  with the four known slow files ignored (`test_walk_forward.py`,
  `test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py`,
  `test_resolution_vs_sample_size.py`,
  `test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`).
  A full run previously took ~3 h 16 m, so the 75-test example-heavy subset
  (11 m 15 s, clean hashes) is the practical immediate check.
- Watcher: snapshot `find <two example dirs> -type f -print0 | sort -z |
  xargs -0 sha256sum` and `git status --porcelain -- <two dirs>` before/after;
  diff both.
- If cross-checkout reproducibility is desired, the follow-up is to make the
  example provenance path relative and the timestamp fixed/omitted, then
  regenerate and re-run the new full-artifact guard. That is a schema/test
  change and was deliberately not done here.

**Secondary note:** the bare system `python3` lacked matplotlib (a declared
dependency); I installed matplotlib 3.11.2 for verification. The new test
skips the full-artifact check without it and still checks the deterministic
core. The committed artifacts still carry the older
`load_timestamp` (`2026-12-26T08:59:55Z`) and absolute repo path; the new test
normalizes these, and the checksum/file size match the current fixture.

## Approaches already failed / avoided (do not repeat)

- Editing committed research JSON, verdicts, thresholds, pins, fixtures, engine,
  CLI defaults, or example outputs to make a guard pass.
- Weakening the whole-artifact byte-identity determinism guard with tolerances;
  the correct fix is regeneration or a precise, documented normalization.
- Re-running backtests or re-measuring grids to seek a different label
  (violates pre-registration; unnecessary).
- Re-running the `resolution_floor` bisect, re-opening the closed 64/64
  falsifications, or re-opening the completed power-curve analysis.
- Treating ULP-level differences or low power as evidence of zero/non-zero
  effects or profitability.
- Committing without explicit authorization (this session made no commit).

## Commit status

No commit made, per the standing constraint. Working tree: one modified test
file, two new gate files, and this handoff. If the next session commits, commit
only the test file plus the gate record/handoff, after reviewing `git diff`;
do not include any research JSON or example output changes.