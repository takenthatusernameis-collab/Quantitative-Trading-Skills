# Handoff — Session 204: Protocol C regression test added

## Prior assignment executed
Added a committed regression test pinning Protocol C (24/12/12, `lookback=252`, `panel_warmup=True`) for all four strategy families, asserting non-vacuity (`periods_with_position == n_periods`) and finite OOS Sharpe, with n=3 labeled UNDERPOWERED.

## What changed (new files only; nothing existing modified)
- `skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py` — regression test with 5 test functions (4 per-family + 1 summary).

## What was actually verified (evidence)
```
python3 skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py
```
All 5 tests PASS:
- `test_protocol_c_sma_crossover_non_vacuous_finite_sharpe`
- `test_protocol_c_time_series_momentum_non_vacuous_finite_sharpe` (critical: was VACUOUS under panel_warmup=False)
- `test_protocol_c_dual_momentum_non_vacuous_finite_sharpe` (critical: was VACUOUS under panel_warmup=False)
- `test_protocol_c_zscore_mean_reversion_non_vacuous_finite_sharpe`
- `test_protocol_c_all_families_non_vacuous_summary`

Protocol C OOS Sharpe (n=3, UNDERPOWERED):
```json
{
  "sma_crossover": {"n_periods": 3, "periods_with_position": 3, "oos_sharpe": 0.0602},
  "time_series_momentum": {"n_periods": 3, "periods_with_position": 3, "oos_sharpe": 0.2409},
  "dual_momentum": {"n_periods": 3, "periods_with_position": 3, "oos_sharpe": -0.1589},
  "multi_pair_zscore_mean_reversion": {"n_periods": 3, "periods_with_position": 3, "oos_sharpe": 0.5673}
}
```

Also verified:
- Existing baseline test still passes: `test_walk_forward_end_to_end_determinism_cross_sectional_train24_test12_real_triple_aapl_msft_googl.py` (2 passed)
- Protocol-soundness probe still EXACTLY reproduces committed Protocol A artifact (TSMOM 1.3244, SMA 0.7438, etc.)

## Key findings / correction
- Protocol C is the ONLY methodologically correct configuration for testing 12-month momentum on a 12-month OOS window with a 252-day lookback.
- The regression test now encodes this as an executable invariant: any regression to a vacuous protocol (e.g., panel_warmup=False with 252-day lookback) will FAIL the test.
- n=3 is UNDERPOWERED -- the test asserts finiteness and non-vacuity ONLY; no significance/deflated-Sharpe/profitability claim.

## What remains unresolved
- Power is inadequate at n=3 on the 3-asset / ~72-month panel; a larger or longer panel is needed before any real cross-family comparison at the 12-month horizon.
- The `panel_warmup` default remains False (not flipped per constraints).
- No profitability/robustness claim made or implied.

## Approaches that failed / were corrected this session
- None; the test was implemented correctly on the first attempt following established patterns.

## Constraints respected
- Offline only; committed fixtures only (AAPL/MSFT/GOOGL).
- No profitability/robustness/significance claim.
- `panel_warmup` default NOT flipped (remains False).
- No commits made.

(End of file)