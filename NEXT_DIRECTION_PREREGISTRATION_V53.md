# Next Research Direction v53 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V52_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **52 evaluations, 52/52 NOT SUPPORTED** (V1–V52). The recent chain (V24–V52) introduced `largecap_single_name_real` as a new universe in V49 (sma_crossover), V50 (cross_sectional_mean_reversion), V51 (cross_sectional_momentum), and V52 (time_series_momentum). All four produced honest NOT SUPPORTED verdicts.

This V53 differs from V49, V50, V51, and V52 on the **hypothesis-class axis**:

- **Universe:** US large-cap single-name equities (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/`, provenance in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (established V13, reused V49/V50/V51/V52).
- **New hypothesis class for the recent chain (never tested on this universe in V24–V52):** Dual Momentum (Antonacci absolute + relative momentum). Each period, apply an absolute-momentum filter (keep names whose trailing lookback return exceeds the risk-free rate), then a relative-momentum selection (rank survivors by trailing return, go long the top quantile equal-weighted, long-only; cash when no name clears the filter). Monthly rebalance. This tests **dual momentum (absolute filter + relative selection)** as the return source — distinct from time-series momentum (V52, absolute only), cross-sectional momentum (V51, relative only), cross-sectional mean reversion (V50, relative reversal), and SMA crossover (V49, single-asset trend via moving averages).

Differs from all 52 prior directions on at least one axis:
- vs. V52 (largecap_single_name_real + time_series_momentum): **same universe, different hypothesis class** (dual momentum ≠ time-series momentum; absolute+relative filter vs absolute only).
- vs. V51 (largecap_single_name_real + cross_sectional_momentum): **same universe, different hypothesis class** (dual momentum with absolute filter + long-only top quantile ≠ cross-sectional long/short top/bottom quantile).
- vs. V50 (largecap_single_name_real + cross_sectional_mean_reversion): **same universe, different hypothesis class** (dual momentum trend-following ≠ mean reversion).
- vs. V49 (largecap_single_name_real + sma_crossover): **same universe, different hypothesis class** (dual momentum on lookback return ≠ SMA crossover on moving averages).
- vs. all other closed pairs in the recent chain (fx_real, sector_etf, commodity_real, index_etf_real, futures_real): **different universe**.

Does **not** re-test any closed V24–V52 pair. The (largecap_single_name_real, dual_momentum) pair is new for the recent chain.

---

## 1. Chosen Direction

**Real-market US large-cap single-name equity universe testing a dual momentum (absolute-momentum filter + relative-momentum selection) hypothesis class under a fresh pre-registration.**

- Universe: 10 real US large-cap equities (see Section 4).
- Hypothesis class: dual momentum — each period, filter assets with trailing lookback return above the risk-free rate, then select the top quantile by relative momentum; equal weight among selected names; long-only book, cash when no asset clears the absolute-momentum filter; priced at book (`panel_pricing="book"`); monthly rebalance via walk-forward step.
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
- Costs: **3 bps round-trip** (2 bps commission + 1 bps slippage) per notional, applied per trade (matching the committed real-large-cap convention).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the 10 names** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31.**

- Walk-forward training windows: 2015-01 → 2023-12 (rolling 24/12/12).
- The held-out 24 months must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` and V49/V50/V51/V52, 2024-01-01 to 2025-12-31 was excluded from all V49/V50/V51/V52 walk-forward windows and was **not evaluated** (all four walk-forwards produced NOT SUPPORTED, so held-out evaluation was not triggered per pre-registration). It remains unused for this new class.
- **No data from any previously tested universe may be used in any form.** This explicitly excludes equities from other universes, synthetic ETFs/futures/crypto/FX, real sector ETFs, real index ETFs, real FX spot, real crypto spot, real commodity ETFs, and real futures.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real large-cap single-name fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` with `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetch timestamp 2026-12-07T00:28:10.153947Z.
**Symbols (10), all with identical 2015-01-02 to 2025-12-30 date index (2765 business days):**

| Symbol | Name | Category |
|--------|------|----------|
| AMZN | Amazon.com Inc. | US Large-Cap Equity |
| HD | Home Depot Inc. | US Large-Cap Equity |
| JNJ | Johnson & Johnson | US Large-Cap Equity |
| JPM | JPMorgan Chase & Co. | US Large-Cap Equity |
| META | Meta Platforms Inc. | US Large-Cap Equity |
| NVDA | NVIDIA Corporation | US Large-Cap Equity |
| PG | Procter & Gamble Co. | US Large-Cap Equity |
| TSLA | Tesla Inc. | US Large-Cap Equity |
| UNH | UnitedHealth Group Inc. | US Large-Cap Equity |
| XOM | Exxon Mobil Corporation | US Large-Cap Equity |

All 10 large-cap names persist; no delisting bias; intersection is availability artifact only. Prices are Yahoo close (no dividend adjustment), consistent with the committed root real-equity fixtures.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/` with `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` documenting real source, date range, sha256 pins, roll/survivorship handling, and held-out period.

**Gating prerequisite SATISFIED:** real large-cap fixtures committed + common index + held-out verified clean (V49/V50/V51/V52) before any evaluation runs.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Dual Momentum (Antonacci absolute + relative momentum)** — each period, apply an absolute-momentum filter (keep names whose trailing lookback return exceeds the risk-free rate), then a relative-momentum selection (rank survivors by trailing return, go long the top quantile equal-weighted, long-only; cash when no name clears the absolute-momentum filter). Monthly rebalance. Tests whether dual momentum across large-cap names beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is distinct from time-series momentum (long when positive, flat when negative, V52), cross-sectional momentum (long top / short bottom, V51), cross-sectional mean reversion (long bottom / short top, V50), and SMA crossover (moving average trend, V49). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results. `allow_short=False` (long/flat only) is inherent to the classic dual momentum construction and is not a tuned parameter.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 10 real large-cap CSVs + `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` in `largecap_single_name_real/`. Synthetic universes and all other real universes untouched.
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
| Real data only; no synthetic fixtures in this direction | `largecap_single_name_real/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` |
| No reuse of any previously tested V24–V52 universe/class pair | `largecap_single_name_real/` only; this direction tests a new hypothesis class (dual momentum) on an already-committed real universe, differing on the class axis from V49/V50/V51/V52 |
| Held-out 2024-2025 excluded & clean | Verified excluded in V49/V50/V51/V52; not evaluated; clean for this new class |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the V53 test configuration |
| Not time-series / not cross-sectional / not SMA crossover | Class is dual momentum (absolute+relative filter), distinct from V52 time-series, V51 cross-sectional, V50 mean reversion, V49 SMA crossover |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day return window (trading days)
    "top_quantile": [0.2, 0.4],        # fraction of absolute-momentum survivors to hold
    "rebalance_freq": ["M"],            # monthly rebalance
}
```

Notes: 3 lookbacks × 2 top_quantile = 6 trials per walk-forward period for DSR correction. `risk_free_rate=0.0` fixed annualized (untuned hyperparameter, not in grid). `allow_short=False` means the signal is +1 (long) for the top quantile of absolute-momentum survivors, 0 (cash) when no asset clears the filter. This grid tests the classic dual momentum formulation across the same lookback grid used by the cross-sectional classes for a like-for-like comparison on this universe. `rebalance_freq` is a single value and does not multiply the trial count.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed V13/V49/V50/V51/V52 fixtures.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days).
- **Common rows per symbol:** 2765 (identical date index across all 10 symbols).
- **SHA256 pins:** Recorded in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` for each fixture.
- **Common full-history date index:** Verified — all 10 symbols share an identical 2765-date index (2015-01-02..2025-12-30).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (V49/V50/V51/V52 verified excluded, not evaluated).
- **Survivorship handling:** All 10 large-cap names included; no delisting bias; intersection is availability artifact only.
- **Provenance file:** `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json`.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real large-cap fixtures~~ **DONE** (V13 committed; `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (V13/V49/V50/V51/V52).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. Implement benchmark-aware walk-forward test for dual momentum on `largecap_single_name_real/` panel (new additive test file following recent chain naming pattern: `test_walk_forward_dual_momentum_benchmark_aware_largecap_single_name_real.py`).
5. Execute walk-forward analysis with locked grid (6 trials per period).
6. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
7. If SUPPORTED, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
8. Confirm all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, READY FOR EVALUATION.