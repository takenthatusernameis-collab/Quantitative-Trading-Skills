# Handoff — Session 323 (2026-12-20): sector_etf_real + largecap volmom signed guard applied (6 files, 30/30 green); next task: continue family-batch audit (crypto_real_expanded batch)

## Assignment executed
From `HANDOFF_SESSION_CURRENT.md` (originating Session 322): apply the signed benchmark-alpha guard to the next bounded family batch — `largecap_single_name_volatility_managed_momentum_benchmark_aware` + the 5 sector_etf_real files (carry, dual_momentum, cslv, sma_crossover, time_series_momentum) — using the SYNTHETIC unit guard for verdict-neutral files and the INTEGRATION guard for significant-negative files, without changing any verdict.

All six turned out VERDICT-NEUTRAL (alpha_pvalue 0.135–0.887 > 0.05), so all six use the synthetic unit guard; no criteria-count changes and no verdict changes. No significant-negative files appeared in this batch.

## What changed (6 files, all under skills/quantitative-backtesting/tests/)
Per file, the same edit set:
- Added `_benchmark_alpha_criterion_passes(summary)` — SIGNED: `alpha is not None and pval is not None and float(alpha) > 0.0 and float(pval) < ALPHA_PVALUE_THRESHOLD`.
- Added `_falsification_criteria(summary, dsr)` returning the 4 keys with criterion 4 = signed helper (each file's original key names preserved: `oos_sharpe_gt_zero`, `oos_sharpe_gt_0.00`, `oos_sharpe_gt_0.50`, `oos_sharpe_gt_0` as appropriate).
- Replaced the inline p-value-only criteria dict with `criteria = _falsification_criteria(summary, dsr)`.
- Replaced the metrics verdict p-value-only assertion/composite clause with `assert not _benchmark_alpha_criterion_passes(summary)` / `and _benchmark_alpha_criterion_passes(summary)`.
- Added `test_benchmark_alpha_criterion_requires_positive_alpha()` — SYNTHETIC unit test of the helper (neg+significant→False, pos+significant→True, pos+not-significant→False, None→False) — and wired it into `__main__`.
- Updated pinned comments to honest verdict-neutral form. Two comments were STALE relative to the pinned metrics and were corrected: carry (old said 1/4 with OOS Sharpe 0.4308; pinned is 0.0838 → 0/4) and time_series_momentum (old said 2/4 with Sharpe 0.4538 / Return 0.8887; pinned is 0.1849 / 0.1954 → 0/4).

Per-file pinned metrics (alpha, alpha_pvalue) and criteria counts after the change:
1. `..._largecap_single_name_volatility_managed_momentum...` (V17): alpha +0.03087, p 0.13531 → 0/4, NOT SUPPORTED.
2. `..._carry_benchmark_aware_sector_etf_real` (V30): alpha +0.01779, p 0.48657 → 0/4, NOT SUPPORTED.
3. `..._dual_momentum_benchmark_aware_sector_etf_real` (V33): alpha +0.04536, p 0.28721 → 1/4, NOT SUPPORTED.
4. `..._cslv_benchmark_aware_sector_etf_real` (V31): alpha +0.00357, p 0.86274 → 0/4, NOT SUPPORTED.
5. `..._sma_crossover_benchmark_aware_sector_etf_real` (V48): alpha_pvalue 0.88748 (alpha not pinned) → 0/4, NOT SUPPORTED.
6. `..._time_series_momentum_benchmark_aware_sector_etf_real` (V47): alpha +0.01617, p 0.50491 → 0/4, NOT SUPPORTED.

No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits; no commits (per constraint). Working tree: 6 modified test files, UNCOMMITTED.

## What was actually verified (evidence)
- `cd skills/quantitative-backtesting && /tmp/quantenv/bin/python -m pytest <6 files> -q -p no:cacheprovider` → **30 passed (6×5: runs, held_out, falsification, metrics_pinned, synthetic guard) in 349.73s**. 72 benign warnings (single-asset z-score/quantile fallbacks on single-asset panels — intentional, noted in prior handoffs).
- `git status`: only the 6 test files modified; **NO `results/` JSON drift** (verified with `git status --short -- results/`).
- Metrics pins pass at their tolerances (alpha, alpha_pvalue, DSR p, returns, counts), so the verdicts/criteria counts are unchanged: 0/4, 1/4, 0/4, 0/4, 0/4, 0/4 respectively — all NOT SUPPORTED.
- Syntax clean (`py_compile` OK) on all 6; old p-value-only criterion expressions (`alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD` and standalone `alpha_pvalue" < ALPHA_PVALUE_THRESHOLD`) removed from all 6 (grep-confirmed 0 occurrences); synthetic guard wired into all 6 `__main__` blocks.

## Deviation / note for the next agent
- The integration guard (real-run alpha<0) is only correct for files with SIGNIFICANT NEGATIVE alpha (`alpha_pvalue<0.05 AND alpha<0`, e.g. V36 futures CSMR, commodity CSMR). For verdict-neutral files it would FAIL → synthetic unit guard. This batch was all verdict-neutral.
- The authoritative remaining set is defined by grep, not by handoff prose: `grep -l 'alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD' tests/*.py` → **48 files** after this batch. The 322 handoff's "~58" was an approximate prose count that included files with different inline structures; use the grep list.
- Two stale pinned comments (carry, tsmom) were fixed as part of the honest-comment requirement; if a next agent re-runs and sees different criteria counts, re-check pins rather than assuming the comment.

## What remains unresolved
- 48 files still use the p-value-only criterion expression (grep list). Categories: crypto_real_expanded (ema_crossover, csm, csmr, dual_momentum, sma_crossover, tsmom), fx_real (cslv, csm, dual_momentum, sma_crossover, fx_real_carry_mean_reversion, tsmom), index_etf_real (carry, cross_sectional_low_volatility, csm, dual_momentum, sma_crossover, tsmom), largecap_single_name_real (csmr, csm, cross_sectional_low_volatility, cross_sectional_momentum, dual_momentum, sma_crossover, time_series_momentum), sector_etf (csm, cross_sectional_mean_reversion, cross_sectional_momentum), real triples (bollinger, donchian, hmm, macd, mean_reversion, simple_momentum, volatility_targeting), plus aapl_googl pair and `positive_control_synthetic_trending_panel.py`. Some have different inline structures (multi-pair `_run`, tuple criteria) and need per-file handling.
- Resolution-floor provenance gap accepted (not fixable in-repo); DIVERGED gate stands; §8.5 crypto funding-rate limitation chronology-locked.

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral files — would FAIL; use synthetic unit guard.
- Re-running the full multi-hour suite for a 6-file batch — unnecessary (focused ~5.8 min).
- Re-opening the 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked (currently uncommitted; the prior session 322 work was committed as `3650cbc`, this batch is not).

## One precise next task for the next agent
**Continue the family-batch audit with the next bounded batch: the 6 crypto_real_expanded benchmark-aware files from the grep list — `test_walk_forward_ema_crossover_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_csm_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_tsmom_benchmark_aware_crypto_real_expanded.py`.**

For each: run it first to read the actual alpha/alpha_pvalue, then apply the INTEGRATION guard if significant-negative (alpha<0 AND p<0.05) and the SYNTHETIC unit guard otherwise; add the two helpers, route the criteria dict through `_falsification_criteria`, route the metrics verdict through `_benchmark_alpha_criterion_passes`, add the appropriate guard test, update the pinned comment to honest form, wire `__main__`, run pytest under `/tmp/quantenv`, confirm green + no JSON drift + only intended edits. Do not change any verdict or pin. Then continue with fx_real (6 files from the grep list) as the following batch.

Reference: this batch's 6 files (pattern); V36 futures CSMR (`e1c720e`) / commodity CSMR (`a30f2ae1`) for the integration-guard form; multi_pair_zscore (`b4e68fa`) and the Session 322 triple files for the synthetic-guard form.

Constraints: offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no V65, no validation weakening, no threshold/pin/JSON/CLI-default changes, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

## Relevant files
- This batch (6 files) as listed above; helpers at ~line 80 (before `_build_panel`), criteria call in the runs/falsification test, metrics routing near the end, synthetic guard before `__main__`.
- Remaining grep list (48 files) is authoritative; prose in the 322 handoff is non-exhaustive.
- Templates: V36/commodity CSMR (integration guard), multi_pair_zscore + Session 322 triple files (synthetic guard).

(End of file)