# Next Research Direction v57 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Reports:** `V56_COMPLETION_RECORD.md`

---

## 0. Why this direction is genuinely distinct

V1–V56 complete, 56/56 NOT SUPPORTED. This V57 opens the `sector_etf` universe on the **dual_momentum** hypothesis class:

- **Universe:** 9 committed real US sector SPDR ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) — committed fixtures in `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`, provenance in `PROVENANCE_SECTOR_ETF.json`.
- **New hypothesis class for this universe:** Dual momentum — each period rank names by trailing relative strength, go long the top `long_quantile` (recent winners) only if the absolute momentum (trailing return) is positive, else move to cash; monthly rebalance. Tests dual (relative + absolute) momentum as the return source — distinct from cross-sectional mean reversion (V56, long losers/short winners), cross-sectional momentum (V54, long top/short bottom by return), time-series momentum (V47), SMA crossover (V48), and cross-sectional low-volatility (V55) already closed here.

Differs from all 56 prior directions on at least one axis:
- vs. V56 (sector_etf + cross_sectional_mean_reversion): same universe, different hypothesis class (dual momentum = long winners with absolute filter ≠ mean reversion = long losers/short winners).
- vs. V54 (sector_etf + cross_sectional_momentum): same universe, different hypothesis class (absolute-momentum filter + long-only ≠ long/short cross-sectional).
- vs. V47/V48/V55: same universe, different hypothesis class.
- vs. all closed pairs on other universes: different universe.

Does **not** re-test any closed pair. V33 pre-registered `sector_etf + dual_momentum` and the benchmark-aware walk-forward test `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` implements it with held-out enforcement, `panel_warmup=False`, locked grid, and pinned metrics, but it was never folded into the V46–V56 falsification chain (no completion record, never added to the closed list). V57 folds it in, following the same precedent V55 used for `sector_etf + cross_sectional_low_volatility` (V31 pre-registered, folded in as V55) and V56 for `sector_etf + cross_sectional_mean_reversion`.

---

## 1. Chosen Direction

**Real-market US sector SPDR ETF universe testing a dual-momentum hypothesis class under a fresh pre-registration.**

- Universe: 9 real US sector ETFs (see Section 4).
- Hypothesis class: dual momentum — each period rank names by trailing relative strength, go long the top `long_quantile` (recent winners) equal-weighted only when absolute momentum (trailing return) is positive, else move to cash; monthly rebalance. Net long-only (or cash) book; priced at book (`panel_pricing="book"`).
- Benchmark: equal-weight buy-and-hold of the 9 sector ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for a **SUPPORTED** verdict. Any failure → honest **NOT SUPPORTED**.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 |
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
- This held-out is **genuinely clean for this hypothesis class**: per `PROVENANCE_SECTOR_ETF.json` and V47/V48/V54/V55/V56, 2024-01-01 to 2025-12-31 was excluded from all prior sector_etf walk-forward windows and was not evaluated. It remains unused for this new class.

---

## 4. Universe Specification (COMMITTED — fixtures already acquired and verified)

**COMMITTED.** Real sector ETF fixtures already committed at `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json` (real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented). No new fetch is required; this section is locked from the committed fixtures.

**Source:** Yahoo Finance chart API (v8/finance/chart), fetch timestamp 2026-12-06.
**Symbols (9), all with identical 2015-01-02 to 2025-12-30 date index (2765 business days):** XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY.

XLRE and XLC are excluded to keep a common 2015-2025 panel with no partial-history survivorship artifacts. All 9 sector funds have continuous listings over 2015-2025; no delisting bias. Prices are Yahoo close (no dividend adjustment), consistent with the committed root real-equity fixtures.

**Commit location:** `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/` with `PROVENANCE_SECTOR_ETF.json`.

**Gating prerequisite SATISFIED:** real sector ETF fixtures committed + common index + held-out verified clean (V47/V48/V54/V55/V56) before any evaluation runs.

---

## 5. Hypothesis Class (pre-registered, 1 class)

**Dual Momentum** — each period, rank names by trailing relative strength, go long the top `long_quantile` (recent winners) equal-weighted only when absolute momentum (trailing return) is positive, else move to cash; monthly rebalance. Net long-only (or cash) book. Tests whether dual (relative + absolute) momentum across sector ETFs beats equal-weight buy-and-hold net of 3 bps round-trip costs and multiple-testing/benchmark-alpha correction.

This is distinct from cross-sectional mean reversion (V56, long losers/short winners), cross-sectional momentum (V54, long top/short bottom by return), time-series momentum (V47), SMA crossover (V48), and cross-sectional low-volatility (V55). The class has its own fixed parameter grid (Section 8). No parameter tuning after seeing results.

---

## 6. Testing Protocol

