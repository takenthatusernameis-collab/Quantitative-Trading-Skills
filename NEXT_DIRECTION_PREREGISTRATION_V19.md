# Next Research Direction v19 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V18_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V18.md`, `V7_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **eighteen universes, 57 evaluations, 57 NOT SUPPORTED** (V1–V18). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V19 differs from all 18 prior directions on at least one axis:

- **Universe:** US FX spot (10 major/cross pairs) — real-market fixtures already committed and verified in `PROVENANCE_FX_REAL.json` (V7). Real FX spot differs from the synthetic FX universes (V1–V5) on the real/synthetic axis, and from the real large-cap single-name universes (V13–V18) and real commodity ETF universe (V9) on the asset-class axis.
- **New hypothesis class (never tested on this universe):** Time-Series (Absolute) Momentum — go long a currency pair when its trailing N-day return is positive, otherwise flat (cash); equal notional per selected position; monthly rebalance. V7 tested the same `fx_real` universe with **FX Carry + Mean-Reversion** (a carry proxy plus a mean-reversion filter), not TSMOM. TSMOM is a distinct class: pure absolute momentum on each pair's own trailing return, long/flat (no short), no carry signal, no mean-reversion filter.
- vs. V7 (real FX + Carry+Mean-Reversion): **same universe, different hypothesis class** (TSMOM absolute momentum vs carry proxy + mean reversion).
- vs. V1–V5 (synthetic FX): **different universe** (real spot vs synthetic factor output).
- vs. V13–V18 (real large-cap single-name): **different universe** (FX spot vs equities).
- vs. V9 (real commodity + TSMOM): **same hypothesis class, different universe** (FX vs commodity ETFs) — distinct on the universe axis.

Does **not** re-test FX Carry+Mean-Reversion on `fx_real` (closed in V7), nor any large-cap single-name class, nor commodity TSMOM. The (real FX spot, time-series momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US FX spot universe testing a time-series (absolute) momentum hypothesis class under a fresh pre-registration.**

- Universe: 10 real FX spot pairs (see Section 4).
- Hypothesis class: time-series momentum — per pair, long when trailing lookback return > 0, else flat (cash); equal notional per long position; monthly rebalance; no shorting.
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
- Costs: **1 bps round-trip** (0.5 bps commission + 0.5 bps slippage) per notional, applied per trade. Matches the established real-FX convention from V7 on the same committed `fx_real` fixtures.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 10 FX pairs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-01 to 2023-12-31 (2344 business days), ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class per V7 (real FX never used in any prior session before V7; V7 used Carry+MR, not TSMOM, so TSMOM on real FX is clean).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` with `PROVENANCE_FX_REAL.json`. No new fetch required.

**Symbols (10):** AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY (2015-01-01 to 2025-12-31).

**Common full-history date index:** 2015-01-01 to 2025-12-31 (2863 business days via inner join; row counts per symbol vary 2863–2865 due to holiday calendars).

**Held-out period:** 2024-01-01 to 2025-12-31 (519 common dates; excluded from all walk-forward windows; verified clean).

**Pre-held-out (training) dates:** 2015-01-01 to 2023-12-31 (2344 business days).

**No reuse:** synthetic FX (V1–V5), real large-cap single-name (V13–V18), real commodity ETFs (V9), real index ETFs (V12), sector ETFs, futures, crypto NOT used.

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Time-series (absolute) momentum on real FX spot produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with V7 on the same real-FX fixtures.

---

## 7. Implementation Notes

- Builder: `time_series_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `allow_short=False`.
- Test file (to be created by the executing session): `test_walk_forward_tsmom_benchmark_aware_fx_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("time_series_momentum", json.dumps(params))` factory pattern, mirroring V13–V18 large-cap tests.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| allow_short | False (fixed; long/flat only) |
| rebalance | monthly |
| commission | 0.00005 (0.5 bps per trade) |
| slippage | 0.00005 (0.5 bps per trade) |
| total cost | 1 bps round-trip per notional |

Grid locked before evaluation. `allow_short=False` and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_FX_REAL.json` (V7). Source: Yahoo Finance chart API, real spot FX mid-prices, sha256-pinned per symbol, held-out documented. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_tsmom_benchmark_aware_fx_real.py` mirroring the V18 large-cap dual-momentum test structure (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 1 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all 23 regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
