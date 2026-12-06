# V10 Completion Record — Real-Market Futures Universe (Closed)

## Status

**CLOSED — honest NOT SUPPORTED for the Futures Cross-Sectional (Relative-Strength) Momentum hypothesis class; no held-out run; no further optimization.**

The V10 pre-registered research direction (`NEXT_DIRECTION_PREREGISTRATION_V10.md`) is complete across its full protocol: real-market fixtures committed with provenance, pre-registration locked, regression guards green, benchmark-aware walk-forward suite executed, and the verdict recorded. Per the decision rule (no class SUPPORTED → no held-out; no post-hoc tuning), the real-futures direction is closed and warrants no further evaluation on this universe/family.

## Evidence attached

- `NEXT_DIRECTION_PREREGISTRATION_V10.md` — pre-registration: criteria, excluded held-out period, universe, class, locked grid (Section 8: lookback 63/126/252, top_quantile 0.3/0.4, bottom_quantile 0.2, rebalance_freq M).
- `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/PROVENANCE_FUTURES_REAL.json` — real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented.
- `skills/quantitative-backtesting/tests/test_walk_forward_csmom_benchmark_aware_futures_real.py` — the walk-forward test (3 tests: basic run, falsification criteria, metrics-pinned regression guard).
- Regression guards: 20 passed across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) — unchanged, still green.

## Consolidated verdict table

Benchmark-aware walk-forward OOS, Protocol C 24/12/12, 1 bps round-trip (0.5 bps commission + 0.5 bps slippage) per notional, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, benchmark = equal notional buy-and-hold of all 17 futures contracts (daily rebalanced, contract-multiplier normalized), held-out 2024-12-30..2025-12-30 **EXCLUDED** from all walk-forward windows.

| # | Criterion (pre-registered, `NEXT_DIRECTION_PREREGISTRATION_V10.md` §2) | Threshold |
|---|---|---|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**All criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Futures Cross-Sectional Momentum | 0.0206 | 0.1072 | 1.3099 | 0.9971 | 0.3772 | PASS | FAIL | FAIL | FAIL | NOT SUPPORTED |

The class clears the raw Sharpe>0 hurdle but fails the total return vs benchmark, multiple-testing (DSR p=0.9971 ≥ 0.10), and benchmark-alpha (α p=0.3772 ≥ 0.05) corrections net of 1 bps costs.
No class warrants held-out evaluation.

## What was verified (this session)

- `python3 skills/quantitative-backtesting/tests/test_walk_forward_csmom_benchmark_aware_futures_real.py` → all 3 tests pass, "ALL NOT SUPPORTED", table above reproduced.
- Held-out exclusion confirmed: panel max date 2025-12-30; held-out period 2024-12-30..2025-12-30; walk-forward test windows end before held-out start.
- Held-out coverage confirmed clean and covered: common panel 2017-07-10..2025-12-30 = 2130 rows; pre-held-out 1878 rows (2017-07-10..2024-12-27); held-out 252 rows (2024-12-30..2025-12-30). Real futures never used in any prior session.
- Regression guards (direct `python3`, offline): 20/20 pass across the 4 suites.
- `git diff --stat`: only the new V10 test file added; existing fixtures and tests unchanged.

## Documented limitations

- Prices are Yahoo Finance continuous front-month futures contracts. The continuous series incorporates roll yield implicitly; explicit roll events are not modeled separately. `adj_close` equals `close` (no splits/dividends for futures). Daily frequency (business days).
- Contract multipliers used for notional normalization in the benchmark. The strategy uses net exposure signal (longs - shorts) / n_assets, which does not explicitly account for contract multipliers in position sizing. The book pricing path generates per-asset target weights; notional equivalence would require multiplier-aware position sizing.
- Costs: 1 bps round-trip per notional applied per trade (futures-appropriate flat assumption; 0.5 bps commission + 0.5 bps slippage). This is a pre-registered assumption, not a tuned parameter.
- Held-out period 2024-12-30..2025-12-30 was intentionally excluded and never inspected/tuned; it remains clean and unused.
- n_periods=6 after the held-out exclusion; the OOS record covers 2017-07-10..2024-12-27.
- RTY has shorter history (starts 2017-07-10); the common index starts at the latest symbol start date. This is a survivorship/availability artifact, not a selection bias.

## Conclusion

Futures Cross-Sectional (Relative-Strength) Momentum on real-market futures continuous contracts does **not** beat equal notional buy-and-hold after multiple-testing correction (DSR p≥0.10) and benchmark alpha correction (α p≥0.05), net of 1 bps round-trip costs. The verdict is honest NOT SUPPORTED.
Per V10 pre-registration Section 6 step 5: no held-out run, no post-hoc parameter tuning, no further optimization on this universe. Direction closed.

## Constraints honored (and to remain honored)

- Held-out (2024-12-30..2025-12-30) evaluation NOT run — no class SUPPORTED in walk-forward.
- Held-out exclusion enforced in the walk-forward test (no test window touches held-out period).
- `panel_warmup=False` default not flipped; validation and costs not weakened; criteria not changed.
- All regression guards continue to pass (20/20).
- No commit made (working tree left as-is unless explicitly asked).
- Pre-registration grid locked (Section 8) before evaluation; no tuning after seeing results.

## One precise next task (for the next agent)

Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, `V6_COMPLETION_RECORD.md`, `V7_COMPLETION_RECORD.md`, `V8_COMPLETION_RECORD.md`, `V9_COMPLETION_RECORD.md` (implicit), and this record, the falsification chain now spans **ten universes, 41 evaluations, 41 NOT SUPPORTED** (37 prior + V8 crypto spot + V9 commodity ETFs + V10 futures). Any continuation requires a **fresh pre-registration** for a genuinely distinct direction (new universe, new hypothesis class, or both) with:
- Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
- Exact pre-registered criteria and an excluded held-out period not overlapping any data used so far
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe
- **A held-out exclusion that is actually enforced in code and verified** (see the V8 defect fixed previously — do not repeat the docstring-vs-code mismatch)
- Honest NOT SUPPORTED over tuned SUPPORT
- All existing regression guards passing

No evaluation may run until that pre-registration is complete.
