# Gate serial 462 — reproducible example artifact coverage hardened

## Result
- Strengthened
  `skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py`
  from a metrics-only check to a full committed-artifact regeneration guard.
- The example now runs from a scratch copy with a CLEAN output directory, so
  stale committed files cannot mask missing or extra outputs.
- When matplotlib is available, all 7 committed artifacts are compared:
  `metrics.json`, `report.txt`, and both PNGs must be byte-identical;
  `data_provenance.json`, `tear_sheet_summary.json`, and `tear_sheet.html` must
  match after normalizing only the absolute source path and source mtime (the
  two inherently environment-dependent provenance fields).
- Added a self-consistency guard: `tear_sheet_summary.json` `plot_files` must
  equal the committed PNGs and `tear_sheet.html` must reference each plot.
- Without matplotlib, the full-artifact test skips with a clear reason; the
  deterministic core (`metrics.json`, `report.txt`, PIT) still runs.

## Defect found and evidence
- A clean regeneration with matplotlib installed produced the same 7 files and
  the same PNG bytes as the committed set; the only diffs were the absolute
  source path and load timestamp. Under the bare system interpreter (no
  matplotlib), the example produced 5 files and empty `plot_files`, so the
  committed 7-file set was not reproducible in that environment.
- The old test ran in a scratch copy that still contained the committed output
  directory and compared only `metrics.json`, so stale/missing plot artifacts
  or an inconsistent `plot_files` list could pass undetected.
- Negative control: injecting `missing_plot.png` into committed
  `plot_files` and removing `equity_curve.png` made 2 of the 3 new tests fail
  with the intended messages; both committed files were restored from backup.

## Verified (system python3 3.14.4, numpy 2.6.0, scipy 1.18.1, pandas 3.1.2;
## matplotlib 3.11.2 installed for verification; requirements.txt pins it)
- New test with matplotlib: **3/3 passed**.
- New test without matplotlib: **2/3 passed, 1 skipped** with a clear reason.
- New test under pytest: **3 passed in 8.57 s**.
- Example-heavy subset with pre/post SHA-256 watcher on both example output
  dirs: **75 passed, 264 deselected in 675.82 s**; `git status` clean; all
  artifact hashes identical before/after.
- `test_examples_coverage.py`: **65 passed in 588.32 s**.
- Costs reproducibility guard: **2 passed in 1.49 s**.
- Whole-artifact costs determinism guard: **1 passed in 73.06 s**.
- Four-guard set: **36 passed in 3.70 s**.
- Regression + 2026 OOS set: **24 passed in 43.17 s**.
- Power-curve sensitivity guard: **15 passed in 0.14 s**.
- `py_compile` clean; `git diff --check` clean.

## Changed
- `skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py`
- `results/gate_serial_462/SUMMARY.md` and `manifest.tsv`
- `HANDOFF_SESSION_482.md` (uncommitted)

## No research changes
No research JSON, verdict, threshold, pin, fixture, grid, CLI default, engine,
or strategy code changed. No profitability, robustness, or production-readiness
claim is made or implied.

## Remaining unresolved
- The committed example artifacts still carry the older `load_timestamp`
  (`2026-12-26T08:59:55Z`) and the absolute repo path. The new test normalizes
  these and the `checksum`/`file_size_bytes` match the current fixture.
  Cross-checkout byte reproducibility would require making the provenance path
  relative and the timestamp fixed/omitted (schema/test change, not done here).
- The bare system `python3` lacked matplotlib (a declared dependency in
  `requirements.txt`); it was installed for verification. Without matplotlib
  the full-artifact check skips by design. The full ~3 h broad suite with a hash
  watcher was not re-run; the 75-test example-heavy subset is clean.

## Next task (next agent)
Run the full broad suite (or the remaining example-touching tests not covered
by the 75-test subset) with a pre/post SHA-256 watcher on the two example
output directories. If clean, close the gate-459 write-watcher item as not
reproduced post-fix. If not, identify the writer with the watcher and redirect
that test to a temp copy; do not weaken assertions. If cross-checkout
reproducibility is desired, follow up by making the example provenance path
relative and the timestamp fixed/omitted, then regenerate and re-run the new
full-artifact guard.