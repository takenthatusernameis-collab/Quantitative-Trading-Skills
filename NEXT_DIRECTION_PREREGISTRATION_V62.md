# Next Research Direction v62 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Handoff:** `HANDOFF_SESSION_CURRENT.md` (session 220→221)

---

## 0. Why this direction is genuinely distinct

V1–V61 complete, 61/61 NOT SUPPORTED. None of the 61 closed pairs uses the **(crypto_real_expanded, dual_momentum)** pair:

- vs. V58 (crypto_real_expanded + cross_sectional_momentum): same universe, different class (dual momentum = absolute+relative momentum long-only cross-sectional book vs cross_sectional_momentum rank long/short market-neutral).
- vs. V59 (crypto_real_expanded + time_series_momentum): same universe, different class (dual momentum = cross-sectional rank vs TSMOM = trailing return sign per asset).
- vs. V60 (crypto_real_expanded + sma_crossover): same universe, different class (trend-following SMA crossover per asset vs dual momentum absolute+relative selection).
- vs. V61 (crypto_real_expanded + ema_crossover): same universe, different class (EMA crossover per asset vs dual momentum).
- vs. prior dual_momentum evaluations on other universes (e.g. triple AAPL/MSFT/GOOGL benchmark-aware): same class, different universe (equity triple vs expanded crypto spot).

Differs from all 61 prior directions on at least one axis (universe and/or class). Does **not** re-test any closed pair.

`crypto_real_expanded` is **PARTIAL** in the final report §2.3 (4/7 classes tested after V61: csm V58, tsmom V59, sma V60, ema_crossover V61; dual_momentum, cslv, csmr untested), so the real-market search space is not exhausted for this universe and a V62 continuation is in scope per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12. The session-220 handoff directs V62 = dual_momentum on crypto_real_expanded if the space is judged not exhausted — it is not.

---

## 1. Chosen Direction

**Real-market expanded crypto spot universe testing a dual-momentum hypothesis class under a fresh pre-registration.**

- Universe: 10 real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — committed fixtures with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.
- Hypothesis class: dual_momentum — absolute momentum filter (trailing lookback return > risk-free floor) plus relative momentum top-quantile selection, long-only, equally weighted among selected names, fully invested book whenever at least one asset clears the filter (gross 1.0); per-asset target book priced with `panel_pricing="book"`; monthly rebalance.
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
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_CRYPTO_REAL_EXPANDED.json`, crypto_real_expanded has never had dual_momentum evaluated on it, so 2024-12-31 to 2025-12-31 was never evaluated for this class on this universe.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real expanded crypto spot fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetched 2026-12-09.
**Symbols (10):** BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD.
**Common date index:** 1927 daily dates (2020-09-22 to 2025-12-31, 7-day weeks including weekends).
**Rows per symbol:** varies by listing date (SOL, AVAX, DOT, ATOM launched later); common panel uses inner join from latest first-date.
**Holdings:** `adj_close` equals `close` (no splits/dividends for crypto); prices are Yahoo spot crypto mid-prices.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` with `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

**Gating prerequisite SATISFIED:** real expanded crypto fixtures committed + common index + held-out verified clean before any evaluation runs.

**Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance. Dual momentum is long-only, so borrow is inert; funding is not applicable to the long-only book, but the 3 bps cost assumption is favorable vs real crypto spot trading costs; result is reported honestly.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Dual Momentum** — per period, filter assets with trailing lookback return above the risk-free floor (absolute momentum), then select the top-quantile of survivors by lookback return (relative momentum), hold selected names equally (fully invested book, gross 1.0 when invested); per-asset target book priced with `panel_pricing="book"`; monthly rebalance. Tests whether the dual-momentum class on expanded crypto spot beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

Distinct from cross_sectional_momentum (V58, same universe), time_series_momentum (V59, same universe), sma_crossover (V60, same universe), ema_crossover (V61, same universe), and dual_momentum on other universes (different universe). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results.

Note on normalization: `DualMomentumStrategy.generate_target_weights` returns a fully invested book (`1 / n_selected` on selected names, gross 1.0 whenever invested), which is *more* invested than its scalar signal (`n_selected / n_assets`) — a documented design exception to `sum(w) == signal`, flagged in session 219 and **not** changed as part of V62.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL_EXPANDED.json` in `crypto_real_expanded/`. Synthetic universes and all other real universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py` (implements this pre-registration: held-out exclusion enforced in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`).
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `crypto_real_expanded/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| No reuse of any previously tested universe/class pair | `(crypto_real_expanded, dual_momentum)` differs on the class axis from V58–V61 and on the universe axis from prior dual_momentum evaluations |
| Held-out 2024-12-31..2025-12-31 excluded & clean | Verified excluded in code (`_build_panel` filters to `< HELD_OUT_START`); clean and unused |
| `panel_warmup=False` default | Test config does not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the test configuration |
| Book pricing for dual_momentum target book | `panel_pricing="book"` so the per-asset target book is priced correctly |
| Do not "fix" dual_momentum's fully-invested book | Documented exception to `sum(w)==signal`; left as-is |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [189, 252],
    "top_quantile": [0.5],
    "risk_free_rate": [0.0],
}
```

Notes: Drawn unchanged from `PARAM_SENSITIVITY_GRID` in `examples/dual_momentum_hypothesis.py` (the registered dual-momentum grid: baseline lookback=252/top_quantile=0.5/rf=0.0 plus shorter lookback 189), and identical to the grid already locked in the existing dual-momentum walk-forward test (`test_dual_momentum_walk_forward_real_triple_aapl_msft_googl.py`, lookback [189, 252] × top_quantile [0.5] × risk_free_rate [0.0]) — adopted unchanged before any crypto dual_momentum result is seen. 2 lookbacks × 1 top_quantile × 1 risk_free_rate = **2 combinations per walk-forward period** for DSR correction (n_trials = 2 × n_periods, with n_periods = 2 for the pre-held-out history as in V58–V61 → n_trials = 4). Rebalance: monthly (handled by the walk-forward step; does not multiply the trial count). `risk_free_rate=0.0` fixed annualized (untuned hyperparameter).

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed fixtures.**

- **Exact common date range:** 2020-09-22 to 2025-12-31 (1927 daily dates).
- **Common rows per symbol:** inner join from latest first-date among successful symbols; all 10 symbols have all 1927 common dates.
- **SHA256 pins:** Recorded in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` for each fixture.
- **Common full-history date index:** Verified — all 10 symbols share an identical 1927-date common index (inner join).
- **Held-out verification evidence:** Final 12 calendar months (2024-12-31 to 2025-12-31, 366 dates) excluded from all walk-forward windows; clean and unused.
- **Survivorship handling:** 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead.
- **Provenance file:** `PROVENANCE_CRYPTO_REAL_EXPANDED.json`.

---

## 10. Next Steps (for implementation)

1. Author `NEXT_DIRECTION_PREREGISTRATION_V62.md` **DONE** (this file).
2. Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance **DONE** (prior handoff session).
3. Write benchmark-aware walk-forward test `test_walk_forward_dual_momentum_benchmark_aware_crypto_real_expanded.py` following the V24–V62 cadence (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`).
4. Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced; honest NOT SUPPORTED unless all four criteria pass.
5. Produce consolidated verdict table (4 criteria).
6. If SUPPORTED, run held-out evaluation on the excluded 2024-12-31..2025-12-31 period.
7. Confirm all regression guards pass before/after evaluation.
8. Author `V62_COMPLETION_RECORD.md`.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session 221 executing the V62 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 220) and `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED.
