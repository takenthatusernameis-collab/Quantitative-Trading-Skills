# Handoff — V34 EXECUTED (Real FX + Cross-Sectional Low Volatility); NOT SUPPORTED

## What changed
- **V34 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V34.md` (real FX spot EURUSD/USDJPY/GBPUSD/USDCHF/AUDUSD/USDCAD/NZDUSD/EURGBP/EURJPY/AUDJPY + cross-sectional low-volatility) — genuinely distinct from all 33 prior directions (fx_real appeared in V19 TSMOM and V24 CSM, but fx_real + low_volatility was never evaluated). Implemented `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_fx_real.py` mirroring the V24–V33 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `long_quantile=0.2`, `short_quantile=0.35`, `rebalance_freq=M` fixed), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -1.8680 FAIL (<= 0.00); Total OOS Return -0.0891 vs Benchmark 0.0348 FAIL; DSR p=1.0000 FAIL; Alpha p=0.0430 PASS but insufficient alone).
- `_EXPECTED` pinned (oos_sharpe -1.8679986552098, total_oos_return -0.089142407666984, benchmark_total_return 0.03479418230176523, DSR p 0.9999999995855955, alpha p 0.04304372334534918, n_periods 6, n_trials 18, n_observations 1550).
- **Program total:** 34 universes/classes evaluated, all honest NOT SUPPORTED (V1–V34). No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V34.md` + `test_walk_forward_cslv_benchmark_aware_fx_real.py`. Working tree otherwise clean (two untracked files: pre-registration + new test; not committed).

## What was verified
- V34 mirrors V24–V33: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw EURUSD.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=18).
- **Regression guards green:** panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V34's own `metrics_pinned` guard passes (4/4). All 20 tests pass (4 V34 + 16 guards).

## Limitation documented (not worked around)
- The `CrossSectionalLowVolatility` strategy emits a `UserWarning` about single-asset fallback when used with dict panel data via `walk_forward_analysis` (walk_forward.py:884). The walk-forward internally flattens to single-asset for signal generation (rolling quantile volatility filter), so this run is effectively single-asset low-volatility filtering rather than true cross-sectional low-volatility. This is the same known framework limitation documented at V32/V33; the test honestly reports results with this caveat.

## What remains unresolved
- V35 pre-registration + execution pending — next agent picks a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).
- Held-out (2024-01-01..2025-12-31) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V34 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 34 universes/classes falsified (V1–V34), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V34 universe/class pair. Closed now includes fx_real + cross_sectional_low_volatility (V34). Full closed list: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26); commodity ETF (CSM V25, TSMOM V9, low_volatility V32); futures (CSM V23, TSMOM V20); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8); sector_etf CSM (V27); sector_etf CSMR (V11); sector_etf carry (V30); sector_etf low_volatility (V31); index_etf CSMR (V28); crypto_real CSMR (V29); index_etf low_volatility (V12); sector_etf dual_momentum (V33); fx_real cross_sectional_low_volatility (V34).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V35 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V35.md`)** for a genuinely distinct direction, then execute it per the V24–V34 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate direction (confirm distinctness before finalizing — must NOT re-test any closed V1–V34 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **futures_real + cross_sectional_low_volatility** (new hypothesis class on futures; futures_real CSM V23 and TSMOM V20 closed; low_volatility on futures_real not yet evaluated; 17 committed futures_real fixtures).
   - Any other pair not in the closed list above.
   - Before finalizing, inspect existing test files to confirm the candidate direction is not already evaluated.
3. Implement test mirroring V24–V34 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V34 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V34 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V34.md` — pre-registration, grid locked pre-evaluation, now EXECUTED (NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_fx_real.py` — 4 tests, all pass; `_EXPECTED` pinned; verdict NOT SUPPORTED.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` — committed fixtures + `PROVENANCE_FX_REAL.json` (sha256 pins; 10 FX pairs; common panel 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass.

(End of file)
