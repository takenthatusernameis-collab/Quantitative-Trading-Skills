# Next Methodological Direction — Pre-Registration: Cross-Asset-Class Borrow/Cost Realism Audit

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-17
**Type:** Methodological pre-registration (NOT a falsification evaluation; no V-number)
**Parent:** `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 / §12 ("Pivot to methodological improvements... Produce a pre-registration for a methodological task, not an evaluation")
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The falsification chain is closed: V1–V64 all NOT SUPPORTED, the real-market evaluative search space on current fixtures is exhausted (all universes at 7/7 viable classes, `crypto_real_expanded` included). §8.1–§8.4 methodological work is complete (resolution floor extrapolation, panel warmup asymmetry, capacity estimation refinement incl. liquidity-event validation, regime-conditioned falsification wiring). §8.5 cost realism audit is complete for benchmark alignment (common-window diagnostic) and for borrow-cost realism on the TSMOM equity triple panel (`AUDIT_BORROW_COST_REALISM.md`, RESOLVED & VERIFIED 2026-12-03).

The one §8.5 item that remains open and is **not** chronology-locked is the first bullet: "Audit borrow/cost assumptions across asset classes." The existing audit covers a single asset class (equities, triple panel AAPL/MSFT/GOOGL) and a single strategy class (TSMOM). This pre-registration scopes a cross-asset-class extension: extend the borrow/funding cost realism audit to the other committed non-crypto asset classes (futures, FX, commodities, sector/index ETFs, largecap single names) using the committed real fixtures, with crypto explicitly OUT OF SCOPE (Yahoo spot lacks funding rates; the crypto funding-rate limitation is chronology-locked per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 and must not be re-opened here).

No profitability claim is made. The audit measures whether net performance degrades monotonically with borrow/funding cost (directional claim) and reports whether the DSR / benchmark-alpha falsification criteria pass or fail at each level, honestly.

---

## 1. Chosen Direction

**Cross-asset-class borrow/funding cost realism audit on committed real fixtures.**

- **In-scope asset classes (committed real fixtures only, no synthetic):**
  - Equities triple panel (AAPL/MSFT/GOOGL): already audited (`AUDIT_BORROW_COST_REALISM.md`); re-verified as the baseline, not re-measured for new claims.
  - Futures (`futures_real/`), FX (`fx_real/`), commodities (`commodity_real/`), sector ETFs (`sector_etf/`), index ETFs (`index_etf_real/`), largecap single names (`largecap_single_name_real/`): extend the audit here.
- **Out of scope:** `crypto`, `crypto_real`, `crypto_real_expanded` — Yahoo spot crypto lacks funding rates; the funding-rate limitation is chronology-locked and is explicitly not addressed by this pre-registration.
- **Hypothesis class:** time_series_momentum (short-capable, `allow_short=True`) — the same class as the existing equity audit, so results are comparable across asset classes; other classes may be added only by a separate pre-registration.
- **Pricing/cost convention:** `panel_pricing="book"`, book-based transaction costs charged on gross turnover, borrow on short legs, funding on gross exposure, per `references/cost_models.md` "Panel pricing modes". 3 bps round-trip base commission/slippage consistent with the chain convention.
- **Benchmark:** asset-class-appropriate buy-and-hold (equal-weight of the committed fixtures in that class), reported over the common OOS window (`benchmark_total_return_common_window`) so cross-class benchmark returns are comparable.
- **Walk-forward protocol:** Protocol C (24/12/12), book pricing, `panel_warmup=False` (unchanged default), `apply_deflation=True`, `validate_pit=True`.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must be reported honestly for every asset class. Any criterion failure is reported as FAIL; no criterion may be cherry-picked as evidence of an edge. **No profitability claim is made regardless of results.**

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Directional claim: net OOS Sharpe decreases monotonically as borrow/funding cost rises across swept levels | Must hold at every adjacent level pair |
| 2 | Directional claim: net OOS total return decreases monotonically as borrow/funding cost rises across swept levels | Must hold at every adjacent level pair |
| 3 | OOS Sharpe > 0 at the frictionless (0% cost) level | Reported pass/fail |
| 4 | Deflated Sharpe Ratio p-value < 0.10 (multiple-testing corrected) at each swept level | Reported pass/fail |
| 5 | Benchmark alpha p-value < 0.05 vs. the class buy-and-hold benchmark at each swept level | Reported pass/fail |

**Verdict semantics:** The audit reports per-class, per-level pass/fail for each criterion. It does NOT issue a single SUPPORTED/NOT SUPPORTED profitability verdict. A class is "cost-realism-consistent" only if criteria 1 and 2 (directional degradation) hold at all levels; criteria 3–5 are reported as sensitivity context.

---

## 3. Locked Parameter Grid (fixed before measurement)

Borrow/funding cost sweep levels (annual decimals), applied identically to every in-scope asset class:

```
borrow_cost / funding_cost in {0.00, 0.01, 0.03, 0.05}
```

per `run_borrow_funding_cost_sweep` convention (long/flat path where borrow is inert but funding applies to gross exposure > 1x), and the short-capable sweep convention (borrow active on short legs) per `AUDIT_BORROW_COST_REALISM.md` §3.

Lookback grid per asset class (chosen to fit the 12-month walk-forward test window ~252 bars, avoiding the all-NaN lookback=252 defect fixed in the equity audit):

- Futures: `lookback=[63, 126, 252]` — but the short-capable path must NOT fix lookback=252 only; use the full grid with `allow_short=True` so at least one lookback fits each test window.
- FX, commodities, sector ETFs, index ETFs, largecap single names: `lookback=[63, 126, 252]`, `allow_short=True`, `rebalance_freq=["M"]`.

`leverage=1.0`, `short_exposure` per strategy default; `--max-borrow-cost` / `--max-funding-cost` unset (full legs charged). Grid is locked here; no level, lookback, or cost may be added or removed after seeing any result.

---

## 4. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any cross-asset-class measurement, per the V24–V64 cadence and the chain constraint that pre-registration must precede measurement. The grid, criteria, and cost convention are adopted from the pre-existing equity borrow-cost audit (`AUDIT_BORROW_COST_REALISM.md`) and the chain-wide walk-forward convention; no number is tuned to any cross-asset-class measurement. The equity triple-panel results in `AUDIT_BORROW_COST_REALISM.md` are treated as the pre-existing baseline and are not re-derived as part of this pre-registration's claims.

---

## 5. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation unless a SUPPORTED verdict exists (none does, so held-out stays unevaluated).
- Offline, committed real fixtures only; no live network; no synthetic data for the audit.
- No V65; do not extend the falsification evaluation chain.
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Crypto funding-rate limitation remains chronology-locked; crypto asset classes are out of scope.
- Real data only for evaluations; no profitability claim.
- All 23 regression guards must remain green; do not commit unless explicitly asked.

---

## 6. Deliverable

A per-asset-class results table (borrow/funding level × Sharpe × total return × DSR p-value × alpha p-value × verdict), the directional-claim pass/fail per class, and an honest statement of which asset classes (if any) show monotonic cost degradation versus which do not, scoped to committed real fixtures. This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

(End of file)
