# Handoff — serial quant gate partial run (files 147→226 of 405), 4 known failures

## What changed
No code changes. Ran serial quant gate from `test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py` (file 147 of 544) with a 5400s wall budget.

## What was actually verified
- 226 files processed, 222 rc=0, 4 failures (all pre-existing/environmental, not new regressions):
  - `test_resolution_vs_sample_size.py` rc=124 (timeout at 240s; known slow ~4-5min, needs 600s)
  - `test_walk_forward.py` rc=124 (timeout at 240s; known slow ~10min, needs 600s+)
  - `test_trading_costs_sensitivity_json_reproducible.py` rc=1 (float repr nondeterminism, pre-existing; session 341 note)
  - `test_trading_costs_sensitivity_json_whole_artifact_determinism.py` rc=1 (same)
- Resume file list: `/tmp/quant_gate_345/files.txt` (405 lines); progress log: `/tmp/quant_gate_345/progress.log`.

## What remains unresolved
- ~179 files (227-405) not yet run.
- 4 known failures need re-runs with larger per-file timeouts / environment investigation.
- Full gate incomplete; do NOT append to FALSIFICATION_CHAIN_FINAL_REPORT.md §8.4 yet.

## One precise next task
Resume serial gate at file 227 (`test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py`), per-file `timeout 240` default (600/900 for slow files), shell `timeout+60s` headroom, wall budget 60-90 min. Re-run the 4 failed files with adequate timeouts. Record exact totals. Leave tree clean/uncommitted.
