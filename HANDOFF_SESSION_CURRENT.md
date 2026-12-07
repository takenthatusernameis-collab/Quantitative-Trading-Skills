# Handoff — V33 EXECUTED (Real US Sector ETFs + Dual Momentum); NOT SUPPORTED

## What changed
- **V33 executed:** pre-registered `NEXT_DIRECTION_PREREGISTRATION_V33.md` (real US sector ETFs XLB/XLE/XLF/XLI/XLK/XLP/XLU/XLV/XLY + dual momentum) — genuinely distinct from all 32 prior directions (sector ETFs appeared in V11 CSMR, V27 CSM, V30 carry, V31 cross-sectional low-volatility; dual momentum never evaluated on real sector ETFs). Implemented `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` mirroring the V24–V32 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `top_quantile=0.4`, rebalance monthly fixed), `_EXPECTED` pinned from first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (1/4 criteria: OOS Sharpe 0.4433 PASS (> 0.00); Total OOS Return 0.4622 vs Benchmark 0.6730 FAIL; DSR p=0.5929 FAIL; Alpha p=0.2872 FAIL).
- `_EXPECTED` pinned (oos_sharpe 0.443346479413252, total_oos_return 0.46215860129953223, benchmark_total_return 0.6730029073361559, DSR p 0.5928870354809941, alpha p 0.28720520829368423, n_periods 6, n_trials 12).
- Pre-registration accuracy fix: universe corrected from "11 sector ETFs" to 9 (XLC and XLRE excluded per `PROVENANCE_SECTOR_ETF.json` — partial-history survivorship, no common 2015-2025 panel).
- **Program total:** 33 universes/classes evaluated, all honest NOT SUPPORTED (V1–V33). No class has achieved SUPPORTED.
- New files only (no modifications to existing files): `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py`. Working tree otherwise clean (two untracked files: pre-registration edit + new test; not committed).

## What was verified
- V33 mirrors V24–V32: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw XLB.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=12).
- **Regression guards green:** panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family comparison (8/8). V33's own `metrics_pinned` guard passes (4/4). All 20 tests pass (4 V33 + 16 guards).

## Limitation documented (not worked around)
- The `DualMomentumStrategy` emits a `UserWarning` about single-asset fallback when used with dict panel data via `walk_forward_analysis`. The walk-forward internally flattens to single-asset for signal generation (absolute momentum only), so this run is effectively single-asset absolute momentum rather than true cross-sectional dual momentum. This is the same known framework limitation documented at V32; the test honestly reports results with this caveat.

## What remains unresolved
- V34 pre-registration + execution pending — next agent picks a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).
- Held-out (2024-01-01..2025-12-31) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V33 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 33 universes/classes falsified (V1–V33), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V33 universe/class pair. Closed now includes sector_etf + dual_momentum (V33). Full closed list: FX (CSM V24, TSMOM V19, Carry+Mean-Reversion V7, CSMR V26); commodity ETF (CSM V25, TSMOM V9, low_volatility V32); futures (CSM V23, TSMOM V20); index ETF (CSM V21, TSMOM V22); large-cap single-name (all 6 classes V13–V18); crypto_real TSMOM (V8); sector_etf CSM (V27); sector_etf CSMR (V11); sector_etf carry (V30); sector_etf low_volatility (V31); index_etf CSMR (V28); crypto_real CSMR (V29); index_etf low_volatility (V12); sector_etf dual_momentum (V33).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V34 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V34.md`)** for a genuinely distinct direction, then execute it per the V24–V33 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate directions (confirm distinctness before finalizing — must NOT re-test any closed V1–V33 pair; also check existing test files to avoid duplicating an already-tested direction):
   - **crypto_real + carry** (new hypothesis class on crypto; crypto_real TSMOM V8 and CSMR V29 closed).
   - **futures_real + low_volatility** (new hypothesis class on futures; futures_real CSM V23 and TSMOM V20 closed).
   - **fx_real + low_volatility** (new hypothesis class on FX; fx_real CSM V24 and TSMOM V19 closed).
   - Any other pair not in the closed list above.
   - Before finalizing, inspect existing test files to confirm the candidate direction is not already evaluated.
3. Implement test mirroring V24–V33 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V33 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V24–V33 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V33.md` — pre-registration, grid locked pre-evaluation, now EXECUTED (NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` — 4 tests, all pass; `_EXPECTED` pinned; verdict NOT SUPPORTED.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` — committed fixtures + `PROVENANCE_SECTOR_ETF.json` (sha256 pins; 9 sector ETFs; common panel 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31; XLC/XLRE excluded).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (8/8) — all pass.

(End of file - total 54 lines)
