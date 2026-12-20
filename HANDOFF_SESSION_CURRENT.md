# Handoff — futures_real siblings signed-alpha guard applied (CSLV, CSM, CSMOM, dual momentum, SMA crossover, TSMOM, vol-managed momentum); next task: multi_pair_zscore + ~255 benchmark-aware audit (2026-12-20)

## What changed

Applied the signed benchmark-alpha guard (`_benchmark_alpha_criterion_passes` + `_falsification_criteria`), mirroring commit `a30f2ae1` (CSMR commodity) and `e1c720ed` (CSMR futures_real), to the 7 `futures_real` benchmark-aware tests that still used p-value-only `summary.get("alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD`. No threshold/pin/fixture/CLI changes; no `scripts/walk_forward.py` edits; no commits. All verdicts unchanged (all verdict-neutral; every `alpha_pvalue` > 0.05, so the signed criterion still FAILS):

1. `tests/test_walk_forward_cslv_benchmark_aware_futures_real.py` (V35) — alpha_pvalue 0.1716
2. `tests/test_walk_forward_csm_benchmark_aware_futures_real.py` (V23) — alpha_pvalue 0.2074
3. `tests/test_walk_forward_csmom_benchmark_aware_futures_real.py` (V10) — alpha_pvalue 0.3772 (uses individual assertions; added `assert not _benchmark_alpha_criterion_passes(summary)`)
4. `tests/test_walk_forward_dual_momentum_benchmark_aware_futures_real.py` (V35) — alpha_pvalue 0.9476; also corrected its stale pinned comment (was copied from CSLV; now honest dual-momentum values)
5. `tests/test_walk_forward_sma_crossover_benchmark_aware_futures_real.py` (V43) — alpha_pvalue 0.1232; corrected stale pinned comment
6. `tests/test_walk_forward_tsmom_benchmark_aware_futures_real.py` (V20) — alpha_pvalue 0.1122
7. `tests/test_walk_forward_vol_managed_momentum_benchmark_aware_futures_real.py` (V37) — alpha_pvalue 0.1236; corrected stale pinned comment

Per file: added the two helpers; routed the criteria test through `_falsification_criteria`; routed the metrics-test verdict conjunction through `_benchmark_alpha_criterion_passes(summary)`; added `Alpha:` print; updated pinned comment to honest verdict-neutral form; added `test_benchmark_alpha_criterion_requires_positive_alpha()` (assert `alpha_pvalue >= ALPHA_PVALUE_THRESHOLD`, `criteria["benchmark_alpha_pvalue_lt_0.05"] is False`, `not all(criteria.values())`); added the guard to `__main__`.

Note: 4 of the 7 files (csm, csmom, tsmom, vol_managed) use literal `0.0` for the oos_sharpe check rather than `OOS_SHARPE_THRESHOLD` (the constant is not defined in them); the helper uses `0.0` there, behaviorally identical since the constant equals 0.0 wherever defined.

## What was actually verified (evidence)

- First run (cslv, dual_momentum, sma_crossover): passed.
- Second run (csm, csmom, tsmom, vol_managed): **19 passed** after fixing the helper to use `0.0` where `OOS_SHARPE_THRESHOLD` is undefined.
- Combined: **45 passed, 0 failed** across the 7 files.
- `git status` clean except the 7 intended test edits; no tracked JSON drift; working tree at HEAD `e1c720ed`.
- Warnings are the benign flat-data PIT screening (`walk_forward.py:920`), not failures.
- 64/64 falsification tally and V65 held closed; `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.

## What remains unresolved

- **multi_pair_zscore_benchmark_aware_futures_real.py** has the identical p-value-only alpha defect (not in this batch; same fix pattern applies).
- Then audit the remaining ~255 benchmark-aware tests in bounded family batches.
- Document the two-sided alpha pattern in `examples/falsifiable_hypothesis_example.py:103` only after checking for example tests.
- Resolution-floor provenance gap (accepted, not fixable in-repo); DIVERGED gate stands.

## Approaches already failed / avoided (do not repeat)

- Re-running full multi-hour cost sweep — prohibited until resolution-floor cause isolated.
- Re-opening 64/64 tally, authoring V65, re-opening §8.5 crypto funding — closed/chronology-locked.
- Flipping panel_warmup, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Apply the same signed benchmark-alpha helper (`_benchmark_alpha_criterion_passes` + `_falsification_criteria`) to `tests/test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py`** (it still uses `summary.get("alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD`), without changing any verdict. Follow the same 7-step checklist from the prior handoff (confirm p-value-only usage, add helpers after `_get`, route criteria test, route metrics verdict via the helper or `assert not _benchmark_alpha_criterion_passes(summary)` if individual assertions, add `test_benchmark_alpha_criterion_requires_positive_alpha()`, update pinned comment to honest verdict-neutral form, add to `__main__`, run pytest under `/tmp/quantenv`, confirm `git diff` shows only intended test edits and no JSON drift).

After that, the bounded next strand is auditing the remaining ~255 benchmark-aware tests in family batches.

Constraints: offline, committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no threshold/pin/CLI-default changes, no weakened validation, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

Relevant files:
- Reference implementation: `tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py:238-409` (commit `a30f2ae1`).
- Already-fixed futures_real: `test_walk_forward_csmr_benchmark_aware_futures_real.py` (commit `e1c720ed`).
- `HANDOFF_SESSION_CURRENT.md` (prior), `HANDOFF_SESSION_321.md`.
