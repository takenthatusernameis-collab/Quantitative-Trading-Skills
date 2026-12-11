# Handoff — Next Session: V45 Complete; V46 Pending

Chain tally: **64/64 NOT SUPPORTED (V1–V64), chain closed** per
`FALSIFICATION_CHAIN_FINAL_REPORT.md`.

## Status

**V45 executed (commodity_real + sma_crossover): NOT SUPPORTED (2/4 criteria).** The honest falsification chain continues across universes with real-market fixtures:

- **Equities (AAPL/MSFT/GOOGL, real data):** 15 families → 15 NOT SUPPORTED (full chain incl. held-out 2025)
- **ETFs (8 tickers, synthetic 3-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures (17 contracts, synthetic 4-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Crypto (11 symbols, synthetic 3-factor with funding rates):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **FX (10 symbols, synthetic multi-factor with carry):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures real (17 contracts, real data):** 7 classes (CSM V23, TSMOM V20, low_volatility V35, CSMR V36, vol_managed_momentum V37, multi_pair_zscore_mean_reversion V38, sma_crossover V43) → 7 NOT SUPPORTED (walk-forward OOS, held-out 2024-12-30..2025-12-30 preserved)
- **Index ETF real (6 ETFs, real data):** 7 classes (cslv V12, csm V21, tsmom V22, csmr V28, dual_momentum V40, carry V41, sma_crossover V42) → 7 NOT SUPPORTED (walk-forward OOS, held-out 2024-01-01..2025-12-31 preserved)
- **FX real (10 pairs, real data):** 7 classes (carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44) → 7 NOT SUPPORTED (walk-forward OOS, held-out 2024-01-01..2025-12-31 preserved)
- **Commodity real (6 ETFs, real data):** 4 classes (TSMOM V9, CSM V25, low_volatility V32, sma_crossover V45) → 4 NOT SUPPORTED (walk-forward OOS, held-out 2024-01-01..2025-12-31 preserved)

**Total: 45 evaluations (V1–V45), 45 NOT SUPPORTED verdicts.**

All 23 regression guard tests pass (5 suites: 3/3, 5/5, 8/8, 4/4, 3/3). V45's own `metrics_pinned` guard passes (4/4). Working tree clean (2 new files: pre-registration + test file).

## Constraints for any future session

Per the decision in `FALSIFICATION_CHAIN_COMPLETE_V3.md` Section 12 and the V24–V45 cadence:

1. **No further evaluation on closed universe/class pairs.** No family warrants further optimization on any tested universe.
2. **Any new direction requires a fresh pre-registration** before evaluation, with:
   - Genuinely distinct direction (new universe, new hypothesis class, or both)
   - Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
   - Exact pre-registered criteria and excluded held-out period not overlapping any data used so far
   - Costs, book pricing, `panel_warmup=False` default appropriate to the universe
   - Honest NOT SUPPORTED over tuned SUPPORT
   - All existing regression guards passing
3. **Do not run held-out evaluation** on 2024 (ETFs/futures/crypto/FX) or 2025 (equities) or 2024-12-30..2025-12-30 (futures_real) periods.
4. **Do not weaken validation** or flip `panel_warmup=True`.
5. **All existing regression guards must continue to pass.**

## One precise next task (if continuing)

**Create a new pre-registration document** (`NEXT_DIRECTION_PREREGISTRATION_V46.md`) for a genuinely distinct research direction, following the template and constraints above. No evaluation may run until that pre-registration is complete and reviewed.

Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V45 pair):
- **commodity_real + carry** (new hypothesis class on commodity_real; 6 commodity ETFs; carry not tested on commodity_real).
- **commodity_real + dual_momentum** (new hypothesis class on commodity_real; dual_momentum not tested on commodity_real).
- **commodity_real + cross_sectional_mean_reversion** (new hypothesis class on commodity_real; CSMR not tested on commodity_real).
- **sector_etf + sma_crossover** (new hypothesis class on sector_etf; 9 sector ETFs; sma_crossover not tested on sector_etf).
- **sector_etf + time_series_momentum** (new hypothesis class on sector_etf; TSMOM not tested on sector_etf).
- **largecap_single_name_real + sma_crossover** (new hypothesis class on largecap_single_name_real; 10 large-cap stocks; sma_crossover not tested on largecap_single_name_real).
- **largecap_single_name_real + carry** (new hypothesis class on largecap_single_name_real; carry not tested on largecap_single_name_real).
- Any other pair not in the closed list above.

## Verification commands (for reference)

```bash
# V45 Commodity real SMA crossover walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py -v

# V44 FX real SMA crossover walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_fx_real.py -v

# V43 Futures real SMA crossover walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_futures_real.py -v

# V42 Index ETF real SMA crossover walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py -v

# Regression guards
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked.py -v
```

---

*V1–V45 complete: all honest NOT SUPPORTED. The primary evidence artifacts are the pre-registration documents and the suite of benchmark-aware walk-forward tests. Any continuation requires a fresh pre-registration for a genuinely distinct direction.*
