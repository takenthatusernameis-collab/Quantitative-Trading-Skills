# Next Research Direction v9 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `V8_COMPLETION_RECORD.md`, `HANDOFF_SESSION_CURRENT.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans eight universes and 38 evaluations, all NOT SUPPORTED. Per the decision rule, any continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V9 differs on the universe axis:

- **New universe (real, not synthetic):** US-listed commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC). No commodity data has ever been used in this program (synthetic futures included commodity-like contracts but on factor-model output, not real prices).
- **Economically distinct margin:** commodity ETFs carry roll-yield/contango economics, inflation sensitivity, and USD-inverse dynamics absent from equities, sector ETFs, FX, and crypto. Time-series (absolute) momentum on real commodity ETFs tests a different risk-premium source than prior universes.
- **Genuinely clean held-out:** real commodity ETFs have never been used; any held-out chosen here is distinct from all previously tested universes.

---

## 1. Chosen Direction

**Real-market commodity ETF universe testing a time-series (absolute) momentum hypothesis class under a fresh pre-registration.**

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold commodity benchmark) |

**Additional constraints:**
- `panel_warmup=False` default.
- Honest NOT SUPPORTED over tuned SUPPORT — grid fixed in Section 8.
- Costs: **10 bps round-trip** (5 bps commission + 5 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all commodity ETFs in the universe** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31**, confirmed at fixture acquisition: real commodity ETF fixtures cover that range with a common full-history date index (501 common dates in held-out). Genuinely clean: commodity ETFs have never been used in any prior session.

No data from any previously tested universe may be used in any form (equities, sector ETFs, real FX, synthetic ETF/futures/crypto/FX, real crypto).

---

## 4. Universe Specification (COMMITTED)

**COMMITTED.** Fixtures acquired at `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` with `PROVENANCE_COMMODITY_REAL.json` (real source, sha256 pins, date range, survivorship handling, held-out documented).

**Symbols (6/6 acquired):** GLD, SLV, USO, UNG, DBA, DBC (Yahoo Finance spot ETFs). All have full history. Common full-history date index across all symbols verified.

| Symbol | Name | Category | Rows | Start Date | End Date | SHA256 |
|--------|------|----------|------|------------|----------|--------|
| GLD | SPDR Gold Shares | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | 9f35ee0e249bd60f30b6d9af0849346d578aaecb6a5f3739b810918a4e72ea14 |
| SLV | iShares Silver Trust | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | 7a9fd85847e52e0c89c3050e3259cacca1b1b11d90484d68ae3e855fe940cc78 |
| USO | United States Oil Fund | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | 5311c4dd05d973b1e1915a011c72e663c46dd9c04b57b6f5ca1b69233d807f76 |
| UNG | United States Natural Gas Fund | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | b10f2c37044150b45d22eed5730a1c5e642ce34d54cec3242e667e1d86e3bf57 |
| DBA | Invesco DB Agriculture Fund | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | e94659f3cd546f57b1545a9eb703fa9e05aa3939974088be62dada27e9481cd5 |
| DBC | Invesco DB Commodity Index Tracking Fund | Commodity ETF | 2765 | 2015-01-02 | 2025-12-30 | 9faae83c4196e5ef7f666a8dca04f255e2ec333b20eb45f30bf8ff62f0c92902 |

**Common full-history date index:** 2015-01-02 to 2025-12-30 (2765 business days).
**Held-out period:** 2024-01-01 to 2025-12-31 (501 common dates in held-out, verified clean).
**Pre-held-out (training) dates:** 2264 business days (2015-01-02 to 2023-12-29).
**Gating prerequisite SATISFIED:** real commodity ETF fixtures are committed and held-out verified clean. Section 9 data-specific fields complete. Evaluation may proceed.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Time-series (absolute) momentum** — go long a commodity ETF when its trailing N-day return is positive, otherwise flat (cash); equal notional per position; daily rebalance. Tests whether absolute momentum beats equal-weight buy-and-hold on real commodity ETFs net of 10 bps round-trip costs and multiple-testing/benchmark-alpha correction. The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED SATISFIED):** real commodity ETF CSVs + `PROVENANCE_COMMODITY_REAL.json` in `commodity_real/` subdirectory. Root real-equity fixtures and synthetic universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 10 bps costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward.
7. **Regression guards:** all existing regression guards must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only | Fixtures real-sourced, sha256-pinned in `PROVENANCE_COMMODITY_REAL.json` |
| No reuse of any previously tested universe data | New `commodity_real/` subdirectory only |
| Held-out 2024-2025 excluded & clean | Verified before evaluation (501 common dates) |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8 |
| All regression guards pass | Runner executes full regression suite before new evaluation |

---

## 8. Parameter Grid (LOCKED)

**Locked at fixture acquisition; no parameter may be added or changed after results are seen.**

- Lookback windows (trailing N-day return): **{20, 60, 120, 252}** trading days
- Signal threshold: **positive trailing return → long, else flat (cash)**
- Rebalance: **daily**
- Costs: **10 bps round-trip** (5 bps commission + 5 bps slippage)
- Position sizing: **equal notional per asset** when signal is long
- Benchmark: **equal-weight buy-and-hold of all 6 commodity ETFs** (daily rebalanced)

Total grid combinations: 4 (lookback windows) = 4 trials for DSR correction.

---

## 9. Data-Specific Fields (COMPLETE)

**Filled at fixture acquisition; all fields complete. Evaluation may now run.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days)
- **Common rows per symbol:** 2765
- **SHA256 pins:** See Section 4 table above (also in `PROVENANCE_COMMODITY_REAL.json`)
- **Common full-history date index:** Verified — all 6 symbols share identical 2765-date index
- **Held-out verification evidence:** 501 common dates in 2024-01-01..2025-12-31; excluded from all walk-forward training/test windows per Protocol C 24/12/12. Commodity ETFs never used in prior sessions — genuinely clean.
- **Survivorship handling:** No symbols dropped; all 6 symbols have full history across the common date index. `detect_survivorship_bias` bias_score = 0.0.
- **Provenance file:** `PROVENANCE_COMMODITY_REAL.json` (sha256: 6269df88bc61a5b6a2325e07c547b1270adbf221c4915fb7caf817a94e0fdb15)
- **Common date index file:** `COMMON_DATE_INDEX.csv` (sha256: a7f59ab5070094be2957acdb54ebee5f81ce689a6c042bc92775788d4d1e8e4c)

---

## 10. Next Steps (for implementation)

1. Implement benchmark-aware walk-forward runner for time-series momentum on commodity_real/ panel
2. Run regression guards (existing test suite)
3. Execute walk-forward analysis with locked grid (4 lookback windows)
4. Produce consolidated verdict table (4 criteria)
5. If SUPPORTED, run held-out evaluation on 2024-2025 period
