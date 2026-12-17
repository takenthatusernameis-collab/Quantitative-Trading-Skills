# Handoff — session complete (pre-registered ETF universe walk-forward falsification executed)

## What changed

No repo code changes. Working tree clean. Two things were done this session (read-only evaluation, outputs in-memory / /tmp scratch only):

1. **Executed the consolidated pre-registered ETF universe benchmark-aware walk-forward suite** (`skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py`) against the committed ETF fixtures (SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC, 2015-01-02 to 2024-12-31; held-out 2024-01-01 to 2024-12-31 excluded per PROVENANCE_ETF.json). Environment: `python3` (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0), `env -u QUANT_ALLOW_HELDOUT` from repo root. Costs 3 bps RT (2 bps commission + 1 bps slippage), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, Protocol C (train 24m / test 12m / step 12m). Grids locked in NEXT_DIRECTION_PREREGISTRATION.md Appendices A–E.

2. **Ran regression guards**: panel_warmup_default_locked, panel_warmup_default_locked_regression, pin_criteria_consistency, panel_book_normalization_regression (30 passed) + walk_forward_benchmark_common_window, committed_json_artifacts_strict, cross_family_cpcv_reality_check_5family, walk_forward_cold_start_dilution, protocol_c_24_12_12_warmup_true (47 passed). Total 77 passed, 0 failed.

## What was actually verified (evidence)

**ETF universe OOS comparison table:**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---|---|---|---|---|
| Cross Sectional Momentum | -0.0593 | 0.1231 | 0.2161 | 0.9790 | 0.4450 | NOT SUPPORTED |
| Time Series Momentum | -0.3240 | -0.0021 | 0.1299 | 1.0000 | 0.7486 | NOT SUPPORTED |
| Volatility Risk Premium | 0.0115 | 0.0685 | 0.4518 | 0.9998 | 0.1725 | NOT SUPPORTED |
| Macro Regime Allocation | 0.1384 | 0.2086 | 0.2161 | 1.0000 | 0.2927 | NOT SUPPORTED |
| Carry | N/A | N/A | N/A | N/A | N/A | NOT IMPLEMENTED |

Runner exit 0: `ALL IMPLEMENTED CLASSES NOT SUPPORTED (4/5)`. No implemented strategy beats the equal-weight buy-and-hold ETF benchmark after DSR multiple-testing correction (p>=0.10) and benchmark alpha correction (p>=0.05) net of 3 bps RT costs. Held-out period (2024) untouched — no class achieved SUPPORTED, so per pre-registration §6 step 5 no held-out evaluation was triggered.

**Regression guards: 77 passed, 0 failed** across both batches. Existing AAPL/MSFT/GOOGL fixtures unaffected; panel_warmup default remains locked; Protocol C warmup guards pass; CPCV cross-family guard passes.

## What remains unresolved

- **Carry (Appendix C) NOT IMPLEMENTED** — pre-registered grid exists (`lookback` [63,126,252] × `carry_threshold` [0.0,0.01,0.02] × `rebalance_freq` ["M"]) but `carry` strategy is not implemented in `strategy_builder.py`. Not counted as tested; no evaluation may add it post-hoc without a new pre-registration. Implementation would require adding `carry` to strategy_builder then re-running the suite.
- **§8.5 crypto funding-rate limitation** (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); no V65; `QUANT_ALLOW_HELDOUT` unset.
- No commits made; none pending.

## Approaches already failed / avoided (do not repeat)

- Tuning ETF parameters post-hoc to force SUPPORTED: forbidden by pre-registration (§7 honest NOT SUPPORTED).
- Re-using AAPL/MSFT/GOOGL data or the Jan–Dec 2025 held-out period for the ETF direction: explicitly excluded.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures, changing CLI defaults: rejected.
- Multi-grid cap sweep / selection-drift confounds: avoided; fixed single-combo only.
- Regeneration of stale TSMOM artifacts (REGENERATION_PLAN.md): requires overwriting committed dirs + commits; blocked by "no commits unless asked" constraint — deferred.

## One precise next task

**Decide the Carry gap.** The only unimplemented pre-registered class is Carry (Appendix C). Two options, in order:

1. **(Preferred, no code)** Leave Carry NOT IMPLEMENTED and close the pre-registered ETF direction as fully executed: all 4 implemented classes NOT SUPPORTED, regression guards green, held-out untouched. Document the result (consolidated verdict table above) as the ETF-direction falsification outcome. No further evaluation without a new pre-registration.
2. **If Carry implementation is wanted:** add `carry` strategy to `skills/quantitative-backtesting/scripts/strategy_builder.py` matching Appendix C grid/notes, then re-run `run_benchmark_aware_etf_suite.py` and confirm Carry yields NOT SUPPORTED (or honestly SUPPORTED) — no post-hoc grid changes; regression guards must still pass.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, change CLI defaults, or change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked; real data only for evaluations.

(End of file)
