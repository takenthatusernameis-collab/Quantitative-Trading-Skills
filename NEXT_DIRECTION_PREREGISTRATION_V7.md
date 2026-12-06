# Next Research Direction v7 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-06
**Parent Reports:** `V6_COMPLETION_RECORD.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md`, `HANDOFF_SESSION_NEXT.md`, `NEXT_DIRECTION_PREREGISTRATION_V6.md`

---

## 0. Why this direction is genuinely distinct

The prior research program is complete: six universes (real equities AAPL/MSFT/GOOGL; real US sector SPDR ETFs; synthetic ETFs, futures, crypto, FX) with 37 hypothesis-class evaluations, ALL honest NOT SUPPORTED. Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12 and `V6_COMPLETION_RECORD.md`:

1. **No further evaluation on these universes/families.** No family warrants further optimization on any tested universe.
2. **Any new direction requires a fresh pre-registration** before evaluation, with a genuinely distinct direction (new universe, new hypothesis class, or both), real-market fixtures with documented provenance, exact criteria, an excluded held-out period not overlapping any data used so far, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all existing regression guards passing.
3. **No evaluation may run until that pre-registration is complete.**

This V7 differs on the data-realism axis the program treats as decisive (cf. `NEXT_DIRECTION_PREREGISTRATION_V6.md` §0):

- **New universe (real, not synthetic): FX spot.** The prior FX universe was synthetic (factor-model output, seed=12345, positive expected returns calibrated to historical characteristics), so its NOT SUPPORTED verdict falsified "active beats buy-and-hold on data constructed to reward buy-and-hold" — weaker than a real-prices test. No real FX data has ever been used in this program.
- **New, clean held-out period** to be selected from fetched real FX fixtures, not overlapping any data used so far.

**Conclusion:** the highest-value next step is a real-market direction with a genuinely clean, never-used held-out period, so a NOT SUPPORTED (or SUPPORTED) verdict is informative about real prices. Real FX fixtures are **not committed** and this session is offline; **acquiring them is the gating prerequisite** below. No evaluation code may run until fixtures are committed and the held-out is verified clean.

---

## 1. Chosen Direction

**Real-market FX spot universe testing an FX carry / mean-reversion hypothesis class under a fresh pre-registration.**

### Rationale

- **Real prices, not factor-model output** — removes the synthetic-circularity handicap that weakened the prior four synthetic universes.
- **New asset class** — FX carry/mean-reversion tests a different economic mechanism than equities time-series momentum or sector rotation.
- **Genuinely clean held-out** — real FX has never been used; the held-out will be selected once fixtures are acquired and must not overlap any period used in any prior session.
- **Economically distinct margin** — carry (interest-rate differential) and mean-reversion (spot vs. rolling mean) are distinct from momentum/rotation.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold FX benchmark) |

**Additional constraints:**
- `panel_warmup=False` default (opt-in only; no blanket flip).
- Honest NOT SUPPORTED over tuned SUPPORT — no post-hoc parameter selection; grids fixed before evaluation.
- Costs: **1 bps round-trip** (FX-appropriate; lower than equities/ETFs) per notional, applied per trade.
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Benchmark: **Equal-weight buy-and-hold of the FX universe** (daily rebalanced, equal notional).
- Minimum OOS periods: ≥ 12 months (≈ 252 trading days).
- Walk-forward window: **Protocol C — train 24 months / test 12 months / step 12 months (24/12/12)**.

---

## 3. Exact Excluded / Held-Out Data Period

**TBD at fixture-acquisition time.** Held-out (excluded from all training and all walk-forward test windows): to be selected from the acquired real FX fixtures, ≥ 12 months, not overlapping any data used so far.

- Walk-forward training windows: from the earliest common fixture date up to (held-out start − 1 day).
- The held-out period must **not** be inspected, tuned on, or used in any walk-forward window.
- This held-out period must be **genuinely clean**: real FX has never been used in any prior session, so any real-FX held-out is distinct from all previously tested universes (equities 2020-2025; sector ETFs 2015-2025; synthetic ETF/futures/crypto/FX 2015-2024).

**No data from any previously tested universe may be used in any form.** This explicitly excludes:
- Equities AAPL/MSFT/GOOGL (2020-2025; held-out 2025 contaminated)
- Sector ETFs XLK/XLF/XLE/XLV/XLI/XLY/XLP/XLU/XLB (2015-2025; V6 held-out 2024-2025)
- Synthetic ETFs SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (2015-2024)
- Synthetic futures (17 contracts, 2015-2024)
- Synthetic crypto (11 symbols, 2020-2024)
- Synthetic FX (10 pairs, 2015-2024)

---

## 4. Universe Specification (GATED — not yet committed)

**NOT YET COMMITTED.** Fixtures to be acquired at `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` with a `PROVENANCE_FX_REAL.json` (real source, sha256 pins, date range, survivorship handling, held-out documented).

