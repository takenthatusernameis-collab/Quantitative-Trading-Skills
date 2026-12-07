# Handoff — V28 VERIFIED + V29 EXECUTED (Real Crypto Spot Cross-Sectional Mean Reversion); NOT SUPPORTED

## What changed
- **V28 verified complete:** `NEXT_DIRECTION_PREREGISTRATION_V28.md` (real US index ETFs + cross-sectional mean reversion) and `test_walk_forward_csmr_benchmark_aware_index_etf_real.py` already existed with `_EXPECTED` pinned; confirmed **all 4 tests pass under pytest** (99s). Verdict NOT SUPPORTED (OOS Sharpe -1.3513; Total OOS Return -0.1787 vs Benchmark 0.3679; DSR p 0.99999; Alpha p 0.0646). `HANDOFF_SESSION_CURRENT.md` previously stated V28 was not yet done — that was stale; V28 is closed.
- **V29 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V29.md` (Sections 0–10, grid locked) for **real crypto spot (BTC-USD, ETH-USD) + cross-sectional mean reversion** — genuinely distinct from V8 (crypto spot + TSMOM, same universe different class), V28 (index ETFs + CSMR, different universe), V11 (sector ETFs + CSMR, different universe). Implemented `test_walk_forward_csmr_benchmark_aware_crypto_real.py` mirroring the V24–V28 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `long_quantile=0.2`, `short_quantile=0.4`, `risk_free_rate=0.0` fixed), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.5332 FAIL; Total OOS Return -0.2111 vs Benchmark 6.6902 FAIL; DSR p=0.9988 FAIL; Alpha p=0.5461 FAIL).
- `_EXPECTED` pinned (oos_sharpe -0.533200486470259, total_oos_return -0.21106775138370537, benchmark_total_return 6.690181536674667, DSR p 0.998830996018271, alpha p 0.5460886040138975, n_periods 4, n_trials 12).
- **Program total:** 29 universes/classes evaluated, all honest NOT SUPPORTED (V1–V29). No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V29.md` and `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real.py`.

## What was verified
- V29 mirrors V24–V28: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw BTC-USD.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=12).
- **Regression guards green:** panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V29's own `metrics_pinned` guard passes (4/4).

## What remains unresolved
- **V30 pre-registered** as `NEXT_DIRECTION_PREREGISTRATION_V30.md` (real US sector SPDR ETFs + cross-sectional carry). Execution pending — next agent must implement `test_walk_forward_carry_benchmark_aware_sector_etf_real.py` mirroring V24–V29, lock grid, run walk-forward, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.- Held-out (2024-01-01..2025-12-31) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V29 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 29 universes/classes falsified (V1–V29), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V29 universe/class pair. Closed: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26); commodity ETF (CSM V25, TSMOM V9); futures (CSM V23, TSMOM V20); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8 probe); sector_etf CSM (V27); index_etf_real CSMR (V28); crypto_real CSMR (V29 just closed).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V30 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V30.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V24–V29 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V29 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **sector_etf + carry** (new hypothesis class on sector ETFs; sector_etf CSM V27 and CSMR V11 closed, but carry not).
   - **sector_etf + low_volatility** (new hypothesis class on sector ETFs).
   - **crypto_real + carry** (new hypothesis class on crypto; crypto_real TSMOM V8 and CSMR V29 closed).
   - Any other pair not in the closed list above.
   - Before finalizing, inspect `tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py` and `tests/test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (both have `_EXPECTED` pinned) to confirm the candidate direction is not already evaluated.
3. Implement test mirroring V24–V29 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V29 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V29 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V29.md` — pre-registration, grid locked pre-evaluation, now EXECUTED.
- `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real.py` — 4 tests, all pass; `_EXPECTED` pinned.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/` — committed fixtures + `PROVENANCE_CRYPTO_REAL.json` (sha256 pins; BTC-USD, ETH-USD; common panel 2017-11-09..2025-12-30; held-out 2024-01-01..2025-12-31).
- `NEXT_DIRECTION_PREREGISTRATION_V28.md` + `test_walk_forward_csmr_benchmark_aware_index_etf_real.py` — V28 verified complete, 4 tests pass.
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass.
