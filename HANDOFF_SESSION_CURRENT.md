# Handoff — Session: largecap_single_name_real signed-guard batch applied (10 files, 50/50 green); next task: real_triple batch

## What changed
Applied the signed benchmark-alpha guard to the complete `largecap_single_name_real` family (10 files, all under `skills/quantitative-backtesting/tests/`):

Integration guard (significant-negative alpha, `alpha<0 AND p<0.05`) — criteria count 1/4→0/4 (intended), verdict stays NOT SUPPORTED:
- `test_walk_forward_cross_sectional_mean_reversion_benchmark_aware_largecap_single_name_real.py` (V50): alpha -0.06346, p 0.02872 → real-run guard asserts alpha<0, p<0.05, signed criterion FAILS, not all criteria.
- `test_walk_forward_largecap_single_name_cross_sectional_mean_reversion_benchmark_aware.py` (V14): alpha -0.06346, p 0.02872 → same integration guard.

Synthetic unit guard (verdict-neutral / significant-positive alpha; criteria count and verdict unchanged):
- `test_walk_forward_cross_sectional_momentum_benchmark_aware_largecap_single_name_real.py` (V51): alpha +0.03711, p 0.2437 → 0/4, NOT SUPPORTED.
- `test_walk_forward_dual_momentum_benchmark_aware_largecap_single_name_real.py` (V53): alpha +0.23195, p 0.0128 (significant POSITIVE → integration guard alpha<0 would FAIL, so synthetic) → 3/4, NOT SUPPORTED.
- `test_walk_forward_largecap_single_name_cross_sectional_low_volatility_benchmark_aware.py` (V13): alpha +0.02217, p 0.5183 → 0/4, NOT SUPPORTED.
- `test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py` (V15): alpha +0.03711, p 0.2437 → 0/4, NOT SUPPORTED.
- `test_walk_forward_largecap_single_name_dual_momentum_benchmark_aware.py` (V18): alpha +0.23195, p 0.0128 → 3/4, NOT SUPPORTED.
- `test_walk_forward_largecap_single_name_time_series_momentum_benchmark_aware.py` (V16): alpha +0.05491, p 0.0835 → 0/4, NOT SUPPORTED.
- `test_walk_forward_sma_crossover_benchmark_aware_largecap_single_name_real.py` (V49): alpha not pinned, p 0.4489 → 0/4, NOT SUPPORTED.
- `test_walk_forward_time_series_momentum_benchmark_aware_largecap_single_name_real.py` (V52): alpha +0.05491, p 0.0835 → 0/4, NOT SUPPORTED.

Per file: added `_benchmark_alpha_criterion_passes(summary)` (signed: alpha>0 AND p<0.05) and `_falsification_criteria(summary, dsr)` (original key names preserved per file: `oos_sharpe_gt_0` or `oos_sharpe_gt_zero`); replaced inline p-value-only criteria dict with the helper; routed metrics verdict through `_benchmark_alpha_criterion_passes(summary)`; added guard test (integration for the two significant-negative files, synthetic unit test for the other eight) and wired it into `__main__`. Fixed a key-name mismatch in V50 (`oos_sharpe_gt_zero`→`oos_sharpe_gt_0`) caught by the falsification key-presence assertion.

No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits; no commits (per constraint). All ten files remain NOT SUPPORTED; verdicts unchanged.

## What was actually verified
- `cd skills/quantitative-backtesting && /tmp/quantenv/bin/python -m pytest <10 largecap files> -q -p no:cacheprovider` → **50 passed** in 1474.01s. (Initial run caught the V50 key-name mismatch; fixed and re-ran V50: 5 passed.)
- `py_compile` clean on all 10.
- `git status`: only the 10 test files modified; **no `results/` JSON drift** (`git status --short -- results/` empty).
- Grep: 0 remaining `alpha_pvalue", 1.0) < ALPHA_PVALUE_THRESHOLD` / `alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD` criteria definitions in the 10 patched files (the 2 remaining matches in the significant-negative files are the intentional integration-guard assertions that the real run's alpha is significant).

## What remains unresolved
- **17 files** still use the p-value-only alpha criterion (authoritative grep list). Categories: real_triple (9: bollinger, donchian, dual_momentum, hmm_regime, macd, mean_reversion, simple_momentum, sma_crossover, volatility_targeting), crypto_real (2: csmr, crypto_real_time_series_momentum), sector_etf (3: csm, cross_sectional_mean_reversion, cross_sectional_momentum), index_etf (1: index_etf_cross_sectional_low_volatility), real_pair (1: rsi_mean_reversion), positive_control (1). All appear verdict-neutral (alpha_pvalue>=0.05) except check per file before choosing guard type.
- `test_heldout_evaluation_top2_families.py` still uses `metrics["alpha_pvalue"] < ALPHA_PVALUE_THRESHOLD` (lines 330, 406) but is a held-out evaluation harness, not a strategy family batch; out of scope for this audit unless re-scoped.
- Resolution-floor provenance gap accepted; DIVERGED gate stands; §8.5 crypto funding chronology-locked.

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral or significant-positive files — would FAIL; use synthetic unit guard. Verified for V53/V18 (significant positive) and all neutral files.
- Full multi-hour suite for a batch — unnecessary (focused ~25 min for 10 files).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked (this batch uncommitted; prior batches committed as `2b1bb96` crypto, `a82be9b` fx_real, `5307250` index_etf_real, `3650cbc` sector_etf/largecap volmom).

## One precise next task
**Continue the family-batch audit with the next bounded batch: the 9 real_triple benchmark-aware files from the grep list — `test_walk_forward_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_hmm_regime_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_macd_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py`.**

For each: run it first to read actual alpha/pvalue, then apply the INTEGRATION guard if significant-negative (alpha<0 AND p<0.05) and the SYNTHETIC unit guard otherwise; add the two helpers, route the criteria dict through `_falsification_criteria` (preserving each file's original `oos_sharpe_gt_*` key name), route the metrics verdict through `_benchmark_alpha_criterion_passes`, add the appropriate guard test, update the pinned comment to honest form if present, wire `__main__`, run pytest under `/tmp/quantenv`, confirm green + no JSON drift + only intended edits. Do not change any verdict or pin. Then continue with crypto_real (2 files) as the following batch.

Constraints: offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no V65, no validation weakening, no threshold/pin/JSON/CLI-default changes, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

(End of file)
