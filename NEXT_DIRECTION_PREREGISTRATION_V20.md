# Next Research Direction v20 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V19_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V19.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **nineteen universes, 61 evaluations, 61 NOT SUPPORTED** (V1–V19). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V20 differs from all 19 prior directions on at least one axis:

- **Universe:** US-listed futures continuous contracts (14 contracts spanning equity indices, rates, energy, metals, agriculture, currencies) — real-market fixtures already committed and verified in `PROVENANCE_FUTURES_REAL.json` (V10 fixtures, never evaluated). Real futures differs from:
  - real FX spot (V7, V19) on the asset-class axis (futures vs OTC spot)
  - real large-cap single-name (V13–V18) on the asset-class axis (futures vs equities)
  - real commodity ETFs (V9) on the asset-class axis (futures vs ETFs)
  - real index ETFs (not yet tested on real data) on the instrument-type axis (futures vs ETFs)
  - all synthetic universes (V1–V6) on the real/synthetic axis

- **Hypothesis class:** Time-Series (Absolute) Momentum — per contract, long when trailing N-day return is positive, otherwise flat (cash); equal notional per selected position; monthly rebalance; no shorting. This class was tested on:
  - commodity ETFs (V9) — **different universe** (futures vs ETFs)
  - FX spot (V19) — **different universe** (futures vs OTC spot)
  - The (real futures, TSMOM) pair is new.

- vs. V9 (real commodity ETFs + TSMOM): **same hypothesis class, different universe** (futures vs ETFs) — distinct on the universe axis.
- vs. V19 (real FX spot + TSMOM): **same hypothesis class, different universe** (futures vs FX spot) — distinct on the universe axis.
- vs. V7 (real FX spot + Carry+MR): **different universe, different hypothesis class** — distinct on both axes.
- vs. V13–V18 (real large-cap single-name + 6 classes): **different universe** (futures vs equities) — distinct on the universe axis.

Does **not** re-test any closed universe/class pair. The (real futures, time-series momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US-listed futures universe testing a time-series (absolute) momentum hypothesis class under a fresh pre-registration.**

- Universe: 14 real futures continuous contracts (see Section 4).
- Hypothesis class: time-series momentum — per contract, long when trailing lookback return > 0, else flat (cash); equal notional per long position; monthly rebalance; no shorting.
- Benchmark: equal-weight buy-and-hold of all 14 futures contracts.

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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per contract notional, applied per trade. Matches the established real-futures convention from the falsification chain on synthetic futures.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 14 futures contracts**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-12-30 to 2025-12-30.**

- Walk-forward training windows: 2017-07 → 2023-12 (rolling 24/12/12; common index starts 2017-07-10 when RTY begins). Pre-held-out common index spans 2017-07-10 to 2024-12-27 (≈ 1880 business days), ample for multiple 24-month train windows and ≥ 5 out-of-sample test years (2020–2024).
- The held-out 12 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class: real futures never used in any prior session (V10 fixtures committed but never evaluated); TSMOM on real futures is clean.

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/` with `PROVENANCE_FUTURES_REAL.json`. No new fetch required.

**Symbols (14):** ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B
(Equity indices: ES, NQ, RTY; Rates: ZB, ZN, ZF; Energy: CL, NG; Metals: GC, SI, HG; Agriculture: ZC, ZW, ZS; Currency: 6E, 6J, 6B)

**Common full-history date index:** 2017-07-10 to 2025-12-30 (≈ 2130 business days via inner join; row counts per symbol vary 2130–2766 due to different listing dates; RTY starts 2017-07-10).

**Held-out period:** 2024-12-30 to 2025-12-30 (252 common dates; excluded from all walk-forward windows; verified clean in provenance).

**Pre-held-out (training) dates:** 2017-07-10 to 2024-12-27 (≈ 1880 business days).

**No reuse:** synthetic futures (V1–V5), real FX spot (V7, V19), real large-cap single-name (V13–V18), real commodity ETFs (V9), real index ETFs (not yet tested), crypto, sector ETFs NOT used.

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Time-series (absolute) momentum on real US-listed futures produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with the falsification chain convention for futures (3 bps round-trip).

---

## 7. Implementation Notes

- Builder: `time_series_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `allow_short=False`.
- Test file (to be created by the executing session): `test_walk_forward_tsmom_benchmark_aware_futures_real.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("time_series_momentum", json.dumps(params))` factory pattern, mirroring V13–V19 tests.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| allow_short | False (fixed; long/flat only) |
| rebalance | monthly |
| commission | 0.0002 (2 bps per trade) |
| slippage | 0.0001 (1 bps per trade) |
| total cost | 3 bps round-trip per contract notional |

Grid locked before evaluation. `allow_short=False` and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_FUTURES_REAL.json` (V10 fixtures). Source: Yahoo Finance chart API, real futures continuous contract prices, sha256-pinned per symbol, held-out documented. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_tsmom_benchmark_aware_futures_real.py` mirroring the V19 FX real TSMOM test structure (`_build_panel` with held-out filter `< 2024-12-30`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all 23 regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
