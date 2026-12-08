# Handoff — Next Session: V38 Complete; V39 Pending

## Status

**V38 executed (futures_real + multi_pair_zscore_mean_reversion): NOT SUPPORTED.** The honest falsification chain continues across universes with real-market fixtures:

- **Equities (AAPL/MSFT/GOOGL, real data):** 15 families → 15 NOT SUPPORTED (full chain incl. held-out 2025)
- **ETFs (8 tickers, synthetic 3-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures (17 contracts, synthetic 4-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Crypto (11 symbols, synthetic 3-factor with funding rates):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **FX (10 symbols, synthetic multi-factor with carry):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures real (17 contracts, real data):** 6 classes (CSM V23, TSMOM V20, low_volatility V35, CSMR V36, vol_managed_momentum V37, multi_pair_zscore_mean_reversion V38) → 6 NOT SUPPORTED (walk-forward OOS, held-out 2024-12-30..2025-12-30 preserved)

**Total: 39 evaluations (V1–V38), 39 NOT SUPPORTED verdicts.** (V10 was an earlier futures CSMOM with different cost structure; V23 superseded it.)

All 20 regression guard tests pass (4 suites: 3/3, 4/4, 5/5, 8/8). V35's, V36's, V37's, and V38's own `metrics_pinned` guards pass (4/4 each). Working tree clean (2 new files: pre-registration + test file).

## Constraints for any future session

Per the decision in `FALSIFICATION_CHAIN_COMPLETE_V3.md` Section 12 and the V24–V38 cadence:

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

**Create a new pre-registration document** (`NEXT_DIRECTION_PREREGISTRATION_V39.md`) for a genuinely distinct research direction, following the template and constraints above. No evaluation may run until that pre-registration is complete and reviewed.

Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V38 pair):
- **fx_real + dual_momentum** (new hypothesis class on fx_real; 10 currency pairs; dual_momentum not tested on fx_real).
- **index_etf_real + dual_momentum** (new hypothesis class on index_etf_real; 6 ETFs; dual_momentum not tested on index_etf_real).
- **index_etf_real + carry** (new hypothesis class on index_etf_real; carry strategy not tested on index_etf_real).
- **crypto_real + cross_sectional_momentum** (new universe/class pair; crypto_real has 2 assets BTC/ETH, but cross-sectional needs >2; may need larger universe).
- Any other pair not in the closed list above.

## Verification commands (for reference)

```bash
# V38 Futures real multi-pair z-score mean reversion walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py -v

# V37 Futures real volatility-managed momentum walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_vol_managed_momentum_benchmark_aware_futures_real.py -v

# V36 Futures real cross-sectional mean reversion walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_futures_real.py -v

# V35 Futures real low-volatility walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_futures_real.py -v

# Regression guards
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
```

---

*V1–V38 complete: all honest NOT SUPPORTED. The primary evidence artifacts are the pre-registration documents and the suite of benchmark-aware walk-forward tests. Any continuation requires a fresh pre-registration for a genuinely distinct direction.*