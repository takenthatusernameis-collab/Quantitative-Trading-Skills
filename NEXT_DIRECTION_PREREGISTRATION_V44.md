# V44: fx_real + sma_crossover

Pre-registered pair: fx_real universe (committed REAL-market FX spot daily OHLCV fixtures) + sma_crossover hypothesis class (per-pair fast/slow SMA crossover; long when fast > slow, flat otherwise; equal-weight mean of per-pair positions priced at book).

Universe: 10 liquid FX spot pairs (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/`, provenance in `PROVENANCE_FX_REAL.json` (real Yahoo Finance spot FX, 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters common index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01).

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-01..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): fast_period = 20, slow_period = 50 (single configuration; n_trials = n_periods = 6 for the DSR multiple-testing correction).

Costs: 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional per trade — established real-FX convention (V7/V19) on the same committed fx_real fixtures. Book pricing (`panel_pricing="book"`), equal-weight mean of per-pair positions, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold FX benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold FX benchmark)

Deliverables:
- `test_walk_forward_sma_crossover_benchmark_aware_fx_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V44_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: fx_real + sma_crossover differs on the universe axis from all closed futures_real/index_etf_real pairs (V1–V43), and sma_crossover has not been evaluated on fx_real (closed fx_real classes: cross_sectional_momentum V24, time_series_momentum V19, carry+mean_reversion V7, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39). Does not re-test any closed pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
