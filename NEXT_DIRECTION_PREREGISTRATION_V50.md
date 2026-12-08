# V50: largecap_single_name_real + cross_sectional_mean_reversion

Pre-registered pair: largecap_single_name_real universe (committed REAL-market US large-cap single-name equity daily OHLCV fixtures) + cross_sectional_mean_reversion hypothesis class (each month, rank the 10 large-cap names by trailing N-day return; go long the bottom-quantile (recent losers, expected to rebound) and short the top-quantile (recent winners, expected to fade); equal notional within each book; monthly rebalance; priced at book with panel_pricing="book").

Universe: 10 liquid US large-cap names (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/`, provenance in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (real Yahoo Finance, 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01). Raw fixtures contain held-out rows (max 2025-12-30), so the held-out exclusion test is non-vacuous.

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-02..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): lookback = [63, 126, 252], long_quantile = [0.2], short_quantile = [0.3], rebalance_freq = ["M"] (3 parameter combinations). The grid is fixed in pre-registration; n_trials is determined by the locked grid and corrected by DSR.

Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade — established largecap convention (V49) applied here. Book pricing (`panel_pricing="book"`), equal notional within each book, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold largecap benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold largecap benchmark)

Deliverables:
- `test_walk_forward_cross_sectional_mean_reversion_benchmark_aware_largecap_single_name_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V50_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: largecap_single_name_real + cross_sectional_mean_reversion differs on the hypothesis-class axis from V49 (largecap_single_name_real + sma_crossover). The universe was introduced in V49; this is the second hypothesis class tested on it in the recent chain. The pair does not re-test any closed V24–V49 pair (closed universes: futures_real, index_etf_real, fx_real, commodity_real, sector_etf, largecap_single_name_real + sma_crossover only).

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.