# Next Research Direction v18 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `HANDOFF_SESSION_218.md`, `V17_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **seventeen universes, 56 evaluations, 56 NOT SUPPORTED** (V1–V5 synthetic ETFs/futures/crypto/FX; V6–V11 real sector ETFs/FX/crypto/commodity/futures; V12 real index ETFs; V13 real large-cap single-name cross-sectional low-volatility; V14 real large-cap single-name cross-sectional mean reversion; V15 real large-cap single-name cross-sectional momentum; V16 real large-cap single-name time-series momentum; V17 real large-cap single-name volatility-managed time-series momentum). Every direction produced an honest NOT SUPPORTED verdict.

This V18 differs from all 17 prior directions on the **hypothesis-class axis**:

- **Universe:** US large-cap single-name equities (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD) — real-market fixtures already committed and verified in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (V13).
- **New hypothesis class (never tested on this universe):** Dual Momentum (Antonacci). Each period, apply an absolute-momentum filter (keep names whose trailing lookback return exceeds the risk-free rate), then a relative-momentum selection (rank the survivors by trailing return and go long the top quantile, equal-weighted, long-only; cash when no name clears the filter). This tests whether combining absolute and relative momentum improves risk-adjusted OOS returns — distinct from V16's unscaled TSMOM (single-asset time-series momentum only), V17's volatility-managed TSMOM, and V15's cross-sectional momentum (pure relative ranking with no absolute-momentum filter).

Differs from all 17 prior directions on at least one axis:
- vs. V16 (large-cap single names + time-series momentum): **same universe, different hypothesis class** (dual momentum = absolute filter + relative ranking; TSMOM = absolute momentum only).
- vs. V17 (large-cap single names + volatility-managed momentum): **same universe, different hypothesis class**.
- vs. V15 (large-cap single names + cross-sectional momentum): **same universe, different hypothesis class** (dual momentum adds an absolute-momentum filter and holds cash when nothing clears it; cross-sectional momentum is always invested long/short).
- vs. V14 (large-cap single names + cross-sectional mean reversion): **same universe, different hypothesis class**.
- vs. V13 (large-cap single names + cross-sectional low-volatility): **same universe, different hypothesis class**.
- vs. all synthetic universes (V1–V5): **different universe (real vs synthetic)**.
- vs. the AAPL/MSFT/GOOGL dual momentum evaluation (five-universe equities chain): **different universe** (large-cap single-name vs AAPL/MSFT/GOOGL triple).

Does **not** re-test cross-sectional momentum, mean reversion, low-volatility, unscaled time-series momentum, or volatility-managed momentum on this universe. The (large-cap single-name, dual momentum) pair is new.

---

## 1. Chosen Direction

**Real-market US large-cap single-name equity universe testing a dual-momentum hypothesis class under a fresh pre-registration.**

- Universe: 10 real US large-cap equities (see Section 4).
- Hypothesis class: dual momentum — absolute-momentum filter (trailing lookback return > risk-free rate) then relative-momentum selection (top quantile of survivors), equal-weighted long-only among selected, cash otherwise; monthly rebalance.
- Benchmark: equal-weight buy-and-hold of the 10 names.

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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 10 names**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- Clean for this class per V13–V17 (not evaluated for dual momentum).

---

## 4. Universe Specification

**COMMITTED.** Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` with `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json`. No new fetch required.

**Symbols (10):** AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD (2015-01-02 to 2025-12-30).

---

## 5. Hypothesis & Falsification Criteria

- **Hypothesis:** Dual momentum on large-cap single names produces positive risk-adjusted OOS returns net of costs, statistically significant after multiple-testing correction and vs. equal-weight buy-and-hold.
- **Falsification:** Any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- Point-in-time correctness (`validate_pit=True`).
- Deflation (`apply_deflation=True`).
- Book pricing (`panel_pricing="book"`).
- `panel_warmup=False`.
- Held-out exclusion enforced in code and verified.
- No parameter tuning after seeing results.

---

## 7. Implementation Notes

- Builder: `dual_momentum` already registered in `STRATEGY_REGISTRY` (`strategy_builder.py:2993`) with defaults `lookback=252`, `top_quantile=0.2`, `risk_free_rate=0.0`.
- Test file: `test_walk_forward_largecap_single_name_dual_momentum_benchmark_aware.py`.
- `_EXPECTED` pinned from first run as regression guard.

---

## 8. Locked Grid (pre-registered, not tuned)

| Parameter | Values |
|---|---|
| lookback_days | 63, 126, 252 |
| top_quantile | 0.2, 0.4 |
| risk_free_rate | 0.0 (fixed annualized; converted to period rate by the builder) |
| rebalance | monthly |

Grid locked before evaluation. `risk_free_rate=0.0` is an untuned hyperparameter, not a grid parameter. No post-hoc selection.

---

## 9. Data Provenance

Reuses `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (V13). No new fetch.

---

## 10. Sign-Off

Pre-registration complete. No evaluation may run until this document is reviewed and all regression guards pass.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** PRE-REGISTERED — AWAITING EXECUTION
