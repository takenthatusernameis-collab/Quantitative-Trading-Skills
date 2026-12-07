# Handoff — Next Session: V35 Complete; V36 Pending

## Status

**V35 executed (futures_real + cross_sectional_low_volatility): NOT SUPPORTED.** The honest falsification chain continues across universes with real-market fixtures:

- **Equities (AAPL/MSFT/GOOGL, real data):** 15 families → 15 NOT SUPPORTED (full chain incl. held-out 2025)
- **ETFs (8 tickers, synthetic 3-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures (17 contracts, synthetic 4-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Crypto (11 symbols, synthetic 3-factor with funding rates):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **FX (10 symbols, synthetic multi-factor with carry):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures real (10 contracts, real data):** 1 class (low_volatility V35) → 1 NOT SUPPORTED (walk-forward OOS, held-out 2024-12-30..2025-12-30 preserved)

**Total: 36 evaluations (V1–V35), 36 NOT SUPPORTED verdicts.**

All 20 regression guard tests pass (4 suites: 3/3, 4/4, 5/5, 8/8). V35's own `metrics_pinned` guard passes (4/4). Working tree clean (2 new files: pre-registration + test file).

## Constraints for any future session

Per the decision in `FALSIFICATION_CHAIN_COMPLETE_V3.md` Section 12 and the V24–V35 cadence:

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

**Create a new pre-registration document** (`NEXT_DIRECTION_PREREGISTRATION_V36.md`) for a genuinely distinct research direction, following the template and constraints above. No evaluation may run until that pre-registration is complete and reviewed.

Leading candidate direction (confirm distinctness before finalizing — must NOT re-test any closed V1–V35 pair):
- **futures_real + cross_sectional_momentum_rank** (new hypothesis class on futures; futures_real CSM V23, TSMOM V20, low_volatility V35 closed; CSMR on futures_real not yet evaluated; 17 committed futures_real fixtures).
- Any other pair not in the closed list above.

## Verification commands (for reference)

```bash
# V35 Futures real low-volatility walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_futures_real.py -v

# V34 FX real low-volatility walk-forward
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_fx_real.py -v

# Regression guards
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
```

---

*V1–V35 complete: all honest NOT SUPPORTED. The primary evidence artifacts are the pre-registration documents and the suite of benchmark-aware walk-forward tests. Any continuation requires a fresh pre-registration for a genuinely distinct direction.*
