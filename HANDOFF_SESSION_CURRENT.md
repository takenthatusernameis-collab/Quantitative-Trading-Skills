# Handoff — commodity TSMOM regime falsification verified; next task: pin it with a regression test (2026-12-20)

## What changed

Nothing in source. The assigned task — execute `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_TSMOM_REGIME.md` (regime-conditioned TSMOM falsification on the commodity futures panel) — had already been committed (script `skills/quantitative-backtesting/examples/commodity_tsmom_regime_hypothesis.py`, result `results/commodity_tsmom_regime_hypothesis.json`, assessment `results/commodity_tsmom_regime_hypothesis_assessment.md` in commits bb68a07f/83b3ec8f/f894d943). This session re-ran the script in `/tmp/quantenv` and confirmed it reproduces the committed NOT SUPPORTED result byte-for-byte (working tree clean, `git diff` empty). Working tree remains clean at `f894d943`. No commit made.

## What was actually verified (evidence)

**Commodity TSMOM regime hypothesis** — `/tmp/quantenv/bin/python examples/commodity_tsmom_regime_hypothesis.py` from `skills/quantitative-backtesting/`:
- Verdict: NOT SUPPORTED (3 of 6 criteria pass), identical to committed JSON.
- Regime-conditioned WF OOS: Sharpe 0.0150 (>0 PASS), total return -1.46% (not >0 FAIL), 9 periods, 1310 OOS observations, PIT passed.
- Unconditional baseline: Sharpe -0.2938, total return -23.10%.
- Regime beats unconditional on Sharpe (0.0150 > -0.2938 PASS) and return (-1.46% > -23.10% PASS).
- Deflated Sharpe p-value 0.9684 (not < 0.10 FAIL), N_TRIALS=6.
- HMM regime concentration = "fragile" (FAIL); bull 396 obs, sideways 893, bear 21.
- CPCV diagnostic Sharpe -0.3636 (secondary, not part of verdict).
- Cost sweep (5 levels) and borrow/funding sweep (4 levels) ran as regression guards.
- Committed commodity_real fixtures only (DBA, DBC, GLD, SLV, UNG, USO), 2015-01-02..2025-12-30, offline, `QUANT_ALLOW_HELDOUT` unset.
- Regenerated `results/commodity_tsmom_regime_hypothesis.json` is byte-identical to committed (no tracked-file drift).

## What remains unresolved

- **V36 futures CSMR benchmark-alpha criterion directionality (newest blocker,
  measured this session).** `tests/test_walk_forward_csmr_benchmark_aware_futures_real.py`
  still uses a p-value-only alpha criterion with a significant NEGATIVE alpha:
  `alpha = -0.11626826258784859`, `alpha_pvalue = 0.030046213650938965`.
  As coded that is 1/4 criteria PASS; with a signed alpha criterion it is 0/4.
  The verdict stays NOT SUPPORTED either way, but the criteria count and the
  guard are wrong. See `HANDOFF_SESSION_321.md` for the exact fix.
- The five remaining commodity_real siblings still use the p-value-only criterion,
  but all have `alpha_pvalue > 0.05`, so they are verdict-neutral today
  (defense-in-depth only).
- **Resolution-floor provenance gap** (accepted, not fixable in-repo): Oct-era commits absent from shallow clone; HEAD captures diverged from Oct captures; DIVERGED gate stands.
- Falsification tally stays 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset.

## Approaches already failed / avoided (do not repeat)

- Re-running the full multi-hour cost sweep — prohibited until cause isolated (resolution floor); not done.
- Re-opening the 64/64 falsification tally, authoring V65, or re-opening §8.5 crypto funding — classification intentional, chronology-locked; not done.
- Flipping `panel_warmup=True`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- Re-adding the commodity TSMOM test (exists in HEAD `0ccd889d`, passes) or re-doing the CSMR commodity signed-alpha fix (exists in HEAD `a30f2ae1`, 5 passed) — do not duplicate.
- No commits unless explicitly asked.

## One precise next task for the next agent

**Fix the V36 futures CSMR p-value-only alpha criterion in
`skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_futures_real.py`,
mirroring the CSMR commodity commit `a30f2ae1`, without changing its NOT SUPPORTED verdict.**

Measured on unmodified code (one `_run()`): `alpha = -0.11626826258784859`,
`alpha_pvalue = 0.030046213650938965` (significant negative). As coded the criteria
are 1/4 PASS; with a signed criterion they are 0/4. Other criteria fail:
`oos_sharpe` -0.7388957737325557, `total_oos_return` -0.44830473955988903 vs
benchmark -0.005636714254514175, DSR p 1.0.

1. Add `_benchmark_alpha_criterion_passes(summary)` returning
   `alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD`,
   and a `_falsification_criteria(summary, dsr)` helper using it. Use both in the
   criteria test and in the metrics test's final verdict conjunction.
2. Update the pinned comment to:
   "Honest verdict: NOT SUPPORTED (0/4 criteria: OOS Sharpe -0.7389 FAIL;
   Total OOS Return -0.4483 vs Benchmark -0.0056 FAIL; DSR p=1.0 FAIL;
   Alpha p=0.0300 would pass p-value-only, but alpha=-0.1163 is negative, so the
   signed criterion FAILS; verdict remains NOT SUPPORTED (0/4))."
3. Add `test_benchmark_alpha_criterion_requires_positive_alpha()` mirroring the
   CSMR commodity guard: assert `summary["alpha"] < 0`,
   `summary["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD`,
   `criteria["benchmark_alpha_pvalue_lt_0.05"] is False`, and
   `not all(criteria.values())`; add it to `__main__`.
4. Do not change `_EXPECTED` (`alpha` and `alpha_pvalue` are already pinned at
   -0.11626826258784859 / 0.030046213650938965, tolerances 1e-3 / 5e-4), thresholds,
   fixtures, CLI defaults, or the V36 label. Do not edit `scripts/walk_forward.py`.
   Do not retune to force SUPPORT.
5. Run `pytest tests/test_walk_forward_csmr_benchmark_aware_futures_real.py -q`
   under `/tmp/quantenv` (expect ~2-4 min; 4 -> 5 passed), confirm `git diff` shows
   only intended test edits and no tracked JSON drift. Commit only if explicitly asked.

Follow-ups (do not bundle): apply the same signed helper to the 5 commodity_real
siblings and the other 8 `futures_real` benchmark-aware tests (verdict-neutral
today), then audit the remaining ~255 benchmark-aware tests in bounded family
batches; document the two-sided pattern in `examples/falsifiable_hypothesis_example.py:103`
only after checking for example tests. Keep the 64/64 tally, V65, and held-out
evaluation closed.

Constraints: offline, committed fixtures only, no live network,
`QUANT_ALLOW_HELDOUT` unset, no V65, no `results/resolution_floor/` edits,
no threshold/bound/pin/CLI-default changes, no weakened validation, no
commits unless explicitly asked.

Relevant files:
- `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_futures_real.py:238-270` (criteria), `:276-357` (comment/_EXPECTED/metrics).
- `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_commodity_real.py:238-409` (reference implementation from `a30f2ae1`).
- `HANDOFF_SESSION_321.md` (full evidence and next-task spec).
