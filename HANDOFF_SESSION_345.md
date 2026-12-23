# Handoff — focused slice green (80 passed, 11 skipped); slow real-data files deferred

## State of play
- Focused fast slice: `test_capacity_normalization_all_artifacts_regression.py` (4) + `test_capacity_sensitivity_normalized_regression.py` + `test_normalized_book_tsmom_artifacts_regression.py` + `test_reporting.py` + `test_resolution_floor_head_regression.py` → **80 passed, 11 skipped in 0.69s**, exit 0.
- Slow real-data file batch could not complete within the 120s tool timeout; deferred to next session with a long outer timeout (>=600s per file, serial).

## Next precise task
Resume session-344 gate: run files 33–71 of the 71-file range serially, per-file `timeout 600` (slow files) / `300` default, with `+60s` headroom, script-style files (no `def test_`) invoked via `python3 <file>`. Start at `test_walk_forward_sma_crossover_benchmark_aware_fx_real.py`. Record exact totals and resume filename. Append §8.4 dated line to FALSIFICATION_CHAIN_FINAL_REPORT.md only when the full 71-file range is green.

Constraints preserved: QUANT_ALLOW_HELDOUT unset; no commits; no validation/threshold/pin/fixture/CLI-default changes.
