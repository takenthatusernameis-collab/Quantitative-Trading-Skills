# Next Research Direction v25 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V24_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V24.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-four universes/classes, all honest NOT SUPPORTED** (V1–V24). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V25 differs from V24 on the hypothesis axis:

- **Universe:** real US-listed commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC) — committed fixtures in `PROVENANCE_COMMODITY_REAL.json` (V9). Same universe as V9.
- **New hypothesis class (never tested on this universe):** Cross-Sectional (relative-strength) Momentum — rank each ETF by trailing lookback return each rebalance; long top quantile, short bottom quantile; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing. V9 tested the same `commodity_real` universe with **Time-Series (Absolute) Momentum** (per-ETF long/flat on its own trailing return), not CSM. CSM is a distinct class: relative ranking across ETFs, two-sided long/short book, no per-ETF absolute threshold.
- vs. V9 (real commodity ETFs + TSMOM): **same universe, different hypothesis class** (cross-sectional relative momentum vs time-series absolute momentum) — distinct on the hypothesis axis.
- vs. V24 (real FX spot + CSM): **same hypothesis class, different universe** (commodity ETFs vs FX spot) — distinct on the universe axis.
- vs. V7 (real FX + Carry+Mean-Reversion): **different universe and different hypothesis class**.
- vs. V13–V18 (real large-cap single-name): **different universe**.

Does **not** re-test commodity TSMOM on `commodity_real` (closed V9), nor FX CSM (closed V24), futures CSM (closed V23), nor any large-cap single-name / index-ETF class. The (real commodity ETFs, cross-sectional momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US commodity ETF universe testing a cross-sectional (relative-strength) momentum hypothesis class under a fresh pre-registration.**

- Universe: 6 real commodity ETFs (see Section 4).
- Hypothesis class: cross-sectional momentum — rank ETFs by trailing lookback return each rebalance; long top quantile, short bottom quantile; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing.
- Benchmark: equal-weight buy-and-hold of all 6 commodity ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold commodity benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **10 bps round-trip** (5 bps commission + 5 bps slippage) per notional, applied per trade. Matches the established real-commodity convention from V9 on the same committed `commodity_real` fixtures.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 6 commodity ETFs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-02 to 2023-12-29 (2264 business days), ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class per V9 (real commodity ETF held-out 2024-01-01..2025-12-31 verified clean; commodity ETFs never used for CSM before V25).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` with `PROVENANCE_COMMODITY_REAL.json`. No new fetch required.

**Symbols (6):** GLD, SLV, USO, UNG, DBA, DBC (2015-01-02 to 2025-12-30).

**Common full-history date index:** 2015-01-02 to 2025-12-30 (2765 business days; 2765 rows per symbol).

**Held-out period:** 2024-01-01 to 2025-12-31 (501 common dates; excluded from all walk-forward windows; verified clean).

**Pre-held-out (training) dates:** 2015-01-02 to 2023-12-29 (2264 business days).

**No reuse:** synthetic FX (V1–V5), real large-cap single-name (V13–V18), real FX (V7/V19/V24), synthetic ETF/futures/crypto/FX, real index ETFs (V21–V22), real futures (V20–V23).

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional (relative-strength) momentum on real commodity ETFs produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `*_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with V9 on the same real-commodity fixtures.

---

## 7. Implementation Notes

- Builder: `cross_sectional_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `top_quantile=0.4`, `bottom_quantile=0.2`.
- Test file (to be created by the executing session): `test_walk_forward_csm_benchmark_aware_commodity_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_momentum", json.dumps(params))` factory pattern, mirroring V24.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| top_quantile | 0.4 (fixed) |
| bottom_quantile | 0.2 (fixed) |
| rebalance | monthly (via walk-forward step; does not multiply trial count) |
| commission | 0.0005 (5 bps per trade) |
| slippage | 0.0005 (5 bps per trade) |
| total cost | 10 bps round-trip per notional per trade |

Grid locked before evaluation. `top_quantile=0.4`, `bottom_quantile=0.2`, and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_COMMODITY_REAL.json` (V9). Source: Yahoo Finance chart API, real commodity ETF prices, sha256-pinned per symbol, held-out documented. No new fetch.

**SHA256 pins:** GLD 9f35ee0e..., SLV 7a9fd858..., USO 5311c4dd..., UNG b10f2c37..., DBA e94659f3..., DBC 9faae83c... (see `PROVENANCE_COMMODITY_REAL.json` for full digests).

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_csm_benchmark_aware_commodity_real.py` mirroring the V24 FX-real cross-sectional momentum test structure (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 10 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
