# Next Research Direction v64 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` (session 222→223) and `HANDOFF_NEXT.md`; `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§10/§12.

---

## 0. Why this direction is genuinely distinct

V1–V63 complete, 63/63 NOT SUPPORTED. None of the 63 closed pairs uses the **(crypto_real_expanded, cross_sectional_mean_reversion)** pair:

- vs. V58–V63 (crypto_real_expanded + cross_sectional_momentum/time_series_momentum/sma_crossover/ema_crossover/dual_momentum/cross_sectional_low_volatility): same universe, different class (csmr ranks by trailing return and longs recent losers / shorts recent winners — the inverse of cross_sectional_momentum).
- vs. prior cross_sectional_mean_reversion evaluations on other universes (V11 sector_etf, V14/V50 largecap_single_name_real, V28 futures_real, V29 crypto_real, V45 commodity_real, V56 sector_etf): same class, different universe.
- vs. V29 (crypto_real, 2 symbols, csmr): same class but `crypto_real` is ⚠️ NOT VIABLE (2/7; insufficient assets) per final report §2.3; V64 uses `crypto_real_expanded` (10 assets), which is a distinct universe.

Differs from all 63 prior directions on at least one axis (universe and/or class). Does **not** re-test any closed pair.

`crypto_real_expanded` has 1 untested viable class (`csmr`) per final report §2.3/§10, so the real-market search space is NOT exhausted for this universe and V64 is in scope per §8.6/§12. csmr is the only remaining class.

### Chronology note (honesty disclosure)

This pre-registration is authored **before** any measurement, per the V24–V63 cadence and the chain constraint that pre-registration must precede measurement (V63's orphan-commit chronology — test committed at `8ac250d` before its pre-registration — must not be repeated). The grid below is locked from the pre-existing cross_sectional_mean_reversion benchmark-aware source tests (V29 crypto_real and V45 commodity_real: `lookback=[63,126,252]` × `long_quantile=[0.2]` × `short_quantile=[0.4]`), which predate any crypto_real_expanded csmr result. No number is tuned to any crypto_real_expanded csmr measurement.

---

## 1. Chosen Direction

**Real-market expanded crypto spot universe testing a cross-sectional mean-reversion hypothesis class under a pre-registration.**

- Universe: 10 real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
- Hypothesis class: cross_sectional_mean_reversion — each rebalance rank assets by trailing `lookback`-day return; long the bottom `long_quantile` (recent losers, expected to mean-revert upward) and short the top `short_quantile` (recent winners, expected to fade), equal notional `1 / n_assets` within each leg; per-asset target book priced with `panel_pricing="book"`; monthly rebalance.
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
- Clean for this class: crypto_real_expanded has never had cross_sectional_mean_reversion evaluated on it before V64, so 2024-12-31..2025-12-31 was never evaluated for this class on this universe.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real expanded crypto spot fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart).
**Symbols (10):** BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD.
**Common date index:** 1927 daily dates (2020-09-22 to 2025-12-31, 7-day weeks including weekends).
**Rows per symbol:** varies by listing date; common panel uses inner join from latest first-date.
**Holdings:** `adj_close` equals `close` (no splits/dividends for crypto); prices are Yahoo spot crypto mid-prices.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

**Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. csmr is long/short on spot fixtures with no borrow/funding model; the 3 bps cost assumption is favorable vs real crypto spot trading costs (and ignores short borrow/funding entirely); result is reported honestly.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Mean Reversion** (relative-strength reversal) — per rebalance, rank the panel by trailing `lookback`-day return; long the bottom `long_quantile` fraction (recent losers), short the top `short_quantile` fraction (recent winners), equal notional `1 / n_assets` per selected name; per-asset target book priced with `panel_pricing="book"`; monthly rebalance. Tests the mean-reversion anomaly on expanded crypto spot vs equal-weight buy-and-hold, net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

`CrossSectionalMeanReversion._mean_reversion_weight_frame` returns `+1/n_assets` per long (loser) name and `-1/n_assets` per short (winner) name; its scalar signal is `(n_long - n_short) / n_assets`, so `sum(w) == signal` whenever the long/short sets are disjoint (true at the locked quantiles on a 10-asset panel: 2 long / 4 short, gross 0.6). Book weights match the `generate_target_weights` convention in `strategy_builder.py` (verified at `strategy_builder.py:1159-1271`).

