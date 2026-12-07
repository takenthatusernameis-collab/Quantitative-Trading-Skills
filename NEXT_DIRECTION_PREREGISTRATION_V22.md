# Next Research Direction v22 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V21` (NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `NEXT_DIRECTION_PREREGISTRATION_V21.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-one universes, ~65+ evaluations, all NOT SUPPORTED** (V1–V21). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

V22 differs from all 21 prior directions on at least one axis:

- **Universe:** US broad index ETF cross-section (6 ETFs: SPY, QQQ, IWM, EFA, EEM, VNQ) — real-market fixtures committed and sha256-pinned in `PROVENANCE_INDEX_ETF_REAL.json`. Same committed universe as V21 but a different hypothesis class (see below).
- **Hypothesis class:** Time-series momentum (absolute/trend momentum) — each ETF's own trailing lookback return determines its long/flat (or long/short) signal; equal-weighted across the panel; monthly rebalance. This class was tested on real futures (V20) and real FX (V19) but **never on the real index-ETF cross-section**. The (real index ETF, time-series momentum) pair is new.

- vs. V21 (real index ETFs + cross-sectional momentum): **same universe, different hypothesis class** — distinct on the hypothesis axis.
- vs. V20 (real futures + TSMOM): **different universe** — distinct on the universe axis.
- vs. V19 (real FX spot + TSMOM): **different universe** — distinct on the universe axis.
- vs. V13–V18 (real large-cap single-name + 6 classes incl. TSMOM): **different universe** (index ETFs vs single names) — distinct on the universe axis.
- vs. all synthetic universes (V1–V6, V8, V11–V12): distinct on the real/synthetic axis.

Does **not** re-test any closed universe/class pair. The (real index ETF, time-series momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US broad index ETF universe testing a time-series (absolute) momentum hypothesis class under a fresh pre-registration.**

- Universe: 6 real index ETFs (see Section 4).
- Hypothesis class: time-series momentum — per ETF trailing lookback return; long if positive, flat/short if negative; equal-weighted portfolio; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of all 6 ETFs.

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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per ETF notional, applied per trade. Matches the established real-ETF convention.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 6 ETFs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12; common index starts 2015-01-02). Pre-held-out common index spans 2015-01-02 to 2023-12-29 (≈ 2265 business days), ample for multiple 24-month train windows and ≥ 5 out-of-sample test years (2019–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class: real index ETF fixtures committed but TSMOM on this universe never evaluated; the held-out rows exist in the raw fixtures and are dropped by code filter.

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/` with `PROVENANCE_INDEX_ETF_REAL.json`. No new fetch required.

**Symbols (6):** SPY, QQQ, IWM, EFA, EEM, VNQ
(US large cap: SPY, QQQ; US small cap: IWM; developed ex-US: EFA; emerging: EEM; real estate: VNQ)

**Common full-history date index:** 2015-01-02 to 2025-12-30 (≈ 2765 business days via inner join; all 6 symbols span the full range).

**Held-out period:** 2024-01-01 to 2025-12-31 (≈ 504 common dates; excluded from all walk-forward windows; verified clean in provenance).

**Pre-held-out (training) dates:** 2015-01-02 to 2023-12-29 (≈ 2265 business days).

**No reuse:** synthetic ETFs (V1–V6), real futures (V10, V20), real large-cap single-name (V13–V18), real FX spot (V7, V19), real commodity ETFs (V9) NOT used.

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Time-series (absolute) momentum on real US broad index ETFs produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflation consistent with the falsification chain convention for ETFs (3 bps round-trip).

---

## 7. Implementation Notes

- Builder: `time_series_momentum` must be registered in `STRATEGY_REGISTRY` (`strategy_builder.py`); verify before execution. Defaults: `lookback=252`, `allow_short=False`.
- Test file (created by the executing session): `test_walk_forward_tsmom_benchmark_aware_index_etf_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("time_series_momentum", json.dumps(params))` factory pattern, mirroring V13–V21 tests.
- `allow_short=True` fixed (long/short book), `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| allow_short | True (fixed; long/short) |
| rebalance | monthly |
| commission | 0.0002 (2 bps per trade) |
| slippage | 0.0001 (1 bps per trade) |
| total cost | 3 bps round-trip per ETF notional |

Grid locked before evaluation. `allow_short` and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_INDEX_ETF_REAL.json` (committed real index ETF fixtures). Source: Yahoo Finance chart API, real index ETF daily OHLCV, sha256-pinned per symbol, held-out documented. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (this session):** Verify `time_series_momentum` is registered in `STRATEGY_REGISTRY`; implement `test_walk_forward_tsmom_benchmark_aware_index_etf_real.py` mirroring the V21 index-ETF CSM test structure (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED.
