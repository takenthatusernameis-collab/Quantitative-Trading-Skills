# Next Research Direction v10 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `V9_COMPLETION_RECORD.md` (implicit via `HANDOFF_SESSION_CURRENT.md`), `V8_COMPLETION_RECORD.md`, `V7_COMPLETION_RECORD.md`, `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

The falsification chain now spans **nine universes, 38+ evaluations, all NOT SUPPORTED** (V1–V5 equities/ETFs/futures/crypto/FX synthetic; V6 real sector ETFs; V7 real FX spot; V8 real crypto spot; V9 real commodity ETFs). Per the decision rule, continuation requires a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both) with real-market fixtures, exact criteria, a clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing.

This V10 differs from all 9 prior directions on the **universe axis**:

- **New universe (real, never tested as real):** US-listed futures continuous contracts (ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B). Futures appeared previously only as **synthetic** factor-model fixtures (V1–V4); **real-market futures prices have never been used in any session.** Real futures is a distinct asset class spanning interest rates, energy, metals, agriculture, equity index, and FX forwards — with roll-yield/term-structure and storage-cost economics absent from equities, sector ETFs, spot FX, spot crypto, and commodity ETFs.
- **New hypothesis class pairing:** Cross-sectional (relative-strength) momentum — long top-quantile / short bottom-quantile futures contracts by trailing return, monthly rebalance, equal notional within each long/short book. This is distinct from time-series (absolute) momentum (V8/V9/commodity/equities families) and from V7's FX carry + mean-reversion. Cross-sectional momentum on futures was never a pre-registered direction.

Differs from all 9 prior directions on the **universe axis** (real futures = new real asset class). Does **not** re-test commodity ETFs or time-series momentum.

---

## 1. Chosen Direction

**Real-market futures universe testing a cross-sectional (relative-strength) momentum hypothesis class under a fresh pre-registration.**

- Universe: 17 real US futures continuous contracts (see Section 4).
- Hypothesis class: cross-sectional momentum (rotation), long top-quantile / short bottom-quantile by trailing return, monthly rebalance.
- Benchmark: equal notional buy-and-hold of all futures in the universe, daily rebalanced.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight notional buy-and-hold futures benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (no override unless per-class justified and documented).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid locked in Section 8 before any evaluation.
- Costs: **1 bps round-trip** (0.5 bps commission + 0.5 bps slippage) per notional, applied per trade (futures-appropriate flat assumption; to be validated against real futures fee schedules after fixture acquisition — a cost assumption, not a tuned parameter).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal notional buy-and-hold of all 17 futures contracts** (daily rebalanced to equal notional, contract-multiplier normalized).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): the final 12 calendar months of the acquired real-futures panel**, exact dates locked at fixture acquisition in Section 9 (e.g., if the common index runs 2015-01-02 to 2025-12-30, held-out ≈ 2024-12-02 to 2025-12-30).