Distinct from cross_sectional_momentum (V58, same universe — csmr is the logical inverse), time_series_momentum (V59), sma_crossover (V60), ema_crossover (V61), dual_momentum (V62), cross_sectional_low_volatility (V63) — all same universe — and from csmr on other universes. No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
2. **Pre-registration complete (this file; grid locked before measurement).**
3. **Grid locked (Section 8)** from the pre-existing csmr benchmark-aware source tests (V29 crypto_real, V45 commodity_real), unchanged.
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py`.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if SUPPORTED in walk-forward. Do NOT run held-out unless SUPPORTED.
7. **Regression guards:** focused guards (inventory, panel-book normalization, V54–V64 tests) must pass.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures | `crypto_real_expanded/` fixtures are Yahoo-sourced, sha256-pinned |
| No reuse of any previously tested universe/class pair | `(crypto_real_expanded, cross_sectional_mean_reversion)` differs on the class axis from V58–V63 and on the universe axis from prior csmr evaluations |
| Held-out 2024-12-31..2025-12-31 excluded & clean | Verified excluded in code (`_build_panel` filters to `< HELD_OUT_START`); non-vacuous test confirms raw fixtures contain held-out rows |
| `panel_warmup=False` default | Test config explicit, pre-registered default |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| Costs: 3 bps per notional | Explicit in test configuration |
| Book pricing for csmr target book | `panel_pricing="book"` |
| Do not weaken validation / move thresholds | DSR < 0.10, alpha < 0.05, Sharpe > 0, return > benchmark, unchanged |
| Pre-registration before measurement | This file authored before any `_EXPECTED` is pinned |

---

## 8. Parameter Grid (LOCKED)

**Locked; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "long_quantile": [0.2],
    "short_quantile": [0.4],
    "rebalance_freq": ["M"],
}
```

Notes: Identical to the grid already locked in the pre-existing cross_sectional_mean_reversion benchmark-aware source tests (`test_walk_forward_csmr_benchmark_aware_crypto_real.py` V29 and `test_walk_forward_csmr_benchmark_aware_commodity_real.py` V45: lookback [63, 126, 252] × long_quantile [0.2] × short_quantile [0.4]) — adopted unchanged from source tests, not from any stale pinned metric. 3 lookbacks × 1 × 1 × 1 = **3 combinations per walk-forward period** for DSR correction (n_trials = 3 × n_periods; n_periods = 2 expected for the pre-held-out history as in V58–V63 on this universe → n_trials = 6). Monthly rebalance does not multiply trial count.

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

1. Author `NEXT_DIRECTION_PREREGISTRATION_V64.md` **DONE** (this file, pre-registered before measurement).
2. Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance **DONE**.
3. Benchmark-aware walk-forward test `test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py` (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED` from measured `_run()`).
4. Execute walk-forward with locked grid; pin `_EXPECTED` from measured `_run()` (direct re-pin pattern); honest NOT SUPPORTED unless all four criteria pass.
5. Produce consolidated verdict table (4 criteria).
6. If SUPPORTED, run held-out evaluation on the excluded 2024-12-31..2025-12-31 period.
7. Confirm regression guards pass.
8. Author `V64_COMPLETION_RECORD.md`; bump tally 63/63 → 64/64 everywhere.

---

## Sign-Off

**Prepared by:** Automated session executing the V64 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 222) and `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12.
**Status:** PRE-REGISTRATION COMPLETE — FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED BEFORE MEASUREMENT.

---

## Correction Note (2026-12-10, session 225) — provenance only, grid unchanged

The references above to "V45 commodity_real" as a
`cross_sectional_mean_reversion` source test (§0 lines 15 and 24, §6 step 3,
§8 note line 136 — line numbers as of this note) are **incorrect** and are
corrected here rather than rewritten, to preserve the locked-grid history:
V45 owns commodity_real + sma_crossover (fast=20, slow=50) per
`NEXT_DIRECTION_PREREGISTRATION_V45.md` / `V45_COMPLETION_RECORD.md`, not
commodity_real + CSMR. No pre-registration or completion record owns
commodity_real + `cross_sectional_mean_reversion`; the grid was adopted from
that pair's unregistered regression guard
(`test_walk_forward_csmr_benchmark_aware_commodity_real.py`, re-pinned
session 224 to measured NOT SUPPORTED 1/4, OOS Sharpe −1.0789) and from the
V29 crypto_real source test. The locked grid itself
(`lookback=[63,126,252]` × `long_quantile=[0.2]` × `short_quantile=[0.4]` ×
`rebalance_freq=["M"]`), the V64 measurement, verdict (NOT SUPPORTED 0/4),
and the 64/64 tally are unchanged.
