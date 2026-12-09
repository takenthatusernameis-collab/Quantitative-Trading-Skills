# Next Research Direction v60 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

V1–V59 complete, 59/59 NOT SUPPORTED. The falsification chain used seven universes (futures_real, index_etf_real, fx_real, commodity_real, sector_etf, largecap_single_name_real, crypto_real_expanded with 10 symbols). None of the 59 closed pairs uses the **(crypto_real_expanded, sma_crossover)** pair:

- vs. V58 (crypto_real_expanded + cross_sectional_momentum): same universe, different hypothesis class (SMA crossover = per-asset trend-following long/flat vs cross-sectional momentum = rank winners/losers long/short market-neutral).
- vs. V59 (crypto_real_expanded + time_series_momentum): same universe, different hypothesis class (SMA crossover = fast/slow SMA crossover per asset vs TSMOM = trailing return sign).
- vs. V49 (largecap_single_name_real + sma_crossover): same hypothesis class, different universe (largecap equity vs expanded crypto spot).

Differs from all 59 prior directions on at least one axis (universe and/or class). Does **not** re-test any closed pair.

`crypto_real_expanded` is **PARTIAL** in the exhaustion summary (2/6 viable classes tested: csm V58, tsmom V59; sma_crossover, ema_crossover, dual_momentum, cslv, csmr untested), so the real-market search space is not exhausted for this universe and a V60 continuation is in scope per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12.

---

## 1. Chosen Direction

**Real-market expanded crypto spot universe testing an SMA-crossover hypothesis class under a fresh pre-registration.**

- Universe: 10 real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
- Hypothesis class: sma_crossover — each asset long when its fast SMA exceeds its slow SMA, flat otherwise (long/flat, `allow_short`-equivalent); per-asset target book priced with `panel_pricing="book"`; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of the 10 crypto spot fixtures.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold benchmark) |

**Additional constraints:**
- `panel_warmup=False` default.
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 10 crypto spot fixtures**.
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-12-31 to 2025-12-31.**

- Walk-forward training/test windows: 2020-09-22 → 2024-12-30 (rolling 24/12/12), enforced in code via `_build_panel` filtering the common index to `< HELD_OUT_START`.
- The held-out 12 calendar months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_CRYPTO_REAL_EXPANDED.json`, crypto_real_expanded has never had sma_crossover evaluated on it, so 2024-12-31 to 2025-12-31 was never evaluated for this class on this universe.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real expanded crypto spot fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetched 2026-12-09.
**Symbols (10):** BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD.
**Common date index:** 1927 daily dates (2020-09-22 to 2025-12-31, 7-day weeks including weekends).
**Rows per symbol:** varies by listing date (SOL, AVAX, DOT, ATOM launched later); common panel uses inner join from latest first-date.
**Holdings:** `adj_close` equals `close` (no splits/dividends for crypto); prices are Yahoo spot crypto mid-prices.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

**Gating prerequisite SATISFIED:** real expanded crypto fixtures committed + common index + held-out verified clean (handoff session verified all 10 CSVs load, sha256 pins, survivorship bias documented bias_score=0.4, common index inner join) before any evaluation runs.

**Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. SMA crossover is long/flat (no shorts), so borrow is inert, but the 3 bps cost assumption is favorable vs real crypto spot trading costs; result is reported honestly.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**SMA Crossover** — per asset, long when fast SMA > slow SMA, flat otherwise; per-asset target book priced with `panel_pricing="book"` (true per-asset book return, costs charged on book rotation); monthly rebalance. Tests whether a simple trend-following class on expanded crypto spot beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

Distinct from cross-sectional momentum (V58, same universe), time-series momentum (V59, same universe), and sma_crossover on largecap_single_name_real (V49, different universe). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL_EXPANDED.json` in `crypto_real_expanded/`. Synthetic universes and all other real universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py` (implements this pre-registration: held-out exclusion enforced in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`).
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `crypto_real_expanded/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| No reuse of any previously tested universe/class pair | `(crypto_real_expanded, sma_crossover)` differs on the class axis from V58/V59 and on the universe axis from V49 |
| Held-out 2024-12-31..2025-12-31 excluded & clean | Verified excluded in code (`_build_panel` filters to `< HELD_OUT_START`); clean and unused |
| `panel_warmup=False` default | Test config does not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the test configuration |
| Book pricing for sma_crossover target book | `panel_pricing="book"` so the per-asset target book is priced correctly |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "fast_period": [10, 20],
    "slow_period": [50, 100],
}
```

Notes: 2 fast_periods × 2 slow_periods = 4 combinations per walk-forward period for DSR correction (n_trials = 4 × 2 periods = 8). All fast < slow so every combination is a valid long/flat crossover. Rebalance: monthly (handled by the walk-forward step; does not multiply the trial count). `risk_free_rate=0.0` fixed annualized (untuned hyperparameter, not in the grid).

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed fixtures.**

- **Exact common date range:** 2020-09-22 to 2025-12-31 (1927 daily dates).
- **Common rows per symbol:** inner join from latest first-date among successful symbols; all 10 symbols have all 1927 common dates.
- **SHA256 pins:** Recorded in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` for each fixture.
- **Common full-history date index:** Verified — all 10 symbols share an identical 1927-date common index (inner join).
- **Held-out verification evidence:** Final 12 calendar months (2024-12-31 to 2025-12-31, 366 dates) excluded from all walk-forward windows; clean and unused (handoff session verified).
- **Survivorship handling:** 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is availability artifact only, no look-ahead.
- **Provenance file:** `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

---

## 10. Next Steps (for implementation)

1. Author `NEXT_DIRECTION_PREREGISTRATION_V60.md` **DONE** (this file).
2. Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance **DONE** (prior handoff session).
3. Write benchmark-aware walk-forward test `test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py` following the V24–V59 cadence (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`).
4. Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced; honest NOT SUPPORTED unless all four criteria pass.
5. Produce consolidated verdict table (4 criteria).
6. If SUPPORTED, run held-out evaluation on the excluded 2024-12-31..2025-12-31 period.
7. Confirm all regression guards pass before/after evaluation.
8. Author `V60_COMPLETION_RECORD.md`.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the V60 continuation decision in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED.
