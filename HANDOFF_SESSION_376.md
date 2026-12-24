# Session 376 Handoff — mixed valid/invalid benchmarks no longer suppress the Deflated Alpha correction

## What changed

- FIXED a reproducible defect in `_benchmark_list_alpha_correction`
  (`skills/quantitative-backtesting/scripts/walk_forward.py:11411` and callers).
  When at least one benchmark had no aligned/degenerate returns, the helper
  passed the total input count as `n_benchmarks` while `trial_alphas` contained
  only the finite alphas. `deflated_alpha_ratio` requires
  `len(trial_alphas) == n_benchmarks`, so it raised, the helper silently fell
  back to Bonferroni over all inputs, and the aggregate was omitted entirely —
  even when the primary and at least one other benchmark were valid.
  - Added `n_valid` (benchmarks with finite alpha) and use it as the
    cross-sectional `n_benchmarks` and Bonferroni factor.
  - Aggregate is computed only when `n_valid >= 2` and the primary is valid,
    still primary-based.
  - Returned dict now includes `n_benchmarks_valid` (top-level `n_benchmarks`
    remains the input count for compatibility). Aggregate dict's
    `n_benchmarks` is the valid count.
  - Updated the helper docstring.
- NEW `skills/quantitative-backtesting/tests/test_walk_forward_cli_invalid_benchmark_deflated_alpha.py`
  (untracked):
  - Test 1: valid primary + disjoint middle benchmark. Asserts the aggregate
    exists, `n_benchmarks == 2`, equals the primary's DAR/p/expected_max_alpha,
    and the valid benchmarks carry real DAR values (not Bonferroni-only).
  - Test 2: disjoint primary + valid later benchmarks. Asserts the primary-based
    aggregate stays absent (no substitution of a later benchmark) while the valid
    benchmarks still receive DAR corrections.
  - Deterministic committed `sample_ohlcv.csv` fixtures; offline; no live network.

## What was actually verified

- New tests: `2 passed in ~2.1-2.4s`; stable across 3 consecutive runs; script
  mode prints `PASS ...` / `OK` exit 0; `py_compile` clean; `git diff --check`
  clean.
- Mutation proof (required): copied the skill tree to `/tmp/mut_fix`, reverted
  only the production fix by changing the three `n_benchmarks=n_valid` DAR calls
  back to `n_benchmarks=n_benchmarks`. Both new tests FAIL with the original
  symptom: aggregate `None` (test 1) and per-benchmark `deflated_alpha=None`
  (test 2). This proves the fix and tests are load-bearing.
- Full `test_walk_forward.py`: `271 passed` (4:51), exit 0.
- CPCV/OOS core: `test_cpcv.py` + `test_out_of_sample_window.py` +
  `test_out_of_sample_positive_control_synthetic_panel.py`: `48 passed`.
- CLI multi-benchmark list slice (CPCV/WF/MC/OOS): `4 passed`.
- DAR/BH/order slice: `11 passed` (new invalid test, WF order test, CPCV API
  order test, cross-sectional DAR reproducibility, BH FDR).
- `test_performance.py -k benchmark`: `17 passed`.
- Environment: system Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / scipy
  1.18.1 / pytest 9.2.0. `QUANT_ALLOW_HELDOUT` unset; offline/committed
  fixtures only. Serial pytest only (monolithic `-n 4` deadlocks).
- The previous agent's WF order-invariance assignment is already committed in
  `a8c0864`; re-verified `test_walk_forward_cli_benchmark_order_invariance.py`
  + `test_cpcv_cli_benchmark_order_invariance.py`: `2 passed`, and the 6-test
  CLI/API multi-benchmark slice: `6 passed`.

## What remains unresolved

- The production fix and new test are UNCOMMITTED (repo convention: no commit
  without explicit authorization). `git status`: one modified production file,
  one untracked test file.
- The Benjamini-Hochberg FDR family in the helper still includes `None`
  benchmarks as `p=1.0`, so valid benchmarks' q-values are conservative when
  any benchmark is invalid. This does not affect the DAR/aggregate (now N=valid)
  but is an internal consistency gap.
- `performance.py` (`run_backtest` path) already uses the finite-alpha count for
  per-benchmark DAR, but its aggregate passes `trial_alphas=None` when any input
  is invalid (falls back to the i.i.d. null instead of the cross-sectional
  estimator). Separate small consistency fix; not changed here.
- Invalid primary still omits the aggregate with no explanatory warning/status.
  The new test pins the current omission; it does not add a user-facing reason.
- Real ETF carry data remains DATA-BLOCKED offline
  (`results/carry_data_gap_356/`). Do not retry or fabricate carry from OHLCV.
- No real-data `SUPPORTED` claim is made; all coverage is synthetic/committed
  fixture machinery.

## Approaches already failed / do not repeat

- Passing total input count as DAR `n_benchmarks` while `trial_alphas` is
  shorter: triggers the estimator's own equality guard and silently downgrades
  to Bonferroni / omits the aggregate. The fix uses the valid count.
- Substituting a later benchmark as primary when the first has no aligned
  returns: violates the documented primary-based contract; test 2 pins the
  absence instead.
- Treating the new test as redundant with the 2-benchmark order test: the
  order test uses two valid benchmarks and cannot reach the N==len(trial_alphas)
  mismatch; the degenerate-alignment test is a distinct code path.
- Monolithic `pytest ... -n 4` deadlocks; serial per-file. No pytest-timeout
  plugin; use shell `timeout`.
- Do not re-open carry sourcing offline, resolution_floor / held-out / §8.5 /
  V65, or amend pushed commits without authorization.

## One precise next task

Add an explicit, non-fabricating warning/status when a multi-benchmark summary
omits the aggregate because the primary (or all) benchmarks have no usable
finite alpha — e.g. a summary key such as `deflated_alpha_status` /
`deflated_alpha_reason` plus a CLI stderr/stdout note — while keeping
`deflated_alpha` absent/None and never substituting a later benchmark or
fabricating a DAR. Extend the new test file with an assertion for the warning/
status in the invalid-primary case. Probe the existing summary/report warning
conventions first (`test_walk_forward.py` has a constant-benchmark defensive
fallback test); do not change the valid-case numbers, thresholds, pins, fixtures,
or CLI defaults. Commit only with explicit authorization; otherwise preserve
the uncommitted diff.

## Constraints / do not repeat

- `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live
  network; no V65; no validation weakened; no threshold/pin/fixture/CLI-default
  moves; no commits without explicit authorization.
- Serial pytest only (monolithic `-n 4` deadlocks); no pytest-timeout plugin —
  use shell `timeout`.
- Do not re-open carry sourcing offline, do not fabricate carry from OHLCV, and
  do not use synthetic FX/futures carry for a real ETF verdict.
- Do not re-open resolution_floor / held-out / §8.5 / V65; do not amend pushed
  commits without authorization.
- Do not use uniform-scaled benchmark pairs to test order invariance; they are
  return-identical.
- Mutation proofs must use isolated `/tmp` copies; do not patch production code
  to satisfy a test.