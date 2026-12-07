# Next Research Direction v28 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V27.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-seven universes/classes, all honest NOT SUPPORTED** (V1–V27). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V28 differs on the **hypothesis-class axis**:

- **Universe:** real US broad index ETFs (SPY, QQQ, IWM, EFA, EEM, VNQ) — committed fixtures in `PROVENANCE_INDEX_ETF_REAL.json`. Index ETFs appeared in V21 (CSM) and V22 (TSMOM), so the *universe* is not fresh on its own.
- **Hypothesis class:** Cross-Sectional Mean Reversion (relative-strength reversal) — rank ETFs by trailing lookback return each rebalance; **long the bottom `long_quantile` (recent losers)**, **short the top `short_quantile` (recent winners)**; equal weight `1 / n_assets` within each leg; monthly rebalance. Cross-sectional mean reversion has **not** been formally evaluated on real index ETFs under the pre-registration + locked-grid + `_EXPECTED` regression-guard cadence.
- vs. V21 (real index ETFs + cross-sectional momentum): **same universe, different hypothesis class** — distinct on the hypothesis axis.
- vs. V22 (real index ETFs + time-series momentum): **same universe, different hypothesis class** — distinct on the hypothesis axis.
- vs. V27 (real sector ETFs + cross-sectional momentum): **different universe and different hypothesis class**.

Does **not** re-test any closed V1–V27 pair. The (real index ETF, cross-sectional mean reversion) pair is new as a formal evaluated direction.

---

## 1. Chosen Direction

**Real-market US broad index ETF universe testing a cross-sectional mean-reversion (relative-strength reversal) hypothesis class under a fresh pre-registration.**

- Universe: 6 real index ETFs (see Section 4).
- Hypothesis class: cross-sectional mean reversion — rank ETFs by trailing lookback return each rebalance; long bottom `long_quantile` (recent losers), short top `short_quantile` (recent winners); equal weight `1 / n_assets` within each leg; monthly rebalance via walk-forward step.
- Benchmark: equal-weight buy-and-hold of all 6 index ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold index ETF benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional per trade — the established real-ETF convention.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 6 index ETFs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12). Pre-held-out common index spans 2015-01-02 to 2023-12-29, ample for multiple 24-month train windows and ≥ 7 out-of-sample test years (2017–2023).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class (cross-sectional mean reversion on real index ETFs has never been formally evaluated in V1–V27).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/` with `PROVENANCE_INDEX_ETF_REAL.json`. No new fetch required.

**Symbols (6):** SPY, QQQ, IWM, EFA, EEM, VNQ (2015-01-02 to 2025-12-30).

**Common full-history date index:** 2015-01-02 to 2025-12-30 (~2765 business days per symbol; alignment to common index via inner join; all symbols share an identical common index).

**Held-out period:** 2024-01-01 to 2025-12-31 (excluded from all walk-forward windows; verified clean in code).

**Pre-held-out (training) dates:** 2015-01-02 to 2023-12-29.

**No reuse:** synthetic (V1–V5), real large-cap single-name (V13–V18), synthetic ETF/futures/crypto/FX, real index ETF CSM (V21), real index ETF TSMOM (V22), real futures (V20–V23), real commodity ETFs (V9/V25), real FX spot (V7/V19/V24/V26), real sector ETF CSM (V27).

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Cross-sectional mean reversion (relative-strength reversal) on real US broad index ETFs produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified by a dedicated `*_held_out_excluded` test.
- No parameter tuning after seeing results.
- Costs/book pricing/deflection consistent with the real-ETF convention.

---

## 7. Implementation Notes

- Builder: `cross_sectional_mean_reversion` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py`) with defaults `lookback=252`, `long_quantile=0.2`, `short_quantile=0.3`.
- Test file: `test_walk_forward_csmr_benchmark_aware_index_etf_real.py` (mirrors the V24–V27 cadence).
- `_EXPECTED` pinned from first locked-grid run as regression guard.
- `build_strategy("cross_sectional_mean_reversion", json.dumps(params))` factory pattern.
- `long_quantile=0.2`, `short_quantile=0.4` (sum 0.6 ≤ 1.0, no overlap); monthly rebalance via walk-forward step; does not multiply trial count.
- Parameter naming: V28 Section 8 names the quantiles `bottom_quantile=0.2` (long losers) and `top_quantile=0.4` (short winners). `CrossSectionalMeanReversion` exposes these as `long_quantile` and `short_quantile` respectively; the grid uses the strategy's parameter names with the pre-registered values.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| long_quantile | 0.2 (fixed) |
| short_quantile | 0.4 (fixed) |
| risk_free_rate | 0.0 (fixed) |
| rebalance | monthly (via walk-forward step; does not multiply trial count) |
| commission | 0.0002 (2 bps per trade) |
| slippage | 0.0001 (1 bps per trade) |
| total cost | 3 bps round-trip per notional per trade |

Grid locked before evaluation. `long_quantile=0.2`, `short_quantile=0.4`, `risk_free_rate=0.0`, and monthly rebalance are fixed design choices, not grid parameters. `lookback_days` is the only grid axis (3 trials for DSR correction). No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_INDEX_ETF_REAL.json`. Source: Yahoo Finance chart API, real index ETF prices, sha256-pinned per symbol, held-out documented. No new fetch.

**SHA256 pins:** see `PROVENANCE_INDEX_ETF_REAL.json` for full per-symbol digests (SPY, QQQ, IWM, EFA, EEM, VNQ).

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — EXECUTED (test file `test_walk_forward_csmr_benchmark_aware_index_etf_real.py`, 4 tests pass; `_EXPECTED` pinned)

**Verdict:** NOT SUPPORTED (0/4 criteria). OOS Sharpe -1.3513; Total OOS Return -0.1787 vs Benchmark 0.3679; DSR p 0.99999; Alpha p 0.0646. Held-out evaluation not run (no class has achieved SUPPORTED).

**Execution task (this session):** Implemented `test_walk_forward_csmr_benchmark_aware_index_etf_real.py` mirroring the V24–V27 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), locked the Section 8 grid, ran the walk-forward, produced the verdict table, pinned `_EXPECTED`, confirmed all regression guards pass.
