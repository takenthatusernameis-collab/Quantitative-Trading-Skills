# Next Methodological Direction — Pre-Registration: Commodity Fixed-Selection Diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 and §10 ("the fixed-selection diagnostic is the next task")
**Chronology:** Authored before any measurement; grid, criteria, diagnostic construction, and classification rule locked here, not tuned to any result. The locked audit grid (`audit_cross_asset_borrow_cost_realism.py`) and its results (`results/cross_asset_borrow_cost_realism.json`) are NOT modified by this pre-registration or by its diagnostic.

---

## 0. Why this direction is genuinely distinct

The locked cross-asset borrow/cost audit found every class passes the directional claim (criteria 1 & 2) except **commodity**, which fails criterion 1 at the single **0.00 → 0.01** step: OOS Sharpe rises **−0.2834 → −0.2751** while total return falls (−0.1134 → −0.1271). The audit's JSON shows commodity is the **only** class with any cost-level parameter-selection change: fold index 3 switches from lookback **126** (frictionless selection) to lookback **63** at **≥ 0.01**, exactly at the uptick step. All other folds and all other classes are selection-stable across cost levels.

This is a strong candidate mechanism, **not proof**: the cost change altered the training objective enough to change one fold's selected lookback, and lookback 63's fold-3 out-of-sample return may have masked borrow-cost degradation. The audit did not pre-register a fixed-selection diagnostic, and changing the locked grid after seeing results would violate its locking rule. The correct next step is a separate pre-registration that isolates fold 3.

## 1. Chosen direction

**Fixed-selection diagnostic for commodity fold 3.** Hold fold 3 at its frictionless selection (lookback 126, `allow_short=True`) while sweeping borrow/funding cost at the locked levels on committed commodity fixtures only; all other folds select freely from the locked grid.

