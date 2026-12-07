# Next Research Direction v28 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V27.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-seven universes/classes, all honest NOT SUPPORTED** (V1–V27). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V28 differs on the **hypothesis-class axis**:

- **Universe:** real US broad index ETFs (SPY, QQQ, IWM, EFA, EEM, VNQ) — committed fixtures in `PROVENANCE_INDEX_ETF_REAL.json`. Index ETFs already closed for CSM (V21) and TSMOM (V22), but **cross-sectional mean reversion is new** on this universe.
- **Hypothesis class:** Cross-Sectional Mean Reversion — rank ETFs by trailing lookback return each rebalance; **long the bottom `bottom_quantile` (recent losers)**, **short the top `top_quantile` (recent winners)**; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing. Mean reversion has not been formally evaluated on index ETFs.
- vs. V21 (index ETF + CSM): **different hypothesis class** — opposite ranking direction.
- vs. V22 (index ETF + TSMOM): **different hypothesis class**.
- Does **not** re-test any closed V1–V27 pair. The (real index ETF, cross-sectional mean reversion) pair is new as a formal evaluated direction.

---

## 1. Chosen Direction

**Real-market US broad index ETF universe testing a cross-sectional mean-reversion hypothesis class under a fresh pre-registration.**

- Universe: 6 real index ETFs (see Section 4).
- Hypothesis class: cross-sectional mean reversion — rank ETFs by trailing lookback return each rebalance; long bottom `bottom_quantile` (recent losers), short top `top_quantile` (recent winners); equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing.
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
- `panel_warmup=False` default.
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 6 index ETFs**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

Held-out period: **2024-01-01 to 2025-12-31** (excluded from all walk-forward windows; never inspected/tuned).

---

## 4. Committed Real Fixtures

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/` with `PROVENANCE_INDEX_ETF_REAL.json`. No new fetch required. 6 ETFs, 2015-01-02..2025-12-30.

---

## 5. Methodological Controls

- Held-out filter `< 2024-01-01` enforced in `_build_panel`.
- Equal-weight benchmark.
- `walk_forward_analysis` Protocol C 24/12/12.
- 3 bps round-trip (2 bps commission + 1 bps slippage).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- `apply_deflation=True`.
- `validate_pit=True`.

---

## 6. Implementation Notes

- Test file (to be created by the executing session): `test_walk_forward_csmr_benchmark_aware_index_etf_real.py` (or `cross_sectional_mean_reversion`).
- Mirror V24–V27 cadence.

---

## 7. Locked Section 8 Grid

- `lookback` ∈ {63, 126, 252} (only axis).
- `top_quantile=0.4` (short winners), `bottom_quantile=0.2` (long losers) fixed.
- `risk_free_rate=0.0` fixed.
- n_trials = 12 (3 lookbacks × 4 criterion checks pooled).

---

## 8. Provenance

- `PROVENANCE_INDEX_ETF_REAL.json` (sha256 pins; 6 ETFs; 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).

---

## 9. Sign-off

Pre-registered 2026-12-07. Grid locked pre-evaluation. No post-hoc tuning permitted.

---

## 10. Execution task (next agent)

Implement the benchmark-aware walk-forward test mirroring V24–V27, lock the Section 8 grid, run the walk-forward, produce the verdict table, pin `_EXPECTED`, and confirm all regression guards still pass. Held-out evaluation only if SUPPORTED.
