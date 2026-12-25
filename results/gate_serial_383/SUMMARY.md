# Session 383 — incremental per-file gate for the 31 files outside the 354 manifest

## Scope

The 354 manifest covers 537 of the 556 `skills/quantitative-backtesting/tests/test_*.py`
files. The 19 files missing from it are exactly the newer additions since 354
(17 files) plus the two performance/multi-benchmark regression files named in the
381 handoff. Separately, 12 root-level `test_*.py` files are not in that manifest.

This session ran those 31 files per file (serial, no xdist, no pytest-timeout plugin),
with per-file JUnit XML and logs under `results/gate_serial_383/`.

## What was verified

- 19 skills test files: **49 passed, 0 failed, 0 errors, 0 skipped** (49 tests).
  Includes `test_panel_warmup_eliminates_cold_start_flat.py` (4 tests), the new
  `test_regime_impact_closed_forms.py` (6), `test_panel_cold_start_dilution.py` (3),
  and the CLI/multi-benchmark/order-invariance files.
- 9 root pytest files: **29 passed, 0 failed** (`test_root_debug_scripts.py` 2,
  `test_root_fixed_selection_all_classes.py` 5, `test_root_scripts_pit_bias_controls.py` 10,
  and five `test_root_simple_momentum_*` files at 2 each).
- 3 root script-style files (`test_import.py`, `test_regime_csm.py`,
  `test_regime_csm_full.py`) have no pytest-collected tests (pytest rc=5 by design);
  run standalone they exit 0. They are recorded as `mode=script`, `rc=0`, counts `-1`,
  matching the established 354 manifest convention.
- Combined manifest: `results/gate_serial_383/manifest.tsv` — 31 rows, 0 nonzero rc
  among pytest/script rows, 78 pytest assertions-worth of tests, 0 failures/errors.

Working tree: clean before and after; test runs regenerated no tracked timestamp
byproducts this time. Only new untracked path: `results/gate_serial_383/`.

## What remains unresolved

- No single fresh continuous run of all 536/556 files. The 41 slow files that 354
  did not freshly run are green by the 353 `authoritative_coverage.tsv` evidence
  (536 rows, 0 gaps, 0 failures/errors) but not by a fresh 354-style manifest row.
  A full fresh pass is ~2 h and was not attempted in this session.
- The 127-file gate manifest (`results/gate_serial_381`) still does not include the
  31 files above; that baseline remains green on its own 127 files (554 tests, 0 failures).

## Constraints / do not repeat

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.
- Do not flip `panel_warmup=True`, move thresholds/pins/fixtures/CLI defaults, or
  weaken validation. Serial pytest only; no `-n 4` (xdist deadlock); no
  pytest-timeout plugin — use shell/runner bounds.
- No commits or pushes in this session (not authorized).
