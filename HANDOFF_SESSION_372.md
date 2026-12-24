# Handoff — Session 372: optimize CLI multi-benchmark DSR/trial-count regression guard added

## What changed
- NEW `skills/quantitative-backtesting/tests/test_optimize_cli_multi_benchmark_dsr_trial_count.py` (155 lines, untracked, no production/existing test changes):
  - Runs the `optimize` CLI on the committed `sample_ohlcv.csv` with a 2×2 grid (4 combos), `--deflate`, and two benchmark CSVs derived from the fixture (one uniformly scaled so they are distinct and date-aligned).
  - Asserts the per-combination list surface: 4 ranked rows; every row has `benchmark_metrics` of length 2, each row with `alpha_pvalue_original` and `alpha_pvalue`; every row has `deflated_alpha` with `n_benchmarks == 2`; every row has `deflated_sharpe` with `n_trials == 4` (the full grid), a non-null `p_value`, and positive `n_observations`; first row is the max Sharpe.
  - The `n_trials` assertion is the load-bearing part: it pins that the optimize DSR is deflated by the number of evaluated grid combinations, not by 1.
- No production code, threshold, pin, fixture, CLI-default, or committed-artifact changes. No commit (repo convention: no commit without explicit authorization).

## What was actually verified (evidence)
- New test under pytest: **1 passed in 0.97s**; script mode `OK`, exit 0; `py_compile` clean.
- Mutation proof 1 (required for the trial-count claim): copied `walk_forward.py` to `/tmp`, changed the per-combo optimization loop `n_trials = len(results)` to `n_trials = 1` (line ~2412, the actual per-combo path). Test **FAILS** with: `ranking[0] expected deflated_sharpe.n_trials 4 (full grid), got 1`.
- Mutation proof 2: copied `walk_forward.py`, changed the optimize multi-benchmark call to pass `benchmark[:1]`. Test **FAILS** with: `ranking[0] expected 2 benchmark_metrics rows, got 1`.
  - Note: patching the two `effective_n_trials = len(opt_results)` lines (MC/summary paths, lines ~12927/13501) did NOT change the per-row DSR; the real per-combo mutation point is the `n_trials = len(results)` block. Do not re-run that ineffective mutation.
- Focused CLI regression slice (new test + `test_optimize_cli_records_regime_analysis_in_artifact.py` + CPCV/WF/OOS CLI multi-benchmark tests): **9 passed in 7.71s**, exit 0.
- Related optimize test `test_optimize_per_combo_regime_conditioned_falsification.py`: **4 passed in 3.51s**.
- Environment: system Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / pytest 9.2.0. `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only. Serial per-file (monolithic `-n 4` deadlocks); no pytest `--timeout` plugin.
- `git status`: only the one new untracked test file. No tracked modifications.

## Empirical finding (interface note, not asserted as a defect)
- `optimize` writes `parameter_optimization.json` as a **list** of per-combination records. With `--deflate` and 2 benchmarks it exposes per-combo `benchmark_metrics` (2 rows) and per-combo `deflated_alpha.n_benchmarks == 2`; the Deflated Sharpe uses `n_trials == len(results)` (verified: 4 for a 4-combo grid, 2 for a 2-combo grid). The DSR correction is correct and now pinned by the new test.
- `monte-carlo` is a separate surface: `tear_sheet_summary.json` carries `benchmark_metrics` (2 rows) and `deflated_alpha`, but **no top-level `benchmark_count` / `multiple_benchmarks`** summary keys. This is an interface inconsistency with the walk-forward/CPCV/OOS summary shape, not a numerical defect. Do not change CLI output unilaterally; decide as a maintainer item and, if adopted, add a test for the chosen contract.

## What remains unresolved
- The new optimize test is untracked/uncommitted; commit authorization was not granted. Next agent commits only if authorized, otherwise preserves the diff.
- The prior session's `test_out_of_sample_cli_multi_benchmark_list.py` still passes (covered in the slice). Its untracked status is unchanged.
- The API-level order-invariance test for `_benchmark_list_alpha_correction` already exists (`test_cpcv_api_benchmark_order_invariance.py`); no follow-up needed there.
- The 18-artifact capacity-guard gap from session 334 is already closed: `test_capacity_normalization_all_artifacts_regression.py` uses `results_*/**/walk_forward_summary.json`, pins 42, and passes **4/4** (re-run this session).
- Real ETF carry data remains DATA-BLOCKED (offline). Do not retry or fabricate carry from OHLCV.
- No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed-fixture machinery.

## One precise next task
Add `skills/quantitative-backtesting/tests/test_monte_carlo_cli_multi_benchmark_surface.py` that runs the `monte-carlo` CLI with the same fixture, a 2×2 grid, two benchmarks, and a small `--n-simulations`/`--n-trials`, then asserts the **actual** contract: `tear_sheet_summary.json` exists with `benchmark_metrics` a 2-list whose rows carry `alpha_pvalue_original`/`alpha_pvalue`, and `deflated_alpha` is a dict with `n_benchmarks == 2`. Do not assert the absent summary-level `benchmark_count`/`multiple_benchmarks`; if the maintainer wants those keys, that is a separate output-contract decision (and then a production change plus a test), not part of this test. Verify with pytest, script mode, and a mutation proof (e.g., truncate the benchmark list → must fail). Commit only if explicitly authorized.

## Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits without explicit authorization.
- Monolithic `pytest ... -n 4` deadlocks (xdist); serial per-file only. pytest `--timeout` unavailable (no plugin) — use shell `timeout` with headroom.
- Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not use synthetic FX/futures carry for a real ETF verdict.
- Do not re-open resolution_floor / held-out / §8.5 / V65; do not amend pushed commits without authorization.
- Do not treat the near-identical scaled benchmark copies as evidence that the cross-benchmark DAR is vacuous: in the probe their alphas were nearly identical, so `expected_max_alpha` was numerically ~0. That is a fixture artifact, not an engine defect.
- Do not patch production code to satisfy a test; mutation proofs use isolated `/tmp` copies.

## Approaches already failed / avoided (do not repeat)
- Committing without explicit authorization (repo convention).
- Assuming the two `effective_n_trials` lines were the optimize per-combo DSR source (they are MC/summary paths; patching them did not change the assertion).
- Re-opening the session-350 MC "defect" (unsupported on this machine) or the session-334 18-artifact guard gap (already closed).
- Re-running the 47-file benchmark_aware reproducibility sweep or adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Treating a test-only green run as evidence of a real-data result.

(End of file)