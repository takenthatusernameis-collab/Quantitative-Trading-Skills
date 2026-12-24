# Handoff — Session 379 (2026-12-24): full 127-file gate green; Deflated-Alpha BH family fixed and pinned

## State of play
- Working tree was clean at HEAD `c9fc360` at session start. This session:
  1. Completed the assigned full 127-file serial quant gate (`results/gate_serial_379/`) on the final tree: 127/127 rc=0, 554 tests, 0 failures, 0 errors, 2 skipped, 2480s, RESUME COMPLETE.
  2. Fixed a deterministic runner crash: `test_examples_coverage.py` exceeded the old 300s per-file bound (prior runtime ~323-572s), and the runner's `TimeoutExpired` handler concatenated bytes/str and died with `TypeError: can't concat str to bytes`, aborting after 96/127 rows.
  3. Fixed a real multiple-testing inconsistency in `_benchmark_list_alpha_correction`: the BH FDR family included invalid benchmarks as `p=1.0`, inflating `m` and making valid rows' q-values conservative/inconsistent with `n_benchmarks_valid`. The family now matches the DAR family (valid finite alphas only; `None` for invalid).
  4. Added Test 3 to the invalid-benchmark CLI regression pinning the valid-only BH q-values and `n_tests == 2`, and restored the 64/64 tally line in `HANDOFF_SESSION_CURRENT.md` that the inventory guard requires.
- No commits/pushes (repo convention; no authorization). The tree is dirty with 4 modified files plus 2 untracked gate-evidence directories; see "What remains unresolved".

## What changed
1. `HANDOFF_SESSION_CURRENT.md` (+2 lines): added `Falsification-chain tally: 64/64 NOT SUPPORTED (V1–V64); chain closed.` The 370 addendum had replaced the current handoff and dropped the tally; `test_falsification_chain_inventory_regression.py::test_current_handoff_tally_matches` was failing (1 of 4) in the first gate pass.
2. `results/gate_serial_350/run_gate.py` (evidence tooling, not quant logic): `per_file_timeout` now returns a 660s floor for every file (was 300/600 by keyword), and the `TimeoutExpired` handler normalizes bytes/str before concatenating (old code crashed after `test_examples_coverage.py` exceeded 360s). The 350 gate is the assigned baseline runner; the 354 runner already had a 660 floor.
3. `skills/quantitative-backtesting/scripts/walk_forward.py` in `_benchmark_list_alpha_correction` (~11468-11486): the BH family is built from valid finite-alpha benchmarks only (`None` for invalid), and q-values/rejections are assigned only to valid rows. This matches the DAR family (`n_valid`) and the helper's documented `None` handling. Valid-only behavior is unchanged.
4. `skills/quantitative-backtesting/tests/test_walk_forward_cli_invalid_benchmark_deflated_alpha.py`: added Test 3, `test_walk_forward_cli_invalid_benchmark_excluded_from_bh_family`, which runs the valid-primary/invalid-middle/valid-last fixture and asserts the valid rows' `alpha_qvalue_fdr_bh`/`alpha_fdr_bh_rejected` equal `benjamini_hochberg` over their valid corrected p-values with `n_tests == 2`, and that the invalid row is `None`. Updated the module docstring and `__main__` to run all 3 tests.

## What was actually verified (evidence)
- Final gate `results/gate_serial_379/` (fresh out dir, fixed runner, 127-file list, 7200s budget): 127 rows, 0 nonzero rc, 554 tests, 0 failures, 0 errors, 2 skipped, 2480s, RESUME COMPLETE. Key rows: `test_examples_coverage.py` 65 passed (442.42s; the old 360s bound would have killed it), `test_falsification_chain_inventory_regression.py` 4 passed (0.31s). The first 96 rows were also green in the interrupted 378 run; 379 is the clean authoritative manifest (378 has one superseded BAD row from before the doc tally fix).
- Focused post-gate slice: 17 passed in 25.13s — the new invalid-benchmark test (3), `test_benjamini_hochberg_fdr.py` (1), the four CLI multi-benchmark list/order tests (4), and the inventory guard (4). The 127-file list does not include the new 376-era test; it is covered by this focused slice.
- Script mode: `test_walk_forward_cli_invalid_benchmark_deflated_alpha.py` prints PASS/OK, exit 0.
- Mutation proof (required): copied the skill tree to `/tmp/mut_bh`, reverted only the production BH block to the old `p=1.0`-for-invalid behavior. The new BH test fails with `0.2536957177637458 != valid-family 0.16913047850916385` (1 failed, 2 passed), proving the test is load-bearing and the old behavior was materially wrong.
- `py_compile` clean on the modified Python files; `git diff --check` clean.
- Environment: `/tmp/quant_venv` Python 3.14.4 / numpy 2.5.4 / pandas 3.1.1 / scipy 1.18.1 / pytest 9.2.0 (recreated with system site packages). Serial per-file only; monolithic `-n 4` deadlocks; no pytest-timeout plugin. `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.

