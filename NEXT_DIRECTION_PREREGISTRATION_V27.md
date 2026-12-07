# Next Research Direction v27 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V26.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-six universes/classes, all honest NOT SUPPORTED** (V1–V26). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V27 differs on the **universe axis**:

- **Universe:** real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `PROVENANCE_SECTOR_ETF.json`. Sector ETFs are **not** in the closed V1–V26 list (closed: FX, commodity ETFs, futures, index ETFs, large-cap single-name; plus real FX + TSMOM/carry+mean-reversion/CSM/CSMR).
- **Hypothesis class:** Cross-Sectional Momentum (relative-strength momentum) — rank ETFs by trailing lookback return each rebalance; **long the top `top_quantile` (recent winners)**, **short the bottom `bottom_quantile` (recent losers)**; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing. Cross-sectional momentum has been tested on real FX (V24), real large-cap (V13–V18 via CSM family), and probed informally on sector ETFs, but **never through the formal pre-registration + locked-grid + `_EXPECTED` regression-guard cadence**. This V27 makes it a formal, reproducible evaluation.
- vs. V24 (real FX spot + CSM): **different universe** — distinct on the universe axis.
- vs. V25 (real commodity ETFs + CSM): **different universe**.
- vs. V21/V22 (real index ETFs + CSM/TSMOM): **different universe**.
- vs. V13–V18 (real large-cap single-name): **different universe**.

Does **not** re-test any closed V1–V26 pair. The (real sector ETF, cross-sectional momentum) pair is new as a formal evaluated direction.

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe testing a cross-sectional momentum (relative-strength momentum) hypothesis class under a fresh pre-registration.**

- Universe: 9 real sector SPDR ETFs (see Section 4).
- Hypothesis class: cross-sectional momentum — rank ETFs by trailing lookback return each rebalance; long top `top_quantile` (recent winners), short bottom `bottom_quantile` (recent losers); equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing.
- Benchmark: equal-weight buy-and-hold of all 9 sector ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector ETF benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade — the established real-sector-ETF convention.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 9 sector ETFs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-02 to 2023-12-29, ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class (cross-sectional momentum on real sector ETFs has never been formally evaluated in V1–V26).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json`. No new fetch required.

**Symbols (9):** XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY (2015-01-02 to 2025-12-30).

**Common full-history date index:** 2015-01-02 to 2025-12-30 (~2765 business days per symbol; alignment to common index via inner join).

**Held-out period:** 2024-01-01 to 2025-12-31 (excluded from all walk-forward windows; verified clean in code).

**Pre-held-out (training) dates:** 2015-01-02 to 2023-12-29.

**No reuse:** synthetic (V1–V5), real large-cap single-name (V13–V18), synthetic ETF/futures/crypto/FX, real index ETFs (V21–V22), real futures (V20–V23), real commodity ETFs (V9/V25), real FX spot (V7/V19/V24/V26).

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional momentum (relative-strength momentum) on real US sector SPDR ETFs produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `*_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with the real-sector-ETF convention.

---

## 7. Implementation Notes

- Builder: `cross_sectional_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `top_quantile=0.4`, `bottom_quantile=0.2`.
- Test file (to be created by the executing session): `test_walk_forward_csm_benchmark_aware_sector_etf.py`.
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_momentum", json.dumps(params))` factory pattern, mirroring V24/V26.
- `top_quantile=0.4`, `bottom_quantile=0.2` (sum 0.6 ≤ 1.0, no overlap); monthly rebalance via walk-forward step; does not multiply trial count.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| top_quantile | 0.4 (fixed) |
| bottom_quantile | 0.2 (fixed) |
| risk_free_rate | 0.0 (fixed) |
| rebalance | monthly (via walk-forward step; does not multiply trial count) |
| commission | 0.0002 (2 bps per trade) |
| slippage | 0.0001 (1 bps per trade) |
| total cost | 3 bps round-trip per notional per trade |

Grid locked before evaluation. `top_quantile=0.4`, `bottom_quantile=0.2`, `risk_free_rate=0.0`, and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_SECTOR_ETF.json`. Source: Yahoo Finance chart API, real sector SPDR ETF prices, sha256-pinned per symbol, held-out documented. No new fetch.

**SHA256 pins:** see `PROVENANCE_SECTOR_ETF.json` for full per-symbol digests (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY).

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION

**Execution task (next agent):** Implement `test_walk_forward_csm_benchmark_aware_sector_etf.py` mirroring the V24/V26 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED (it is not expected to be).
