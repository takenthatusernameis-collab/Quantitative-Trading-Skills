# Handoff — V38 EXECUTED (Real Futures + Multi-Pair Z-Score Mean Reversion); NOT SUPPORTED

## What changed
- **V38 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V38.md` (real futures spot all 17 contracts + multi_pair_zscore_mean_reversion) — genuinely distinct from all 37 prior directions (futures_real appeared in V23 CSM, V20 TSMOM, V35 low_volatility, V36 CSMR, V37 vol_managed_momentum; multi_pair_zscore_mean_reversion evaluated on largecap_single_name_real (AAPL/MSFT/GOOGL triple and AAPL/GOOGL pair) but never on futures_real). Implemented `skills/quantitative-backtesting/tests/test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py` mirroring the V24–V37 cadence (`_build_panel` with held-out filter `< 2024-12-30`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`period` [20,60] × `entry_z` [2.0,2.5] × `exit_z` [0.5] × `spread_method` [log_ratio,ols_hedge] = 8 configs), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.3248 FAIL (> 0); Total OOS Return -0.2230 vs Benchmark 0.1512 FAIL; DSR p=0.9993 FAIL; Alpha p=0.1274 FAIL).
- `_EXPECTED` pinned (oos_sharpe -0.3248401627321596, total_oos_return -0.22300498320308715, benchmark_total_return 0.15119185506369104, DSR p 0.999289466010092, alpha p 0.1274136828449206, n_periods 5, n_trials 40, n_observations 1248).
- **Program total:** 38 universes/classes evaluated (V1–V38), all honest NOT SUPPORTED. No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V38.md` + `test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py`. Working tree otherwise clean (two untracked files: pre-registration + new test; not committed).

## What was verified
- V38 mirrors V24–V37: held-out filter `< 2024-12-30` enforced in code and verified non-vacuous (raw ES.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=40 from 8 grid configs across 5 OOS periods).
- **Regression guards green:** panel_warmup default locked regression (3/3), cold start dilution (4/4), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V35's, V36's, V37's, and V38's own `metrics_pinned` guards pass (4/4 each). All 36 tests pass (4 V38 + 16 V35-V37 + 20 guards).
- V35 (CSLV), V36 (CSMR), and V37 (vol_managed_momentum) on futures_real continue to pass.

## Limitation documented (not worked around)
- The `MultiPairZScoreMeanReversion` strategy (via its parent `MeanReversionZScore`) emits a `UserWarning` about single-asset fallback when used with dict panel data via `walk_forward_analysis` (walk_forward.py:884). The walk-forward internally flattens to single-asset for signal generation during the parameter search phase, but the test uses `panel_pricing="book"` which correctly prices the per-asset target book from `generate_target_weights`. The verdict is honest with this caveat.

## What remains unresolved
- V39 pre-registration + execution pending — next agent picks a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).
- Held-out (2024-12-30..2025-12-30 for futures; 2024-01-01..2025-12-31 for FX/ETF/crypto; 2025 for equities) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V38 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 38 universes/classes falsified (V1–V38), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V38 universe/class pair. Closed now includes futures_real + multi_pair_zscore_mean_reversion (V38). Full closed list: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26, low_volatility V34); commodity ETF (CSM V25, TSMOM V9, low_volatility V32); futures (CSM V23, TSMOM V20, low_volatility V35, CSMR V36, vol_managed_momentum V37, multi_pair_zscore_mean_reversion V38); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8); sector_etf CSM (V27); sector_etf CSMR (V11); sector_etf carry (V30); sector_etf low_volatility (V31); index_etf CSMR (V28); crypto_real CSMR (V29); index_etf low_volatility (V12); sector_etf dual_momentum (V33).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V39 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V39.md`)** for a genuinely distinct direction, then execute it per the V24–V38 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V38 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **fx_real + dual_momentum** (new hypothesis class on fx_real; 10 currency pairs; dual_momentum not tested on fx_real).
   - **index_etf_real + dual_momentum** (new hypothesis class on index_etf_real; 6 ETFs; dual_momentum not tested on index_etf_real).
   - **index_etf_real + carry** (new hypothesis class on index_etf_real; carry strategy not tested on index_etf_real).
   - **crypto_real + cross_sectional_momentum** (new universe/class pair; crypto_real has 2 assets BTC/ETH, but cross-sectional needs >2; may need larger universe).
   - Any other pair not in the closed list above.
3. Before finalizing, inspect existing test files to confirm the candidate direction is not already evaluated.
4. Implement test mirroring V24–V38 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V38 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V38 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V38.md` — pre-registration, grid locked pre-evaluation, now EXECUTED (NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_walk_forward_multi_pair_zscore_benchmark_aware_futures_real.py` — 4 tests, all pass; `_EXPECTED` pinned; verdict NOT SUPPORTED.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/` — committed fixtures + `PROVENANCE_FUTURES_REAL.json` (sha256 pins; 17 futures contracts; common panel 2015-01-02..2025-12-30; held-out 2024-12-30..2025-12-30).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_walk_forward_cold_start_dilution.py` (4/4), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass.

(End of file)