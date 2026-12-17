# Handoff — session complete (ETF walk-forward falsification verified; Carry gap closed as option 1)

## What changed

No repo code changes. Working tree clean. Read-only verification only:

1. **Ran the consolidated pre-registered ETF universe benchmark-aware walk-forward suite** (`skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py`) against committed ETF fixtures (SPY/QQQ/IWM/EFA/EEM/GLD/TLT/DBC, 2015-01-02 to 2024-12-31; held-out 2024 excluded). Environment: `python3` (numpy 2.5.5, pandas 3.1.2), `env -u QUANT_ALLOW_HELDOUT` from repo root. Costs 3 bps RT, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, Protocol C (train 24m / test 12m / step 12m).

2. **Ran regression guards**: test_panel_warmup_default_locked + test_panel_warmup_default_locked_regression + test_panel_book_normalization_regression (25 passed) + test_walk_forward_benchmark_common_window + test_walk_forward_cold_start_dilution + test_walk_forward_cross_family_reality_check_5family_real_triple (39 passed). Total 64 passed, 0 failed.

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

**Regression guards: 64 passed, 0 failed** across both batches. Existing fixtures unaffected; panel_warmup default remains locked; Protocol C warmup guards pass; CPCV cross-family guard passes.

## What remains unresolved

- **Carry (Appendix C) NOT IMPLEMENTED** — pre-registered grid exists (`lookback` [63,126,252] × `carry_threshold` [0.0,0.01,0.02] × `rebalance_freq` ["M"]) but `carry` strategy is not implemented in `strategy_builder.py`. **Decision: option 1 — leave Carry NOT IMPLEMENTED and close the ETF direction as fully executed.** No further evaluation without a new pre-registration. Documented verdict table above stands as the ETF-direction falsification outcome.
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

**Resolve the `capacity_book` question in `walk_forward.py` (HANDOFF_SESSION_NEXT_AGENT.md):**

`summary["capacity_book"]` is currently a structural estimate identical across `max_impact` caps by design, while `book_diagnostic.gross_book` carries the capped reading. Decide:
- **(a)** Leave `capacity_book` structural and document that `book_diagnostic` carries the capped book. No code change needed; update documentation only.
- **(b)** Make `capacity_book` reflect the capped execution book and add a regression test asserting it changes under a binding cap and is unchanged when unset/inert. Smallest change in `walk_forward.py`, add assertions to `test_walk_forward_book_diagnostic_max_impact.py`, run the 34-test regression slice to confirm green.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, change CLI defaults, or change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked; real data only for evaluations.

(End of file)