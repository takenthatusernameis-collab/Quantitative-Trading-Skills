# Next Research Direction v28 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `NEXT_DIRECTION_PREREGISTRATION_V27.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **twenty-seven universes/classes, all honest NOT SUPPORTED** (V1–V27). Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V28 differs on **both axes**:

- **Universe:** real crypto spot (BTC-USD, ETH-USD) — committed fixtures in `PROVENANCE_CRYPTO_REAL.json`. Crypto has only been tested as TSMOM (V8 probe); never as cross-sectional mean reversion.
- **Hypothesis class:** Cross-Sectional Mean Reversion (relative-strength reversal) — rank assets by trailing lookback return each rebalance; **long the bottom `bottom_quantile` (recent losers)**, **short the top `top_quantile` (recent winners)**; equal weight `1 / n_assets` within each leg; long/short book priced per-leg with book pricing. Cross-sectional mean reversion tested on FX (V26), large-cap (V13 family), sector ETFs (V11), but **never on crypto**.

Does **not** re-test any closed V1–V27 pair. The (real crypto, cross-sectional mean reversion) pair is new.

---

## 1. Chosen Direction

**Real-market crypto spot universe testing a cross-sectional mean-reversion (relative-strength reversal) hypothesis class under a fresh pre-registration.**

- Universe: 2 real crypto spot (BTC-USD, ETH-USD).
- Hypothesis class: cross-sectional mean reversion — rank by trailing lookback return; long recent losers, short recent winners.
- Benchmark: equal-weight buy-and-hold of both crypto assets.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**Additional constraints:**
- `panel_warmup=False` default.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: equal-weight buy-and-hold of both crypto assets.
- Walk-forward window: **Protocol C — 24/12/12**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded): 2024-01-01 to 2025-12-31.**

---

## 4. Universe Specification (COMMITTED)

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/` with `PROVENANCE_CRYPTO_REAL.json`. No new fetch required.

**Symbols (2):** BTC-USD, ETH-USD (common panel 2017-11-09 to 2025-12-31).

---

## 5. Methodological Controls

- Held-out filter `< 2024-01-01` enforced in code.
- Point-in-time validation, bias controls, multiple-testing correction.
- No parameter tuning after seeing results; grid locked in Section 8.

---

## 6. Implementation Notes

- Mirror V24/V26 cadence (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`).
- New test file: `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real.py` (4-test suite).

---

## 7. Locked Section 8 Grid

- `lookback`: [63, 126, 252] (only axis).
- `top_quantile=0.5`, `bottom_quantile=0.5` fixed (binary long/short on 2 assets: long loser, short winner).
- `risk_free_rate=0.0` fixed.
- n_trials = 3 (one per lookback).

---

## 8. Provenance

- Fixtures: `crypto_real/` with `PROVENANCE_CRYPTO_REAL.json` (sha256 pins).
- Held-out period: 2024-01-01..2025-12-31 (clean, never inspected).

---

## 9. Sign-off

Pre-registered 2026-12-07. Execution and `_EXPECTED` pinning to follow in next session. Held-out evaluation only if SUPPORTED.
filePath: /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/NEXT_DIRECTION_PREREGISTRATION_V28.md