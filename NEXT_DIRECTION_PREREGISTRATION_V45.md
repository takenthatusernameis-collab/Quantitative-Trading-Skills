# V45: commodity_real + sma_crossover

Pre-registered pair: commodity_real universe (committed REAL-market US commodity ETF daily OHLCV fixtures) + sma_crossover hypothesis class (per-asset fast/slow SMA crossover; long when fast > slow, flat otherwise; equal-weight mean of per-asset positions priced at book).

Universe: 6 liquid US commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/`, provenance in `PROVENANCE_COMMODITY_REAL.json` (real Yahoo Finance, 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters common index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01).

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-02..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): fast_period = 20, slow_period = 50 (single configuration; n_trials = n_periods = 6 for the DSR multiple-testing correction).

Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade — established commodity_real convention (V9/V25/V32) on the same committed commodity_real fixtures. Book pricing (`panel_pricing="book"`), equal-weight mean of per-asset positions, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold commodity benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold commodity benchmark)

Deliverables:
- `test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V45_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: commodity_real + sma_crossover differs on the universe axis from all closed futures_real/index_etf_real/fx_real pairs (V1–V44), and sma_crossover has not been evaluated on commodity_real (closed commodity_real classes: cross_sectional_momentum V25, time_series_momentum V9, cross_sectional_low_volatility V32). Does not re-test any closed pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
