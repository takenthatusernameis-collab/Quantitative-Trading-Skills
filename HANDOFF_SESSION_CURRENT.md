# Handoff — V30 EXECUTED (Real US Sector ETFs + Cross-Sectional Carry); NOT SUPPORTED

## What changed
- **V30 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V30.md` (real US sector SPDR ETFs XLB/XLE/XLF/XLI/XLK/XLP/XLU/XLV/XLY + cross-sectional carry) — genuinely distinct from V11 (sector ETFs + CSMR), V27 (sector ETFs + CSM), V30's own universe/class pair not previously evaluated. Implemented `skills/quantitative-backtesting/tests/test_walk_forward_carry_benchmark_aware_sector_etf_real.py` mirroring the V24–V29 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`carry_lookback` [63,126,252] only axis; `carry_threshold=0.0`, `allow_short=True`, `position_sizing="equal_weight"` fixed), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (1/4 criteria: OOS Sharpe 0.4308 FAIL (> 0.50); Total OOS Return 0.7989 vs Benchmark 0.6730 PASS; DSR p=0.8180 FAIL; Alpha p=0.3919 FAIL).
- `_EXPECTED` pinned (oos_sharpe 0.43083888339543097, total_oos_return 0.7988696955070935, benchmark_total_return 0.6730029073361559, DSR p 0.8179585544574324, alpha p 0.3918598107295391, n_periods 6, n_trials 13).
- **Program total:** 30 universes/classes evaluated, all honest NOT SUPPORTED (V1–V30). No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `test_walk_forward_carry_benchmark_aware_sector_etf_real.py`. Working tree otherwise clean (one untracked test file; not committed).

## What was verified
- V30 mirrors V24–V29: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw XLB.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=13).
- **Regression guards green:** panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V30's own `metrics_pinned` guard passes (4/4). All 16 guard tests pass.

## Limitation documented (not worked around)
- Committed sector ETF fixtures are OHLCV-only; no `annualized_carry`/dividend-yield column. The registered `carry` strategy (strategy_builder.py:2641) falls back to an internal 12-month price-return proxy computed on each test slice, which under `panel_warmup=False` yields an all-NaN signal and a flat book. The test therefore derives a deterministic 12-month price-return carry proxy in `_build_panel` on the full pre-held-out panel and feeds it to the strategy. Result honestly tests carry-by-momentum proxy, not true carry. True carry requires dividend/roll-yield data not present in committed fixtures.

## What remains unresolved
- V31 pre-registration + execution pending — next agent picks a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).
- Held-out (2024-01-01..2025-12-31) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V30 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 30 universes/classes falsified (V1–V30), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V30 universe/class pair. Closed now includes sector_etf + carry (V30). Full closed list: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26); commodity ETF (CSM V25, TSMOM V9); futures (CSM V23, TSMOM V20); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8); sector_etf CSM (V27); sector_etf CSMR (V11); index_etf CSMR (V28); crypto_real CSMR (V29); sector_etf carry (V30); index_etf low_volatility (V12).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V31 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V31.md`)** for a genuinely distinct direction, then execute it per the V24–V30 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V30 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **sector_etf + low_volatility** (new hypothesis class on sector ETFs; sector_etf CSM V27, CSMR V11, carry V30 closed, but low_volatility not). Note: `test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` is index_ETF + low_vol (V12, closed) — different universe, does not block sector_etf + low_volatility.
   - **crypto_real + carry** (new hypothesis class on crypto; crypto_real TSMOM V8 and CSMR V29 closed).
   - Any other pair not in the closed list above.
   - Before finalizing, inspect `tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py` and `tests/test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (both have `_EXPECTED` pinned) to confirm the candidate direction is not already evaluated.
3. Implement test mirroring V24–V30 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V30 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V30 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V30.md` — pre-registration, grid locked pre-evaluation, now EXECUTED.
- `skills/quantitative-backtesting/tests/test_walk_forward_carry_benchmark_aware_sector_etf_real.py` — 4 tests, all pass; `_EXPECTED` pinned; verdict NOT SUPPORTED.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` — committed fixtures + `PROVENANCE_SECTOR_ETF.json` (sha256 pins; 9 sector SPDR ETFs; common panel 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass.