1. **Fixtures committed (GATED):** 9 real sector ETF CSVs + `PROVENANCE_SECTOR_ETF.json` in `sector_etf/`. Synthetic universes and all other real universes untouched.
2. **Pre-registration complete (this file).**
3. **Grid locked (Section 8) before any evaluation.**
4. **Walk-forward benchmark-aware suite executed** at 3 bps round-trip costs, book pricing, `panel_warmup=False`, Protocol C 24/12/12. Offline, committed fixtures only; no live network at evaluation time. Execution artifact: `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` (implements this pre-registration: held-out exclusion enforced in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`).
5. **Consolidated verdict table produced:** one row, all four criteria.
6. **Held-out evaluation:** only if the class achieves SUPPORTED in walk-forward, run a genuinely held-out evaluation on the Section 3 excluded period with the same criteria. (Pre-registered: do NOT run held-out unless SUPPORTED in walk-forward.)
7. **Regression guards:** all existing regression guards must still pass before the new evaluation runs.

---

## 7. Constraints & Guardrails

| Constraint | Enforcement |
|------------|-------------|
| Real data only; no synthetic fixtures in this direction | `sector_etf/` fixtures are Yahoo-sourced, sha256-pinned in `PROVENANCE_SECTOR_ETF.json` |
| No reuse of any previously tested universe/class pair | `sector_etf/` only; this direction tests dual_momentum, differing on the class axis from V56 (cross_sectional_mean_reversion), V54 (cross_sectional_momentum), V55 (cross_sectional_low_volatility), V47 (time_series_momentum), V48 (sma_crossover) on this universe |
| Held-out 2024-2025 excluded & clean | Verified excluded in V47/V48/V54/V55/V56; not evaluated; clean for this new class |
| `panel_warmup=False` default | Test config does not override unless justified and documented |
| Honest NOT SUPPORTED | Grid fixed in Section 8; no tuning after seeing results |
| All regression guards pass | Runner executes full regression suite before new evaluation |
| Costs: 3 bps per notional | Explicitly implemented in the test configuration |
| Not momentum / not SMA crossover / not low-volatility / not mean reversion | Class is dual momentum (relative + absolute filter), distinct from V47/V48/V54/V55/V56 |
| Carry not viable | sector_etf fixtures have no `annualized_carry` column — `sector_etf + carry` not assessed |

---

## 8. Parameter Grid (LOCKED)

**Locked before any evaluation; no parameter may be added or changed after results are seen.**

```python
PARAM_GRID = {
    "lookback": [63, 126, 252],        # trailing N-day relative-strength window per asset
    "long_quantile": [0.3],            # fraction of names held long (recent winners)
    "rebalance_freq": ["M"],            # monthly rebalance (single value; does not multiply the trial count)
}
```

Notes: 3 lookbacks × 1 long_quantile = 3 combinations per walk-forward period for DSR correction; 6 Protocol C periods yield the pooled OOS record driving the DSR correction. `risk_free_rate=0.0` fixed annualized (untuned hyperparameter, not in the grid). `rebalance_freq` is a single value and does not multiply the trial count. Absolute-momentum filter is fixed (positive trailing return) and is not a tuned parameter.

---

## 9. Data-Specific Fields (LOCKED AT FIXTURE ACQUISITION)

**Complete — all fields locked from the committed V6/V47/V48/V54/V55/V56 fixtures.**

- **Exact common date range:** 2015-01-02 to 2025-12-30 (2765 business days).
- **Common rows per symbol:** 2765 (identical date index across all 9 symbols).
- **SHA256 pins:** Recorded in `PROVENANCE_SECTOR_ETF.json` for each fixture.
- **Common full-history date index:** Verified — all 9 symbols share an identical 2765-date index (2015-01-02..2025-12-30).
- **Held-out verification evidence:** Final 24 calendar months (2024-01-01 to 2025-12-31) excluded from all walk-forward windows; clean and unused (V47/V48/V54/V55/V56 verified excluded, not evaluated).
- **Survivorship handling:** All 9 sector ETFs included; XLRE and XLC excluded; no delisting bias; common panel is availability artifact only.
- **Provenance file:** `PROVENANCE_SECTOR_ETF.json`.
- **Carry column:** absent — `sector_etf + carry` not viable; not part of V57.

---

## 10. Next Steps (for implementation)

1. ~~Fetch real sector ETF fixtures~~ **DONE** (V6 committed; `PROVENANCE_SECTOR_ETF.json` sha256-pinned).
2. ~~Verify common index, sha256 pins, held-out cleanliness~~ **DONE** (V6/V47/V48/V54/V55/V56).
3. Fill Section 9 data-specific fields; lock grid (Section 8). **DONE**
4. **Execute** the benchmark-aware walk-forward test `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py` following the V24–V56 cadence (held-out enforced in code; `panel_warmup=False`; locked grid; pinned `_EXPECTED`).
5. Produce consolidated verdict table (4 criteria); honest NOT SUPPORTED unless all pass.
6. If SUPPORTED, run held-out evaluation on the excluded 2024-01-01..2025-12-31 period.
7. Confirm all regression guards pass before/after evaluation.

---

## Sign-Off

This pre-registration is complete when all sections above are filled and fixtures are committed. No evaluation may proceed until the regression guards pass and the Section 6 protocol is run.

**Prepared by:** Automated session executing the handoff in `V56_COMPLETION_RECORD.md` Section 10.
**Status:** PRE-REGISTRATION COMPLETE — REAL FIXTURES COMMITTED & VERIFIED, HELD-OUT CLEAN, UNIVERSE & CRITERIA LOCKED, GRID LOCKED.
