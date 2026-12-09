# Next Research Direction v63 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` (session 221→222) and `HANDOFF_NEXT.md`

---

## 0. Why this direction is genuinely distinct

V1–V62 complete, 62/62 NOT SUPPORTED. None of the 62 closed pairs uses the **(crypto_real_expanded, cross_sectional_low_volatility)** pair:

- vs. V58 (crypto_real_expanded + cross_sectional_momentum): same universe, different class (cslv ranks by trailing realized volatility, long defensive / short aggressive, vs csm ranks by return).
- vs. V59 (crypto_real_expanded + time_series_momentum): same universe, different class (cross-sectional vol rank vs per-asset trailing-return sign).
- vs. V60 (crypto_real_expanded + sma_crossover): same universe, different class (cross-sectional ranking vs per-asset SMA crossover).
- vs. V61 (crypto_real_expanded + ema_crossover): same universe, different class (cross-sectional ranking vs per-asset EMA crossover).
- vs. V62 (crypto_real_expanded + dual_momentum): same universe, different class (long/short vol-ranked book vs long-only absolute+relative momentum selection).
- vs. prior cross_sectional_low_volatility evaluations on other universes (futures_real, fx_real, commodity_real, sector_etf_real, largecap_single_name_real): same class, different universe.

Differs from all 62 prior directions on at least one axis (universe and/or class). Does **not** re-test any closed pair.

`crypto_real_expanded` is **PARTIAL** in the final report §2.3 (5/7 classes tested after V62: csm V58, tsmom V59, sma V60, ema_crossover V61, dual_momentum V62; cslv, csmr untested), so the real-market search space is not exhausted for this universe and a V63 continuation is in scope per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12. The session-221 handoff directs V63 = cslv or csmr on crypto_real_expanded if the space is judged not exhausted — it is not; cslv is chosen here (alphabetical/first-listed of the two remaining classes in §8.6).

### Chronology note (honesty disclosure)

An orphan first version of the V63 test file was committed at `8ac250d` (test file only, with `_EXPECTED` already pinned, but no pre-registration and no completion record, and with stale V62/dual-momentum template text). This session (222) completed V63 as follows, without changing the grid or any pinned number: verified the grid is identical to the grid locked in the four pre-existing cslv benchmark-aware tests (futures/fx/commodity/sector_etf), which predate the orphan commit; corrected the stale documentation (including an incorrect claim that cslv has dual_momentum's fully-invested book exception — cslv's book is `±1/n_assets`, `sum(w)` matches the scalar signal); re-ran the measured evaluation and confirmed `_EXPECTED` reproduces byte-for-byte within tolerance. No parameter was added, removed, or tuned at any point in this session. This document therefore formalizes, after the orphan commit, a grid whose source predates any crypto cslv result; it is not claimed that this document preceded commit `8ac250d`.

---

## 1. Chosen Direction

**Real-market expanded crypto spot universe testing a cross-sectional low-volatility hypothesis class under a pre-registration.**

- Universe: 10 real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
- Hypothesis class: cross_sectional_low_volatility — each period rank assets by trailing realized volatility; long the bottom `long_quantile` (lowest-vol / defensive) and short the top `short_quantile` (highest-vol / aggressive), equal notional `1 / n_assets` within each book; per-asset target book priced with `panel_pricing="book"`; monthly rebalance.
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
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 10 crypto spot fixtures**.
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-12-31 to 2025-12-31.**

- Walk-forward training/test windows: 2020-09-22 → 2024-12-30 (rolling 24/12/12), enforced in code via `_build_panel` filtering the common index to `< HELD_OUT_START`.
- The held-out 12 calendar months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class: crypto_real_expanded has never had cross_sectional_low_volatility evaluated on it before V63, so 2024-12-31..2025-12-31 was never evaluated for this class on this universe.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real expanded crypto spot fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetched 2026-12-09.
**Symbols (10):** BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD.
**Common date index:** 1927 daily dates (2020-09-22 to 2025-12-31, 7-day weeks including weekends).
**Rows per symbol:** varies by listing date (SOL, AVAX, DOT, ATOM launched later); common panel uses inner join from latest first-date.
**Holdings:** `adj_close` equals `close` (no splits/dividends for crypto); prices are Yahoo spot crypto mid-prices.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

**Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. cslv is long/short on spot fixtures with no borrow/funding model; the 3 bps cost assumption is favorable vs real crypto spot trading costs (and ignores short borrow/funding entirely); result is reported honestly.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Low Volatility** — per rebalance, rank the panel by trailing `lookback`-day realized volatility (annualized); long the bottom `long_quantile` fraction (defensive), short the top `short_quantile` fraction (aggressive), equal notional `1 / n_assets` per selected name; per-asset target book priced with `panel_pricing="book"`; monthly rebalance. Tests the volatility anomaly on expanded crypto spot vs equal-weight buy-and-hold, net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

