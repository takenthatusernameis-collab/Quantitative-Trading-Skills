# Handoff — Session 323 (2026-12-20): sector_etf_real + largecap volmom signed guard applied (6 files, 30/30 green); next task: continue family-batch audit (crypto_real_expanded batch)

> Full detail, per-file alpha/pvalues, comment corrections, and the 48-file grep-defined remaining set: see `HANDOFF_SESSION_323.md`.

## What changed
Applied the signed benchmark-alpha guard to the next family batch: `largecap_single_name_volatility_managed_momentum_benchmark_aware` + the 5 sector_etf_real files (carry, dual_momentum, cslv, sma_crossover, time_series_momentum). Per file: added `_benchmark_alpha_criterion_passes` (signed: alpha>0 AND p<0.05) and `_falsification_criteria`; replaced inline criteria with the helper; replaced metrics verdict p-value-only asserts/composites with the helper; added `test_benchmark_alpha_criterion_requires_positive_alpha` (synthetic unit guard) + `__main__` wiring; updated pinned comments. All six are verdict-neutral (alpha_pvalue 0.135–0.887) → synthetic unit guard, criteria counts unchanged, verdicts unchanged (NOT SUPPORTED). Two stale pinned comments (carry, tsmom) corrected to the pinned metrics (both 0/4).

## Key deviation (read before applying to more files)
The integration guard (real-run alpha<0) only fits files with SIGNIFICANT NEGATIVE alpha (`alpha_pvalue<0.05 AND alpha<0`: V36/commodity CSMR, fixed in e1c720e/a30f2ae1). For VERDICT-NEUTRAL files (`alpha_pvalue>=0.05`) it would FAIL → synthetic unit guard. Significant-negative files change criteria count 1/4→0/4 (intended); verdict-neutral files unchanged.

## What was actually verified
- pytest on the 6 files: **30 passed (6×5) in 349.73s** under `/tmp/quantenv` (`-p no:cacheprovider`); 72 benign warnings (single-asset fallbacks).
- `git status`: only the 6 test files modified; **no `results/` JSON drift**.
- Criteria counts after change: 0/4, 0/4, 1/4, 0/4, 0/4, 0/4 — all NOT SUPPORTED unchanged; metrics pins intact. Old p-value-only patterns removed (grep-confirmed 0). Syntax clean.

## What remains unresolved
- **48 files** still use `alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD` (grep-defined, authoritative; the 322 prose list was non-exhaustive): crypto_real_expanded (6: ema_crossover, csm, csmr, dual_momentum, sma_crossover, tsmom), fx_real (6), index_etf_real (6), largecap_single_name_real (7), sector_etf (3), real triples (7), aapl_googl pair, positive_control. Some have multi-run/tuple structures needing per-file handling.
- Resolution-floor provenance gap accepted; DIVERGED gate stands; §8.5 crypto funding chronology-locked.

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral files — would FAIL; use synthetic unit guard.
- Full multi-hour suite for a 6-file batch — unnecessary (focused ~6 min).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping panel_warmup, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked (this batch uncommitted; 322 work committed as 3650cbc).

## One precise next task
**Continue the family-batch audit with the next bounded batch: the 6 crypto_real_expanded benchmark-aware files — `test_walk_forward_ema_crossover_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_csm_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py`, `test_walk_forward_tsmom_benchmark_aware_crypto_real_expanded.py`.**

For each: run to read actual alpha/pvalue, then INTEGRATION guard if significant-negative else SYNTHETIC unit guard; add helpers, route criteria and metrics verdict, add guard, update pinned comment, wire `__main__`, run pytest under `/tmp/quantenv`, confirm green + no JSON drift + only intended edits; do not change any verdict/pin. Then fx_real (6 grep files) as the following batch.

Constraints: offline/committed fixtures, `QUANT_ALLOW_HELDOUT` unset, no V65, no validation weakening, no threshold/pin/JSON/CLI-default changes, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep 64/64 tally, V65 closed.

(End of file)