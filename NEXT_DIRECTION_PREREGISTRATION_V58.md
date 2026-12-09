# Next Research Direction v58 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

V1–V57 complete, 57/57 NOT SUPPORTED. The falsification chain used seven universes (futures_real, index_etf_real, fx_real, commodity_real, sector_etf, largecap_single_name_real, crypto_real with only 2 symbols). None of the 57 closed pairs uses the **crypto_real_expanded** universe, so any hypothesis class on this universe differs on the universe axis from every prior direction.

V58 opens the **crypto_real_expanded** universe (10 real crypto spot symbols committed in `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json`) on the **cross_sectional_momentum** hypothesis class:

- **Universe:** 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — common panel via inner join, 1927 common daily dates (2020-09-22 to 2025-12-31), held-out final 12 calendar months (2024-12-31 to 2025-12-31).
- **New hypothesis class for this universe:** Cross-sectional momentum — each rebalance rank names by trailing lookback return, go long the top `top_quantile` (recent winners) equal-weighted and short the bottom `bottom_quantile` (recent losers) equal-weighted, market-neutral book, monthly rebalance. Tests whether cross-sectional relative strength across crypto spot beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.
- **Benchmark:** equal-weight buy-and-hold of the 10 crypto spot fixtures.
- **Pricing:** `panel_pricing="book"` (market-neutral long/short book priced per-asset, not net exposure), `panel_warmup=False`.

Differs from all 57 prior directions on at least one axis:
- vs. all V1–V57: different universe (crypto_real_expanded never used in any closed pair).
- vs. V29 (crypto_real + cross_sectional_mean_reversion): different universe (2-symbol crypto_real vs 10-symbol crypto_real_expanded) and different hypothesis class (momentum = long winners/short losers ≠ mean reversion = long losers/short winners).
- vs. all other closed pairs on other universes: different universe.

Does **not** re-test any closed pair.

---

## 1. Chosen Direction

**Real-market expanded crypto spot universe testing a cross-sectional-momentum hypothesis class under a fresh pre-registration.**

- Universe: 10 real crypto spot fixtures (see Section 4).
- Hypothesis class: cross_sectional_momentum — rank names by trailing lookback return each rebalance; long top `top_quantile`, short bottom `bottom_quantile`; equal weight `1 / n_assets` within each leg; market-neutral book; monthly rebalance.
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
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 10 crypto spot fixtures**.
- Minimum OOS periods: ≥ 6 targeted (Protocol C 24/12/12 over the available pre-held-out history).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-12-31 to 2025-12-31.**

- Walk-forward training/test windows: 2020-09-22 → 2024-12-30 (rolling 24/12/12), enforced in code via `_build_panel` filtering the common index to `< HELD_OUT_START`.
- The held-out 12 calendar months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_CRYPTO_REAL_EXPANDED.json`, crypto_real_expanded has never been used in any prior session, so 2024-12-31 to 2025-12-31 was never evaluated for any class on this universe.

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

**Known limitation:** Yahoo spot crypto lacks funding rates — this conflates time-series momentum with funding dynamics and weakens the test of the pure absolute momentum hypothesis (documented in provenance). Cross-sectional momentum is less directly exposed to this than time-series momentum, but the cost assumption (3 bps) is favorable to the hypothesis given real crypto spot trading costs are typically higher; result is reported honestly.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Momentum** — each rebalance, rank names by trailing lookback return; long top `top_quantile` (recent winners), short bottom `bottom_quantile` (recent losers); equal weight `1 / n_assets` within each leg; market-neutral book; monthly rebalance. Tests whether cross-sectional relative strength across crypto spot beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is distinct from cross-sectional mean reversion (V29 on the 2-symbol crypto_real; long losers/short winners), time-series momentum, SMA crossover, EMA crossover, dual momentum, and cross-sectional low-volatility already closed on other universes. The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL_EXPANDED.json` in `crypto_real_expanded/`. Synthetic universes and all other real universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_crypto_real_expanded.py` (implements this pre-registration: held-out exclusion enforced in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`).
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `crypto_real_expanded/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| No reuse of any previously tested universe/class pair | `crypto_real_expanded/` is a new universe; this direction tests cross_sectional_momentum, differing on the universe axis from all V1–V57 |
| Held-out 2024-12-31..2025-12-31 excluded & clean | Verified excluded in code (`_build_panel` filters to `< HELD_OUT_START`); clean and unused |
| `panel_warmup=False` default | Test config does not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the test configuration |
| Carry not viable | crypto_real_expanded fixtures have no `annualized_carry` column — `crypto_real_expanded + carry` not assessed |
| Book pricing for cross-sectional class | `panel_pricing="book"` so the market-neutral book is priced correctly |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day lookback return per asset
    "top_quantile": [0.4],             # fraction of names held long (recent winners)
    "bottom_quantile": [0.2],          # fraction of names held short (recent losers)
}
```

Notes: 3 lookbacks × 1 top_quantile × 1 bottom_quantile = 3 combinations per walk-forward period for DSR correction; top_quantile + bottom_quantile = 0.6 <= 1.0 (no overlap, asymmetric directional book). With 10 assets this selects 4 long and 2 short per rebalance. Rebalance: monthly (handled by the walk-forward step; does not multiply the trial count). `risk_free_rate=0.0` fixed annualized (untuned hyperparameter, not in the grid).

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
- **Carry column:** absent — `crypto_real_expanded + carry` not viable; not part of V58.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real expanded crypto fixtures~~ **DONE** (handoff session committed fixtures + provenance; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (handoff session verified all 10 CSVs load, sha256 pins, survivorship bias documented, common index inner join).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. **Execute** the benchmark-aware walk-forward test `test_walk_forward_csm_benchmark_aware_crypto_real_expanded.py` following the V24–V57 cadence (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`).
5. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
6. If SUPPORTED, run held-out evaluation on the excluded 2024-12-31..2025-12-31 period.
7. Confirm all regression guards pass before/after evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED.
