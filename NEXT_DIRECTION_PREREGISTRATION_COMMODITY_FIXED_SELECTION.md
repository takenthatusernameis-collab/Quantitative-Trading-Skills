# Next Methodological Direction — Pre-Registration: Commodity Fixed-Selection Borrow-Cost Diagnostic

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §10 ("One precise next task"); `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`
**Chronology:** Authored before any measurement; grid, criteria, and fixed selection locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The cross-asset borrow/funding cost realism audit (`AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`, executed 2026-12-18) is complete and reproducible: 6 committed asset classes × 4 cost levels, all finite and non-NaN, point-in-time validation passed, 184 period-folds traded.

One open item remains from that audit: **commodity fails criterion 1** (net OOS Sharpe must decrease at every adjacent cost step). At the 0.00 → 0.01 step commodity Sharpe rises (−0.2834 → −0.2751) while total return falls (−0.1134 → −0.1271). The audit's Section 6 identifies a strong candidate mechanism: commodity is the only class whose walk-forward parameter selection changes across cost levels — fold 3 switches from lookback 126 (frictionless) to lookback 63 (≥0.01), exactly at the uptick step. This is a candidate mechanism, not proof.

This pre-registration scopes a **fixed-selection diagnostic**: hold the frictionless per-fold parameter selection constant across all cost levels (thereby holding fold 3 at lookback 126) while sweeping borrow/funding cost, on committed commodity fixtures only. If the uptick disappears under fixed selection, the c1 failure is classification: selection-induced. If it persists, it is a genuine finite-sample / cost-model effect.

No profitability claim is made. The diagnostic measures cost sensitivity honestly and reports a classification, not a SUPPORTED/NOT SUPPORTED verdict.

---

## 1. Chosen direction

**Fixed-selection borrow-cost diagnostic for commodities, committed real fixtures only.**

- **In-scope asset class:** commodities (`commodity_real/`), committed real fixtures, no synthetic data.
  - Symbols: DBA, DBC, GLD, SLV, UNG, USO (6 symbols; `COMMON_DATE_INDEX.csv` and `PROVENANCE_COMMODITY_REAL.json` excluded from the panel).
- **Out of scope:** all other asset classes; crypto (`crypto`, `crypto_real`, `crypto_real_expanded`) is out of scope (Yahoo spot lacks funding rates; chronology-locked).
- **Hypothesis class:** time_series_momentum, short-capable (`allow_short=True`), same class as the existing audits so results are comparable.
- **Pricing / cost convention:** `panel_pricing="book"`, book-based transaction costs on gross turnover, borrow on short legs, funding on gross exposure. 3 bps round-trip base (2 bps commission + 1 bps slippage). `borrow_cost == funding_cost` at each swept level.
- **Benchmark:** equal-weight buy-and-hold of the committed commodity fixtures, over the common OOS window.
- **Walk-forward protocol:** Protocol C (train 24 months / test 12 months / step 12 months), book pricing, `panel_warmup=False` (unchanged default), `apply_deflation=True`, `validate_pit=True`.
- **Lookback grid:** `lookback=[63, 126, 252]`, `allow_short=True` — chosen to fit the 12-month walk-forward test window (~252 bars), avoiding the all-NaN lookback=252-only defect.
- **Fixed selection (locked):** the frictionless (0.00 cost) best `params_per_period` is captured once and held constant across all swept cost levels via `walk_forward_analysis(fixed_params_per_period=...)`. Per the audit, the frictionless selection is folds 0–1 lookback 63, folds 2–7 lookback 126; this diagnostic re-derives it from the committed fixtures rather than hard-coding it, and holds it fixed so fold 3 remains at lookback 126 at every cost level. No per-fold re-optimization occurs at any swept level.
- The grid, levels, cost convention, protocol, and fixed-selection rule are locked here; none may be added, removed, or tuned after seeing any result.

---

## 2. Pre-registered evaluation criteria (falsification criteria)

All criteria are reported honestly for the commodity class. No criterion may be cherry-picked as evidence of an edge. **No profitability claim is made regardless of results.**

| # | Criterion | Threshold | Classification use |
|---|-----------|-----------|-------------------|
| F1 | Under fixed selection, net OOS Sharpe decreases monotonically across adjacent swept cost levels (0.00 → 0.01 → 0.03 → 0.05) | Must hold at every adjacent pair | If PASS → the c1 uptick is selection-induced (fixed selection removes it). |
| F2 | Under fixed selection, net OOS total return decreases monotonically across adjacent swept cost levels | Must hold at every adjacent pair | Supporting consistency check. |
| F3 | OOS Sharpe is finite and non-NaN at the frictionless (0.00) level under fixed selection | Reported | Sanity check that the diagnostic is executable. |
| F4 | Deflated Sharpe p-value < 0.10 at each swept level | Reported pass/fail | Sensitivity context (not part of the c1 classification). |
| F5 | Benchmark alpha p-value < 0.05 vs. commodity buy-and-hold at each swept level | Reported pass/fail | Sensitivity context (not part of the c1 classification). |

**Decision rule (pre-registered):**
- If F1 holds (Sharpe monotonic down under fixed selection) → classify the audit's commodity c1 failure as **selection-induced**: the fold-3 lookback 126→63 switch at ≥0.01 caused the apparent uptick; it is not a direct cost-model violation.
- If F1 fails (Sharpe still rises at 0.00 → 0.01, or any adjacent pair rises) under fixed selection → classify as a **genuine finite-sample / cost-model effect**, warranting a separate investigation; the fixed-selection variant is recorded as a new artifact, not folded into the locked audit results.

**Verdict semantics:** The diagnostic reports per-level metrics and the F1/F2 pass/fail plus the classification. It does NOT issue a SUPPORTED/NOT SUPPORTED profitability verdict.

---

## 3. Chronology note (honesty disclosure)

This pre-registration is authored before any fixed-selection measurement. The grid, criteria, cost convention, protocol, and fixed-selection rule are adopted from `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` (§6, §10) and `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`; no number is tuned to any commodity fixed-selection measurement. The audit's commodity rows (Sharpe −0.2834 → −0.2751 → −0.3435 → −0.4119) are treated as the pre-existing baseline and are not re-derived as part of this pre-registration's claims.

---

## 4. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data.
- No V65; do not extend the falsification evaluation chain.
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto asset classes are out of scope.
- Real data only for evaluations; no profitability claim.
- All existing regression guards must remain green; do not commit unless explicitly asked.

---

## 5. Deliverable

A deterministic JSON artifact (commodity fixed-selection diagnostic) containing: the locked grid, pre-registration reference + SHA-256, per-fixture SHA-256, frictionless best `params_per_period` (the fixed selection), per-level metrics (Sharpe, total return, DSR p-value, alpha p-value, periods, point-in-time flag), F1/F2 pass/fail, and the pre-registered classification (selection-induced vs. genuine cost effect). This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

(End of file)
