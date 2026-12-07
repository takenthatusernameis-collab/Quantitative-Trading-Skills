# Next Research Direction v23 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V22` (NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `NEXT_DIRECTION_PREREGISTRATION_V22.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-two universes, all honest NOT SUPPORTED** (V1–V22). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

V23 differs from all 22 prior directions on at least one axis:

- **Universe:** US-listed futures continuous contracts (17 contracts: ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) — real-market fixtures committed and sha256-pinned in `PROVENANCE_FUTURES_REAL.json`.
- **Hypothesis class:** Cross-sectional (relative) momentum — rank the 17 futures by trailing lookback return, go long the top quantile and short the bottom quantile (equal weight `1 / n_assets` within each leg), monthly rebalance. This class was tested on real large-cap single names (V13–V18) and real index ETFs (V21) but **never on the real futures cross-section**. The (real futures, cross-sectional momentum) pair is new.

- vs. V20 (real futures + time-series momentum): **same universe, different hypothesis class** — distinct on the hypothesis axis.
- vs. V21 (real index ETFs + cross-sectional momentum): **different universe** — distinct on the universe axis.
- vs. V13–V18 (real large-cap single-name + CSM): **different universe** (futures vs single names) — distinct on the universe axis.
- vs. V19 (real FX spot + TSMOM), V10 (real futures TSMOM per older numbering): different universe/hypothesis — distinct.
- vs. all synthetic universes: distinct on the real/synthetic axis.

Does **not** re-test any closed universe/class pair. The (real futures, cross-sectional momentum) pair is new. (Real futures, time-series momentum) is V20 and remains closed; this is CSM, not TSMOM.

---

## 1. Chosen Direction

**Real-market US-listed futures universe testing a cross-sectional (relative) momentum hypothesis class under a fresh pre-registration.**

- Universe: 17 real futures contracts (see Section 4).
- Hypothesis class: cross-sectional momentum — rank contracts by trailing lookback return; long top quantile, short bottom quantile; equal weight `1 / n_assets` within each leg; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of all 17 futures contracts.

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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per contract notional, applied per trade. Matches the established real-futures convention (V20).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 17 futures contracts**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-12-30 to 2025-12-30.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12; common index starts 2015-01-02). Pre-held-out common index spans 2015-01-02 to 2023-12-29, ample for multiple 24-month train windows and ≥ 5 out-of-sample test years (2019–2023).
- The held-out 12 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class: real futures fixtures committed; CSM on real futures never evaluated under this pre-registration; the held-out rows exist in the raw fixtures and are dropped by code filter.

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/` with `PROVENANCE_FUTURES_REAL.json`. No new fetch required.

**Symbols (17):** 6B, 6E, 6J, CL, ES, GC, HG, NG, NQ, RTY, SI, ZB, ZC, ZF, ZN, ZS, ZW
(Equity index: ES, NQ, RTY; Rates: ZB, ZN, ZF; Energy: CL, NG; Metals: GC, SI, HG; Agriculture: ZC, ZW, ZS; Currency: 6E, 6J, 6B)

**Common full-history date index:** 2015-01-02 to 2025-12-30 (≈ 2765 business days via inner join).

**Held-out period:** 2024-12-30 to 2025-12-30 (≈ 252 common dates; excluded from all walk-forward windows; documented in provenance).

**Pre-held-out (training) dates:** 2015-01-02 to 2023-12-29.

**No reuse:** synthetic futures, real index ETFs (V21, V22), real large-cap single-name (V13–V18), real FX spot (V7, V19), real commodity ETFs (V9) NOT used.

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional (relative) momentum on real US-listed futures produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflation consistent with the falsification chain convention for futures (3 bps round-trip, V20).

---

## 7. Implementation Notes

- Builder: `cross_sectional_momentum` must be registered in `STRATEGY_REGISTRY` (`strategy_builder.py`); verify before execution. Defaults: `lookback=252`, `top_quantile=0.4`, `bottom_quantile=0.2`.
- Test file (created by the executing session): `test_walk_forward_csm_benchmark_aware_futures_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_momentum", json.dumps(params))` factory pattern, mirroring V13–V22 tests.
- `top_quantile=0.4`, `bottom_quantile=0.2` fixed (asymmetric, directional long/short book), `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 |
| top_quantile | 0.4 (fixed) |
| bottom_quantile | 0.2 (fixed) |
| rebalance | monthly |
| commission | 0.0002 (2 bps per trade) |
| slippage | 0.0001 (1 bps per trade) |
| total cost | 3 bps round-trip per contract notional |

Grid locked before evaluation. `top_quantile`, `bottom_quantile`, and monthly rebalance are fixed design choices, not grid parameters. `lookback` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_FUTURES_REAL.json` (committed real futures fixtures). Source: Yahoo Finance chart API, real futures daily OHLCV, sha256-pinned per contract, held-out documented. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (this session):** Verify `cross_sectional_momentum` is registered in `STRATEGY_REGISTRY`; implement `test_walk_forward_csm_benchmark_aware_futures_real.py` mirroring the V20 futures TSMOM test structure (`_build_panel` with held-out filter `< 2024-12-30`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED.
