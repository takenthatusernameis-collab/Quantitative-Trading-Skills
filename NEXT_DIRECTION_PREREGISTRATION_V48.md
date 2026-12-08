# V48: sector_etf + sma_crossover

Pre-registered pair: sector_etf universe (committed REAL-market US sector SPDR ETF daily OHLCV fixtures) + sma_crossover hypothesis class (long-only SMA crossover; each period go long assets where fast SMA > slow SMA, flat otherwise; equal weight among selected names; long-only book, cash when no asset clears the crossover filter; priced at book with panel_pricing="book").

Universe: 9 liquid US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` (real Yahoo Finance, 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01). Raw fixtures contain held-out rows (max 2025-12-30), so the held-out exclusion test is non-vacuous.

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-02..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): fast_period = [20], slow_period = [50] trading days (single parameter combination). The grid is fixed in pre-registration; n_trials is determined by the locked grid and corrected by DSR.

Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade — established sector_etf convention (V47) applied here. Book pricing (`panel_pricing="book"`), equal weight among selected names, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold sector benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold sector benchmark)

Deliverables:
- `test_walk_forward_sma_crossover_benchmark_aware_sector_etf_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V48_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: sector_etf + sma_crossover differs on the hypothesis-class axis from V47 (sector_etf + time_series_momentum) and on the universe axis from all 46 closed directions in V1–V46 (closed universes are futures_real, index_etf_real, fx_real, commodity_real only; sector_etf is not among them). Does not re-test any closed pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.