## What remains unresolved
- `performance.py` (`run_backtest` path) still has the same class of inconsistency, reported in session 376 and not changed here:
  - Line 561 `n_benchmarks` counts finite alphas, and the per-benchmark loop uses finite `trial_alphas`, but the aggregate at line 662 passes `trial_alphas=benchmark_alphas if len(benchmark_alphas) == n_benchmarks else None`. If any benchmark alpha is NaN, the aggregate falls back to the i.i.d. null instead of the finite-count cross-sectional estimator.
  - The BH family at lines 635-640 builds `family_p` from all `benchmark_metrics`, defaulting empty/invalid entries to 1.0, so it can be inflated the same way.
  - This is the next task (below). It was not probed/changed in this session; reproduce with a fast fixture first.
- All 4 modified files and the runner fix are uncommitted; no commit authorization. `results/gate_serial_378/` is the superseded pre-doc-fix run (one BAD inventory row); `results/gate_serial_379/` is authoritative.
- The full current 552-file suite has not been freshly gated end-to-end. `results/gate_serial_354/` covers 536 files at that time (2724 tests, 0 failures/errors, all 41 slow files present), and the 16 new tests since were focused-tested; the 127-file 379 gate is the assigned baseline. A full 552-file gate in chunks is the natural coverage follow-up, not a blocker.
- Real ETF carry data remains DATA-BLOCKED offline (`results/carry_data_gap_356/`); `test_walk_forward_etf_carry_benchmark_aware.py` stays NOT IMPLEMENTED. No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed fixtures.

## Approaches already failed / do not repeat
- The original 350 runner on `test_examples_coverage.py`: 300s per-file bound plus the bytes/str concat crashed the whole gate after 96/127 rows. Fixed by the 660 floor and robust timeout handling; do not revert either.
- The old BH family (`p=1.0` for invalid benchmarks): the valid rows got `q=0.2537` instead of the valid-family `0.1691` in the probe; the new test fails under that mutation. Do not "simplify" back to including invalid benchmarks.
- Do not re-run the 378 manifest as authoritative (superseded BAD row); use 379.
- Do not modify production code mid-gate: the final 379 gate was run on the fixed tree, but a future gate must not be contaminated by concurrent edits.
- Do not re-open: carry sourcing offline, resolution_floor / held-out / §8.5 / V65, falsification-chain additions (64/64 complete), threshold/pin/fixture/CLI-default moves, validation weakening, `panel_warmup` flip, or amending pushed commits without authorization.
- Do not treat test-only green runs as real-data results.

## One precise next task
Fix the `performance.py` multiple-testing family/aggregate consistency, mirroring the walk-forward fix:
1. In `skills/quantitative-backtesting/scripts/performance.py`, define a valid-benchmark mask (non-empty `benchmark_metrics[i]` and finite `benchmark_{i}_alpha`; equivalently the finite `benchmark_alphas` used at line 561). Use it for:
   - the aggregate at line ~662: pass `trial_alphas=[a for a in benchmark_alphas if not np.isnan(a)]` and `n_benchmarks=len(valid)` (or otherwise guarantee `len(trial_alphas) == n_benchmarks`), so a NaN in one benchmark no longer forces the i.i.d. null fallback;
   - the BH family at lines ~635-640: build `family_p` with `None` for invalid/empty entries and assign q-values/rejections only to valid rows, matching `walk_forward.py`.
2. Add a fast offline test that drives the `performance.py`/`run_backtest` path with one invalid benchmark (e.g., a benchmark DataFrame with no aligned dates) and asserts: the aggregate `deflated_alpha` equals the finite-count cross-sectional DAR (not the i.i.d. null), and the BH `n_tests` equals the valid count. Probe the CLI/API fixture path first; do not assume a fast path.
3. Mutation proof: in an isolated `/tmp` copy, revert the aggregate conditional and the BH family to the old behavior; the new test must fail. Run focused tests + `py_compile`; do not change thresholds/pins/fixtures/CLI defaults or weaken validation.
4. Verification: focused tests, mutation proof, and re-run the 127-file gate (or the fast subset that covers the path) if the production change is kept. The 379 gate is green on the pre-performance-fix tree; a full re-run after the fix is advisable before committing (if authorized).

## Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits/pushes without explicit authorization.
- Serial pytest only (monolithic `-n 4` deadlocks); no pytest-timeout plugin — use shell `timeout`/runner bounds with +60s headroom. The 350 runner now has a 660s floor and robust timeout handling.
- Do not re-open carry sourcing offline, resolution_floor / held-out / §8.5 / V65, or add falsification-chain evaluations (64/64 complete).
- Do not use uniform-scaled benchmark pairs to test order invariance (return-identical); mutation proofs use isolated `/tmp` copies; do not patch production code to satisfy a test.