# Handoff — session 386: executed pre-registered ETF universe walk-forward falsification suite; all implemented classes NOT SUPPORTED

## What changed

- No code/test changes. No commits. Tree clean.
- New evidence: executed `scripts/run_benchmark_aware_etf_suite.py` (pre-registered ETF universe walk-forward suite) and `skills/quantitative-backtesting/tests/test_etf_consolidated_verdicts_regression.py` (regression guard). Both exit 0 / all pass. No artifacts written to disk (git status clean).

## What was verified

Per `NEXT_DIRECTION_PREREGISTRATION.md` (Option 2: diversified ETF portfolio), pre-registration status: direction chosen, criteria locked, excluded period (2024-01-01 to 2024-12-31) locked, universe (SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC) specified, 5 hypothesis classes registered, fixtures committed with `PROVENANCE_ETF.json`, appendices A-E locked.

Executed suite (offline, committed fixtures only; 3 bps round-trip; `panel_pricing="book"`; `apply_deflation=True`; `validate_pit=True`; Protocol C train 24m/test 12m/step 12m):

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---|---|---|---|---|
| Cross-Sectional Momentum | -0.0593 | 0.1231 | 0.2161 | 0.9790 | 0.4450 | NOT SUPPORTED |
| Time-Series Momentum | -0.3240 | -0.0021 | 0.1299 | 1.0000 | 0.7486 | NOT SUPPORTED |
| Carry | N/A | N/A | N/A | N/A | N/A | NOT IMPLEMENTED |
| Volatility Risk Premium | 0.0115 | 0.0685 | 0.4518 | 0.9998 | 0.1725 | NOT SUPPORTED |
| Macro Regime Allocation | 0.1384 | 0.2086 | 0.2161 | 1.0000 | 0.2927 | NOT SUPPORTED |

Result: **ALL IMPLEMENTED CLASSES NOT SUPPORTED (4/5)**. Carry is NOT IMPLEMENTED (pre-registered Appendix C; strategy not yet implemented offline). No implemented strategy beats the equal-weight ETF buy-and-hold benchmark after DSR (p≥0.10) and benchmark-alpha (p≥0.05) correction, net of 3 bps costs. Held-out evaluation not applicable (no class achieved SUPPORTED).

Regression guard `test_etf_consolidated_verdicts_regression.py`: **4/4 passed** (runner exits 0; carry NOT IMPLEMENTED; 4 implemented classes NOT SUPPORTED; all 4 criteria evaluated per class).

Pre-registered gate baseline (unchanged, no code modified): session 384 consolidated manifest 568/568 rows green, 2800 tests, 0 failures/errors.

## What remains unresolved

- Pre-registration success criterion #4: "All existing regression guards still pass (verified by running the regression test suite)." No code was changed in this session, so no regression is possible from this session's work; the session 384 gate (568/568 green) is the baseline. A fresh focused regression-slice re-run has not been performed in this session.
- `/tmp/quant_venv` absent; system `python3` lacks matplotlib (3.14.4 / numpy 2.5.5 / pandas 3.1.2 / scipy 1.18.1 available; matplotlib missing). Full suite re-run would need the venv recreated.

## Next precise task

Run a focused regression slice of the existing AAPL/MSFT/GOO guards to confirm pre-registration criterion #4 (no regression from the unchanged codebase), then the ETF pre-registration is complete:

`python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short`

Expect green (~95 passed, 11 skipped baseline). If green, mark `NEXT_DIRECTION_PREREGISTRATION.md` success criterion #4 satisfied and the ETF direction complete (all NOT SUPPORTED, honest; carry remains NOT IMPLEMENTED pending a future implementation decision).

Constraints: `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live network; do not flip `panel_warmup=True`; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only (no `-n 4`, no pytest-timeout); commit only if explicitly authorized. Do not re-open carry sourcing, resolution-floor/held-out/§8.5/V65, or falsification-chain evaluations (64/64 complete).

## Approaches already failed / avoided (do not repeat)

- None new this session. Prior avoided: re-doing the 47-file benchmark sweep; adding another falsification test (64/64 NOT SUPPORTED); re-opening resolution_floor / §8.5 / held-out; speculative edits to walk_forward.py; flipping panel_warmup; amending pushed commits.
