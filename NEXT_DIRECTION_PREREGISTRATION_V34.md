# Next Research Direction v34 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V33` (NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`, `NEXT_DIRECTION_PREREGISTRATION_V33.md`

---

## 0. Why this direction is genuinely distinct

V34 differs from all 33 prior directions on at least one axis:

- **Universe:** US-listed futures continuous contracts (17 contracts: ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B) — real-market fixtures committed and sha256-pinned in `PROVENANCE_FUTURES_REAL.json`.
- **Hypothesis class:** Cross-sectional low-volatility / defensive — rank contracts by trailing realized volatility; long the low-volatility quantile, short the high-volatility quantile (equal weight `1 / n_assets` within each leg), monthly rebalance. This class was tested on real sector ETFs (V31) but **never on the real futures cross-section**. The (real futures, cross-sectional low-volatility) pair is new.

- vs. V23 (real futures + cross-sectional momentum): same universe, different hypothesis class — distinct on the hypothesis axis.
- vs. V20 (real futures + time-series momentum): same universe, different hypothesis class — distinct.
- vs. V31 (real sector ETFs + cross-sectional low-volatility): different universe — distinct on the universe axis.
- vs. all synthetic universes: distinct on the real/synthetic axis.

Does **not** re-test any closed V1–V33 universe/class pair. The (real futures, cross-sectional low-volatility) pair is new.

---

## 1. Chosen Direction

**Real-market US-listed futures universe testing a cross-sectional low-volatility (defensive) hypothesis class under a fresh pre-registration.**

- Universe: 17 real futures contracts (see Section 4).
- Hypothesis class: cross-sectional low-volatility — rank contracts by trailing realized volatility; long low-vol quantile, short high-vol quantile; equal weight `1 / n_assets` within each leg; monthly rebalance.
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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per contract notional, applied per trade. Matches the established real-futures convention (V20/V23).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all 17 futures contracts**.
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Universe / Fixtures

- Real futures continuous contracts, 17 assets, committed under `skills/quantitative-backtesting/assets/example_data/real_market_data/futures/` with sha256 pins in `PROVENANCE_FUTURES_REAL.json`.
- Held-out period excluded in code (`_build_panel` filters common index to `< HELD_OUT_START`).

---

## 4. Strategy Registration

- Registered in `STRATEGY_REGISTRY` as `"cross_sectional_low_volatility"` (`strategy_builder.py`).
- Defaults: `{"lookback": 252, "long_quantile": 0.2, "short_quantile": 0.35, "rebalance_freq": "M"}`.

---

## 5. Methodological Controls

- Point-in-time validation (`validate_pit=True`).
- `panel_warmup=False`.
- Book pricing (`panel_pricing="book"`).
- Deflated Sharpe (`apply_deflation=True`).
- Equal-weight buy-and-hold benchmark.
- Costs 3 bps round-trip.

---

## 6. Implementation Notes

Mirror V23 test (`test_walk_forward_csm_benchmark_aware_futures_real.py`) with strategy `"cross_sectional_low_volatility"`.

---

## 7. Held-Out Period

Held-out: 2024-12-30..2025-12-30 (or per provenance). Excluded from all walk-forward windows; enforced in code.

---

## 8. Locked Grid (pre-evaluation)

- `lookback`: [63, 126, 252] (only axis)
- `long_quantile=0.2`, `short_quantile=0.35`, `rebalance_freq="M"` fixed.
- n_trials = 3 (one per lookback).

---

## 9. Provenance

- `PROVENANCE_FUTURES_REAL.json` sha256 pins.

---

## 10. Sign-Off

Author: agent (V34 pre-registration). Execution pending.
