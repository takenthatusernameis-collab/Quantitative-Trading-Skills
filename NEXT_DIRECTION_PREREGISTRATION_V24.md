# Next Research Direction v24 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V23_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V23.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-three universes/classes, all honest NOT SUPPORTED** (V1–V23). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V24 differs from V23 on the hypothesis axis:

- **Universe:** real US-listed FX spot (10 major/cross pairs) — committed fixtures in `PROVENANCE_FX_REAL.json` (V7/V19). Same universe as V19/V7.
- **New hypothesis class (never tested on this universe):** Cross-Sectional (relative-strength) Momentum — rank each pair by trailing lookback return; long top quantile, short bottom quantile; equal weight `1 / n_assets` within each leg; monthly rebalance; long/short book priced per-leg with book pricing. V19 tested the same `fx_real` universe with **Time-Series (Absolute) Momentum** (per-pair long/flat on its own trailing return), not CSM. CSM is a distinct class: relative ranking across pairs, two-sided long/short book, no per-pair absolute threshold.
- vs. V19 (real FX + TSMOM): **same universe, different hypothesis class** (cross-sectional relative momentum vs time-series absolute momentum) — distinct on the hypothesis axis.
- vs. V23 (real futures + CSM): **same hypothesis class, different universe** (FX spot vs futures) — distinct on the universe axis.
- vs. V7 (real FX + Carry+Mean-Reversion): **same universe, different hypothesis class**.
- vs. V1–V5 (synthetic FX): **different universe** (real spot vs synthetic factor output).

Does **not** re-test FX TSMOM on `fx_real` (closed V19), FX Carry+Mean-Reversion (closed V7), futures CSM (closed V23), nor any large-cap single-name / commodity / index-ETF class. The (real FX spot, cross-sectional momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US FX spot universe testing a cross-sectional (relative-strength) momentum hypothesis class under a fresh pre-registration.**

- Universe: 10 real FX spot pairs (see Section 4).
- Hypothesis class: cross-sectional momentum — rank pairs by trailing lookback return each rebalance; long top quantile, short bottom quantile; equal weight `1 / n_assets` within each leg; monthly rebalance; long/short book.
- Benchmark: equal-weight buy-and-hold of all 10 FX pairs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **1 bps round-trip** (0.5 bps commission + 0.5 bps slippage) per notional, applied per trade. Matches the established real-FX convention from V7/V19 on the same committed `fx_real` fixtures.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 10 FX pairs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-01 to 2023-12-31 (2344 business days), ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class per V19 (real FX held-out 2024-01-01..2025-12-31 verified clean; FX never used for CSM before V24).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` with `PROVENANCE_FX_REAL.json`. No new fetch required.

**Symbols (10):** AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY (2015-01-01 to 2025-12-31).

**Common full-history date index:** 2015-01-01 to 2025-12-31 (2863 business days via inner join; row counts per symbol vary 2863–2865 due to holiday calendars).

**Held-out period:** 2024-01-01 to 2025-12-31 (519 common dates; excluded from all walk-forward windows; verified clean).

**Pre-held-out (training) dates:** 2015-01-01 to 2023-12-31 (2344 business days).

**No reuse:** synthetic FX (V1–V5), real large-cap single-name (V13–V18), real commodity ETFs (V9), real index ETFs (V12), real futures (V20–V23), crypto NOT used.

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional (relative-strength) momentum on real FX spot produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `*_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with V7/V19 on the same real-FX fixtures.

---

## 7. Implementation Notes

- Builder: `cross_sectional_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `top_quantile=0.4`, `bottom_quantile=0.2`.
- Test file (to be created by the executing session): `test_walk_forward_csm_benchmark_aware_fx_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_momentum", json.dumps(params))` factory pattern, mirroring V23.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| top_quantile | 0.4 (fixed) |
| bottom_quantile | 0.2 (fixed) |
| rebalance | monthly |
| commission | 0.00005 (0.5 bps per trade) |
| slippage | 0.00005 (0.5 bps per trade) |
| total cost | 1 bps round-trip per notional per trade |

Grid locked before evaluation. `top_quantile=0.4`, `bottom_quantile=0.2`, and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_FX_REAL.json` (V7/V19). Source: Yahoo Finance chart API, real spot FX mid-prices, sha256-pinned per symbol, held-out documented. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_csm_benchmark_aware_fx_real.py` mirroring the V23 futures-real cross-sectional momentum test structure (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 1 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
