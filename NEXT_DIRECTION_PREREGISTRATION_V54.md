# Next Research Direction v54 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V53_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **53 evaluations, 53/53 NOT SUPPORTED** (V1–V53). The recent chain (V24–V53) closed `largecap_single_name_real` on all 5 viable hypothesis classes (sma_crossover V49, cross_sectional_mean_reversion V50, cross_sectional_momentum V51, time_series_momentum V52, dual_momentum V53) plus `cross_sectional_low_volatility` (V13) and `volatility_managed_momentum` (V17) — `carry` not viable on that universe (no `annualized_carry` column). The earlier V1–V17 era additionally closed `fx_real`, `commodity_real`, `index_etf_real`, and `futures_real` on most classes.

This V54 opens the **`sector_etf`** universe on the **cross-sectional momentum** hypothesis class:

- **Universe:** 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json` (sha256-pinned, established V6, reused V47/V48).
- **New hypothesis class for this universe:** Cross-Sectional Momentum — each period, rank names by trailing lookback return, go long the top quantile and short the bottom quantile, equal-weight within each book, monthly rebalance. Tests **cross-sectional relative momentum** as the return source — distinct from time-series momentum (V47, absolute-only) and SMA crossover (V48, moving-average trend) already closed on this universe.

Differs from all 53 prior directions on at least one axis:
- vs. V47 (sector_etf + time_series_momentum): **same universe, different hypothesis class** (cross-sectional long/short ≠ time-series absolute).
- vs. V48 (sector_etf + sma_crossover): **same universe, different hypothesis class** (cross-sectional ranking on lookback return ≠ SMA crossover on moving averages).
- vs. all closed pairs on other universes (fx_real, commodity_real, index_etf_real, futures_real, largecap_single_name_real): **different universe**.

Does **not** re-test any closed pair. The (sector_etf, cross_sectional_momentum) pair is new: no V-number completion record exists for it, and the existing repository test file for this pair is a stub (no held-out enforcement, no `panel_warmup=False`, no pinned metrics, no falsification verdict).

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe testing a cross-sectional momentum (long top-quantile / short bottom-quantile by trailing return) hypothesis class under a fresh pre-registration.**

- Universe: 9 real US sector ETFs (see Section 4).
- Hypothesis class: cross-sectional momentum — each period rank names by trailing lookback return, long top quantile equal-weighted, short bottom quantile equal-weighted, monthly rebalance; net long/short book; priced at book (`panel_pricing="book"`).
- Benchmark: equal-weight buy-and-hold of the 9 sector ETFs.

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
- Benchmark: **Equal-weight buy-and-hold of the 9 sector ETFs**.
- Minimum OOS periods: ≥ 6 (Protocol C 24/12/12 over 2015–2023 yields 6 periods).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training/test windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_SECTOR_ETF.json` and V47/V48, 2024-01-01 to 2025-12-31 was excluded from all V47/V48 walk-forward windows and was not evaluated. It remains unused for this new class.
- **No data from any previously tested universe may be used in any form.** This explicitly excludes equities from other universes, synthetic ETFs/futures/crypto/FX, real index ETFs, real FX spot, real crypto spot, real commodity ETFs, real futures, and real large-cap single names.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real sector ETF fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetch timestamp 2026-12-06.
**Symbols (9), all with identical 2015-01-02 to 2025-12-30 date index (2765 business days):**

| Symbol | Name | Category |
|--------|------|----------|
| XLB | Materials Select Sector SPDR ETF | US Sector Equity ETF |
| XLE | Energy Select Sector SPDR ETF | US Sector Equity ETF |
| XLF | Financials Select Sector SPDR ETF | US Sector Equity ETF |
| XLI | Industrials Select Sector SPDR ETF | US Sector Equity ETF |
| XLK | Technology Select Sector SPDR ETF | US Sector Equity ETF |
| XLP | Consumer Staples Select Sector SPDR ETF | US Sector Equity ETF |
| XLU | Utilities Select Sector SPDR ETF | US Sector Equity ETF |
| XLV | Health Care Select Sector SPDR ETF | US Sector Equity ETF |
| XLY | Consumer Discretionary Select Sector SPDR ETF | US Sector Equity ETF |

