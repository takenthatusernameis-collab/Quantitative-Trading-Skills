# Handoff — V36 futures CSMR signed-alpha guard verified green; next task: apply to siblings (2026-12-20)

## What changed

Fixed the p-value-only benchmark-alpha defect in
`skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_futures_real.py`
(V36), mirroring the CSMR commodity commit `a30f2ae1`, without changing the NOT SUPPORTED verdict:

- Added `_benchmark_alpha_criterion_passes(summary)` (alpha > 0 AND p < ALPHA_PVALUE_THRESHOLD) and
  `_falsification_criteria(summary, dsr)` helpers; the criteria test now uses `_falsification_criteria`.
- Pinned comment corrected to honest 0/4 verdict: "NOT SUPPORTED (0/4 criteria: OOS Sharpe -0.7389 FAIL;
  Total OOS Return -0.4483 vs Benchmark -0.0056 FAIL; DSR p-value missing/None -> 1.0 FAIL;
  Alpha p=0.0300 would pass p-value-only, but alpha=-0.1163 is negative, so the signed criterion FAILS;
  verdict remains NOT SUPPORTED (0/4))."
- Metrics test verdict conjunction now uses `_benchmark_alpha_criterion_passes(summary)`.
- Added `test_benchmark_alpha_criterion_requires_positive_alpha()` (asserts alpha=-0.1163 < 0,
  alpha_pvalue=0.0300 < 0.05, criterion False, not all criteria pass); added to `__main__`.
- No changes to `_EXPECTED`, thresholds, fixtures, CLI defaults, V36 label, or `scripts/walk_forward.py`.

## What was actually verified (evidence)

- `/tmp/quantenv/bin/python -m pytest tests/test_walk_forward_csmr_benchmark_aware_futures_real.py -q -p no:cacheprovider`
  -> **5 passed in 99.01s** (was 4; +1 new guard). Measured: alpha = -0.11626826258784859,
  alpha_pvalue = 0.030046213650938965 (significant but negative).
- `git status` clean except the one intended test edit; no tracked JSON drift; working tree at f894d943.
- Verdict remains NOT SUPPORTED (0/4); no retune to force SUPPORT.

## What remains unresolved

- **Defense-in-depth follow-ups (do not bundle):** apply the same signed helper to the 5 commodity_real
  siblings (verdict-neutral today, all alpha_pvalue > 0.05) and the other 8 `futures_real`
  benchmark-aware tests, then audit the remaining ~255 benchmark-aware tests in bounded family batches.
- Document the two-sided alpha pattern in `examples/falsifiable_hypothesis_example.py:103` only after
  checking for example tests.
- Resolution-floor provenance gap (accepted, not fixable in-repo); DIVERGED gate stands.
- Falsification tally stays 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset.

## Approaches already failed / avoided (do not repeat)

- Re-running full multi-hour cost sweep — prohibited until resolution-floor cause isolated.
- Re-opening 64/64 tally, authoring V65, re-opening §8.5 crypto funding — closed/chronology-locked.
- Flipping panel_warmup, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Apply the same signed benchmark-alpha helper (`_benchmark_alpha_criterion_passes` +
`_falsification_criteria`) to the 5 commodity_real siblings of V36, mirroring commit `a30f2ae1`,
without changing any NOT SUPPORTED verdict.** Target file:
`skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py`
already has the fix (committed `a30f2ae1`); the other 4 commodity_real benchmark-aware tests
(CSLV, CSM, dual momentum, SMA crossover, TSMOM — all alpha_pvalue > 0.05, verdict-neutral today)
still use `summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD` p-value-only. Add the signed helper,
route criteria + metrics verdict through it, add the `test_benchmark_alpha_criterion_requires_positive_alpha()`
guard asserting the criterion is False on their (non-significant) alphas and `not all(criteria.values())`,
and run each test under `/tmp/quantenv`. Confirm `git diff` shows only intended test edits, no JSON drift.
Constraints: offline, committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no threshold/pin/CLI changes,
no weakened validation, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

Relevant files:
- `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py:238-258` (reference signed helper from `a30f2ae1`).
- The 4 remaining commodity_real benchmark-aware tests (p-value-only criterion, verdict-neutral).
- `HANDOFF_SESSION_321.md` (full prior evidence).
