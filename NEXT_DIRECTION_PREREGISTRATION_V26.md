# Next Research Direction v26 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V25_COMPLETION_RECORD.md` (pending), `NEXT_DIRECTION_PREREGISTRATION_V25.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-five universes/classes, all honest NOT SUPPORTED** (V1–V25). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V26 differs from V24/V25 on the **hypothesis axis**:

- **Universe:** real FX spot (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY) — committed fixtures in `PROVENANCE_FX_REAL.json` (V7). Same universe as V7/V19/V24.
- **New hypothesis class (never tested on this universe):** Cross-Sectional Mean Reversion (relative-strength reversal) — rank pairs by trailing lookback return each rebalance; **long the bottom `long_quantile` (recent losers)**, **short the top `short_quantile` (recent winners)**; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing. V24 tested the same `fx_real` universe with **Cross-Sectional Momentum** (long winners, short losers) — the logical opposite. V19 tested FX + Time-Series Momentum. V7 tested FX + Carry+Mean-Reversion. Cross-sectional mean reversion is a distinct class from all three.
- vs. V24 (real FX spot + CSM): **same universe, different hypothesis class** (relative-strength reversal vs relative-strength momentum) — distinct on the hypothesis axis.
- vs. V7 (real FX + Carry+Mean-Reversion): **same universe, different hypothesis class**.
- vs. V19 (real FX + TSMOM): **same universe, different hypothesis class**.
- vs. V25 (real commodity ETFs + CSM): **different universe and different hypothesis class**.
- vs. V13–V18 (real large-cap single-name): **different universe**.

Does **not** re-test FX CSM (closed V24), FX TSMOM (closed V19), FX Carry+Mean-Reversion (closed V7), nor any commodity/futures/index-ETF/large-cap class. The (real FX spot, cross-sectional mean reversion) pair is new.

---

## 1. Chosen Direction

**Real-market FX spot universe testing a cross-sectional mean-reversion (relative-strength reversal) hypothesis class under a fresh pre-registration.**

- Universe: 10 real FX spot pairs (see Section 4).
- Hypothesis class: cross-sectional mean reversion — rank pairs by trailing lookback return each rebalance; long bottom `long_quantile` (recent losers), short top `short_quantile` (recent winners); equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing.
- Benchmark: equal-weight buy-and-hold of all 10 FX pairs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold FX benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **1 bps round-trip** (0.5 bps commission + 0.5 bps slippage) per notional, applied per trade. Matches the established real-FX convention from V7/V19/V24 on the same committed `fx_real` fixtures.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 10 FX pairs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-01 to 2023-12-29, ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class (cross-sectional mean reversion on real FX has never been tested in V1–V25).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` with `PROVENANCE_FX_REAL.json`. No new fetch required.

**Symbols (10):** AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY (2015-01-01 to 2025-12-31).

**Common full-history date index:** 2015-01-01 to 2025-12-31 (~2863–2865 business days per symbol; alignment to common index via inner join).

**Held-out period:** 2024-01-01 to 2025-12-31 (excluded from all walk-forward windows; verified clean in code).

**Pre-held-out (training) dates:** 2015-01-01 to 2023-12-29.

**No reuse:** synthetic FX (V1–V5), real large-cap single-name (V13–V18), synthetic ETF/futures/crypto/FX, real index ETFs (V21–V22), real futures (V20–V23), real commodity ETFs (V9/V25).

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional mean reversion (relative-strength reversal) on real FX spot pairs produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `*_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with V7/V19/V24 on the same real-FX fixtures.

---

## 7. Implementation Notes

- Builder: `cross_sectional_mean_reversion` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `long_quantile=0.2`, `short_quantile=0.3`.
- Test file (to be created by the executing session): `test_walk_forward_csmr_benchmark_aware_fx_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_mean_reversion", json.dumps(params))` factory pattern, mirroring V24.
- `long_quantile=0.2`, `short_quantile=0.3` (sum 0.5 ≤ 1.0, no overlap); monthly rebalance via walk-forward step; does not multiply trial count.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| long_quantile | 0.2 (fixed) |
| short_quantile | 0.3 (fixed) |
| rebalance | monthly (via walk-forward step; does not multiply trial count) |
| commission | 0.00005 (0.5 bps per trade) |
| slippage | 0.00005 (0.5 bps per trade) |
| total cost | 1 bps round-trip per notional per trade |

Grid locked before evaluation. `long_quantile=0.2`, `short_quantile=0.3`, and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_FX_REAL.json` (V7). Source: Yahoo Finance chart API, real FX spot prices, sha256-pinned per symbol, held-out documented. No new fetch.

**SHA256 pins:** see `PROVENANCE_FX_REAL.json` for full per-symbol digests (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY).

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_csmr_benchmark_aware_fx_real.py` mirroring the V24 FX-real cross-sectional momentum test structure (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 1 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
