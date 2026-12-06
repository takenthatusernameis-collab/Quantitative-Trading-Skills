# Handoff — V10 Real Futures Fixtures Acquired & Walk-Forward Evaluation Complete (NOT SUPPORTED)

## What changed
- **Fixtures acquired**: All 17 real US futures continuous contracts (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) fetched from Yahoo Finance into `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/` with common date index 2017-07-10..2025-12-30 (2130 business days). RTY has shorter history (starts 2017-07-10); the common index starts at the latest symbol start date.
- **Provenance committed**: `PROVENANCE_FUTURES_REAL.json` with sha256 pins for all 17 fixtures, held-out verification (252 common dates in 2024-12-30..2025-12-30), survivorship handling documented. `COMMON_DATE_INDEX.csv` also committed.
- **Pre-registration updated**: `NEXT_DIRECTION_PREREGISTRATION_V10.md` Sections 4, 9 now complete — universe specification filled, parameter grid LOCKED (lookback ∈ {63, 126, 252}, top_quantile ∈ {0.3, 0.4}, bottom_quantile = 0.2), data-specific fields complete with exact date ranges, sha256 pins, and held-out evidence.
- **Walk-forward evaluation implemented**: `skills/quantitative-backtesting/tests/test_walk_forward_csmom_benchmark_aware_futures_real.py` with three tests:
  1. Basic run test (completes on futures panel)
  2. Falsification criteria test (evaluates all 4 pre-registered criteria)
  3. Metrics-pinned regression guard (pins NOT SUPPORTED verdict)
- **Evaluation executed**: Protocol C 24/12/12, 1 bps round-trip, book pricing, `panel_warmup=False`, equal notional buy-and-hold futures benchmark (contract-multiplier normalized).

## What was verified
- All 17 fixtures acquired successfully with common date index verified across all symbols (2130 common dates).
- Held-out period 2024-12-30..2025-12-31 confirmed clean (252 common dates, real futures never used in prior sessions).
- Survivorship handling: all 17 contracts included; no partial-history drops from common index; continuous front-month roll (monthly).
- All regression guards pass (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family).
- V10 evaluation completes and produces honest NOT SUPPORTED verdict.

## Evaluation results (V10 Futures Cross-Sectional Momentum — Protocol C 24/12/12, 1 bps, book pricing)

| Criterion | Threshold | Result | Status |
|-----------|-----------|--------|--------|
| 1. OOS Sharpe Ratio | > 0 | 0.0206 | **PASS** |
| 2. Total OOS Return > Benchmark | Strategy > Benchmark | 0.1072 vs 1.3099 | **FAIL** |
| 3. DSR p-value (multiple-testing corrected) | < 0.10 | 0.9971 | **FAIL** |
| 4. Benchmark Alpha p-value | < 0.05 | 0.3772 | **FAIL** |

**Overall verdict: NOT SUPPORTED** (honest, no tuning)

- n_periods: 6, periods_with_position: 6, n_trials (DSR): 24
- OOS volatility: 0.1026, correlation with benchmark: -0.1804
- Beta vs benchmark: -0.0893 (near-zero net exposure to futures benchmark)
- Deflated Sharpe Ratio: 0.0029 (essentially zero after multiple-testing correction)
- Point-in-time validation: PASSED

## What remains unresolved
- Held-out evaluation (2024-12-30..2025-12-30) is NOT RUN — only triggered if walk-forward achieves SUPPORTED (it did not).
- No further parameter tuning permitted (grid locked in Section 8).
- This direction (real futures, cross-sectional momentum) is falsified.

## One precise next task (for next agent)
Per the decision rule (10 universes × NOT SUPPORTED → fresh pre-registration required): create `NEXT_DIRECTION_PREREGISTRATION_V11.md` for a **genuinely distinct direction** (new universe, new hypothesis class, or both) with real-market fixtures, exact criteria, clean held-out, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT. Do not re-test commodity ETFs, real futures, or time-series/cross-sectional momentum on these universes. The next pre-registration must differ on at least one axis (universe or hypothesis class) from all 10 prior directions.
