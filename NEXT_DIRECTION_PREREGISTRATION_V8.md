# Next Research Direction v8 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `V7_COMPLETION_RECORD.md`, `HANDOFF_SESSION_NEXT.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`, `V6_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

The research program is complete: seven universes (real equities AAPL/MSFT/GOOGL; real US sector SPDR ETFs; real FX spot; synthetic ETFs, futures, crypto, FX) with 37 hypothesis-class evaluations, ALL honest NOT SUPPORTED. Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12:

1. **No further evaluation on these universes/families.** No family warrants further optimization on any tested universe.
2. **Any new direction requires a fresh pre-registration** before evaluation, with a genuinely distinct direction (new universe, new hypothesis class, or both), real-market fixtures with documented provenance, exact criteria, an excluded held-out period not overlapping any data used so far, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all existing regression guards passing.
3. **No evaluation may run until that pre-registration is complete.**

This V8 differs on both axes:

- **New universe (real, not synthetic):** crypto spot (BTC-USD, ETH-USD). The prior crypto universe was synthetic (factor-model output, seed=12345, positive expected returns calibrated to historical characteristics), so its NOT SUPPORTED verdicts falsified "active beats buy-and-hold on data constructed to reward buy-and-hold" — weaker than a real-prices test. No real crypto data has ever been used in this program.
- **Economically distinct margin:** crypto spot trades 24/7 with weekend gaps and funding-rate economics absent from equities/FX; time-series (absolute) momentum on real crypto spot tests a different market microstructure than equities time-series momentum or sector rotation.

**Conclusion:** the highest-value next step is a real-market direction with a genuinely clean, never-used held-out period, so a NOT SUPPORTED (or SUPPORTED) verdict is informative about real prices. Real crypto spot fixtures are **not committed** and this session is rate-limited on Yahoo Finance (HTTP 429); **acquiring them is the gating prerequisite**. No evaluation code may run until fixtures are committed and the held-out is verified clean.

---

## 1. Chosen Direction

**Real-market crypto spot universe testing a time-series (absolute) momentum hypothesis class under a fresh pre-registration.**

### Rationale

- **Real prices, not factor-model output** — removes the synthetic-circularity handicap that weakened the prior four synthetic universes.
- **New asset class** — crypto spot (never tested with real data in this program) vs. equities, sector ETFs, FX spot, and synthetic futures/crypto.
- **Genuinely clean held-out** — real crypto has never been used; any real-crypto held-out is distinct from all previously tested universes (equities 2020-2025; sector ETFs 2015-2025; real FX 2015-2025; synthetic ETF/futures/crypto/FX 2015-2024).
- **Different cost structure** — crypto spot round-trip costs are materially higher than equities/ETFs; pre-registered at 10 bps to keep the test honest.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (opt-in only; no blanket flip).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grid fixed below.
- Costs: **10 bps round-trip** (5 bps commission + 5 bps slippage) per notional, applied per trade — crypto-appropriate, higher than equities/ETFs (3 bps) and FX (1 bps).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of BTC-USD and ETH-USD** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**Held-out (excluded from all training and all walk-forward test windows): 2024-01-01 to 2025-12-31**, to be confirmed at fixture acquisition once real crypto spot fixtures cover that range with a common full-history date index.

- Walk-forward training windows: from the earliest common fixture date up to (held-out start − 1 day).
- The held-out period must **not** be inspected, tuned on, or used in any walk-forward window.
- This held-out period is **genuinely clean**: real crypto has never been used in any prior session, so any real-crypto held-out is distinct from all previously tested universes.

**No data from any previously tested universe may be used in any form.** This explicitly excludes:
- Equities AAPL/MSFT/GOOGL (2020-2025; held-out 2025 contaminated)
- Sector ETFs XLK/XLF/XLE/XLV/XLI/XLY/XLP/XLU/XLB (2015-2025; V6 held-out 2024-2025)
- Real FX EURUSD/USDJPY/GBPUSD/USDCHF/AUDUSD/USDCAD/NZDUSD/EURGBP/EURJPY/AUDJPY (2015-2025; V7 held-out 2024-2025)
- Synthetic ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (2015-2024)
- Synthetic futures (17 contracts, 2015-2024)
- Synthetic crypto (11 symbols, 2020-2024)
- Synthetic FX (10 pairs, 2015-2024)

---

## 4. Universe Specification (GATED — not yet committed)