**Gating prerequisite (offline blocked):** fetch real FX spot fixtures (e.g., major currency pairs against USD) with a common full-history date index. Exclude pairs with partial history to avoid survivorship/look-ahead artifacts. Record the exact date range, row count, sha256 pins, and held-out period in `PROVENANCE_FX_REAL.json`.

Until fixtures are committed and the held-out is verified clean, this pre-registration's Section 4/9 data-specific fields remain unfilled and **no evaluation may run**.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**FX carry with mean-reversion filter** — long high-interest-rate / short low-interest-rate currency pairs by forward-implied carry, scaled by a mean-reversion filter (deviation of spot from rolling mean reduces/inverts exposure), testing whether carry plus risk management beats equal-weight buy-and-hold net of costs net of multiple-testing correction.

*The class has its own fixed parameter grid (Section 9). No parameter tuning after seeing results.*

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** real FX spot CSVs + `PROVENANCE_FX_REAL.json` in a new `fx_real/` subdirectory. Root real-equity fixtures and synthetic universes untouched.
2. **Pre-registration complete (this file):** locked criteria, excluded period structure, universe, class.
3. **Grids locked (Section 9) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed:** a runner analogous to `run_benchmark_aware_sector_etf_suite.py` but for the `fx_real/` universe and the class above, at 1 bps costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only.
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the locked held-out period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family) must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | Fixtures to be real-sourced, sha256-pinned in `PROVENANCE_FX_REAL.json` |
| No reuse of any previously tested universe data | New `fx_real/` subdirectory only; old data not imported |
| Held-out period excluded & clean | Selected from real FX fixtures; not overlapping any used period; verified before evaluation |
| `panel_warmup=False` default | Test configs must not override unless per-class justified and documented |
| Honest NOT SUPPORTED | No parameter tuning after seeing results; grids fixed in Section 9 |
| All regression guards pass | Runner must execute full regression suite before new evaluation |
| No evaluation before pre-registration + fixtures | This file + committed fixtures must exist before any test runs |
| Costs: 1 bps per notional | Explicitly implemented in the V7 test configurations |

---

## 8. Success Criteria for This Pre-Registration

- [ ] `NEXT_DIRECTION_PREREGISTRATION_V7.md` exists with this content (one chosen direction, exact criteria, excluded-period structure, costs/pricing/benchmark stated).
- [ ] Real FX fixtures committed with `PROVENANCE_FX_REAL.json` documenting real source, date range, sha256 pins, survivorship handling, and the held-out period. **(GATED — offline blocked)**
- [ ] Per-class parameter grid locked (Section 9) before any evaluation. **(GATED)**
- [ ] All existing regression guards still pass.
- [ ] No evaluation code executed for the FX universe before fixtures committed and held-out verified clean (gate honored).

---

## 9. Appendices (Locked Before Evaluation)

### Appendix A: FX Carry + Mean-Reversion Parameter Grid (values TBD from fixtures)

Grid values to be set from acquired fixtures and locked before evaluation. Placeholder structure:

```python
PARAM_GRID = {
    "carry_lookback": [21, 63, 126],
    "zscore_lookback": [20, 60],
    "zscore_entry": [1.0, 2.0],
    "zscore_exit": [0.0, 0.5],
    "risk_free_rate": [0.0],
}
```

*Notes: numeric entries are placeholders; final values depend on fixture frequency and carry availability and must be locked pre-evaluation. No tuning after seeing results.*

---

## 10. Sign-Off

This pre-registration is complete when all sections above are filled, fixtures are committed, grids are locked, and regression guards pass. No evaluation may proceed until then.

**Prepared by:** Session executing the handoff in `V6_COMPLETION_RECORD.md` / `HANDOFF_SESSION_NEXT.md`.
**Status:** PRE-REGISTRATION DRAFT — METHODOLOGICAL FRAMEWORK LOCKED; FIXTURE ACQUISITION AND HELD-OUT SELECTION GATED (offline, no clean held-out on committed fixtures).

---

## One precise next task (for the next agent)

**Obtain real-market FX spot fixtures, commit them with `PROVENANCE_FX_REAL.json`, select and verify a clean held-out period not overlapping any used period, lock the Section 9 grid, confirm all regression guards pass, then execute the Section 6 protocol.** Until fixtures are committed, no evaluation may run. Relevant evidence: `V6_COMPLETION_RECORD.md`, `NEXT_DIRECTION_PREREGISTRATION_V6.md`, `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12, `HANDOFF_SESSION_NEXT.md`. Constraints: offline-committed-fixtures-only for any code that runs; no weakening of multiplicity/cost criteria; verdicts must remain honest NOT SUPPORTED unless all four criteria genuinely pass; do not commit unless explicitly asked.
