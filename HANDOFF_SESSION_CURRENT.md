# Handoff — V9 Commodity ETF Fixtures Acquired & Walk-Forward Evaluation Complete (NOT SUPPORTED)

## What changed
- **Fixtures acquired**: All 6 commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC) fetched from Yahoo Finance into `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` with common date index 2015-01-02..2025-12-30 (2765 business days).
- **Provenance committed**: `PROVENANCE_COMMODITY_REAL.json` with sha256 pins, held-out verification (501 common dates in 2024-01-01..2025-12-31), survivorship bias_score = 0.0. `COMMON_DATE_INDEX.csv` also committed.
- **Pre-registration updated**: `NEXT_DIRECTION_PREREGISTRATION_V9.md` Sections 4, 8, 9 now complete — universe specification filled, parameter grid LOCKED (lookback ∈ {20, 60, 120, 252}, allow_short=False), data-specific fields complete.
- **Walk-forward evaluation implemented**: `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_commodity_real.py` with three tests:
  1. Basic run test (completes on commodity panel)
  2. Falsification criteria test (evaluates all 4 pre-registered criteria)
  3. Metrics-pinned regression guard (pins NOT SUPPORTED verdict)
- **Evaluation executed**: Protocol C 24/12/12, 10 bps round-trip, book pricing, `panel_warmup=False`, equal-weight commodity benchmark.

## What was verified
- All 6 fixtures acquired successfully with identical date ranges (2765 rows each).
- Common full-history date index verified across all symbols.
- Held-out period 2024-01-01..2025-12-31 confirmed clean (501 common dates, commodity ETFs never used in prior sessions).
- Survivorship bias check: bias_score = 0.0 (no symbols dropped, all have full history).
- All regression guards pass (existing benchmark-aware walk-forward tests for SMA/EMA/Donchian on triple equity panel still pass).
- V9 evaluation completes and produces honest NOT SUPPORTED verdict.

## Evaluation results (V9 Commodity TSMOM — Protocol C 24/12/12, 10 bps, book pricing)

| Criterion | Threshold | Result | Status |
|-----------|-----------|--------|--------|
| 1. OOS Sharpe Ratio | > 0 | 0.1191 | **PASS** |
| 2. Total OOS Return > Benchmark | Strategy > Benchmark | -0.4178 vs +0.1974 | **FAIL** |
| 3. DSR p-value (multiple-testing corrected) | < 0.10 | 0.9976 | **FAIL** |
| 4. Benchmark Alpha p-value | < 0.05 | 0.9402 | **FAIL** |

**Overall verdict: NOT SUPPORTED** (honest, no tuning)

- n_periods: 8, periods_with_position: 8, n_trials (DSR): 24
- OOS volatility: 0.5496, correlation with benchmark: 0.614
- Beta vs benchmark: 1.98 (strategy is ~2x leveraged to commodity benchmark)
- Deflated Sharpe Ratio: 0.0024 (essentially zero after multiple-testing correction)
- Point-in-time validation: PASSED

## What remains unresolved
- Held-out evaluation (2024-2025) is NOT RUN — only triggered if walk-forward achieves SUPPORTED (it did not).
- No further parameter tuning permitted (grid locked in Section 8).
- This direction (commodity ETFs, time-series momentum) is falsified.

## One precise next task (for next agent)
Per the decision rule (8 universes × NOT SUPPORTED → fresh pre-registration required): create `NEXT_DIRECTION_PREREGISTRATION_V10.md` for a **genuinely distinct direction** (new universe, new hypothesis class, or both) with real-market fixtures, exact criteria, clean held-out, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT. Do not re-test commodity ETFs or time-series momentum. The next pre-registration must differ on at least one axis (universe or hypothesis class) from all 9 prior directions.
