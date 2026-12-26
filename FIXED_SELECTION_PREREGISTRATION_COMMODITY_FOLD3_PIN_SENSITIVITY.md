# Pre-Registration: Commodity Fold-3 Pin-Sensitivity Diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-26
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md`, `FIXED_SELECTION_ALL_CLASSES.md` follow-up #2
**Chronology:** Authored before any measurement of this variant. Grid, criteria, fixtures, pins, and construction are locked here and are not tuned to any result of this variant.

---

## 0. Why this variant exists

The fold-3-only fixed-selection diagnostic (`audit_commodity_fold3_only.py`, results `results/commodity_fixed_selection_fold3_only.json`) freezes only fold 3 at its frictionless lookback 126 while periods 0,1,2,4,5,6,7 remain freely selected. Its fixed sequence exactly matches the canonical all-period-fixed sequence (−0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295) within 1e-9, so the 0.00 → 0.01 Sharpe uptick disappears under fold-3-only fixed selection and commodity's locked criterion-1 failure is classified selection-induced.

That result shows fold-3-only freezing is *sufficient* to remove the uptick, but it does not isolate *why*. Two hypotheses are open:

1. **Causal-switch hypothesis:** the uptick is caused specifically by fold 3 switching from 126 (at 0.00) to 63 (at ≥ 0.01). Pinning fold 3 at 63 (the ≥ 0.01 selection) at every level should reproduce the uptick even at 0.00.
2. **Frictionless-pin hypothesis:** pinning fold 3 at any non-63 lookback (e.g. 126 frictionless, or 252) removes the uptick; 126 is not special.

This variant pins fold 3 at 63, 126, and 252 (one pin per variant), with all other periods freely selected, to test which fold-3 pin removes the uptick. It is a diagnostic sensitivity, not a SUPPORTED/NOT SUPPORTED profitability evaluation; no profitability claim is made. It does not alter the locked audit grid, the canonical pre-registration, the fold-3-only pre-registration, or any historical result.

---

## 1. Chosen direction

**Commodity fold-3 pin-sensitivity on committed commodity fixtures only.**

- **In-scope asset class:** commodities (`commodity_real/`, 6 committed symbols: DBA, DBC, GLD, SLV, UNG, USO) only.
- **Out of scope:** all other asset classes; crypto (chronology-locked); no synthetic or live data.
- **Strategy class:** `time_series_momentum`, `allow_short=True` (same as the audit).
- **Pricing/cost convention:** `panel_pricing="book"`, 3 bps round-trip (2 bps commission + 1 bps slippage), borrow == funding at each swept level, borrow charged on short legs, funding on gross exposure above 1x.
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
- **Benchmark:** equal-weight buy-and-hold of the committed commodity fixtures over the common OOS window.
- **Held-out carve-out:** none (locked full-history grid, `held_out_start: null`), matching the audit.

**Pin-sensitivity construction:** at each cost level, run free selection over the full lookback grid `[63, 126, 252]` for every period except period 3, which is pinned to `{"lookback": PIN, "allow_short": True}` at every level, where PIN ∈ {63, 126, 252}. One variant per pin. Periods 0,1,2,4,5,6,7 remain freely selected and must reproduce the frictionless selection at every level (selection-stability precondition, asserted by the runner). The freely selected (normal) rows must reproduce the locked audit pattern (fold 3 = 126 at 0.00 → 63 at ≥ 0.01) within 1e-9.

The three variants are:
- **pin 63:** fold 3 pinned to lookback 63 at every level.
- **pin 126:** fold 3 pinned to lookback 126 at every level (frictionless pin; identical construction to `audit_commodity_fold3_only.py`; internal consistency check).
- **pin 252:** fold 3 pinned to lookback 252 at every level.

---

## 2. Pre-registered falsification criteria

All criteria are reported honestly for every level and every pin. No criterion may be cherry-picked as evidence of an edge. **No profitability claim is made regardless of results.**

For each pin P ∈ {63, 126, 252}, the fixed-selection rows are evaluated on:

| # | Falsification criterion (per pin) | Threshold / decision rule |
|---|-----------------------------------|---------------------------|
| F1 | Fixed-selection net OOS Sharpe decreases at every adjacent cost step (0.00 → 0.01 → 0.03 → 0.05) | Strict monotonic down; PASS/FAIL |
| F2 | Fixed-selection net OOS total return decreases at every adjacent cost step | Strict monotonic down; PASS/FAIL |
| F3 | The 0.00 → 0.01 Sharpe uptick disappears under this fold-3 pin | fixed_sharpe[0.01] ≤ fixed_sharpe[0.00]; PASS/FAIL (non-strict; equality counts as no uptick) |
| F4 | The remaining adjacent pairs still decline under this fold-3 pin | fixed_sharpe[0.01] ≥ fixed_sharpe[0.03] ≥ fixed_sharpe[0.05]; strict; PASS/FAIL |
| F5 | Fixed-selection c1 (directional Sharpe degradation) PASSes | F1 == PASS; PASS/FAIL |
| F6 | Deflated Sharpe p-value ≥ 0.10 at every fixed-selection level | reported pass/fail (sensitivity context) |
| F7 | Benchmark alpha p-value ≥ 0.05 at every fixed-selection level | reported pass/fail (sensitivity context) |

**Classification rule (per pin):**
- If F3 == PASS (uptick disappears) **and** F1/F2/F4/F5 all PASS → classify as **selection-induced**, this fold-3 pin sufficient to remove the uptick.
- Otherwise → classify as **genuine-finite-sample-or-cost-model**, this fold-3 pin not sufficient on its own.
- F5 is the operational criterion-1 analogue under fixed selection; F1/F2 mirror audit criteria 1/2.
- The strengthened classification requires F1/F2/F3/F4/F5 together, so a tie cannot yield "selection-induced".

**Internal consistency (registered):** the pin-126 fixed Sharpe sequence must equal the fold-3-only canonical all-period-fixed sequence (−0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295) within 1e-9, since pin 126 reproduces the fold-3-only construction.

**Registered interpretation:**
- pin 63 reproduces the uptick (F3 FAIL) → causal role of the 126 → 63 switch confirmed; the switch is what removes the uptick under fold-3-only.
- pin 126 removes the uptick (F3 PASS) → frictionless pin sufficient.
- pin 252 also removes the uptick (F3 PASS) → any non-63 pin suffices (less specific; 126 not uniquely special).
- pin 252 does NOT remove the uptick (F3 FAIL) → 126 is special relative to 252.

---

## 3. Locked parameter grid (fixed before measurement)

| Item | Locked value |
|---|---|
| Asset class | commodity (`commodity_real/`) |
| Symbols | DBA, DBC, GLD, SLV, UNG, USO (6 committed fixtures) |
| Strategy | `time_series_momentum`, `allow_short=True` |
| Lookback grid (normal selection) | `[63, 126, 252]` |
| Fold-3 pins evaluated | `63`, `126`, `252` (one variant per pin) |
| Fixed selection (per variant) | period 3 pinned to `{"lookback": PIN, "allow_short": True}` at every level; periods 0,1,2,4,5,6,7 freely selected |
| Cost levels | `borrow_cost = funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals) |
| Protocol | Train 24 / test 12 / step 12 months |
| Pricing | `panel_pricing="book"` |
| Base costs | commission 0.0002, slippage 0.0001 (3 bps round-trip) |
| Deflation / PIT | `apply_deflation=True`, `validate_pit=True` |
| Panel warmup | `panel_warmup=False` |
| Held-out | none (`held_out_start: null`) |