- Walk-forward training windows: pre-held-out data only (rolling 24/12/12).
- The held-out must **not** be inspected, tuned on, or used in any walk-forward training/test window.
- This held-out is **genuinely clean**: real-market futures prices have never been used in any prior session, so no real-futures held-out dates have ever been touched. (The dates may numerically overlap the synthetic futures' 2024 held-out from V1–V4, but per V6 precedent that is acceptable because the fixtures differ — real vs. synthetic.)
- **No data from any previously tested universe may be used in any form.** This explicitly excludes equities AAPL/MSFT/GOOGL, synthetic ETFs/futures/crypto/FX, real sector ETFs, real FX spot, real crypto spot, and real commodity ETFs.

---

## 4. Universe Specification (TO BE COMMITTED — acquisition blocked this session, see §9 & blocker note)

**NOT YET COMMITTED.** Real futures fixtures are pending acquisition (blocked this session by persistent Yahoo Finance HTTP 429 rate limit; bounded backoff planned for next session, see Blocker note below). Acquisition procedure and universe are pre-registered here so acquisition is deterministic and reproducible.

**Source:** Yahoo Finance daily continuous front-month futures contracts.
**Symbols (17), all to be acquired with sha256 pins and a common full-history date index:**

| Symbol | Name | Category | Sector | Contract Multiplier |
|--------|------|----------|--------|---------------------|
| ES | E-mini S&P 500 | Equity Index | Equity | 50 |
| NQ | E-mini Nasdaq 100 | Equity Index | Equity | 20 |
| RTY | E-mini Russell 2000 | Equity Index | Equity | 50 |
| ZB | 30-Year US Treasury Bond | Rates | Fixed Income | 1000 |
| ZN | 10-Year US Treasury Note | Rates | Fixed Income | 1000 |
| ZF | 5-Year US Treasury Note | Rates | Fixed Income | 1000 |
| CL | WTI Crude Oil | Energy | Commodity | 1000 |
| NG | Henry Hub Natural Gas | Energy | Commodity | 10000 |
| GC | Gold | Metals | Commodity | 100 |
| SI | Silver | Metals | Commodity | 5000 |
| HG | Copper | Metals | Commodity | 25000 |
| ZC | Corn | Agriculture | Commodity | 5000 |
| ZW | Wheat | Agriculture | Commodity | 5000 |
| ZS | Soybeans | Agriculture | Commodity | 5000 |
| 6E | Euro FX | Currency | FX | 125000 |
| 6J | Japanese Yen FX | Currency | FX | 12500000 |
| 6B | British Pound FX | Currency | FX | 62500 |

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/futures_real/` (new subdirectory, distinct from the committed synthetic `futures/`) with `PROVENANCE_FUTURES_REAL.json` documenting real source, date range, sha256 pins, roll methodology (monthly front-month continuous), survivorship handling, and held-out period.

**Gating prerequisite:** real futures fixtures committed + common index + held-out verified clean before any evaluation runs (mirrors V9 §4 "Gating prerequisite SATISFIED").

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Cross-sectional (relative-strength) momentum** — each month, rank the 17 futures by trailing N-day return; go long the top-quantile and short the bottom-quantile with equal notional within each book; daily rebalance (positions held between monthly rebalances; notional rebalanced daily to target). Tests whether relative strength across the futures cross-section beats equal notional buy-and-hold net of 1 bps round-trip costs and multiple-testing/benchmark-alpha correction.

The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results. `allow_short=True` is inherent to the long/short construction and is not a tuned parameter.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 17 real futures CSVs + `PROVENANCE_FUTURES_REAL.json` in the new `futures_real/` subdirectory. Synthetic `futures/` and all other universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 1 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | New `futures_real/` subdirectory; synthetic `futures/` not imported |
| No reuse of any previously tested universe data | Real futures only; old universes not imported |
| Held-out excluded & clean | Final 12 months of real-futures panel excluded from all windows |
| `panel_warmup=False` default | Test configs must not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| No evaluation before pre-registration | This file + committed fixtures must exist before any test runs |
| Costs: 1 bps per notional | Explicitly implemented in the V10 test configuration |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],      # trailing N-day return ranking window (trading days)
    "top_quantile": [0.3, 0.4],      # long book quantile
    "bottom_quantile": [0.2],        # short book quantile
    "rebalance_freq": ["M"],         # monthly rebalance
}
```

Notes: 3 lookbacks × 2 top_quantile × 1 bottom_quantile = 6 trials per walk-forward period for DSR correction. Asymmetric quantiles (top > bottom) keep the long/short books differently sized so the net signal is non-zero. `allow_short=True` inherent to long/short construction.

---

## 9. Data-Specific Fields (TO BE LOCKED AT FIXTURE ACQUISITION)

**Not filled yet — real futures fixtures are pending acquisition (blocker below). All fields must be complete before evaluation.**

- **Exact common date range:** TBD at acquisition (target start 2015-01-02, matching synthetic futures convention).
- **Common rows per symbol:** TBD at acquisition.
- **SHA256 pins:** TBD at acquisition (also in `PROVENANCE_FUTURES_REAL.json`).
- **Common full-history date index:** to be verified — all 17 symbols share identical index.
- **Held-out verification evidence:** final 12 calendar months of common index, excluded from all walk-forward windows; real futures never used in prior sessions — genuinely clean.
- **Survivorship handling:** all 17 contracts included; no partial-history drops; continuous front-month roll (monthly).
- **Provenance file:** `PROVENANCE_FUTURES_REAL.json` (sha256 TBD at acquisition).
- **Common date index file:** `COMMON_DATE_INDEX.csv` (sha256 TBD at acquisition).

---

## 10. Next Steps (for implementation)

1. Acquire real futures fixtures from Yahoo Finance (17 symbols, daily continuous contracts), bounded backoff on rate limits.
2. Commit fixtures + `PROVENANCE_FUTURES_REAL.json` + `COMMON_DATE_INDEX.csv`; verify common index, sha256 pins, held-out cleanliness.
3. Fill Section 9 data-specific fields; lock grid (Section 8).
4. Run regression guards (existing test suite).
5. Implement benchmark-aware walk-forward runner for cross-sectional momentum on `futures_real/` panel (`build_strategy("cross_sectional_momentum", ...)`).
6. Execute walk-forward analysis with locked grid (6 trials per period).
7. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
8. If SUPPORTED, run held-out evaluation on the excluded final 12 months.

---

## Blocker Note (this session)

Real futures fixture acquisition is **blocked** by a persistent Yahoo Finance HTTP 429 (Too Many Requests) from this environment (3 attempts, including browser User-Agent and delayed retry). Network reachability is confirmed (a 429 is an application response, not a connection failure), so this is a rate limit, not a connectivity outage.

**Bounded backoff plan for next session:** retry Yahoo Finance serially (one symbol at a time, ≥ 30 s between attempts, ≤ 5 attempts per symbol) with a hard stop if 429 persists across the session. If acquisition remains blocked, preserve this pre-registration and hand off with the blocker documented; do not substitute synthetic `futures/` fixtures (V6 explicitly rejected synthetic circularity) and do not weaken the real-data requirement.

This pre-registration is complete in structure (Sections 0–10) with Sections 4 and 9 pending fixture acquisition, mirroring the accepted `NEXT_DIRECTION_PREREGISTRATION_V5.md` "fixtures pending commit" pattern.

**Prepared by:** Automated session executing the handoff in `HANDOFF_SESSION_CURRENT.md`.
**Status:** PRE-REGISTRATION COMPLETE IN STRUCTURE — UNIVERSE & CRITERIA LOCKED, GRID LOCKED, REAL FIXTURES PENDING ACQUISITION (Yahoo 429 blocker documented), NO EVALUATION RUN.
