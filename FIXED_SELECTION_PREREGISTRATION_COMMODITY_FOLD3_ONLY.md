# Pre-Registration: Commodity Fold-3-Only Fixed-Selection Diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-26
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `FIXED_SELECTION_ALL_CLASSES.md` follow-up #1
**Chronology:** Authored before any measurement of this variant. Grid, criteria, fixtures, and the fold-3-only construction are locked here and are not tuned to any result of this variant.

---

## 0. Why this variant exists

The canonical fixed-selection diagnostic (`audit_commodity_fixed_selection.py`, results `results/commodity_fixed_selection_fold3.json`) holds every commodity fold at its frictionless (0.00) lookback while sweeping borrow/funding cost at `{0.00, 0.01, 0.03, 0.05}`. Its fixed sequence is −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295, strictly decreasing, so the 0.00 → 0.01 Sharpe uptick disappears and commodity's locked criterion-1 failure is classified selection-induced.

Because folds 0–1 and 2–7 are selection-stable across cost levels in the locked grid (only fold 3 switches, 126 → 63 at ≥ 0.01), freezing all folds is numerically dominated by the fold-3 freeze. This variant isolates fold 3 alone: periods 0,1,2,4,5,6,7 use free selection; period 3 is fixed at lookback 126 at every level. It directly tests whether the fold-3 switch is sufficient to remove the uptick, or whether freezing all periods is required.

This is a diagnostic sensitivity, not a SUPPORTED/NOT SUPPORTED profitability evaluation; no profitability claim is made. It does not alter the locked audit grid, the canonical pre-registration, or any historical result.

---

## 1. Chosen direction

**Fold-3-only frozen selection on committed commodity fixtures only.**

- **In-scope asset class:** commodities (`commodity_real/`, 6 committed symbols: DBA, DBC, GLD, SLV, UNG, USO) only.
- **Out of scope:** all other asset classes; crypto (chronology-locked); no synthetic or live data.
- **Strategy class:** `time_series_momentum`, `allow_short=True` (same as the audit).
- **Pricing/cost convention:** `panel_pricing="book"`, 3 bps round-trip (2 bps commission + 1 bps slippage), borrow == funding at each swept level, borrow charged on short legs, funding on gross exposure above 1x.
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
- **Benchmark:** equal-weight buy-and-hold of the committed commodity fixtures over the common OOS window.
- **Held-out carve-out:** none (locked full-history grid, `held_out_start: null`), matching the audit.

**Fold-3-only construction:** at each cost level, run free selection over the full lookback grid `[63, 126, 252]` for every period except period 3, which is pinned to `{"lookback": 126, "allow_short": True}` at every level. Periods 0,1,2,4,5,6,7 remain freely selected and must reproduce the frictionless selection at every level (selection-stability precondition, asserted by the runner).

---

## 2. Pre-registered falsification criteria

All criteria are reported honestly for every level. No criterion may be cherry-picked as evidence of an edge. **No profitability claim is made regardless of results.**

| # | Falsification criterion | Threshold / decision rule |
|---|-------------------------|---------------------------|
| F1 | Fold-3-only fixed-selection net OOS Sharpe decreases at every adjacent cost step (0.00 → 0.01 → 0.03 → 0.05) | Strict monotonic down; PASS/FAIL |
| F2 | Fold-3-only fixed-selection net OOS total return decreases at every adjacent cost step | Strict monotonic down; PASS/FAIL |
| F3 | The 0.00 → 0.01 Sharpe uptick disappears under fold-3-only fixed selection | fixed_sharpe[0.01] ≤ fixed_sharpe[0.00]; PASS/FAIL (non-strict; equality counts as no uptick) |
| F4 | The remaining adjacent pairs still decline under fold-3-only fixed selection | fixed_sharpe[0.01] ≥ fixed_sharpe[0.03] ≥ fixed_sharpe[0.05]; strict; PASS/FAIL |
| F5 | Fold-3-only fixed-selection c1 (directional Sharpe degradation) PASSes | F1 == PASS; PASS/FAIL |
| F6 | Deflated Sharpe p-value ≥ 0.10 at every fold-3-only fixed-selection level | reported pass/fail (sensitivity context) |
| F7 | Benchmark alpha p-value ≥ 0.05 at every fold-3-only fixed-selection level | reported pass/fail (sensitivity context) |

**Classification rule:**
- If F3 == PASS (uptick disappears) **and** F1/F2/F4/F5 all PASS → classify as **selection-induced**, fold-3-only sufficient.
- Otherwise → classify as **genuine-finite-sample-or-cost-model**, fold-3-only not sufficient on its own.
- F5 is the operational criterion-1 analogue under fold-3-only fixed selection; F1/F2 mirror audit criteria 1/2.

The strengthened classification requires F1/F2/F3/F4/F5 together, so a tie cannot yield "selection-induced".

---

## 3. Locked parameter grid (fixed before measurement)

| Item | Locked value |
|---|---|
| Asset class | commodity (`commodity_real/`) |
| Symbols | DBA, DBC, GLD, SLV, UNG, USO (6 committed fixtures) |
| Strategy | `time_series_momentum`, `allow_short=True` |
| Lookback grid (normal selection) | `[63, 126, 252]` |
| Fixed selection (fold-3-only) | period 3 pinned to lookback 126 at every level; periods 0,1,2,4,5,6,7 freely selected |
| Cost levels | `borrow_cost = funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals) |
| Protocol | Train 24 / test 12 / step 12 months |
| Pricing | `panel_pricing="book"` |
| Base costs | commission 0.0002, slippage 0.0001 (3 bps round-trip) |
| Deflation / PIT | `apply_deflation=True`, `validate_pit=True` |
| Panel warmup | `panel_warmup=False` |
| Held-out | none (`held_out_start: null`) |

The grid, cost levels, lookback grid, fixed-selection map, and criteria are locked here. No level, lookback, fixture, period, or selection may be added, removed, or changed after seeing any result of this variant.

---

## 4. Constraints (unchanged from the chain and audit)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data.
- No V-number; this diagnostic does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto is out of scope.
- Real data only; no profitability claim.
- Do not alter `audit_commodity_fixed_selection.py`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `results/commodity_fixed_selection_fold3.json`, `audit_cross_asset_borrow_cost_realism.py`, or `results/cross_asset_borrow_cost_realism.json`. This variant is recorded as new pre-registration/runner/artifact files only.
- No commits unless explicitly asked.

---

## 5. Deliverables

1. This pre-registration (`FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md`), authored before measurement.
2. Runner `audit_commodity_fold3_only.py` and results JSON artifact `results/commodity_fixed_selection_fold3_only.json` (deterministic, timing-excluded).
3. Evidence whether fold-3-only freezing reproduces the canonical all-period-fixed sequence (−0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295) within 1e-9, plus the honest classification.
4. Regression guard `skills/quantitative-backtesting/tests/test_commodity_fold3_only_strict_monotonic_guard.py` pinning this pre-registration, the runner, and the artifact.
5. A session handoff for the next agent.

---

## 6. Approaches already avoided (do not repeat)

- Do not re-run the canonical all-period-fixed grid and call it new evidence; it is deterministic and already recorded.
- Do not "fix" the commodity non-monotonicity by changing the locked grid, thresholds, or selection after seeing results; that violates the locking rule.
- Do not edit the canonical runner, its pre-registration, or its results JSON; record this variant as new files only.
- Do not treat fold-3-only equivalence as proven without the within-1e-9 numerical check and the selection-stability precondition assertions.

(End of file)
