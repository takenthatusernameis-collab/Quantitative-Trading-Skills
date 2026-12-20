# Handoff — Session 325: crypto_real benchmark-aware batch applied (2 files, 10/10 green); next task: sector_etf batch

## What changed
Applied the signed benchmark-alpha guard to the complete `crypto_real` benchmark-aware family (2 files, both under `skills/quantitative-backtesting/tests/`). Per file: added `_benchmark_alpha_criterion_passes(summary)` (signed: alpha>0 AND p<0.05) and `_falsification_criteria(summary, dsr)` (original `oos_sharpe_gt_zero` key preserved), replaced the inline p-value-only `benchmark_alpha_pvalue_lt_0.05` criterion with the helper call, routed the `metrics_pinned` verdict through `_benchmark_alpha_criterion_passes(summary)`, added the synthetic unit guard (`test_benchmark_alpha_criterion_requires_positive_alpha`) and wired it into `__main__`.

Files:
- `test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py` (V8, alpha +0.1248/p 0.258 → non-significant → SYNTHETIC guard)
- `test_walk_forward_csmr_benchmark_aware_crypto_real.py` (V29, alpha −0.0262/p 0.546 → non-significant → SYNTHETIC guard)

Both are verdict-neutral (NOT SUPPORTED), so each got the SYNTHETIC unit guard, not an integration guard. No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits; no verdict changes (all remain NOT SUPPORTED); no commits (per constraint).

## What was actually verified
- `cd skills/quantitative-backtesting && env -u QUANT_ALLOW_HELDOUT /tmp/quantenv/bin/python -m pytest test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py test_walk_forward_csmr_benchmark_aware_crypto_real.py -q -p no:cacheprovider` → **10 passed, 8 warnings in 178.55s** (tsmom 4 + csmr 4 + 2 unit guards).
- `py_compile` clean on both; `git status`: only the 2 test files modified; `git diff --check` clean; **no `results/` JSON drift**.
- Grep: 0 remaining p-value-only alpha criteria in both files.

## What remains unresolved
- **8 files** still use the p-value-only alpha criterion (authoritative grep, excluding intentional integration guards and the held-out harness): sector_etf (3: `csm`, `cross_sectional_mean_reversion`, `cross_sectional_momentum`), index_etf (1: `index_etf_cross_sectional_low_volatility`), real_pair (1: `rsi_mean_reversion_real_pair_aapl_googl`), positive_control (1: `positive_control_synthetic_trending_panel`).
- `test_heldout_evaluation_top2_families.py` (~lines 330, 406) is a held-out harness, out of scope unless re-scoped.
- 4 already-patched files intentionally match the grep via integration guards (`cslv_benchmark_aware_fx_real`, `csmr_benchmark_aware_commodity_real`, `csmr_benchmark_aware_futures_real`, largecap V50/V14) — do not "fix" these.
- Resolution-floor provenance gap accepted; DIVERGED gate stands; §8.5 crypto funding chronology-locked.

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral or significant-positive files — would FAIL; use synthetic unit guard.
- Full multi-hour suite for a batch — unnecessary (focused 2 files = ~179s).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked (this batch uncommitted; prior batches committed as `2b1bb96` crypto, `a82be9b` fx_real, `5307250` index_etf_real, `3650cbc` sector_etf/largecap volmom).

## One precise next task
**Continue the family-batch audit with the next bounded batch: the 3 `sector_etf` benchmark-aware files — `test_walk_forward_csm_benchmark_aware_sector_etf.py`, `test_walk_forward_sector_etf_cross_sectional_mean_reversion_benchmark_aware.py`, `test_walk_forward_sector_etf_cross_sectional_momentum_benchmark_aware.py`.**

For each: run it first to read actual alpha/pvalue, then apply the INTEGRATION guard if significant-negative (alpha<0 AND p<0.05) and the SYNTHETIC unit guard otherwise; add the two helpers, route the criteria dict through `_falsification_criteria` (preserving each file's original `oos_sharpe_gt_*` key), route the metrics verdict through `_benchmark_alpha_criterion_passes`, add the appropriate guard test, update the pinned comment to honest form if present, wire `__main__`, run pytest under `/tmp/quantenv`, confirm green + no JSON drift + only intended edits. Do not change any verdict or pin. Then continue with index_etf (1), real_pair (1), positive_control (1).

Constraints: offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no V65, no validation weakening, no threshold/pin/JSON/CLI-default changes, no `scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the 64/64 tally and V65 closed.

(End of file)
