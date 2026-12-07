# Handoff — V26 EXECUTED (Real FX Spot Cross-Sectional Mean Reversion); NOT SUPPORTED

## What changed
- **V26 pre-registered** in `NEXT_DIRECTION_PREREGISTRATION_V26.md` (Sections 0–10, grid locked): real US FX spot universe (10 committed pairs in `fx_real/` with `PROVENANCE_FX_REAL.json`) + cross-sectional mean-reversion (relative-strength reversal) hypothesis class.
- **V26 executed and verified**: `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_fx_real.py` implemented mirroring V24 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 1 bps round-trip = 0.5 bps commission + 0.5 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `long_quantile=0.2`, `short_quantile=0.3` fixed), `_EXPECTED` pinned from the first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.9206 FAIL; Total OOS Return 0.0090 vs Benchmark 0.0342 FAIL; DSR p=0.9999 FAIL; Alpha p=0.8487 FAIL).
- `_EXPECTED` pinned (oos_sharpe -0.9206348709158331, total_oos_return 0.009027786014032868, benchmark_total_return 0.034236449534877256, DSR p 0.9998882592153464, alpha p 0.8487455659678571, n_periods 6, n_trials 18).
- **Program total:** 26 universes/classes evaluated, all honest NOT SUPPORTED (V1–V26).
- `cross_sectional_mean_reversion` confirmed registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V26.md` and `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_fx_real.py`.

## What was verified
- V26 mirrors V24 structure: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw EURUSD.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=18).
- **Regression guards green:** panel_warmup default locked (3/3), panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family (9/9). V26's own `metrics_pinned` guard passes (4/4).

## What remains unresolved
- **V27 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-01-01..2025-12-31 for commodity/FX; 2024-12-30..2025-12-30 for futures; 2024-01-01..2025-12-31 for index ETFs; 2025 for equities) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V26 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 26 universes/classes falsified (V1–V26), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V26 universe/class pair. Closed FX pairs: CSM (V24), TSMOM (V19), Carry+Mean-Reversion (V7), Cross-Sectional Mean Reversion (V26). Closed commodity ETF pairs: CSM (V25), TSMOM (V9). Closed futures pairs: CSM (V23), TSMOM (V20). Closed index ETF pairs: CSM (V21), TSMOM (V22). Closed large-cap single-name: all 6 classes (V13–V18).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V27 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V27.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V24/V25/V26 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V26 pair):
   - **crypto_real + TSMOM** (new universe; TSMOM not yet tested on crypto) on committed `crypto_real/` fixtures (BTC-USD, ETH-USD).
   - **sector_etf + cross_sectional_momentum** (new universe) on committed `sector_etf/` fixtures (XLB..XLY).
   - **index ETFs + cross_sectional_low_volatility / carry / mean reversion** (new hypothesis class on an already-tested real universe).
   - Any other pair not in the closed list above.
3. Implement test mirroring V24/V25/V26 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V26 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24/V25/V26 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V26.md` — pre-registration, grid locked pre-evaluation.
- `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_fx_real.py` — 4 tests, all pass; `_EXPECTED` pinned.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` — committed fixtures + `PROVENANCE_FX_REAL.json` (sha256 pins; 10 pairs; 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_walk_forward_cold_start_dilution.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (9/9) — all pass.