**NOT YET COMMITTED.** Fixtures to be acquired at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/` with a `PROVENANCE_CRYPTO_REAL.json` (real source, sha256 pins, date range, survivorship handling, held-out documented).

**Candidate symbols:** BTC-USD, ETH-USD (Yahoo Finance spot crypto). Exclude any pair with partial history to avoid survivorship/look-ahead artifacts. Require a common full-history date index across both symbols. Record exact date range, row count, sha256 pins, and held-out period in `PROVENANCE_CRYPTO_REAL.json`.

**Gating prerequisite (rate-limited this session):** Yahoo Finance returned HTTP 429 on 2026-12-06; real crypto spot fixtures could not be fetched in this session. Fixture acquisition is deferred to the next session. Until fixtures are committed and the held-out is verified clean, this pre-registration's Section 4/9 data-specific fields remain unfilled and **no evaluation may run**.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Time-series (absolute) momentum** — go long BTC-USD or ETH-USD when its trailing N-day return is positive, otherwise flat (cash); equal notional per position; daily rebalance. Tests whether absolute momentum beats equal-weight buy-and-hold on real crypto spot net of 10 bps round-trip costs and multiple-testing/benchmark-alpha correction.

*The class has its own fixed parameter grid (Section 9). No parameter tuning after seeing results.*

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** real crypto spot CSVs + `PROVENANCE_CRYPTO_REAL.json` in a new `crypto_real/` subdirectory. Root real-equity fixtures and synthetic universes untouched.
2. **Pre-registration complete (this file):** locked criteria, excluded-period structure, universe, class.
3. **Grid locked (Section 9) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed:** a runner analogous to `run_benchmark_aware_sector_etf_suite.py` / `run_benchmark_aware_fx_real_suite.py` but for the `crypto_real/` universe and the class above, at 10 bps costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the locked held-out period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | Fixtures to be real-sourced, sha256-pinned in `PROVENANCE_CRYPTO_REAL.json` |
| No reuse of any previously tested universe data | New `crypto_real/` subdirectory only; old data not imported |
| Held-out 2024-2025 excluded & clean | Selected from real crypto fixtures; verified clean before evaluation |
| `panel_warmup=False` default | Test configs must not override unless per-class justified and documented |
| Honest NOT SUPPORTED | No parameter tuning after seeing results; grid fixed in Section 9 |
| All regression guards pass | Runner must execute full regression suite before new evaluation |
| No evaluation before pre-registration + fixtures | This file + committed fixtures must exist before any test runs |
| Costs: 10 bps per notional | Explicitly implemented in the V8 test configurations |
| Network rate-limit respected | No repeated Yahoo fetches while HTTP 429 persists; acquisition deferred |

---

## 8. Success Criteria for This Pre-Registration

- [x] `NEXT_DIRECTION_PREREGISTRATION_V8.md` exists with this content (one chosen direction, exact criteria, excluded-period structure, costs/pricing/benchmark stated).
- [ ] Real crypto spot fixtures committed with `PROVENANCE_CRYPTO_REAL.json` documenting real source, date range, sha256 pins, survivorship handling, and the held-out period. **(GATED — Yahoo rate-limited this session)**
- [ ] Held-out period 2024-01-01..2025-12-31 verified clean and covered by committed fixtures. **(GATED)**
- [ ] Per-class parameter grid locked (Section 9) before any evaluation.
- [ ] All existing regression guards still pass (20 tests across 4 suites).
- [ ] No evaluation code executed for the crypto universe before fixtures committed and held-out verified clean (gate honored).

---

## 9. Appendix (Locked Before Evaluation)

### Appendix A: Time-Series Momentum Parameter Grid

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],
    "risk_free_rate": [0.0],
}
```

*Notes: 3 lookbacks = 3 trials per walk-forward period. Grid is independent of fixture specifics and is locked now. No tuning after seeing results. A volatility-managed variant (if pursued) would be a separate V9 direction requiring its own pre-registration.*

---

## 10. Sign-Off

This pre-registration is complete when all sections above are filled, fixtures are committed, the held-out is verified clean, the grid is locked, and regression guards pass. No evaluation may proceed until then.

**Prepared by:** Session executing the handoff in `V7_COMPLETION_RECORD.md` / `HANDOFF_SESSION_NEXT.md`.
**Status:** PRE-REGISTRATION DRAFT — METHODOLOGICAL FRAMEWORK LOCKED; FIXTURE ACQUISITION AND HELD-OUT VERIFICATION GATED (Yahoo Finance rate-limited this session, HTTP 429).

---

## One precise next task (for the next agent)

**Acquire real-market crypto spot fixtures (BTC-USD, ETH-USD), commit them at `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real/` with `PROVENANCE_CRYPTO_REAL.json` (real source, sha256 pins, date range, row counts, survivorship handling, held-out documented), verify the held-out period 2024-01-01..2025-12-31 is clean and covered, confirm all regression guards still pass (20/20 across 4 suites), then execute the Section 6 protocol (create the `crypto_real` walk-forward suite, run it, record the verdict table). Until fixtures are committed, no evaluation may run. Constraints: honor the Yahoo rate-limit (no retry loops while HTTP 429 persists); do not weaken multiplicity/cost criteria (`panel_warmup=False`, 10 bps, book pricing, DSR p<0.10, alpha p<0.05); do not run the held-out unless walk-forward is SUPPORTED; no post-hoc grid tuning; commit per repo convention when the work is done.**

**Relevant evidence:** `V7_COMPLETION_RECORD.md`, `V6_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, `HANDOFF_SESSION_NEXT.md`, `NEXT_DIRECTION_PREREGISTRATION_V6.md` / `_V7.md` (templates). Current verified baseline: regression guards 20/20 pass; V6 sector-ETF suite exit 0 (both NOT SUPPORTED); V7 FX-real suite exit 0 (NOT SUPPORTED); working tree clean; 37 evaluations, 37 NOT SUPPORTED across seven universes.
