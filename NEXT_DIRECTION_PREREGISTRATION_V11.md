# Next Research Direction v11 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V6_COMPLETION_RECORD.md`, `V10_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **ten universes, 41 evaluations, 41 NOT SUPPORTED** (V1–V5 equities/ETFs/futures/crypto/FX synthetic; V6 real sector ETFs; V7 real FX spot; V8 real crypto spot; V9 real commodity ETFs; V10 real futures). Every direction produced an honest NOT SUPPORTED verdict. Per the decision rule, continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both) differing on at least one axis (universe or hypothesis class) from all 10 prior directions, with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V11 differs from all 10 prior directions on the **hypothesis-class axis**:

- **Universe:** US sector SPDR ETFs (XLK, XLF, XLE, XLV, XLI, XLY, XLP, XLU, XLB) — real-market fixtures already committed and verified in `PROVENANCE_SECTOR_ETF.json` (V6). This universe was previously tested only with momentum-family classes (V6: cross-sectional momentum and volatility-managed momentum, both NOT SUPPORTED).
- **New hypothesis class (never tested on this universe):** Cross-Sectional Mean Reversion (relative-strength reversal). Each month, rank the 9 sector ETFs by trailing N-day return; go long the bottom-quantile (recent losers, expected to rebound) and short the top-quantile (recent winners, expected to fade), equal notional within each book, monthly rebalance. This tests **mean reversion / reversal** as the return source — the logical opposite of the momentum/continuation hypothesis tested on this same universe in V6 (and on futures in V10, and on equities/ETFs/crypto/FX in V1–V5).

Differs from all 10 prior directions on at least one axis:
- vs. V6 (sector ETFs + cross-sectional / volatility-managed momentum): same universe, **different hypothesis class** (mean reversion ≠ momentum).
- vs. V1 equities + mean-reversion family: **different universe** (sector ETFs ≠ single-name equities); mean reversion as a cross-sectional sector phenomenon was not tested on equities (V1 tested single-asset mean reversion, not cross-sectional sector reversal).
- vs. all other universes (ETFs/futures/crypto/FX synthetic; FX spot; crypto spot; commodity ETFs; futures): **different universe and/or different hypothesis class**.

Does **not** re-test commodity ETFs, real futures, or time-series/cross-sectional momentum. The class is mean reversion (reversal), not momentum (continuation).

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe testing a cross-sectional mean-reversion (relative-strength reversal) hypothesis class under a fresh pre-registration.**

- Universe: 9 real US sector SPDR ETFs (see Section 4).
- Hypothesis class: cross-sectional mean reversion — long bottom-quantile / short top-quantile sectors by trailing return, monthly rebalance, equal notional within each book.
- Benchmark: equal-weight buy-and-hold of the 9 sector ETFs (daily rebalanced, equal notional).

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold sector benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade (matching the committed real-sector-ETF convention).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 9 sector ETFs** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean**: per `PROVENANCE_SECTOR_ETF.json` and V6, 2024-01-01 to 2025-12-31 was never used in any prior session and does not overlap any previously tested universe's data. It remains unused.
- **No data from any previously tested universe may be used in any form.** This explicitly excludes equities AAPL/MSFT/GOOGL, synthetic ETFs/futures/crypto/FX, real FX spot, real crypto spot, real commodity ETFs, and real futures.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real sector-ETF fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance daily OHLCV for US sector SPDR ETFs.
**Symbols (9), all with identical 2015-01-02 to 2025-12-30 date index (2765 business days):**

| Symbol | Name | Category |
|--------|------|----------|
| XLK | Technology Select Sector SPDR | US Sector Equity ETF |
| XLF | Financials Select Sector SPDR | US Sector Equity ETF |
| XLE | Energy Select Sector SPDR | US Sector Equity ETF |
| XLV | Health Care Select Sector SPDR | US Sector Equity ETF |
| XLI | Industrials Select Sector SPDR | US Sector Equity ETF |
| XLY | Consumer Discretionary Select Sector SPDR | US Sector Equity ETF |
| XLP | Consumer Staples Select Sector SPDR | US Sector Equity ETF |
| XLU | Utilities Select Sector SPDR | US Sector Equity ETF |
| XLB | Materials Select Sector SPDR | US Sector Equity ETF |

XLRE and XLC excluded (partial history / later inception) to keep a common full-history panel with no survivorship artifacts. Prices are Yahoo close (no dividend adjustment), consistent with the committed root real-equity fixtures.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json` documenting real source, date range, sha256 pins, roll/survivorship handling, and held-out period.

**Gating prerequisite SATISFIED:** real sector-ETF fixtures committed + common index + held-out verified clean (V6) before any evaluation runs.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Mean Reversion (relative-strength reversal)** — each month, rank the 9 sector ETFs by trailing N-day return; go long the bottom-quantile (recent losers, expected to mean-revert upward) and short the top-quantile (recent winners, expected to mean-revert downward) with equal notional within each book; monthly rebalance (positions held between monthly rebalances; notional rebalanced daily to target). Tests whether cross-sectional reversal across sectors beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is the logical opposite of cross-sectional momentum (long winners / short losers), which was tested on this same universe in V6 (NOT SUPPORTED) and on futures in V10 (NOT SUPPORTED). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results. `allow_short=True` is inherent to the long/short construction and is not a tuned parameter.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 9 real sector-ETF CSVs + `PROVENANCE_SECTOR_ETF.json` in `sector_etf/`. Synthetic universes and all other real universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `sector_etf/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_SECTOR_ETF.json` |
| No reuse of any previously tested universe data | `sector_etf/` only; this direction tests a new hypothesis class (mean reversion) on an already-committed real universe, differing on the class axis from V6 |
| Held-out 2024-2025 excluded & clean | Verified clean in V6; excluded from all walk-forward windows |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| No evaluation before pre-registration | This file + committed fixtures must exist before any test runs |
| Costs: 3 bps per notional | Explicitly implemented in the V11 test configuration |
| Not time-series/cross-sectional momentum | Class is mean reversion (reversal), not momentum (continuation) |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day return ranking window (trading days)
    "long_quantile": [0.2],            # long book = bottom quantile (recent losers)
    "short_quantile": [0.3],           # short book = top quantile (recent winners)
    "rebalance_freq": ["M"],           # monthly rebalance
}
```

Notes: 3 lookbacks × 1 long_quantile × 1 short_quantile = 3 trials per walk-forward period for DSR correction. Asymmetric quantiles (short 0.3 > long 0.2) keep the long/short books differently sized so the net reversal signal is non-zero. `allow_short=True` inherent to long/short construction. This grid tests reversal across the same lookback grid used by the momentum classes in V6/V10 for a like-for-like comparison.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed V6 fixtures.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days).
- **Common rows per symbol:** 2765 (identical date index across all 9 symbols).
- **SHA256 pins:** Recorded in `PROVENANCE_SECTOR_ETF.json` for each fixture.
- **Common full-history date index:** Verified — all 9 symbols share an identical 2765-date index (2015-01-02..2025-12-30).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (V6 verified).
- **Survivorship handling:** All 9 sector ETFs included; XLRE and XLC excluded for partial history; no partial-history drops from the common index.
- **Provenance file:** `PROVENANCE_SECTOR_ETF.json`.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real sector-ETF fixtures~~ **DONE** (V6 committed; `PROVENANCE_SECTOR_ETF.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (V6).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. Implement benchmark-aware walk-forward runner for cross-sectional mean reversion on `sector_etf/` panel.
5. Execute walk-forward analysis with locked grid (3 trials per period).
6. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
7. If SUPPORTED, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
8. Confirm all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, READY FOR EVALUATION.
