# Pre-Registration: Commodity Fixed-Selection Diagnostic (fold 3 held at lookback 126)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-19
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `HANDOFF_SESSION_CURRENT.md` / `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6, §10 (next task)
**Chronology:** Authored before any measurement of this diagnostic. Grid, criteria, and fixtures are locked here and are not tuned to any result of this diagnostic.

---

## 0. Why this diagnostic exists

The cross-asset borrow/cost realism audit (`AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`) found that commodity is the only class failing criterion 1 (directional Sharpe degradation). The failure is isolated to the 0.00 → 0.01 step (Sharpe rises −0.2834 → −0.2751 while total return falls −0.1134 → −0.1271).

The audit's JSON shows commodity is the only class with cost-level parameter-selection changes: fold index 3 switches from lookback 126 (frictionless) to lookback 63 at every level ≥ 0.01, and the switch coincides exactly with the 0.00 → 0.01 Sharpe uptick. All other folds and all other classes are selection-stable across cost levels.

This is a strong candidate mechanism, not proof. The audit did not pre-register a fixed-selection diagnostic, and the locked grid must not be altered after seeing results. This pre-registration scopes a separate, pre-registered diagnostic that isolates fold 3.

---

## 1. Chosen direction

**Fixed-selection diagnostic on committed commodity fixtures only.**

Hold every commodity fold's selected lookback at its frictionless (0.00) value while sweeping borrow/funding cost at the locked levels. The frictionless selection for commodity is:

- folds 0–1: lookback 63
- folds 2–7: lookback 126

Equivalently, fold 3 (the only fold that changes) is held at lookback 126 at every cost level; all other folds already equal their frictionless selection at every level in the locked grid, so freezing the full frictionless selection changes only fold 3 at levels ≥ 0.01.

This isolates the cost effect from any cost-induced parameter-selection change. If the 0.00 → 0.01 Sharpe uptick disappears under fixed selection, the c1 failure is selection-induced. If it persists, it is a genuine finite-sample/cost-model effect.

- **In-scope asset class:** commodities (`commodity_real/`, 6 committed symbols: DBA, DBC, GLD, SLV, UNG, USO) only.
- **Out of scope:** all other asset classes; crypto (chronology-locked); no synthetic or live data.
- **Strategy class:** `time_series_momentum`, `allow_short=True` (same as the audit).
- **Pricing/cost convention:** `panel_pricing="book"`, 3 bps round-trip (2 bps commission + 1 bps slippage), borrow == funding at each swept level, borrow charged on short legs, funding on gross exposure above 1x (inert for this grid since gross_book never exceeds 1x).
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
- **Benchmark:** equal-weight buy-and-hold of the committed commodity fixtures over the common OOS window.
- **Held-out carve-out:** none (locked full-history grid, `held_out_start: null`), matching the audit.

---

## 2. Pre-registered falsification criteria

All criteria are reported honestly for every level. No criterion may be cherry-picked as evidence of an edge. **No profitability claim is made regardless of results.**

| # | Falsification criterion | Threshold / decision rule |
|---|-------------------------|---------------------------|
| F1 | Fixed-selection net OOS Sharpe decreases at every adjacent cost step (0.00 → 0.01 → 0.03 → 0.05) | Strict monotonic down; PASS/FAIL |
| F2 | Fixed-selection net OOS total return decreases at every adjacent cost step | Strict monotonic down; PASS/FAIL |
| F3 | The 0.00 → 0.01 Sharpe uptick disappears under fixed selection | fixed_sharpe[0.01] ≤ fixed_sharpe[0.00]; PASS/FAIL |
| F4 | The remaining adjacent pairs still decline under fixed selection | fixed_sharpe[0.01] ≥ fixed_sharpe[0.03] ≥ fixed_sharpe[0.05]; PASS/FAIL |
| F5 | Fixed-selection c1 (directional Sharpe degradation) PASSes | F1 == PASS; PASS/FAIL |
| F6 | Deflated Sharpe p-value ≥ 0.10 at every fixed-selection level | reported pass/fail (sensitivity context) |
| F7 | Benchmark alpha p-value ≥ 0.05 at every fixed-selection level | reported pass/fail (sensitivity context) |

**Classification rule:**
- If F3 == PASS (uptick disappears) → classify the locked-audit c1 FAIL as **selection-induced**. Annotate without rewriting the locked historical results.
- If F3 == FAIL (uptick persists under fixed selection) → classify as a **genuine finite-sample/cost-model effect**, warranting separate investigation.
- F5 is the operational criterion-1 analogue under fixed selection; F1/F2 mirror audit criteria 1/2.

---

## 3. Locked parameter grid (fixed before measurement)

| Item | Locked value |
|---|---|
| Asset class | commodity (`commodity_real/`) |
| Symbols | DBA, DBC, GLD, SLV, UNG, USO (6 committed fixtures) |
| Strategy | `time_series_momentum`, `allow_short=True` |
| Lookback grid (normal selection) | `[63, 126, 252]` |
| Fixed selection (frozen at frictionless) | folds 0–1 = 63; folds 2–7 = 126 (fold 3 held at 126 at every level) |
| Cost levels | `borrow_cost = funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals) |
| Protocol | Train 24 / test 12 / step 12 months |
| Pricing | `panel_pricing="book"` |
| Base costs | commission 0.0002, slippage 0.0001 (3 bps round-trip) |
| Deflation / PIT | `apply_deflation=True`, `validate_pit=True` |
| Panel warmup | `panel_warmup=False` |
| Held-out | none (`held_out_start: null`) |

The grid, cost levels, lookback grid, and fixed-selection map are locked here. No level, lookback, fixture, or selection may be added, removed, or changed after seeing any result of this diagnostic.

---

## 4. Constraints (unchanged from the chain and audit)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data.
- No V65; this diagnostic does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto is out of scope.
- Real data only; no profitability claim.
- Do not alter the locked audit grid (`audit_cross_asset_borrow_cost_realism.py`) or `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` historical results. If this diagnostic is material, record it as a new pre-registration/artifact rather than editing the locked results.
- No commits unless explicitly asked.

---

## 5. Deliverables

1. This pre-registration (`FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`), authored before measurement.
2. A fixed-selection results table (borrow/funding level × fixed-selection Sharpe × total return × DSR p-value × alpha p-value × verdict), alongside the locked-grid baseline for comparison.
3. An honest classification: selection-induced c1 failure vs genuine finite-sample/cost-model effect, with evidence.
4. A results JSON artifact (deterministic, timing-excluded) and a session handoff for the next agent.

---

## 6. Approaches already avoided (do not repeat)

- Do not re-run the identical 24-run locked grid and call it new evidence; it is deterministic and already recorded.
- Do not "fix" the commodity non-monotonicity by changing the locked grid, thresholds, or selection after seeing results; that would violate the pre-registration's locking rule.
- Do not treat the commodity selection coincidence as proven causation; this fixed-selection diagnostic is required.
- Do not modify `audit_cross_asset_borrow_cost_realism.py`, its locked grid, or `results/cross_asset_borrow_cost_realism.json`.

(End of file)
