# Next Research Direction v52 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-08
**Parent Reports:** `HANDOFF_SESSION_CURRENT.md`, `V51_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **51 evaluations, 51/51 NOT SUPPORTED** (V1–V51). The recent chain (V24–V51) introduced `largecap_single_name_real` as a new universe in V49 (sma_crossover), V50 (cross_sectional_mean_reversion), and V51 (cross_sectional_momentum). All three produced honest NOT SUPPORTED verdicts.

This V52 differs from V49, V50, and V51 on the **hypothesis-class axis**:

- **Universe:** US large-cap single-name equities (AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/largecap_single_name_real/`, provenance in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` (established V13, reused V49/V50/V51).
- **New hypothesis class for the recent chain (never tested on this universe in V24–V51):** Time-Series Momentum (absolute momentum / trend-following). Each period, compute the trailing N-day return for each of the 10 names; go long when positive, flat when negative (long-only absolute momentum), equal-weighted across names, monthly rebalance. This tests **time-series trend continuation** as the return source — distinct from cross-sectional momentum (relative strength across names, V51), cross-sectional mean reversion (relative reversal, V50), and SMA crossover (single-asset trend via moving averages, V49).

Differs from all 51 prior directions on at least one axis:
- vs. V51 (largecap_single_name_real + cross_sectional_momentum): **same universe, different hypothesis class** (time-series momentum ≠ cross-sectional momentum; absolute vs relative).
- vs. V50 (largecap_single_name_real + cross_sectional_mean_reversion): **same universe, different hypothesis class** (trend-following ≠ mean reversion).
- vs. V49 (largecap_single_name_real + sma_crossover): **same universe, different hypothesis class** (time-series momentum on lookback return ≠ SMA crossover on moving averages).
- vs. all other closed pairs in the recent chain (fx_real, sector_etf, commodity_real, index_etf_real, futures_real): **different universe**.

Does **not** re-test any closed V24–V51 pair. The (largecap_single_name_real, time_series_momentum) pair is new for the recent chain.

---

## 1. Chosen Direction

**Real-market US large-cap single-name equity universe testing a time-series momentum (absolute momentum / trend-following) hypothesis class under a fresh pre-registration.**

- Universe: 10 real US large-cap equities (see Section 4).
- Hypothesis class: time-series momentum — long each name when its trailing N-day return is positive, flat when negative, equal-weighted across names, monthly rebalance.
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
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` and V49/V50/V51, 2024-01-01 to 2025-12-31 was excluded from all V49/V50/V51 walk-forward windows and was **not evaluated** (all three walk-forwards produced NOT SUPPORTED, so held-out evaluation was not triggered per pre-registration). It remains unused for this new class.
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

**Gating prerequisite SATISFIED:** real large-cap fixtures committed + common index + held-out verified clean (V49/V50/V51) before any evaluation runs.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Time-Series Momentum (absolute momentum / trend-following)** — each month, compute the trailing N-day return for each of the 10 names; go long when positive, flat when negative (long-only absolute momentum), equal-weighted across names, monthly rebalance. Tests whether time-series momentum across large-cap names beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is distinct from cross-sectional momentum (long top-return / short bottom-return across names, V51), cross-sectional mean reversion (long bottom-return / short top-return, V50), and SMA crossover (moving average trend signal, V49). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results. `allow_short=False` (long/flat only) is inherent to the classic time-series momentum construction and is not a tuned parameter.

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
| No reuse of any previously tested V24–V51 universe/class pair | `largecap_single_name_real/` only; this direction tests a new hypothesis class (time-series momentum) on an already-committed real universe, differing on the class axis from V49/V50/V51 |
| Held-out 2024-2025 excluded & clean | Verified excluded in V49/V50/V51; not evaluated; clean for this new class |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the V52 test configuration |
| Not cross-sectional / not SMA crossover | Class is time-series momentum (absolute), distinct from V51 cross-sectional, V50 mean reversion, V49 SMA crossover |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day return window (trading days)
    "allow_short": [False],             # long/flat only (classic TSMOM)
    "rebalance_freq": ["M"],            # monthly rebalance
}
```

Notes: 3 lookbacks × 1 allow_short = 3 trials per walk-forward period for DSR correction. `allow_short=False` means the signal is +1 (long) when trailing return > 0, 0 (flat) when ≤ 0. This grid tests the classic TSMOM formulation across the same lookback grid used by the cross-sectional classes for a like-for-like comparison on this universe. `rebalance_freq` is a single value and does not multiply the trial count.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed V13/V49/V50/V51 fixtures.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days).
- **Common rows per symbol:** 2765 (identical date index across all 10 symbols).
- **SHA256 pins:** Recorded in `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` for each fixture.
- **Common full-history date index:** Verified — all 10 symbols share an identical 2765-date index (2015-01-02..2025-12-30).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (V49/V50/V51 verified excluded, not evaluated).
- **Survivorship handling:** All 10 large-cap names included; no delisting bias; intersection is availability artifact only.
- **Provenance file:** `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json`.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real large-cap fixtures~~ **DONE** (V13 committed; `PROVENANCE_LARGE_CAP_SINGLE_NAME_REAL.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (V13/V49/V50/V51).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. Implement benchmark-aware walk-forward test for time-series momentum on `largecap_single_name_real/` panel (new additive test file following recent chain naming pattern).
5. Execute walk-forward analysis with locked grid (3 trials per period).
6. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
7. If SUPPORTED, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
8. Confirm all regression guards pass before evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED, READY FOR EVALUATION.
