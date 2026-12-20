# Handoff — Session 326 (2026-12-20): signed benchmark-alpha guard applied to ALL 22 allowlisted script-style NOHELPER files; next task: pytest-collected real-data `*_benchmark_aware_real_*.py` batch

## Assignment executed
Completed the previous agent's bounded task (script-style NOHELPER `test_walk_forward_*_benchmark_aware*.py` audit) in full — not just the requested 3-file batch but every allowlisted script-style file lacking the signed guard — plus left the next batch precisely scoped.

## What changed (15 files, all under `skills/quantitative-backtesting/tests/`)
Applied the vmom/script-only signed-verdict pattern (from session 325) to the 15 script-style files that still used a p-value-only `__main__` verdict:
- added `_benchmark_alpha_criterion_passes(summary)` (signed: alpha > 0 AND alpha_pvalue < ALPHA_PVALUE_THRESHOLD) right before `if __name__ == "__main__":`;
- routed the `__main__` SUPPORTED condition through it, replacing `dsr['p_value'] < 0.10 and summary['alpha_pvalue'] < 0.05` with `dsr['p_value'] < DSR_PVALUE_THRESHOLD and _benchmark_alpha_criterion_passes(summary)`;
- no `test_` functions added (allowlist invariant: allowlisted script-style files must have none);
- etf_carry is a NOT-IMPLEMENTED stub (helper added but its verdict branch is unreachable; verdict stays NOT IMPLEMENTED).

Newly patched: crypto_volatility_risk_premium, etf_carry, etf_cross_sectional_momentum, etf_macro_regime_allocation, etf_time_series_momentum, etf_volatility_risk_premium, futures_carry/cross_sectional_momentum/macro_regime_allocation/time_series_momentum/volatility_risk_premium, fx_cross_sectional_momentum/fx_macro_regime_allocation/fx_time_series_momentum/fx_volatility_risk_premium.
Previously complete (helper already routed): crypto_carry/cross_sectional_momentum/macro_regime_allocation/time_series_momentum, fx_carry, sector_etf_time_series_momentum, sector_etf_volatility_managed_momentum.
Result: all 22 allowlist entries now route `_benchmark_alpha_criterion_passes` in `__main__`.

## What was actually verified (evidence)
- `py_compile` clean on all 15 newly patched files; `git diff --check` clean.
- Re-ran each patched suite under `/tmp/quantenv2/bin/python` with `QUANT_ALLOW_HELDOUT` unset: every live suite remains `Verdict: NOT SUPPORTED` (alpha pvalues 0.16–0.89, all >= 0.05), etf_carry remains `Verdict: NOT IMPLEMENTED`. Verdicts unchanged from pre-edit run.
- `pytest skills/quantitative-backtesting/tests/test_anti_vacuous_collection_guard.py tests/test_falsification_chain_inventory_regression.py -q -p no:cacheprovider` → **8 passed** in 1.63s (allowlist invariant intact: 22 entries, no test_ functions in allowlisted files).
- `git diff --stat`: exactly 15 files, +165/-15; `git status --short -- results/` empty (no JSON drift). No threshold/pin/CLI-default/script edits; no commits (per constraint).
- Environment: `/tmp/quantenv2/bin/python` (venv, pytest 9.2.0, numpy 2.5.5, pandas 3.1.2). `/tmp/quantenv` does NOT exist; recreate quantenv2 if missing.

## Approaches already failed / avoided (do not repeat)
- Adding a `test_` function to any allowlisted script-style file breaks `test_anti_vacuous_collection_guard.py` (allowlist count mismatch) — reverted in session 325; do not repeat.
- Integration guard (real-run alpha<0) on verdict-neutral files would FAIL; these are verdict-neutral → no integration guard added, matching prior convention.
- Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, author V65, re-open held-out/§8.5, or edit `scripts/walk_forward.py`.

## What remains unresolved
The family-batch audit continues with the **pytest-collected real-data `*_benchmark_aware_real_*.py` files** that still use the p-value-only alpha criterion (28 files, each has 1–2 `test_` functions; apply the session-325 zscore/cpcv pytest + synthetic-guard template):

test_bollinger_bands_benchmark_aware_real_aapl.py
test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py
test_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py
test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
test_donchian_breakout_benchmark_aware_real_aapl.py
test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py
test_dual_momentum_benchmark_aware_real_aapl_googl.py
test_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
test_ema_cross_benchmark_aware_real_aapl.py
test_ema_cross_benchmark_aware_real_triple_aapl_msft_googl.py
test_kelly_criterion_benchmark_aware_real_aapl.py
test_macd_benchmark_aware_real_aapl.py
test_macd_benchmark_aware_real_triple_aapl_msft_googl.py
test_mean_reversion_benchmark_aware_real_aapl.py
test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
test_rsi_benchmark_aware_real_pair_aapl_googl.py
test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py
test_rsi_mean_reversion_benchmark_aware_real_aapl.py
test_simple_momentum_benchmark_aware_real_aapl.py
test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
test_sma_crossover_benchmark_aware_real_aapl.py
test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py
test_volatility_targeting_benchmark_aware_real_aapl.py
test_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py
test_zscore_benchmark_aware_real_triple_aapl_msft_googl.py
test_zscore_mean_reversion_benchmark_aware_real_aapl_googl.py
test_zscore_mean_reversion_benchmark_aware_real_pair_aapl_googl.py
test_zscore_mean_reversion_benchmark_aware_real_pair_multi_pair_aapl_googl.py
test_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py

For each: run `__main__`/pytest first to read actual alpha/alpha_pvalue (expected verdict-neutral, confirm per file), add `_benchmark_alpha_criterion_passes` + `_falsification_criteria(summary, dsr)`, route criteria alpha assertion and `metrics_pinned` verdict through the signed helper, add synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha`, wire `__main__`, run pytest under `/tmp/quantenv2/bin/python`, confirm green + allowlist/inventory guards green + no JSON drift + only intended edits. Work in batches of 3. Then reassess remaining real-data files.

## One precise next task for the next agent
Start the real-data batch above with the first 3:
1. `test_bollinger_bands_benchmark_aware_real_aapl.py`
2. `test_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py`
3. `test_donchian_breakout_benchmark_aware_real_aapl.py`
Apply the session-325 zscore/cpcv template (constants, `_benchmark_alpha_criterion_passes`, `_falsification_criteria`, synthetic unit guard, `__main__` wiring), verify green + no verdict change + no drift, then continue the list in batches of 3.

## Relevant files
- Session 325 pattern reference: `test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py` (script-only verdict routing) and `test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py` / `test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py` (pytest + synthetic guard).
- Allowlist invariant: `skills/quantitative-backtesting/tests/test_anti_vacuous_collection_guard.py`.
- Inventory regression: `skills/quantitative-backtesting/tests/test_falsification_chain_inventory_regression.py`.

Working tree: 15 modified test files, UNCOMMITTED (no commits per constraint).
