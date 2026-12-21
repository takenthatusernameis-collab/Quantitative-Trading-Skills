# Handoff — reproducibility re-verification sweep COMPLETE (all 47 benchmark_aware_real files green)

## What changed
Nothing was modified (verification only; tree clean, no commit).

## What was verified
Re-ran `__main__` (prints `OK`, asserts pinned `EXPECTED` at `REL_TOL=1e-3`, verdict NOT SUPPORTED unless otherwise noted) for every `skills/quantitative-backtesting/tests/*benchmark_aware_real_*.py` file — all 47 files print `OK`. No pinned-number drift detected; all honesty pins hold. Each run ~2-8 s.

Files confirmed OK this sweep (all 47):
- test_bollinger_bands_benchmark_aware_real_aapl.py
- test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py
- test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py
- test_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py
- test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_donchian_breakout_benchmark_aware_real_aapl.py
- test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py
- test_dual_momentum_benchmark_aware_real_aapl_googl.py (verdict SUPPORTED)
- test_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py (verdict SUPPORTED)
- test_ema_cross_benchmark_aware_real_aapl.py (verdict SUPPORTED)
- test_ema_cross_benchmark_aware_real_triple_aapl_msft_googl.py (verdict SUPPORTED)
- test_kelly_criterion_benchmark_aware_real_aapl.py
- test_macd_benchmark_aware_real_aapl.py
- test_macd_benchmark_aware_real_triple_aapl_msft_googl.py
- test_mean_reversion_benchmark_aware_real_aapl.py
- test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
- test_rsi_benchmark_aware_real_pair_aapl_googl.py
- test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py
- test_rsi_mean_reversion_benchmark_aware_real_aapl.py
- test_simple_momentum_benchmark_aware_real_aapl.py
- test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_sma_crossover_benchmark_aware_real_aapl.py
- test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py
- test_volatility_targeting_benchmark_aware_real_aapl.py (verdict SUPPORTED)
- test_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py (verdict SUPPORTED)
- test_walk_forward_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_hmm_regime_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_macd_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_rsi_mean_reversion_benchmark_aware_real_pair_aapl_googl.py
- test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_time_series_momentum_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py
- test_walk_forward_zscore_benchmark_aware_real_triple_aapl_msft_googl.py
- test_walk_forward_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
- test_zscore_benchmark_aware_real_triple_aapl_msft_googl.py
- test_zscore_mean_reversion_benchmark_aware_real_aapl_googl.py
- test_zscore_mean_reversion_benchmark_aware_real_pair_aapl_googl.py
- test_zscore_mean_reversion_benchmark_aware_real_pair_multi_pair_aapl_googl.py
- test_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py

(Previously confirmed this same environment in sessions 326/331/332:
 test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py,
 test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py,
 test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py,
 test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py.)

`git status`: clean. No files modified, no commits.

## What remains unresolved
- `test_heldout_evaluation_top2_families.py` remains gated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict in training window) — out of scope unless re-scoped.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage — labelled, do not regenerate in place.
- No new pre-registration / no V65 / no held-out per existing constraints.

## Approaches already failed / avoided (do not repeat)
- Re-doing already-green reproducibility files (sweep now complete across all 47).
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Re-opening held-out / §8.5 / REGENERATION_PLAN §18.

## One precise next task
Run the focused regression slice to lock the baseline green after the completed sweep:

```
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_walk_forward.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short
```

Expect green (baseline was 352 passed, 11 skipped). If green, the next agent should then select a new bounded methodological gap (prefer honesty/robustness/reproducibility improvements, not another strategy falsification test).

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no validation weakened; no `panel_warmup` flip; no threshold/pin/fixture/CLI-default changes; no commits unless explicitly asked; all regression guards remain green.

(End of file)
