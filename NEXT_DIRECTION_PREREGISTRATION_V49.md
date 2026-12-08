# V49: largecap_single_name_real + sma_crossover

Pre-registered pair: largecap_single_name_real universe (committed REAL-market US large-cap single-name equity daily OHLCV fixtures) + sma_crossover hypothesis class (long-only SMA crossover; each period go long assets where fast SMA > slow SMA, flat otherwise; equal weight among selected names; long-only book, cash when no asset clears the crossover filter; priced at book with panel_pricing="book").

Universe: 10 liquid US large-cap names (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/`, provenance in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (real Yahoo Finance, 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01). Raw fixtures contain held-out rows (max 2025-12-30), so the held-out exclusion test is non-vacuous.

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-02..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): fast_period = [20], slow_period = [50] trading days (single parameter combination). The grid is fixed in pre-registration; n_trials is determined by the locked grid and corrected by DSR.

Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade — established sector_etf convention (V47/V48) applied here. Book pricing (`panel_pricing="book"`), equal weight among selected names, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold largecap benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold largecap benchmark)

Deliverables:
- `test_walk_forward_sma_crossover_benchmark_aware_largecap_single_name_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V49_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: largecap_single_name_real + sma_crossover differs on the universe axis from all 48 closed directions in V1–V48 (closed universes are futures_real, index_etf_real, fx_real, commodity_real, sector_etf only; largecap_single_name_real is not among them). sma_crossover as a hypothesis class has been tested on other universes but not on largecap_single_name_real, so the pair does not re-test any closed V1–V48 pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