XLRE and XLC are excluded to keep a common 2015-2025 panel with no partial-history survivorship artifacts. All 9 sector funds have continuous listings over 2015-2025; no delisting bias. Prices are Yahoo close (no dividend adjustment), consistent with the committed root real-equity fixtures.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json` documenting real source, date range, sha256 pins, roll/survivorship handling, and held-out period.

**Gating prerequisite SATISFIED:** real sector ETF fixtures committed + common index + held-out verified clean (V47/V48) before any evaluation runs.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-Sectional Momentum** — each period, rank names by trailing lookback return, go long the top quantile equal-weighted and short the bottom quantile equal-weighted, monthly rebalance. Net long/short book. Tests whether cross-sectional relative momentum across sector ETFs beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is distinct from time-series momentum (long when positive / flat when negative, V47) and SMA crossover (moving-average trend, V48). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results. `allow_short=True` (long/short) is inherent to the classic cross-sectional momentum construction and is not a tuned parameter.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 9 real sector ETF CSVs + `PROVENANCE_SECTOR_ETF.json` in `sector_etf/`. Synthetic universes and all other real universes untouched.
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
| No reuse of any previously tested universe/class pair | `sector_etf/` only; this direction tests cross_sectional_momentum, differing on the class axis from V47 (time_series_momentum) and V48 (sma_crossover) on this universe |
| Held-out 2024-2025 excluded & clean | Verified excluded in V47/V48; not evaluated; clean for this new class |
| `panel_warmup=False` default | Test config must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the V54 test configuration |
| Not time-series / not SMA crossover | Class is cross-sectional momentum (long top / short bottom), distinct from V47 time-series, V48 SMA crossover |
| Carry not viable | sector_etf fixtures have no `annualized_carry` column — `sector_etf + carry` not assessed |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day return window (trading days)
    "top_quantile": [0.3, 0.4],        # fraction of names held long
    "bottom_quantile": [0.2],          # fraction of names held short
    "rebalance_freq": ["M"],            # monthly rebalance
}
```

Notes: 3 lookbacks × 2 top_quantile × 1 bottom_quantile = 6 trials per walk-forward period for DSR correction. `risk_free_rate=0.0` fixed annualized (untuned hyperparameter, not in grid). `rebalance_freq` is a single value and does not multiply the trial count. The asymmetric quantiles (top > bottom) keep the long and short books differently sized so the portfolio signal is non-zero by construction.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed V6/V47/V48 fixtures.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days).
- **Common rows per symbol:** 2765 (identical date index across all 9 symbols).
- **SHA256 pins:** Recorded in `PROVENANCE_SECTOR_ETF.json` for each fixture.
- **Common full-history date index:** Verified — all 9 symbols share an identical 2765-date index (2015-01-02..2025-12-30).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (V47/V48 verified excluded, not evaluated).
- **Survivorship handling:** All 9 sector ETFs included; XLRE and XLC excluded; no delisting bias; common panel is availability artifact only.
- **Provenance file:** `PROVENANCE_SECTOR_ETF.json`.
- **Carry column:** absent — `sector_etf + carry` not viable; not part of V54.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real sector ETF fixtures~~ **DONE** (V6 committed; `PROVENANCE_SECTOR_ETF.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (V6/V47/V48).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. Implement benchmark-aware walk-forward test for cross-sectional momentum on `sector_etf/` panel following the V24–V53 cadence (additive test; held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`).
5. Execute walk-forward analysis with locked grid.
6. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
7. If SUPPORTED, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
8. Confirm all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, READY FOR EVALUATION.
