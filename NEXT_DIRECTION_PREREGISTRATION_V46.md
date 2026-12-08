# V46: commodity_real + dual_momentum

Pre-registered pair: commodity_real universe (committed REAL-market US commodity ETF daily OHLCV fixtures) + dual_momentum hypothesis class (absolute + relative momentum panel strategy; each period, filter assets with trailing lookback return above the risk-free rate, then select the top quantile by relative momentum; equal weight among selected names; long-only book, cash when no asset clears the absolute-momentum filter; priced at book with panel_pricing="book").

Universe: 6 liquid US commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC), committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/`, provenance in `PROVENANCE_COMMODITY_REAL.json` (real Yahoo Finance, 2015-01-01..2025-12-31; held-out 2024-01-01..2025-12-31).

Held-out: 2024-01-01..2025-12-31 excluded from all walk-forward windows; enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START` where HELD_OUT_START = 2024-01-01).

Walk-forward protocol: Protocol C, train 24 months / test 12 months / step 12 months (expected n_periods = 6 over 2015-01-02..2023-12-29).

Parameter grid (LOCKED, no tuning after seeing results): lookback = [63, 126, 252] trading days (~3, 6, 12 months), top_quantile = 0.2, risk_free_rate = 0.0. The grid is fixed in pre-registration; the short lookbacks are required because `panel_warmup=False` generates OOS signals on the test window alone (~251-253 bars), so a 252-day lookback would signal only on the final bar and be shifted out of range by the book lag. n_trials is determined by the locked grid and corrected by DSR.

Costs: 3 bps round-trip (2 bps commission + 1 bps slippage) per notional per trade — established commodity_real convention (V45) on the same committed commodity_real fixtures. Book pricing (`panel_pricing="book"`), equal weight among selected names, monthly rebalance via walk-forward step.

`panel_warmup=False` (pre-registered default; cold-start dilution preserved, not corrected). `apply_deflation=True`, `validate_pit=True`.

Falsification thresholds (pre-registered; all four must pass for SUPPORTED, any failure -> honest NOT SUPPORTED):
1. OOS Sharpe Ratio > 0
2. Total OOS Return > equal-weight buy-and-hold commodity benchmark total return
3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold commodity benchmark)

Deliverables:
- `test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py` (runs + held-out excluded + falsification criteria + metrics-pinned regression guard; `_EXPECTED` pinned from first deterministic run)
- `V46_COMPLETION_RECORD.md` (verdict, criteria table, detailed metrics, provenance, regression guards)
- Held-out evaluation only if walk-forward verdict is SUPPORTED (expected NOT SUPPORTED; skip otherwise)
- All 23 existing regression guards must stay green; no existing evaluation logic modified; additive test file only.

Distinctness: commodity_real + dual_momentum differs on the hypothesis-class axis from all closed commodity_real pairs (cross_sectional_momentum V25, time_series_momentum V9, cross_sectional_low_volatility V32, cross_sectional_mean_reversion, sma_crossover V45), and dual_momentum has not been evaluated on commodity_real. Differs on the universe axis from all closed futures_real/index_etf_real/fx_real dual_momentum pairs. Does not re-test any closed pair.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.
