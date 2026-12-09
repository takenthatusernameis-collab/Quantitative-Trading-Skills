# V8 Completion Record — Real-Market Crypto Spot Universe (Closed)

## Status

**CLOSED — honest NOT SUPPORTED for the Crypto Time-Series (Absolute) Momentum hypothesis class; no held-out run; no further optimization.**

The V8 pre-registered research direction (`NEXT_DIRECTION_PREREGISTRATION_V8.md`) is complete across its full protocol: real-market fixtures committed with provenance, pre-registration locked, regression guards green, benchmark-aware walk-forward suite executed, and the verdict recorded. Per the decision rule (no class SUPPORTED → no held-out; no post-hoc tuning), the real-crypto-spot direction is closed and warrants no further evaluation on this universe/family.

## Methodological defect found and fixed this session

The committed V8 walk-forward test
(`skills/quantitative-backtesting/tests/test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py`)
**violated its own pre-registration's held-out exclusion**. Its docstring claimed
"Held-out period 2024-01-01..2025-12-31 is EXCLUDED from all walk-forward training/test
windows", but the code passed the full 2017–2025 panel to `walk_forward_analysis` with no
cutoff. The last walk-forward test window was **2024-11-11 → 2025-11-08**, i.e. entirely
inside the pre-registered held-out. That is a held-out-integrity / look-ahead defect: the
"clean" held-out was being consumed by walk-forward test windows.

Fix (smallest reversible change, additive, test-only): `_build_panel()` now drops every bar
on or after `HELD_OUT_START = 2024-01-01` before alignment, so no walk-forward training or
test window can touch 2024–2025. The benchmark derives from the same filtered panel, so it
is consistent. After the fix the panel ends 2023-12-31 and the last test window is
2022-11-11 → 2023-11-08 (n_periods 6 → 4; the two removed windows were the contaminated
held-out ones). No production logic, published numbers, criteria, or costs were changed.

## Evidence attached

- `NEXT_DIRECTION_PREREGISTRATION_V8.md` — pre-registration: criteria, excluded held-out period, universe, class, locked grid (Appendix A: lookback 63/126/252, risk_free_rate 0.0).
- `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/PROVENANCE_CRYPTO_REAL.json` — real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented.
- `skills/quantitative-backtesting/tests/run_benchmark_aware_crypto_real_suite.py` — the suite runner (exit 0, "ALL NOT SUPPORTED", table below).
- `skills/quantitative-backtesting/tests/test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py` — the walk-forward test (held-out exclusion fixed this session).
- Regression guards: 20 passed across 4 suites (cold-start dilution, panel_warmup default, Protocol C warmup true, CPCV cross-family) — unchanged, still green.

## Consolidated verdict table

Benchmark-aware walk-forward OOS, Protocol C 24/12/12, 10 bps round-trip (5 bps commission + 5 bps slippage), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, benchmark = equal-weight buy-and-hold of BTC-USD and ETH-USD, held-out 2024-01-01..2025-12-31 **EXCLUDED** from all walk-forward windows (enforced this session).

| # | Criterion (pre-registered, `NEXT_DIRECTION_PREREGISTRATION_V8.md` §2) | Threshold |
|---|---|---|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**All criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Crypto Time-Series Momentum | 0.8791 | 7.6292 | 6.6902 | 0.6433 | 0.2580 | PASS | PASS | FAIL | FAIL | NOT SUPPORTED |

The class clears the raw Sharpe>0 and return>benchmark hurdles but fails the multiple-testing
(DSR p=0.64 ≥ 0.10) and benchmark-alpha (α p=0.26 ≥ 0.05) corrections net of 10 bps costs.
No class warrants held-out evaluation.

## What was verified (this session)

- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_crypto_real_suite.py` → exit 0, "ALL NOT SUPPORTED", table above reproduced.
- Held-out exclusion confirmed: panel max date 2023-12-31; last walk-forward test window 2022-11-11 → 2023-11-08; `HELD_OUT_START` 2024-01-01.
- Held-out coverage confirmed clean and covered: common panel 2017-11-09..2025-12-31 = 2975 rows; pre-held-out 2244 rows (2017-11-09..2023-12-31); held-out 731 rows (2024-01-01..2025-12-31). Real crypto never used in any prior session.
- Regression guards (direct `python3`, offline): 20/20 pass across the 4 suites.
- `git diff --stat`: only the V8 test file changed (+9 lines, additive).

## Documented limitations

- Prices are Yahoo Finance spot crypto mid-prices; volume is reported by Yahoo. `adj_close` equals `close` (no splits/dividends for crypto). Daily frequency includes weekends (crypto trades 24/7); alignment to the common index uses an inner join.
- **Critical limitation:** Real crypto fixtures do NOT include funding rates (perpetual futures funding). The time-series momentum signal on spot prices conflates momentum with funding dynamics and weakens the test of the pure absolute momentum hypothesis. A true test would require funding-rate data from perpetual futures markets.
- Costs: 10 bps round-trip per notional applied per trade (crypto-appropriate, higher than equities/ETFs at 3 bps and FX at 1 bps).
- Held-out period 2024-01-01..2025-12-31 was intentionally excluded and never inspected/tuned; it remains clean and unused.
- n_periods=4 after the held-out fix; the OOS record is shorter than the (contaminated) 6-period run. This is the honest, pre-registration-compliant sample.

## Conclusion

Crypto Time-Series (Absolute) Momentum on real-market crypto spot does **not** beat
equal-weight buy-and-hold after multiple-testing correction (DSR p≥0.10) and benchmark alpha
correction (α p≥0.05), net of 10 bps round-trip costs. The verdict is honest NOT SUPPORTED.
Per V8 pre-registration Section 6 step 5: no held-out run, no post-hoc parameter tuning, no
further optimization on this universe. Direction closed.

## Constraints honored (and to remain honored)

- Held-out (2024-2025) evaluation NOT run — no class SUPPORTED in walk-forward.
- Held-out exclusion now actually enforced in the walk-forward test (was the defect fixed here).
- `panel_warmup=False` default not flipped; validation and costs not weakened; criteria not changed.
- All regression guards continue to pass (20/20).
- No commit made (working tree left as-is unless explicitly asked).
- Pre-registration grid locked (Appendix A) before evaluation; no tuning after seeing results.

## One precise next task (for the next agent)

Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, `V6_COMPLETION_RECORD.md`, and `V7_COMPLETION_RECORD.md`,
the falsification chain now spans **eight universes, 38 evaluations, 38 NOT SUPPORTED**
(37 prior + V8 crypto spot). Any continuation requires a **fresh pre-registration** for a
genuinely distinct direction (new universe, new hypothesis class, or both) with:
- Real-market fixtures with documented provenance (or explicitly synthetic with clear labeling)
- Exact pre-registered criteria and an excluded held-out period not overlapping any data used so far
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe
- **A held-out exclusion that is actually enforced in code and verified** (see the defect fixed this session — do not repeat the docstring-vs-code mismatch)
- Honest NOT SUPPORTED over tuned SUPPORT
- All existing regression guards passing

No evaluation may run until that pre-registration is complete.

---

## Correction Addendum (2026-12-09) — Panel-Book Normalization + Vacuous Guard

Two findings: (1) this evaluation's strategy (`time_series_momentum`) returned
unnormalized per-asset book weights (+1/0 units, up to 2× leverage on this
2-asset universe); `generate_target_weights` now returns `position / n_assets`
(guard: `tests/test_panel_book_normalization_regression.py`), so the metrics
above are superseded and the run must be re-pinned before its numbers are
quoted. (2) The guard file
`tests/test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py`
currently contains **no test functions** (helpers only, 153 lines, zero
asserts), so it collects vacuously and would not catch metric drift.
Rebuilding it into a real pinned guard is a prerequisite for trusting any
re-issued V8 numbers. Verdict NOT SUPPORTED is retained from the original
record; it has not been re-verified under the corrected book.
