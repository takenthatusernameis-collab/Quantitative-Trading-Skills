# Handoff — commodity_real siblings signed-alpha guard applied (CSLV, CSM, dual momentum, SMA crossover, TSMOM); next task: futures_real siblings (2026-12-20)

## What changed

Applied the signed benchmark-alpha guard (`_benchmark_alpha_criterion_passes` + `_falsification_criteria`), mirroring commit `a30f2ae1` (CSMR commodity) and commit `e1c720ed` (V36 futures CSMR), to the 5 commodity_real benchmark-aware siblings that still used p-value-only `summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD`. No threshold/pin/fixture/CLI changes; no `scripts/walk_forward.py` edits; no commits. All verdicts unchanged (all alpha_pvalue > 0.05, verdict-neutral):

1. `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_commodity_real.py` (V32)
2. `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_commodity_real.py` (V25)
3. `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py` (V46)
4. `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py` (V45)
5. `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_commodity_real.py` (V9)

Per file: added the two helpers; routed the criteria test through `_falsification_criteria`; routed the metrics-test verdict conjunction through `_benchmark_alpha_criterion_passes`; updated the pinned comment to the honest verdict (verdict-neutral, e.g. "Alpha p=0.5486 FAIL (non-significant; signed criterion also FAILS)"); added `test_benchmark_alpha_criterion_requires_positive_alpha()` asserting `alpha_pvalue >= ALPHA_PVALUE_THRESHOLD` (non-significant), `criteria["benchmark_alpha_pvalue_lt_0.05"] is False`, and `not all(criteria.values())`; added the guard to `__main__`.

## What was actually verified (evidence)

- CSLV: `pytest tests/test_walk_forward_cslv_benchmark_aware_commodity_real.py -q -p no:cacheprovider` -> **5 passed in 127.02s**.
- CSM: **5 passed in 126.70s**.
- dual momentum: **5 passed in 89.50s**.
- SMA crossover: **5 passed in 7.36s**.
- TSMOM: **4 passed in 8.38s**.
- `git status` clean except the 5 intended test edits; no tracked JSON drift; working tree at HEAD `e1c720ed`.
- Warnings are the benign flat-data PIT screening (`walk_forward.py:920`) noted in session 321, not failures.
- 64/64 falsification tally and V65 held closed; `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.

## What remains unresolved

- **Futures_real siblings (next task):** the other `futures_real` benchmark-aware tests still using `summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD` (verdict-neutral today) need the same signed helper. Candidates to inspect: `test_walk_forward_cslv_benchmark_aware_futures_real.py`, `test_walk_forward_csm_benchmark_aware_futures_real.py`, `test_walk_forward_csmom_benchmark_aware_futures_real.py`, `test_walk_forward_dual_momentum_benchmark_aware_futures_real.py`, `test_walk_forward_sma_crossover_benchmark_aware_futures_real.py`, `test_walk_forward_tsmom_benchmark_aware_futures_real.py`, `test_walk_forward_vol_managed_momentum_benchmark_aware_futures_real.py` (V36 `csmr_benchmark_aware_futures_real.py` already fixed at `e1c720ed`).
- Then audit the remaining ~255 benchmark-aware tests in bounded family batches.
- Document the two-sided alpha pattern in `examples/falsifiable_hypothesis_example.py:103` only after checking for example tests.
- Resolution-floor provenance gap (accepted, not fixable in-repo); DIVERGED gate stands.

## Approaches already failed / avoided (do not repeat)

- Re-running full multi-hour cost sweep — prohibited until resolution-floor cause isolated.
- Re-opening 64/64 tally, authoring V65, re-opening §8.5 crypto funding — closed/chronology-locked.
- Flipping panel_warmup, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Apply the same signed benchmark-alpha helper (`_benchmark_alpha_criterion_passes` + `_falsification_criteria`) to the `futures_real` benchmark-aware tests that still use p-value-only `summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD`, without changing any NOT SUPPORTED verdict.**

For each candidate file:
1. Confirm it still uses `summary["alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD` in the criteria dict (skip if already uses `_falsification_criteria`).
2. Add `_benchmark_alpha_criterion_passes(summary)` and `_falsification_criteria(summary, dsr)` helpers after `_get`.
3. Route the criteria test through `_falsification_criteria`; docstring criterion 4 -> "... with POSITIVE alpha"; add `Alpha:` print.
4. Route the metrics-test verdict conjunction through `_benchmark_alpha_criterion_passes(summary)` (or add `assert not _benchmark_alpha_criterion_passes(summary)` where the test uses individual assertions, e.g. TSMOM-style).
5. Add `test_benchmark_alpha_criterion_requires_positive_alpha()`: run `_run()`, assert `summary["alpha_pvalue"] >= ALPHA_PVALUE_THRESHOLD` (non-significant), `criteria["benchmark_alpha_pvalue_lt_0.05"] is False`, `not all(criteria.values())`; add to `__main__`.
6. Update the pinned comment to the honest verdict-neutral form; do not change any verdict, threshold, pin, fixture, or CLI default.
7. Run `pytest <file> -q -p no:cacheprovider` under `/tmp/quantenv`; confirm `git diff` shows only intended test edits and no tracked JSON drift.

Constraints: offline, committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no threshold/pin/CLI-default changes, no weakened validation, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

Relevant files:
- Reference implementation: `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py:238-409` (commit `a30f2ae1`).
- Already-fixed: `test_walk_forward_csmr_benchmark_aware_futures_real.py` (commit `e1c720ed`).
- `HANDOFF_SESSION_CURRENT.md` (prior), `HANDOFF_SESSION_321.md`, `HANDOFF_SESSION_320.md`.