Distinct from cross_sectional_momentum (V58, same universe), time_series_momentum (V59), sma_crossover (V60), ema_crossover (V61), dual_momentum (V62) — all same universe — and from cslv on other universes. No parameter tuning after seeing results.

Note on normalization: `CrossSectionalLowVolatility._low_vol_weight_frame` returns `+1/n_assets` per long name and `-1/n_assets` per short name; its scalar signal is `(n_long - n_short) / n_assets`, so `sum(w) == signal` whenever the long/short sets are disjoint (true at the locked quantiles on a 10-asset panel: 2 long / 4 short, gross 0.6). Unlike dual_momentum there is no fully-invested book exception for cslv; nothing to "fix" in V63 (verified in `strategy_builder.py:1293-1500`).

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
2. **Pre-registration complete (this file; see §0 chronology note).**
3. **Grid locked (Section 8)** from the pre-existing cslv tests, unchanged.
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_crypto_real_expanded.py`.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if SUPPORTED in walk-forward. Do NOT run held-out unless SUPPORTED.
7. **Regression guards:** focused guards (inventory, panel-book normalization, V54–V63 tests) must pass.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures | `crypto_real_expanded/` fixtures are Yahoo-sourced, sha256-pinned |
| No reuse of any previously tested universe/class pair | `(crypto_real_expanded, cross_sectional_low_volatility)` differs on the class axis from V58–V62 and on the universe axis from prior cslv evaluations |
| Held-out 2024-12-31..2025-12-31 excluded & clean | Verified excluded in code (`_build_panel` filters to `< HELD_OUT_START`); non-vacuous test confirms raw fixtures contain held-out rows |
| `panel_warmup=False` default | Test config explicit, pre-registered default |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| Costs: 3 bps per notional | Explicit in test configuration |
| Book pricing for cslv target book | `panel_pricing="book"` |
| Do not weaken validation / move thresholds | DSR < 0.10, alpha < 0.05, Sharpe > 0, return > benchmark, unchanged |

---

## 8. Parameter Grid (LOCKED)

**Locked; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "long_quantile": [0.2],
    "short_quantile": [0.35],
    "rebalance_freq": ["M"],
}
```

Notes: Identical to the grid already locked in every existing cross_sectional_low_volatility benchmark-aware walk-forward test (`test_walk_forward_cslv_benchmark_aware_futures_real.py`, `_fx_real.py`, `_commodity_real.py`, `_sector_etf_real.py`: lookback [63, 126, 252] × long_quantile [0.2] × short_quantile [0.35] × rebalance_freq ["M"]) — adopted unchanged. 3 lookbacks × 1 × 1 × 1 = **3 combinations per walk-forward period** for DSR correction (n_trials = 3 × n_periods; n_periods = 2 expected for the pre-held-out history as in V58–V62 → n_trials = 6).

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed fixtures.**

- **Exact common date range:** 2020-09-22 to 2025-12-31 (1927 daily dates).
- **Common rows per symbol:** inner join from latest first-date; all 10 symbols share the common index.
- **SHA256 pins:** Recorded in `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
- **Held-out verification evidence:** Final 12 calendar months (2024-12-31 to 2025-12-31) excluded from all walk-forward windows; clean and unused for this class.
- **Survivorship handling:** 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead.
- **Provenance file:** `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

---

## 10. Next Steps (for implementation)

1. Author `NEXT_DIRECTION_PREREGISTRATION_V63.md` **DONE** (this file, with §0 chronology note).
2. Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance **DONE**.
3. Benchmark-aware walk-forward test `test_walk_forward_cslv_benchmark_aware_crypto_real_expanded.py` (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`) — orphan version corrected this session, numbers unchanged.
4. Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced; honest NOT SUPPORTED unless all four criteria pass.
5. Produce consolidated verdict table (4 criteria).
6. If SUPPORTED, run held-out evaluation on the excluded 2024-12-31..2025-12-31 period.
7. Confirm regression guards pass.
8. Author `V63_COMPLETION_RECORD.md`; bump tally 62/62 → 63/63 everywhere.

---

## Sign-Off

**Prepared by:** Automated session 222 completing the V63 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 221) and `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12, finishing the orphan test commit `8ac250d`.
**Status:** PRE-REGISTRATION COMPLETE (see §0 chronology note) — FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED.
