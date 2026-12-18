# Next Methodological Direction — Pre-Registration: Commodity Fixed-Selection Diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 / §10 ("a pre-registered fixed-selection diagnostic is the next task")
**Chronology:** Authored before any measurement; grid, criteria, arms, and falsification rules locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The cross-asset borrow/cost audit (`AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`) executed its locked grid exactly and is reproducible (determinism verified, 0 non-timing diffs on a second run). No locked result will be altered.

The audit found one methodological anomaly: **commodity fails criterion 1** (Sharpe rises −0.2834 → −0.2751 at the 0.00 → 0.01 borrow/funding step) while total return declines (−0.1134 → −0.1271). Commodity is also the only asset class whose walk-forward parameter selection changes across cost levels: fold index 3 switches from lookback 126 (frictionless) to lookback 63 at ≥0.01, exactly at the uptick step.

This is a strong candidate mechanism, not proof. This pre-registration isolates the question: **is the commodity c1 failure selection-induced (parameter selection responding to cost) or a genuine finite-sample/cost-model effect?**

No profitability claim is made. The diagnostic measures whether the non-monotonicity survives when selection is frozen.

---

## 1. Chosen Direction

**Fixed-selection diagnostic on committed commodity fixtures only.**

- **In-scope asset class:** commodities (`commodity_real/`, committed real fixtures only — DBA, DBC, GLD, SLV, UNG, USO; no synthetic, no live network).
- **Out of scope:** all other asset classes; crypto is out of scope per the chain (chronology-locked funding-rate limitation).
- **Strategy class:** time_series_momentum, `allow_short=True` (same as the locked audit, comparable).
- **Pricing/cost convention:** `panel_pricing="book"`, book-based transaction costs charged on gross turnover, borrow on short legs, funding on gross exposure > 1x (inert here: gross_book never exceeds 1x in the locked audit). 3 bps round-trip base (2 bps commission + 1 bps slippage).
- **Benchmark:** equal-weight buy-and-hold of the committed commodity fixtures over the common OOS window.
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), `panel_warmup=False` (pre-registered default), `apply_deflation=True`, `validate_pit=True`, `QUANT_ALLOW_HELDOUT` unset (full committed history; no held-out carve-out).
- **Cost sweep (locked levels, identical to the audit):** `borrow_cost = funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals).
- **Lookback grid (locked):** `[63, 126, 252]`, `allow_short=[True]`.

---

## 2. Arms (fixed before measurement)

Two arms run on the same committed commodity fixtures at the same locked cost levels:

| Arm | Lookback grid per fold | Purpose |
|-----|------------------------|---------|
| **A** — frictionless selection (baseline replication) | `{lookback: [63, 126, 252], allow_short: [True]}` | Replicates the locked audit grid on commodity alone; confirms fold 3 = lookback 126 at 0.00 and lookback 63 at ≥0.01 on the committed fixtures. |
| **B** — frozen frictionless selection (the diagnostic) | `{lookback: [126], allow_short: [True]}` | All folds frozen at the frictionless lookback 126 at every cost level. No parameter selection can respond to cost. |

Arm B is the "freeze the frictionless selection" option named in `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §10. It is stricter than holding only fold 3 at 126: it removes *all* selection response to cost, so any residual non-monotonicity cannot be blamed on the selection mechanism.

The lookback=126 choice is the frictionless selection for fold 3 (and folds 2–7) per the audit's `selection_diagnostics`; folds 0–1 selected 63 at frictionless but are also frozen to 126 in Arm B for a clean, single-parameter comparison.

No level, lookback, arm, cost convention, fixture, threshold, pin, or CLI default may be added, removed, or changed after seeing any measurement.

---

## 3. Pre-Registered Evaluation Criteria

All criteria reported honestly for every arm and level. No criterion may be cherry-picked as evidence of an edge. No profitability claim is made regardless of results.

| # | Criterion | Threshold |
|---|-----------|-----------|
| D1 | Directional claim: net OOS Sharpe decreases at every adjacent cost step | Strict monotonic down at every adjacent level pair |
| D2 | Directional claim: net OOS total return decreases at every adjacent cost step | Strict monotonic down at every adjacent level pair |
| S3 | OOS Sharpe > 0 at the frictionless (0.00) level | Reported pass/fail |
| S4 | Deflated Sharpe Ratio p-value < 0.10 at every level | Reported pass/fail |
| S5 | Benchmark alpha p-value < 0.05 at every level | Reported pass/fail |

**Falsification rules (locked before measurement):**

- **F1 (selection-induced):** If under Arm B the 0.00 → 0.01 Sharpe uptick *disappears* (Sharpe monotonically decreases across all adjacent pairs at every level), the commodity c1 failure in the locked audit is classified **selection-induced**. The locked c1 FAIL is annotated as selection-induced; the locked historical results are NOT rewritten.
- **F2 (genuine effect):** If under Arm B the 0.00 → 0.01 Sharpe uptick *persists* (Sharpe rises at 0.00 → 0.01 while selection is frozen), it is classified a **genuine finite-sample/cost-model effect** and warrants a separate investigation.
- **F3 (sanity):** Adjacent pairs 0.01 → 0.03 and 0.03 → 0.05 should still decline under both arms (they declined in the locked audit). A reversal here under Arm B would indicate the freeze itself altered the economics and is reported as a limitation, not treated as new evidence.

The classification is F1 or F2, not both. Criteria S3–S5 are sensitivity context only; no class passes c4/c5 in the locked audit, and this diagnostic does not seek to change that.

---

## 4. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any fixed-selection measurement. The grid, criteria, arms, and falsification rules are adopted from `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 and §10; no number is tuned to any fixed-selection measurement. The locked audit results (including commodity's −0.2834 → −0.2751 uptick) are treated as the pre-existing baseline and are not re-derived as claims here.

---

## 5. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data.
- No V65; do not extend the falsification evaluation chain (64/64 unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto out of scope.
- Real data only for evaluations; no profitability claim.
- All regression guards remain green; do not commit unless explicitly asked.
- The locked audit grid, report, and JSON are not modified; this diagnostic is a separate artifact.

---

## 6. Deliverable

1. This pre-registration (`NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md`), with its sha256 recorded in the diagnostic artifact.
2. A fixed-selection results table (arm × borrow/funding level × OOS Sharpe × total return × DSR p-value × alpha p-value × best-lookback-per-period), produced only after this pre-registration is locked.
3. An honest classification: **selection-induced** (F1) or **genuine cost-model effect** (F2), with the supporting table and a statement of what is and is not concluded.
4. A new results artifact (e.g., `results/commodity_fixed_selection.json`) and a short outcome note; the locked audit results remain untouched.

(End of file)
