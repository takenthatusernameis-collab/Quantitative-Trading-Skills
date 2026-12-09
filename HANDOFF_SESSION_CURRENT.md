# Handoff — crypto_real_expanded universe acquired (10 symbols, 1927 common dates, held-out clean); ready for V58 pre-registration

## What changed
- Created and executed `scripts/fetch_crypto_real.py` to acquire a NEW real-market universe: **crypto_real_expanded** (10 crypto spot symbols from Yahoo Finance).
- Fetched 10/12 symbols successfully (MATIC-USD, UNI-USD not available on Yahoo Finance; 404 errors).
- Successful symbols: BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD.
- Common date index: 1927 daily bars (2020-09-22 to 2025-12-31, 7-day weeks including weekends).
- Held-out period: Final 12 calendar months (2024-12-31 to 2025-12-31, 366 dates) — genuinely clean, never used in any prior session.
- Provenance file `PROVENANCE_CRYPTO_REAL_EXPANDED.json` with schema v1, sha256 pins for all 10 fixtures + provenance + common index, raw source note, survivorship note, data notes (funding rate limitation documented).
- This is the 8th committed universe, distinct from all prior 7 (futures_real, index_etf_real, fx_real, commodity_real, sector_etf, largecap_single_name_real, crypto_real with only 2 symbols).

## What was actually verified
- All 10 CSV files load correctly with required OHLCV + adj_close columns.
- `load_data()` validation passes for each symbol.
- `load_multi_symbol()` loads all 10 symbols with 0 dropped (data integrity clean).
- Survivorship bias detection: 6 surviving (full history from 2018), 4 entered (SOL, AVAX, DOT, ATOM launched later) — documented in provenance, bias_score=0.4.
- Common date index inner join verified: all 10 symbols have all 1927 common dates.
- sha256 hashes computed and pinned in provenance for byte-identity reproducibility.

## What remains unresolved
- The falsification chain (V1–V57) is complete at 57/57 NOT SUPPORTED. This new universe enables V58+.
- Need to author a fresh pre-registration (V58) for a new universe/class pair differing on at least one axis from all 57 prior directions.
- Candidate hypothesis classes for crypto_real_expanded: tsmom, sma_crossover, ema_crossover, csm, cslv, csmr, dual_momentum, carry (carry NOT viable — no funding_rate column in Yahoo spot data).
- Must follow V24–V57 cadence: held-out exclusion enforced in code, `panel_warmup=False`, locked grid, 3 bps round-trip book pricing, all 23 regression guards green, honest NOT SUPPORTED over tuned SUPPORT.

## Approaches already tried / failed
- MATIC-USD and UNI-USD not available on Yahoo Finance (HTTP 404). Could try alternative symbols (e.g., SHIB-USD, XRP-USD) or alternative data source, but 10 symbols is sufficient for a viable panel.

## One precise next task (for the next agent)
- V58 (crypto_real_expanded + cross_sectional_momentum) is COMPLETE: pre-registered in `NEXT_DIRECTION_PREREGISTRATION_V58.md`, executed and verified in `test_walk_forward_csm_benchmark_aware_crypto_real_expanded.py` (4/4 tests pass, NOT SUPPORTED, 1/4 criteria), record in `V58_COMPLETION_RECORD.md`. Chain is now 58/58 NOT SUPPORTED. Do NOT re-test this closed pair.
- Precise next task: continue the falsification chain with **V59** on the same `crypto_real_expanded` universe using a hypothesis class not yet tested on it (e.g., `time_series_momentum`/`tsmom`, `sma_crossover`, `ema_crossover`, `dual_momentum`, `cslv`, `csmr` — all differ from V58's cross_sectional_momentum on the class axis and from all V1–V57 on the universe axis). Follow the identical V24–V58 cadence: author `NEXT_DIRECTION_PREREGISTRATION_V59.md` (locked grid, Protocol C 24/12/12, `panel_pricing="book"`, `panel_warmup=False`, 3 bps round-trip, held-out 2024-12-31..2025-12-31 excluded in code), write the benchmark-aware walk-forward test `test_walk_forward_<class>_benchmark_aware_crypto_real_expanded.py`, execute it, pin `_EXPECTED`, produce the verdict table, and author `V59_COMPLETION_RECORD.md`. Do NOT run held-out evaluation unless walk-forward is SUPPORTED; do NOT commit unless explicitly asked.
- Alternative higher-value path (per V57 Section 10): if the real-market search space is judged exhausted, pivot to methodological work (resolution floor extrapolation, panel warmup asymmetry, capacity refinement, regime-conditioned falsification) rather than another evaluation.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
- All 23 regression guards must stay green.
- Use `panel_pricing=book` for cross-sectional strategies (csm, cslv, csmr, dual_momentum) so the market-neutral book is priced correctly.
- Known limitation: Yahoo spot crypto lacks funding rates — this conflates time-series momentum with funding dynamics and weakens the test of the pure absolute momentum hypothesis (documented in provenance).

(End of file - total 37 lines)