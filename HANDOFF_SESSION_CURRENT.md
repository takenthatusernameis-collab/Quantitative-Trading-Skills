# Handoff — V27 EXECUTED (Real US Sector ETF Cross-Sectional Momentum); NOT SUPPORTED

## What changed
- **V27 pre-registered** in `NEXT_DIRECTION_PREREGISTRATION_V27.md` (Sections 0–10, grid locked): real US sector SPDR ETF universe (9 committed ETFs in `sector_etf/` with `PROVENANCE_SECTOR_ETF.json`) + cross-sectional momentum (relative-strength momentum) hypothesis class. **Fresh universe** — sector ETFs are not in the closed V1–V26 list.
- **V27 executed and verified**: `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_sector_etf.py` implemented mirroring V24/V26 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `top_quantile=0.4`, `bottom_quantile=0.2`, `risk_free_rate=0.0` fixed), `_EXPECTED` pinned from the first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (1/4 criteria: OOS Sharpe 0.0076 PASS; Total OOS Return 0.1244 vs Benchmark 0.6730 FAIL; DSR p=0.9857 FAIL; Alpha p=0.2101 FAIL).
- `_EXPECTED` pinned (oos_sharpe 0.007619385593595348, total_oos_return 0.1243871875858924, benchmark_total_return 0.6730029073361559, DSR p 0.9856552166025958, alpha p 0.21010553674719856, n_periods 6, n_trials 12).
- **Program total:** 27 universes/classes evaluated, all honest NOT SUPPORTED (V1–V27).
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V27.md` and `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_sector_etf.py`.

## What was verified
- V27 mirrors V24/V26: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw XLF.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=12).
- **Regression guards green:** panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family (9/9). V27's own `metrics_pinned` guard passes (4/4).

## What remains unresolved
- **V28 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-01-01..2025-12-31) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V27 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 27 universes/classes falsified (V1–V27), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V27 universe/class pair. Closed: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26); commodity ETF (CSM V25, TSMOM V9); futures (CSM V23, TSMOM V20); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8 probe); sector_etf CSM (V27 just closed).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V28 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V28.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V24/V25/V26/V27 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V27 pair):
   - **index_etf_real + cross_sectional_mean_reversion** (new hypothesis class on index ETFs; committed `index_etf_real/` fixtures EEM, EFA, IWM, QQQ, SPY, VNQ with `PROVENANCE_INDEX_ETF_REAL.json`; index ETF CSM V21 and TSMOM V22 are closed, but mean reversion is NOT).
   - **crypto_real + cross_sectional_mean_reversion** (new universe + new class; committed `crypto_real/` fixtures BTC-USD, ETH-USD; crypto only TSMOM V8 tested).
   - **sector_etf + carry / low_volatility** (new hypothesis class on sector ETFs; CSM just closed V27).
   - Any other pair not in the closed list above.
3. Implement test mirroring V24–V27 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V27 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V27 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V27.md` — pre-registration, grid locked pre-evaluation.
- `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_sector_etf.py` — 4 tests, all pass; `_EXPECTED` pinned.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` — committed fixtures + `PROVENANCE_SECTOR_ETF.json` (sha256 pins; 9 ETFs; 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (9/9) — all pass.
