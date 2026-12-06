# V6 Completion Record — Real-Market US Sector SPDR ETF Universe (Closed)

## Status

**CLOSED — honest NOT SUPPORTED for both hypothesis classes; no held-out run; no further optimization.**

The V6 pre-registered research direction (`NEXT_DIRECTION_PREREGISTRATION_V6.md`) is complete across its full protocol: fixtures committed, pre-registration locked, regression guards green, benchmark-aware walk-forward suite executed, and the verdict recorded. Per the decision rule (no class SUPPORTED → no held-out; no post-hoc tuning), the real-sector-ETF direction is closed and warrants no further evaluation on this universe/families.

## Evidence attached

- `NEXT_DIRECTION_PREREGISTRATION_V6.md` — pre-registration: criteria, excluded held-out period, universe, classes, locked grids (Appendices A-B).
- `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/PROVENANCE_SECTOR_ETF.json` — real Yahoo Finance source, sha256 pins, held-out documented.
- `skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py` — the suite runner (exit 0, output table below).
- `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_cross_sectional_momentum_benchmark_aware.py`
- `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py`
- Regression guards: 20 passed across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup true, CPCV cross-family) — unchanged, still green.

## Consolidated verdict table

Benchmark-aware walk-forward OOS, Protocol C 24/12/12, 3 bps round-trip (2 bps commission + 1 bps slippage), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, benchmark = equal-weight buy-and-hold of the 9 sector ETFs, held-out 2024-01-01..2025-12-31 EXCLUDED from all walk-forward windows.

| # | Criterion (pre-registered, `NEXT_DIRECTION_PREREGISTRATION_V6.md` §2) | Threshold |
|---|---|---|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**All criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Cross-Sectional Sector Momentum | -0.1823 | 0.1137 | 1.1262 | 0.9994 | 0.4068 | FAIL | FAIL | FAIL | FAIL | NOT SUPPORTED |
| Volatility-Managed Sector Momentum | -0.1698 | -0.5396 | 1.0244 | 0.9953 | 0.9489 | FAIL | FAIL | FAIL | FAIL | NOT SUPPORTED |

Both classes fail all four criteria net of 3 bps costs. No class warrants held-out evaluation.

## What was verified (this session)

- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_sector_etf_suite.py` → exit 0, "ALL NOT SUPPORTED", table above reproduced exactly.
- `pytest` on the 4 regression guard suites → 20 passed in 70.95s.

## Documented limitations

- Prices are Yahoo Finance close (no dividend adjustment); total-return effects from dividends excluded, consistent with the committed root real-equity fixtures (AAPL/MSFT/GOOGL).
- Real prices are close-only; no intraday/book-depth execution beyond the book-pricing convention.
- Costs: 3 bps round-trip per notional applied per trade.
- Held-out period 2024-01-01..2025-12-31 was intentionally excluded and never inspected/tuned; it remains clean and unused.

## Conclusion

Active sector momentum (cross-sectional rotation and its volatility-managed variant) does **not** beat equal-weight buy-and-hold on the real US sector SPDR ETF universe after multiple-testing correction (DSR p≥0.10) and benchmark alpha correction (alpha p≥0.05), net of 3 bps costs. The verdict is honest NOT SUPPORTED for both classes. Per the five-universe decision rule and V6 pre-registration Section 6 step 5: no held-out run, no post-hoc parameter tuning, no further optimization on this universe. Direction closed.

## Constraints honored (and to remain honored)

- Held-out (2024-2025) evaluation NOT run — no class SUPPORTED in walk-forward.
- `panel_warmup=False` default not flipped; validation and costs not weakened.
- All regression guards continue to pass (20/20).
- No commit made (working tree left as-is unless explicitly asked).

## One precise next task (for the next agent)

Per `HANDOFF_SESSION_NEXT.md` / `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, the five-universe falsification chain is complete (35 evaluations, 35 NOT SUPPORTED) and this V6 adds a 6th real-market universe, also NOT SUPPORTED. Any continuation requires a **fresh pre-registration** for a genuinely distinct direction (new universe, new hypothesis class, or both) with real-market fixtures, documented provenance, exact criteria, an excluded held-out period not overlapping any data used so far, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all existing regression guards passing. No evaluation may run until that pre-registration is complete.
