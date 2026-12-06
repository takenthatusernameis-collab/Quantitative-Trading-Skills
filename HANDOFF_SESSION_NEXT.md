# Handoff — Next Session: Research Line Concluded

## Status

**Research line concluded.** The complete falsification chain across three universes has been documented in `FALSIFICATION_CHAIN_COMPLETE.md` and verified:

- **Equities (AAPL/MSFT/GOOGL, real data):** 15 families → 15 NOT SUPPORTED (full chain incl. held-out 2025)
- **ETFs (8 tickers, synthetic 3-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)
- **Futures (17 contracts, synthetic 4-factor):** 5 classes → 5 NOT SUPPORTED (walk-forward OOS, held-out 2024 preserved)

**Total: 25 evaluations, 25 NOT SUPPORTED verdicts.**

All 17 regression guard tests pass (4 suites). Working tree clean.

## Constraints for any future session

Per the decision in `FALSIFICATION_CHAIN_COMPLETE.md` Section 10:

1. **No further evaluation on these universes/families.** No family warrants further optimization on any tested universe.
2. **Any new direction requires a fresh pre-registration** before evaluation, with:
   - Genuinely distinct direction (new universe, new hypothesis class, or both)
   - Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
   - Exact pre-registered criteria and excluded held-out period not overlapping any data used so far
   - 3 bps costs, book pricing, `panel_warmup=False` default
   - Honest NOT SUPPORTED over tuned SUPPORT
   - All existing regression guards passing
3. **Do not run held-out evaluation** on 2024 (ETFs/futures) or 2025 (equities) periods.
4. **Do not weaken validation** or flip `panel_warmup=True`.
5. **All existing regression guards must continue to pass.**

## One precise next task (if continuing)

**Create a new pre-registration document** (`NEXT_DIRECTION_PREREGISTRATION_V4.md` or similar) for a genuinely distinct research direction, following the template and constraints above. No evaluation may run until that pre-registration is complete and reviewed.

## Verification commands (for reference)

```bash
# Equities walk-forward
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py

# ETFs walk-forward
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py

# Futures walk-forward
python3 skills/quantitative-backtesting/tests/run_benchmark_aware_futures_suite.py

# Regression guards
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py -v
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py -v
```

---

*This research line is complete. The primary evidence artifact is `FALSIFICATION_CHAIN_COMPLETE.md`.*