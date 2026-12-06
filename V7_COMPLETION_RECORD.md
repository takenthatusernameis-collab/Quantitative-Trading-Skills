# V7 Completion Record — Real-Market FX Spot Universe (Closed)

## Status

**CLOSED — honest NOT SUPPORTED for the FX Carry + Mean-Reversion hypothesis class; no held-out run; no further optimization.**

The V7 pre-registered research direction (`NEXT_DIRECTION_PREREGISTRATION_V7.md`) is complete across its full protocol: fixtures committed, pre-registration locked, regression guards green, benchmark-aware walk-forward suite executed, and the verdict recorded. Per the decision rule (no class SUPPORTED → no held-out; no post-hoc tuning), the real-FX direction is closed and warrants no further evaluation on this universe/family.

## Evidence attached

- `NEXT_DIRECTION_PREREGISTRATION_V7.md` — pre-registration: criteria, excluded held-out period, universe, class, locked grid (Appendix A).
- `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/PROVENANCE_FX_REAL.json` — real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented.
- `skills/quantitative-backtesting/tests/run_benchmark_aware_fx_real_suite.py` — the suite runner (exit 0, output table below).
- `skills/quantitative-backtesting/tests/test_walk_forward_fx_real_carry_mean_reversion_benchmark_aware.py` — the walk-forward test.
- `skills/quantitative-backtesting/scripts/strategy_builder.py` — new `FXCarryMeanReversionStrategy` class added to registry.
- Regression guards: 20 passed across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup true, CPCV cross-family) — unchanged, still green.

## Consolidated verdict table

Benchmark-aware walk-forward OOS, Protocol C 24/12/12, 1 bps round-trip (0.5 bps commission + 0.5 bps slippage), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, benchmark = equal-weight buy-and-hold of the 10 FX pairs, held-out 2024-01-01..2025-12-31 EXCLUDED from all walk-forward windows.

| # | Criterion (pre-registered, `NEXT_DIRECTION_PREREGISTRATION_V7.md` §2) | Threshold |
|---|---|---|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**All criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| FX Carry + Mean-Reversion | -0.3823 | -0.1961 | 0.0052 | 0.9989 | 0.6057 | FAIL | FAIL | FAIL | FAIL | NOT SUPPORTED |

The class fails all four criteria net of 1 bps costs. No class warrants held-out evaluation.

## What was verified (this session)

- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_fx_real_suite.py` → exit 0, "ALL NOT SUPPORTED", table above reproduced exactly.
- `pytest` on the 4 regression guard suites → 20 passed in 66.75s.
- Real FX fixtures committed: 10 major/cross pairs (EURUSD, USDJPY, GBPUSD, USDCHF, AUDUSD, USDCAD, NZDUSD, EURGBP, EURJPY, AUDJPY) with full 2015-2025 history, sha256-pinned.
- Held-out period 2024-01-01..2025-12-31 verified clean (real FX never used in any prior session) and excluded from all walk-forward windows.

## Documented limitations

- Prices are Yahoo Finance spot FX mid-prices (not central-bank fixing rates); volume is not meaningful for OTC spot FX and is reported as 0 by Yahoo.
- **Critical limitation:** Real FX fixtures do NOT include interest-rate differentials. The carry signal is proxied by the 12-month price return (momentum proxy). This conflates carry with momentum and weakens the test of the genuine carry hypothesis. A true carry test would require real interest-rate differential data (central bank policy rates or government bond yields for each currency).
- adj_close equals close (no splits/dividends for FX).
- Costs: 1 bps round-trip per notional applied per trade.
- Held-out period 2024-01-01..2025-12-31 was intentionally excluded and never inspected/tuned; it remains clean and unused.
- Row counts vary slightly (2863-2865) due to different holiday calendars; alignment to common index uses inner join.

## Conclusion

FX Carry with Mean-Reversion Filter (using a momentum proxy for carry due to data limitations) does **not** beat equal-weight buy-and-hold on the real FX spot universe after multiple-testing correction (DSR p≥0.10) and benchmark alpha correction (α p≥0.05), net of 1 bps costs. The verdict is honest NOT SUPPORTED. Per the five-universe decision rule extended to six universes and V7 pre-registration Section 6 step 5: no held-out run, no post-hoc parameter tuning, no further optimization on this universe. Direction closed.

## Constraints honored (and to remain honored)

- Held-out (2024-2025) evaluation NOT run — no class SUPPORTED in walk-forward.
- `panel_warmup=False` default not flipped; validation and costs not weakened.
- All regression guards continue to pass (20/20).
- No commit made (working tree left as-is unless explicitly asked).
- Pre-registration grid locked (Appendix A) before evaluation; no tuning after seeing results.

## One precise next task (for the next agent)

Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12 and `V6_COMPLETION_RECORD.md`, the five-universe falsification chain is complete (35 evaluations, 35 NOT SUPPORTED). V6 added a 6th real-market universe (sector ETFs), also NOT SUPPORTED. V7 adds a 7th real-market universe (FX spot), also NOT SUPPORTED. Total: 37 evaluations, 37 NOT SUPPORTED.

Any continuation requires a **fresh pre-registration** for a genuinely distinct direction (new universe, new hypothesis class, or both) with:
- Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
- Exact pre-registered criteria and excluded held-out period not overlapping any data used so far
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe
- Honest NOT SUPPORTED over tuned SUPPORT
- All existing regression guards passing

No evaluation may run until that pre-registration is complete.
