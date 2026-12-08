# Handoff — V39 EXECUTED (Real FX + Dual Momentum); NOT SUPPORTED

## What changed
- **V39 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V39.md` (real FX spot all 10 pairs + dual_momentum) — genuinely distinct from all 38 prior directions (fx_real appeared in V24 CSM, V19 TSMOM, V7 carry+mean_reversion, V26 CSMR, V34 low_volatility; dual_momentum never tested on fx_real). Implemented `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_fx_real.py` mirroring the V24–V38 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 1 bps round-trip = 0.5 bps commission + 0.5 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] × `top_quantile` [0.2] × `risk_free_rate` [0.0] = 3 configs, 18 DSR trials across 6 OOS periods), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.6544 FAIL (> 0); Total OOS Return -0.1433 vs Benchmark 0.0342 FAIL; DSR p=1.0000 FAIL; Alpha p=0.3367 FAIL).
- `_EXPECTED` pinned (oos_sharpe -0.6543684976527425, total_oos_return -0.14327795935321497, benchmark_total_return 0.034236449534877256, DSR p 1.0, alpha p 0.3366960227435407, n_periods 6, n_trials 18). n_observations omitted from pin (null in summary).
- **Program total:** 39 universes/classes evaluated (V1–V39), all honest NOT SUPPORTED. No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V39.md` + `test_walk_forward_dual_momentum_benchmark_aware_fx_real.py`. Working tree otherwise clean (two untracked files: pre-registration + new test; not committed).

## What was verified
- V39 mirrors V24–V38: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw AUDJPY.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=18 from 3 grid configs across 6 OOS periods).
- **Regression guards green:** panel_warmup default locked regression (3/3), cold start dilution (4/4), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V35's, V36's, V37's, V38's, and V39's own `metrics_pinned` guards pass (5/5 each). All 40 tests pass (4 V39 + 16 V35-V38 + 20 guards).
- V35 (CSLV), V36 (CSMR), V37 (vol_managed_momentum), V38 (multi_pair_zscore_mean_reversion) on futures_real continue to pass.

## Limitation documented (not worked around)
- The `DualMomentumStrategy` emits a `UserWarning` about single-asset fallback when used with dict panel data via `walk_forward_analysis` (walk_forward.py:884): the walk-forward internally flattens to single-asset for signal generation during the parameter search phase, i.e. relative momentum across pairs is not exercised — the test effectively runs absolute momentum (asset vs cash) per pair. The walk-forward prices per-asset books from `generate_target_weights` via `panel_pricing="book"`. The verdict is honest with this caveat; it weakens rather than strengthens the dual-momentum hypothesis test.

## What remains unresolved
- V40 pre-registration + execution pending — next agent picks a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).
- Held-out (2024-12-30..2025-12-30 for futures_real; 2024-01-01..2025-12-31 for fx_real; 2024-01-01..2025-12-31 for FX/ETF/crypto per provenance; 2025 for equities) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V39 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 39 universes/classes falsified (V1–V39), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V39 universe/class pair. Closed now includes fx_real + dual_momentum (V39). Full closed list: FX synthetic (CSM, TSMOM, Carry+Mean-Reversion, CSMR, low_volatility); fx_real (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26, low_volatility V34, dual_momentum V39); commodity ETF (CSM V25, TSMOM V9, low_volatility V32); futures (CSM V23, TSMOM V20, low_volatility V35, CSMR V36, vol_managed_momentum V37, multi_pair_zscore_mean_reversion V38); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8); sector_etf CSM (V27); sector_etf CSMR (V11); sector_etf carry (V30); sector_etf low_volatility (V31); index_etf CSMR (V28); crypto_real CSMR (V29); index_etf low_volatility (V12); sector_etf dual_momentum (V33).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V40 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V40.md`)** for a genuinely distinct direction, then execute it per the V24–V39 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V39 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **index_etf_real + dual_momentum** (new hypothesis class on index_etf_real; 6 ETFs SPY/QQQ/EEM/EFA/IWM/VNQ; dual_momentum not tested on index_etf_real — sector_etf dual_momentum V33 is a different universe).
   - **index_etf_real + carry** (new hypothesis class on index_etf_real; carry not tested on index_etf_real).
   - **crypto_real + cross_sectional_momentum** is NOT viable: crypto_real has only BTC/ETH (2 assets); cross-sectional needs >2.
   - Any other pair not in the closed list above.
3. Before finalizing, inspect existing test files to confirm the candidate direction is not already evaluated.
4. Implement test mirroring V24–V39 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V39 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V39 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V39.md` — pre-registration, grid locked pre-evaluation, now EXECUTED (NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_fx_real.py` — 4 tests, all pass; `_EXPECTED` pinned; verdict NOT SUPPORTED.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` — committed fixtures + `PROVENANCE_FX_REAL.json` (sha256 pins; 10 FX pairs; common panel 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_walk_forward_cold_start_dilution.py` (4/4), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass. V35–V39 metrics_pinned guards pass (5/5 each). All 40 tests pass.

(End of file)