The grid, cost levels, lookback grid, pins, fixed-selection maps, and criteria are locked here. No level, lookback, fixture, period, pin, or selection may be added, removed, or changed after seeing any result of this variant.

---

## 4. Constraints (unchanged from the chain and audit)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data.
- No V-number; this diagnostic does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto is out of scope.
- Real data only; no profitability claim.
- Do not alter `audit_commodity_fixed_selection.py`, `audit_commodity_fold3_only.py`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md`, `results/commodity_fixed_selection_fold3.json`, `results/commodity_fixed_selection_fold3_only.json`, `audit_cross_asset_borrow_cost_realism.py`, or `results/cross_asset_borrow_cost_realism.json`. This variant is recorded as new pre-registration/runner/artifact files only.
- No commits unless explicitly asked.

---

## 5. Deliverables

1. This pre-registration (`FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md`), authored before measurement.
2. Runner `audit_commodity_fold3_pin_sensitivity.py` and results JSON artifact `results/commodity_fixed_selection_fold3_pin_sensitivity.json` (deterministic, timing-excluded).
3. Evidence, per pin {63, 126, 252}: fixed Sharpe/return sequences, F1–F7 criteria, classification, whether the uptick disappears, and the honest interpretation; plus the pin-126 within-1e-9 internal-consistency check against the fold-3-only canonical sequence.
4. Regression guard `skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py` pinning this pre-registration, the runner, and the artifact.
5. A session handoff for the next agent.

---

## 6. Approaches already avoided (do not repeat)

- Do not re-run the canonical all-period-fixed grid or the fold-3-only grid and call it new evidence; both are deterministic and already recorded.
- Do not "fix" the commodity non-monotonicity by changing the locked grid, thresholds, pins, or selection after seeing results; that violates the locking rule.
- Do not edit the canonical runner, its pre-registration, or its results JSON; record this variant as new files only.
- Do not treat a pin's interpretation as proven without the within-1e-9 numerical checks and the selection-stability precondition assertions.
- Do not run the full 2781-test gate (~2h deterministic blocker, deferred).

(End of file)
