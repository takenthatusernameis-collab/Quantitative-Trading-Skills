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
- Honest NOT SUPPORTED over tuned SUPPORT — grid fixed in Section 9.
- Costs: **10 bps round-trip** (5 bps commission + 5 bps slippage) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of all commodity ETFs in the universe** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31**, to be confirmed at fixture acquisition once real commodity ETF fixtures cover that range with a common full-history date index. Genuinely clean: commodity ETFs have never been used in any prior session.

No data from any previously tested universe may be used in any form (equities, sector ETFs, real FX, synthetic ETF/futures/crypto/FX, real crypto).

---

## 4. Universe Specification (GATED — not yet committed)

**NOT YET COMMITTED.** Fixtures to be acquired at `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` with `PROVENANCE_COMMODITY_REAL.json` (real source, sha256 pins, date range, survivorship handling, held-out documented).

**Candidate symbols:** GLD, SLV, USO, UNG, DBA, DBC (Yahoo Finance spot ETFs). Exclude any with partial history. Require a common full-history date index across all symbols. Record exact date range, row count, sha256 pins, and held-out period.

**Gating prerequisite:** real commodity ETF fixtures are **not committed** in this session. Fixture acquisition is deferred. Until fixtures are committed and the held-out is verified clean, Section 4/9 data-specific fields remain unfilled and **no evaluation may run**.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Time-series (absolute) momentum** — go long a commodity ETF when its trailing N-day return is positive, otherwise flat (cash); equal notional per position; daily rebalance. Tests whether absolute momentum beats equal-weight buy-and-hold on real commodity ETFs net of 10 bps round-trip costs and multiple-testing/benchmark-alpha correction. The class has its own fixed parameter grid (Section 9). No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** real commodity ETF CSVs + `PROVENANCE_COMMODITY_REAL.json` in a new `commodity_real/` subdirectory. Root real-equity fixtures and synthetic universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 9) before any evaluation.**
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
| Held-out 2024-2025 excluded & clean | Verified before evaluation |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 9 |
| All regression guards pass | Runner executes full regression suite before new evaluation |

---

## 8. Parameter Grid (to be locked before evaluation)

To be filled at fixture acquisition; placeholder skeleton:

- Lookback windows: {20, 60, 120, 252} trading days
- Signal threshold: positive trailing return → long, else flat
- Rebalance: daily
- Costs: 10 bps round-trip

No parameter may be added or changed after results are seen.

---

## 9. Data-Specific Fields (GATED)

To be filled when fixtures are committed: exact date range, row counts, sha256 pins, common full-history date index, held-out verification evidence. **No evaluation may run until this section is complete.**
