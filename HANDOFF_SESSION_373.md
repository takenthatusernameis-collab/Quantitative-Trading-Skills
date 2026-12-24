# Handoff — Session 373: add monte-carlo CLI multi-benchmark tear-sheet surface test

## What changed
- NEW `skills/quantitative-backtesting/tests/test_monte_carlo_cli_multi_benchmark_surface.py` (untracked, no production/existing test changes):
  - Runs the `monte-carlo` CLI on the committed `sample_ohlcv.csv` fixture with a 2×2 grid (4 combos), `--n-simulations 200`, `--n-trials 4`, and two benchmark CSVs derived from the fixture (scale 1.0 and 1.05, date-aligned, distinct checksums).
  - Asserts the **actual** `tear_sheet_summary.json` contract: `benchmark_metrics` is a list of length 2, each row is a dict carrying `alpha_pvalue_original` and `alpha_pvalue`; `deflated_alpha` is a dict with non-null `p_value` and `n_benchmarks == 2`.
  - Deliberately does **not** assert the absent summary-level `benchmark_count` / `multiple_benchmarks` keys on `tear_sheet_summary.json`; those live on `monte_carlo_results.json`'s `summary` and are pinned by `test_monte_carlo_cli_multi_benchmark_list.py`. The test docstring records this artifact-contract distinction so the next agent does not "fix" it by adding the keys.
  - Script mode works: prints `PASS ...` then `OK`, exit 0.

## What was actually verified (evidence)
- New test alone: **1 passed in 1.61s** under pytest; script mode `OK`, exit 0; `py_compile` clean.
- Mutation proof (required to show the test is load-bearing): copied `walk_forward.py` to `/tmp/mut_mc/walk_forward.py`, changed the Monte Carlo tear-sheet input from `benchmark_returns_list` to `benchmark_returns_list[:1]` (the line `mc_base_results["benchmark_list"] = benchmark_returns_list`, run `monte-carlo` path). The new test **FAILS** with `benchmark_metrics must be a list, got <class 'NoneType'>`. The mutated script was run with `PYTHONPATH=.../scripts` so its local imports resolve; the test copy used the real fixture path and only the CLI path was redirected to `/tmp/mut_mc/walk_forward.py`.
- Focused CLI multi-benchmark regression slice (new surface test + MC list test + WF CLI list test + CPCV CLI list test + OOS CLI list test): **5 passed in 5.98s**, exit 0.
- Related MC modules (`test_monte_carlo.py`, `test_monte_carlo_records_regime_robustness.py`): **30 passed in 2.26s**, exit 0.
- Environment: system Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / pytest 9.2.0. `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only. Serial per-file (monolithic `pytest ... -n 4` deadlocks); no pytest `--timeout` plugin — use shell `timeout` with headroom.
- `git status`: only the one new untracked test file. No tracked modifications, no commits (repo convention: no commit without explicit authorization).

## Empirical interface note (not asserted as a defect)
- `monte_carlo_results.json` summary carries `benchmark_metrics` (2-list), `multiple_benchmarks: True`, `benchmark_count: 2`, and aggregate `deflated_alpha` with `n_benchmarks: 2`; this is the surface covered by the existing `test_monte_carlo_cli_multi_benchmark_list.py`.
- `tear_sheet_summary.json` carries the same per-benchmark metrics and aggregate `deflated_alpha`, but not the summary-level `benchmark_count` / `multiple_benchmarks` keys. This is an artifact-shape asymmetry, not a numerical defect; the new test pins the tear-sheet side without inventing missing keys. If a maintainer later wants the summary-level keys in the tear-sheet summary, that is a separate output-contract decision requiring a production change plus a test — not something to fold into this test.

## What remains unresolved
- The new test is untracked/uncommitted; commit authorization was not granted. Next agent commits only if authorized, otherwise preserves the diff.
- Real ETF carry data remains DATA-BLOCKED (offline, `results/carry_data_gap_356/`). Do not retry or fabricate carry from OHLCV.
- No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed-fixture machinery.
- Optional from earlier handoffs, still open and not re-opened: `out_of_sample_validation` CLI multi-benchmark smoke test (probe first; CPCV/WF are covered); API-level order-invariance test for `_benchmark_list_alpha_correction` (optional).

## One precise next task
1. If commit authorization is granted: commit `skills/quantitative-backtesting/tests/test_monte_carlo_cli_multi_benchmark_surface.py` with a message such as "test: add monte-carlo CLI multi-benchmark tear-sheet surface test" and report the commit SHA; otherwise leave it untracked/uncommitted and preserve the diff above.
2. Optional, only if a fast CLI fixture path is verified: add an analogous `out_of_sample_validation` CLI multi-benchmark smoke test asserting the list-mode surface in that command's summary artifact. Probe first; do not assume `--benchmark nargs="+"` or a fast path.
3. Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and do not change thresholds/pins/fixtures/CLI defaults.

## Constraints / do not repeat
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default moves; no commits without explicit authorization.
- Monolithic `pytest ... -n 4` deadlocks (xdist); serial per-file only. pytest `--timeout` unavailable (no plugin) — use shell `timeout` with headroom.
- Do not patch production code to satisfy a test; mutation proofs use isolated `/tmp` copies.
- Do not add `benchmark_count` / `multiple_benchmarks` assertions to the `tear_sheet_summary.json` test: those keys are absent by design of the current artifact shape. Assert only fields that exist.
- Do not re-open resolution_floor / held-out / §8.5 / V65; do not amend pushed commits without authorization.
- Do not treat the near-identical scaled benchmark copies as evidence that the cross-benchmark DAR is vacuous: in the probe their alphas were nearly identical, so `expected_max_alpha` was numerically ~0. That is a fixture artifact, not an engine defect.

## Approaches already failed / avoided (do not repeat)
- Committing without explicit authorization (repo convention).
- Patching production code to make a test pass; mutation proofs must use isolated `/tmp` copies.
- Re-opening the session-350 MC `...000846` "defect" (unsupported on this machine; trading-costs guards pass consistently).
- Re-opening the session-334 18-artifact capacity-guard gap (already closed by `test_capacity_normalization_all_artifacts_regression.py`, 4/4).
- Re-running the 47-file benchmark-aware reproducibility sweep or adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Assuming the two `effective_n_trials` lines are the optimize per-combo DSR source (they are MC/summary paths; the real per-combo point is the `n_trials = len(results)` block).
- Re-adding summary-level key assertions to the tear-sheet test (the keys do not exist there).

(End of file)