- **In scope:** commodity only (`commodity_real/`, 6 committed symbols: DBA, DBC, GLD, SLV, UNG, USO); `time_series_momentum`, `allow_short=True`; locked audit grid only.
- **Out of scope:** the other five classes (unchanged by this diagnostic), crypto, held-out evaluation (`QUANT_ALLOW_HELDOUT` remains unset), and any modification of levels, lookbacks, costs, thresholds, pins, fixtures, or CLI defaults.
- **Cost convention:** `borrow_cost == funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals); 3 bps round-trip (2 bps commission + 1 bps slippage); `panel_pricing="book"`; borrow charged on short legs, funding on gross exposure above 1x (inert in this grid: max `gross_book = 1 + 1e-12` per the audit; 48/184 folds have negative net exposure, so borrow acts).
- **Walk-forward:** Protocol C, train 24 months / test 12 months / step 12 months; 8 periods over full committed history through 2025-12-30 (`held_out_start: null`); `apply_deflation=True`; `validate_pit=True`; `panel_warmup=False`.

**Diagnostic construction (locked, identical at every level):** Run the engine twice on the same commodity panel:
- **(A) Free selection:** full grid `lookback × [63, 126, 252]`, `allow_short × [True]` — reproduces the locked commodity rows.
- **(B) Fixed selection:** param grid reduced to `lookback × [126]`, `allow_short × [True]` — every period forced to the frictionless lookback; take **period 3's** out-of-sample test returns from (B).
- **Stitched OOS record:** periods 0, 1, 2, 4, 5, 6, 7 from (A) + period 3 from (B). Period boundaries (train/test start/end dates) are deterministic from the panel index, are identical between (A) and (B) by construction, and are asserted equal before stitching. This holds fold 3 at lookback 126 while every other fold selects freely — precisely the intervention named in `HANDOFF_SESSION_CURRENT.md` ("hold fold 3 at the frictionless lookback 126 ... while sweeping borrow/funding at the locked levels").

No skill code is modified; the diagnostic reuses `walk_forward_analysis` and its metrics helpers unchanged.

---

## 2. Pre-registered falsification criteria (locked before measurement)

Reported per cost level for the stitched design: OOS Sharpe, total return, Deflated Sharpe Ratio p-value, benchmark alpha p-value vs the class equal-weight buy-and-hold, plus the period-3 direct comparison (lookback 63 free vs lookback 126 fixed, OOS return at each level).

DSR trial count convention (locked): `n_trials` = number of evaluated combinations with finite in-sample training Sharpe in the stitched design — up to 3 combos × 7 freely-selected periods, plus 1 fixed combo at period 3 (22 if none are degenerate); the exact count is recorded in the artifact and used for the DSR computation.

| # | Criterion | Decision rule |
|---|-----------|---------------|
| **D1 (primary)** | The 0.00 → 0.01 Sharpe uptick disappears under fixed selection | `Sharpe(0.01) <= Sharpe(0.00)` **and** the full sequence is weakly decreasing: `Sharpe(0.00) >= Sharpe(0.01) >= Sharpe(0.03) >= Sharpe(0.05)` |
| **D2** | Total return still declines at every adjacent step | Total return strictly decreasing across all three adjacent pairs |
| **D3** | Period-3 mechanism evidence (reported, not pass/fail) | Period-3 OOS return at lookback 63 (free, ≥ 0.01) vs lookback 126 (fixed) at each level; shows whether the switch genuinely improved that fold's OOS result |
| **D4** | Significance context (reported, not pass/fail) | DSR p and alpha p at each level with documented `n_trials`; expected non-significant (DSR p > 0.10, alpha p > 0.05), consistent with the locked run |

**Reproducibility checks (assertions inside the diagnostic runner; must pass or the session stops):**
- Free-selection run (A) reproduces the locked audit commodity rows (Sharpe/total return/DSR p/alpha p within 1e-9) and the locked selection pattern (fold 3: lookback 126 at 0.00; lookback 63 at ≥ 0.01).
- Period boundaries match between runs (A) and (B).

---

## 3. Classification rule (locked)

- **If D1 passes:** the locked audit's commodity criterion-1 FAIL is classified **selection-induced**: changing the cost altered fold 3's selected lookback (126 → 63 at ≥ 0.01), and lookback 63's fold-3 OOS return masked the borrow-cost degradation. The c1 failure is annotated as selection-induced; the locked audit grid and results are **not** rewritten.
- **If D1 fails** (uptick persists with fold 3 fixed at 126): a genuine finite-sample/cost-model effect; record it as a new methodological finding warranting a separate investigation.
- **In neither case** is any profitability claim made: every commodity Sharpe ratio remains negative and no class passes criteria 4 or 5.

---

## 4. Constraints (unchanged from the audit)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation unless a SUPPORTED verdict exists (none does).
- Offline, committed real fixtures only; no live network; no synthetic data for the diagnostic.
- No V65; the 64/64 falsification chain is unchanged; this diagnostic does not extend it.
- No skill code, fixture, threshold, pin, or CLI-default changes; `panel_warmup` stays `False`; validation not weakened.
- Real data only for evaluations; no profitability or capacity claim; no commits unless explicitly asked.
- No modification of `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` or `results/cross_asset_borrow_cost_realism.json`.

---

## 5. Deliverable

1. This pre-registration (`NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md`), with its sha256 recorded in the diagnostic artifact.
2. `diagnose_commodity_fixed_selection.py` — deterministic reproduction runner (locked grid, stitching, reproducibility assertions).
3. `results/commodity_fixed_selection.json` — per-level stitched table, DSR/alpha with documented trial counts, period-3 comparison, and reproducibility-check results.
4. `COMMODITY_FIXED_SELECTION_DIAGNOSTIC.md` — honest report with the results table and the **selection-induced vs genuine** classification.

---

## 6. Execution boundary

Measurement happens only after this pre-registration is in place, against this locked design. The diagnostic runner is executed once; a second run confirms determinism (0 non-timing differences across the recorded table). If a reproducibility assertion fails, the design is invalid and the session ends with an evidence-based handoff rather than tuning.

(End of file)
