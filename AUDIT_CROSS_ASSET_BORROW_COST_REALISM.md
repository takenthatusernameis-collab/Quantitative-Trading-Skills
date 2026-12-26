# Audit Report: Cross-Asset-Class Borrow/Funding Cost Realism (TSMOM, Short-Capable)

**Date:** 2026-12-18
**Status:** **Executed and reproducible.** Diagnostic sensitivity only; no profitability claim and no SUPPORTED/NOT SUPPORTED profitability verdict.
**Pre-registration:** [`NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`](NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md) (sha256 `80500a88fc16eb1e5922c46e8a53cb3e9a659bb8b76a61ae10593699e1702922`).
**Runner:** [`audit_cross_asset_borrow_cost_realism.py`](audit_cross_asset_borrow_cost_realism.py) (sha256 `6b8e5f99114f3eff8c540c44b677b5f1ba4bf7fa83fc0d0cfe51996e85201502`).
**Raw results:** [`results/cross_asset_borrow_cost_realism.json`](results/cross_asset_borrow_cost_realism.json) (sha256 `7353efdcbf4bfdb4b0bdad38e73a40439187425b1e0ee8cb22fde23db66891a0`).
**Chain tally:** 64/64 NOT SUPPORTED (V1–V64), unchanged. This audit is not a V-number and does not extend the chain.

---

## 1. Executive summary

The locked grid was executed exactly: **6 committed real asset classes × 4 borrow/funding levels = 24 walk-forwards**, using time-series momentum with `allow_short=True`, lookback `[63, 126, 252]`, Protocol C 24/12/12, book pricing, deflation + point-in-time validation, `panel_warmup=False`, and 3 bps round-trip costs. Every run produced finite, non-NaN OOS metrics, passed point-in-time validation, and traded in every period (6 or 8 periods per class, 184 period-folds total).

Headline results:

- **Directional claim (Sharpe and total return decrease at every adjacent cost step): 5/6 classes PASS.** Commodity FAILS criterion 1 at the 0.00 → 0.01 step (Sharpe rises −0.2834 → −0.2751) while its total return falls (−0.1134 → −0.1271). Criteria 1 and 2 are the audit's "cost-realism-consistent" test; the other three are reported as sensitivity context.
- **No class is profitable or significant.** All six classes fail criterion 4 (Deflated Sharpe p < 0.10 at every level; observed p ∈ [0.7421, 0.9988]) and criterion 5 (benchmark alpha p < 0.05 at every level; observed p ∈ [0.0900, 0.9591]). Only futures (0.4033) and largecap single names (0.6854) have positive frictionless Sharpe; fx, commodity, sector ETF, and index ETF are negative at 0.00.
- **The cost mechanism is borrow, not funding.** Across all 184 period-folds, **zero** have `gross_book > 1` beyond floating-point epsilon (maximum `gross_book = 1.0000000000000002`), so the funding leg (charge on gross exposure above 1x) is inert. **48 of 184** folds have negative net exposure, so the strategy carries short exposure and borrow costs do act. The observed degradation is therefore borrow-cost degradation on short legs, not funding-cost degradation.
- **The commodity criterion-1 failure is associated with a walk-forward parameter-selection change, and is not a proven direct cost benefit.** Commodity is the only class whose selected per-period parameters change across cost levels: fold index 3 (the fourth fold) switches from lookback 126 at 0.00 to lookback 63 at ≥0.01, and the Sharpe uptick occurs exactly at the 0.00 → 0.01 step. All other classes have identical selected parameters at every cost level. This is a strong candidate mechanism, not proof; a pre-registered fixed-selection diagnostic is the next task (Section 7).
- **No class is "cost-realism-consistent" in the full sense.** Even the five directional-pass classes fail criteria 4 and 5 at every level. The audit does not issue a profitability verdict; it reports honest sensitivity.

The audit uses committed fixtures only, no synthetic or live data, and crypto is out of scope (Yahoo spot has no funding rates; the funding-rate limitation is chronology-locked).

---

## 2. Locked grid and method

The grid, criteria, and cost convention were locked in the pre-registration before measurement. The runner reads them literally and does not tune thresholds, pins, fixtures, or CLI defaults.

| Item | Locked value |
|---|---|
| Strategy | `time_series_momentum`, `allow_short=True` |
| Lookback grid | `[63, 126, 252]` |
| Walk-forward protocol | Train 24 months / test 12 months / step 12 months (Protocol C) |
| Pricing | `panel_pricing="book"`; 3 bps round-trip (2 bps commission + 1 bps slippage) |
| Cost sweep | `borrow_cost = funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals) |
| Deflation / PIT | `apply_deflation=True`, `validate_pit=True` |
| Panel warmup | `panel_warmup=False` (pre-registered default) |
| Benchmark | Equal-weight buy-and-hold of each class's committed fixtures, over the common OOS window |
| In-scope classes | futures (17 symbols), fx (10), commodity (6), sector ETF (9), index ETF (6), largecap single name (10) |
| Out of scope | crypto / crypto_real / crypto_real_expanded (no funding rates in Yahoo spot data; chronology-locked) |
| Held-out carve-out | **None in the locked grid.** The runner defaults to full committed history through 2025-12-30. See Section 8. |

Per-class fixture counts are recorded in the JSON (`n_symbols`, `fixture_dir`, and SHA-256 per fixture CSV). The audit uses the committed fixtures under `skills/quantitative-backtesting/assets/example_data/real_market_data/`; it does not download or synthesize data.

The pre-registration's criteria are:

| # | Criterion | Threshold | Verdict semantics |
|---|---|---|---|
| 1 | Net OOS Sharpe decreases at every adjacent cost step | Strict monotonic down | PASS/FAIL per class |
| 2 | Net OOS total return decreases at every adjacent cost step | Strict monotonic down | PASS/FAIL per class |
| 3 | OOS Sharpe > 0 at the frictionless (0.00) level | Reported | PASS/FAIL per class |
| 4 | Deflated Sharpe p-value < 0.10 at every level | Reported | PASS/FAIL per class |
| 5 | Benchmark alpha p-value < 0.05 at every level | Reported | PASS/FAIL per class |

A class is "cost-realism-consistent" only if criteria 1 and 2 hold at all levels; criteria 3–5 are sensitivity context. The audit does **not** issue a single SUPPORTED/NOT SUPPORTED profitability verdict.

---

## 3. Results by asset class

All values are net OOS, book-priced, 3 bps round-trip, with borrow = funding at each level. DSR p is the Deflated Sharpe Ratio p-value; alpha p is the benchmark alpha p-value versus the class equal-weight buy-and-hold. "Gross>1" and "Net<0" count walk-forward folds whose book diagnostic has gross exposure above 1x or negative net exposure, respectively.

### futures (17 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | 0.4033 | 0.2679 | 0.9633 | 0.1260 | 6 (6) | 0 | 1 |
| 1.00% | 0.3729 | 0.2487 | 0.9723 | 0.1433 | 6 (6) | 0 | 1 |
| 3.00% | 0.3121 | 0.2111 | 0.9847 | 0.1832 | 6 (6) | 0 | 1 |
| 5.00% | 0.2513 | 0.1747 | 0.9918 | 0.2308 | 6 (6) | 0 | 1 |

### fx (10 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | −0.2970 | 0.0156 | 0.9346 | 0.7181 | 8 (8) | 0 | 3 |
| 1.00% | −0.4197 | 0.0041 | 0.9562 | 0.8593 | 8 (8) | 0 | 3 |
| 3.00% | −0.6651 | −0.0184 | 0.9823 | 0.8492 | 8 (8) | 0 | 3 |
| 5.00% | −0.9102 | −0.0404 | 0.9938 | 0.5775 | 8 (8) | 0 | 3 |

### commodity (6 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | −0.2834 | −0.1134 | 0.9714 | 0.7751 | 8 (8) | 0 | 4 |
| 1.00% | −0.2751 | −0.1271 | 0.9741 | 0.8123 | 8 (8) | 0 | 4 |
| 3.00% | −0.3435 | −0.1660 | 0.9828 | 0.6995 | 8 (8) | 0 | 4 |
| 5.00% | −0.4119 | −0.2031 | 0.9890 | 0.5929 | 8 (8) | 0 | 4 |

### sector_etf (9 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | −0.7935 | −0.2493 | 0.9968 | 0.1660 | 8 (8) | 0 | 1 |
| 1.00% | −0.8229 | −0.2591 | 0.9973 | 0.1478 | 8 (8) | 0 | 1 |
| 3.00% | −0.8818 | −0.2784 | 0.9982 | 0.1161 | 8 (8) | 0 | 1 |
| 5.00% | −0.9407 | −0.2971 | 0.9988 | 0.0900 | 8 (8) | 0 | 1 |

### index_etf (6 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | −0.0238 | 0.0444 | 0.9078 | 0.7353 | 8 (8) | 0 | 2 |
| 1.00% | −0.0518 | 0.0300 | 0.9182 | 0.7789 | 8 (8) | 0 | 2 |
| 3.00% | −0.1078 | 0.0020 | 0.9367 | 0.8682 | 8 (8) | 0 | 2 |
| 5.00% | −0.1638 | −0.0253 | 0.9519 | 0.9591 | 8 (8) | 0 | 2 |

### largecap_single_name (10 symbols)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | Periods (with position) | Gross>1 | Net<0 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.00% | 0.6854 | 0.5337 | 0.7421 | 0.2872 | 8 (8) | 0 | 1 |
| 1.00% | 0.6666 | 0.5175 | 0.7582 | 0.3049 | 8 (8) | 0 | 1 |
| 3.00% | 0.6292 | 0.4855 | 0.7888 | 0.3425 | 8 (8) | 0 | 1 |
| 5.00% | 0.5917 | 0.4542 | 0.8171 | 0.3829 | 8 (8) | 0 | 1 |

---

## 4. Criteria matrix and honest verdicts

| Class | c1 Sharpe↓ | c2 Return↓ | c3 SR>0 @0 | c4 DSR p<0.10 | c5 alpha p<0.05 | Directional (c1 & c2) |
|---|---|---|---|---|---|---|
| futures | PASS | PASS | PASS | FAIL | FAIL | PASS |
| fx | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| commodity | **FAIL** | PASS | FAIL | FAIL | FAIL | **FAIL** |
| sector_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| index_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| largecap_single_name | PASS | PASS | PASS | FAIL | FAIL | PASS |

- **Directional claim: 5/6 PASS.** Commodity fails only at the 0.00 → 0.01 pair; its 0.01 → 0.03 and 0.03 → 0.05 pairs decline. Its total return declines at every step, so it passes c2.
- **c3:** futures and largecap single names are the only classes with positive frictionless Sharpe. The other four are negative at 0.00; this is a property of the committed fixtures and the locked grid, not a cost artifact.
- **c4:** DSR p is far above 0.10 at every level for every class. The lowest is 0.7421 (largecap, 0.00); the highest is 0.9988 (sector, 5.00). No multiple-testing-corrected significance.
- **c5:** alpha p is above 0.05 at every level for every class. The lowest is 0.0900 (sector, 5.00), still above the 0.05 threshold; the highest is 0.9591 (index, 5.00). No alpha significance.
- **No class is profitable and significant.** Even the two positive-Sharp classes have DSR p ≈ 0.74–0.82 and alpha p ≈ 0.29–0.38 at 0.00. The audit therefore makes **no profitability claim** and does not characterize any class as robust or production-ready.

The commodity anomaly is reported honestly, not cherry-picked: its Sharpe rises at the first cost step while its return falls. It is the only class that fails c1, and the only class with cost-level parameter-selection changes (Section 6).

### 4.1 Criterion strictness and regression guard

The runner's `_criteria` originally used non-strict `>=` for criteria 1 and 2, which would have passed an equal adjacent cost level despite the pre-registration's requirement that Sharpe and total return decrease at every adjacent level pair. It now uses strict `>`. The committed JSON contains no adjacent ties in Sharpe or total return, so its matrix and the 5/6 directional tally are unchanged; a full re-run with the fixed runner reproduces the committed JSON exactly except for per-row wall-clock `elapsed_s`. `skills/quantitative-backtesting/tests/test_borrow_cost_audit_strict_monotonic_guard.py` pins tie/increase failures, strict thresholds, the JSON recomputation, and the documented artifact hashes.

---

## 5. Cost mechanism: borrow acts, funding is inert

The book diagnostics in the JSON show that the short-capable strategy is not merely a long/flat book:

- **0 of 184 period-folds** have `gross_book > 1` beyond a 1e-12 tolerance. The maximum is `1.0000000000000002`, i.e. floating-point epsilon above 1. The funding charge is `max(gross exposure − 1, 0) × rate`, so it is effectively zero in every run.
- **48 of 184 period-folds** have negative net exposure. Per class (summed over the four levels): futures 4, fx 12, commodity 16, sector ETF 4, index ETF 8, largecap 4. These are the folds where the strategy carries short notional and borrow cost can act.
- `gross_book ≈ 1.0` with net exposure swinging between negative and positive values is consistent with a fully invested long/short book whose net exposure varies, not with a pure long-only book.

Consequences for interpretation:

1. The cost sweep is a **borrow-cost** test on short exposure. The pre-registration's funding leg is not exercised because the strategy's gross book never exceeds 1x. This is a property of the locked strategy/grid, not a bug in the runner.
2. The observed monotonic degradation (except commodity's first step) is attributable to borrow cost, not funding. Any claim that "funding costs hurt this strategy" is not supported by these runs.
3. The audit does not measure borrow availability, recall, or term structure; it applies a flat annual rate to short notional. A strategy that could not borrow would face a different constraint (position reduction/forced flat), which is out of scope.

---

## 6. Commodity criterion-1 failure and the selection artifact

Commodity is the only class that fails c1. Its sequence is:

| Step | Sharpe | Total Return | DSR p | Alpha p |
|---|---:|---:|---:|---:|
| 0.00 → 0.01 | −0.2834 → −0.2751 (**up**) | −0.1134 → −0.1271 (down) | 0.9714 → 0.9741 | 0.7751 → 0.8123 |
| 0.01 → 0.03 | −0.2751 → −0.3435 (down) | −0.1271 → −0.1660 (down) | 0.9741 → 0.9828 | 0.8123 → 0.6995 |
| 0.03 → 0.05 | −0.3435 → −0.4119 (down) | −0.1660 → −0.2031 (down) | 0.9828 → 0.9890 | 0.6995 → 0.5929 |

The 0.00 → 0.01 Sharpe uptick is the only non-monotonic adjacent pair. The audit's JSON also records walk-forward parameter selection per period per level. Commodity is the only class with any selection change:

- **Frictionless selection:** folds 0–1 lookback 63; folds 2–7 lookback 126.
- **At ≥0.01:** fold 3 switches from lookback 126 to lookback 63; all other folds are unchanged.
- The switch occurs exactly at the 0.00 → 0.01 step, the same step where Sharpe rises. At 0.03 and 0.05 the selection remains lookback 63 at fold 3, and Sharpe declines.

This is a strong candidate mechanism: the cost change alters the training objective enough to change the selected lookback for one fold, and that selection change coincides with the apparent Sharpe improvement. It is **not proof** that the selection change caused the uptick; the audit did not pre-register a fixed-selection diagnostic, and changing the grid after seeing results would violate the pre-registration's locking rule. The correct next step is a new pre-registration that isolates fold 3 (e.g., hold fold 3 at the frictionless lookback 126 while sweeping cost, or re-run with parameters fixed at the frictionless selection) and pre-registers the falsification criteria before measurement. If the uptick disappears under fixed selection, the c1 failure should be reported as selection-induced rather than a direct cost-model violation. If it persists, it is a genuine finite-sample/cost-model effect and warrants a separate investigation.

No other class has selection changes, so their monotonic results are not contaminated by this mechanism (within the locked grid).

### Addendum (2026-12-26, non-retroactive: commodity fold-3-only fixed selection)

This addendum supplements the diagnostic above without altering its historical table, locked grid, or verdicts. It records a later, separately pre-registered fixed-selection diagnostic on the committed commodity fixtures only.

- Pre-registration: `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md` — fold-3-only stitch (periods 0,1,2,4,5,6,7 free selection; period 3 pinned at lookback 126), committed commodity fixtures only, Protocol C 24/12/12, book pricing, 3 bps round-trip, borrow/funding {0.00, 0.01, 0.03, 0.05}, deflation + PIT, `panel_warmup=false`.
- Runner: `audit_commodity_fold3_only.py` (new; the canonical runner is untouched). Result: `results/commodity_fixed_selection_fold3_only.json` (8 rows). Regression guard: `skills/quantitative-backtesting/tests/test_commodity_fold3_only_strict_monotonic_guard.py`.
- Result: fold-3-only fixed Sharpe sequence −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295, identical (max deviation 0.0) to the canonical all-period-fixed sequence in `results/commodity_fixed_selection_fold3.json`; fixed total return declines at every level (−0.113396 → −0.203192). Classification: selection-induced. Normal rows reproduce the locked audit commodity rows within 1e-9, including the fold-3 switch (lookback 126 at 0.00 → 63 at ≥0.01).
- Interpretation: freezing the frictionless selection at fold 3 alone is sufficient to remove the 0.00 → 0.01 uptick; freezing all periods is not required. This is a diagnostic, not a re-evaluation: the locked audit used free selection, so the locked commodity c1 FAIL stands. The diagnostic does not rewrite the locked grid or this report's historical table.
- Verification: a second full run to `/tmp` is identical excluding per-row `elapsed_s`; the new guard passes 7 tests and the canonical strict-monotonic guard passes 7 tests; `git diff --check` is clean.

---

## 7. Chronology, held-out window, and prior-table discrepancy

**Held-out disclosure.** The locked pre-registration did not include a held-out carve-out, and the runner's default is full committed history through 2025-12-30 (`held_out_start: null`). The audit is explicitly a diagnostic sensitivity, not a SUPPORTED/NOT SUPPORTED profitability evaluation; no parameter selection, threshold choice, or verdict used the final 2024-12-30..2025-12-30 window. The chain's rule that held-out remains unevaluated while `QUANT_ALLOW_HELDOUT` is unset is unchanged. A held-out-excluded re-run would be a different grid and requires a new pre-registration; it must not be presented as a replication of the locked results.

Fixture provenance is not uniform on this point: `index_etf_real` and `largecap_single_name_real` document a held-out period of 2024-01-01..2025-12-31; `futures_real`, `fx_real`, `commodity_real`, and `sector_etf` do not document a held-out period. The chain's 2024-12-30 convention is used by the real-futures tests, but adopting it uniformly across these classes is a methodological decision that should be pre-registered, not inferred.

**Futures-only spot check (not part of the locked grid).** To characterize the sensitivity to the final window, futures was re-run with `--held-out-start 2024-12-30` (5 folds). Results: Sharpe 0.6208 → 0.4769, total return 0.3628 → 0.2762, DSR p 0.9267 → 0.9814, alpha p 0.0751 → 0.1387 across 0.00 → 0.05. The directional claim still holds and the result remains non-significant. This spot check is reported only to document the chronology sensitivity; it is not a locked-grid result and was not used to change the grid.

**Prior-table discrepancy.** The prior handoff (`HANDOFF_SESSION_CURRENT.md`) reports futures alpha p 0.1278 → 0.2335; the reproducible run gives 0.1260 → 0.2308. All strategy metrics (Sharpe, total return, DSR p) match the prior table exactly, and the other five classes match the prior table to four decimals. The futures alpha cells differ in the fourth decimal, which is consistent with a minor benchmark-construction/alignment difference; the cause is not established and does not change any verdict (alpha p is far above 0.05 at every level). This report uses the reproducible run and flags the prior cells as a documentation inconsistency rather than silently overwriting history.

---

## 8. Limitations and non-claims

- **Committed fixtures only.** No live/network data, no synthetic data, no crypto. Results are conditional on the six fixture universes and their date ranges.
- **Diagnostic, not an evaluation.** The audit reports criteria 1–5 as sensitivity context; it does not issue a SUPPORTED/NOT SUPPORTED profitability verdict and does not extend the 64/64 chain. A "PASS" on c1/c2 means only that net metrics degraded monotonically with cost under the locked grid.
- **No profitability claim.** No class is significant on DSR or alpha. Positive frictionless Sharpe for futures/largecap is not evidence of a tradable edge; it is an in-sample/backtest observation on committed fixtures.
- **Cost model.** Flat annual borrow/funding rates, 3 bps round-trip commission/slippage, book pricing, no market impact/ADV/capacity, no borrow availability/recall/term structure, no funding term structure, no transaction-level execution. The audit measures cost sensitivity, not implementation feasibility.
- **Selection.** The walk-forward selects parameters per fold from the locked grid. Commodity's fold-3 selection change is a real feature of the pipeline and the focus of the next diagnostic; other classes are selection-stable across cost levels in this grid.
- **Statistical uncertainty.** DSR p and alpha p are reported by the engine's existing multiple-testing/correlation-adjusted machinery; the audit does not add new estimators. With 6–17 symbols and 6–8 folds per class, power is limited; the absence of significance is not proof of absence of an edge.
- **No trading recommendation.** Nothing here supports deploying, scaling, or treating any strategy as production-ready.

---

## 9. Reproduction and verification

Run from the repository root:

```bash
python3 audit_cross_asset_borrow_cost_realism.py \
  --output results/cross_asset_borrow_cost_realism.json
```

Expected: 24 rows, six classes, four levels each; `directional_claim_pass_classes` = `["futures","fx","sector_etf","index_etf","largecap_single_name"]`; `selection_changed_classes` = `["commodity"]`; `periods_gross_book_gt_1` sums to 0 and `periods_net_exposure_negative` sums to 48. Runtime is ~50 s on the committed fixtures. The runner writes the full manifest (locked grid, pre-registration SHA-256, per-fixture SHA-256, criteria definitions, exposure stats, parameter selection, and all rows) and excludes wall-clock timing from the data so the JSON is deterministic.

A second full run to `/tmp/repro_check2.json` produced **0 non-timing differences** across all 24 rows and identical criteria, selection, and exposure blocks. The runner passes `python3 -m py_compile`; the audit itself was executed end-to-end with the system Python and the skill's pinned dependencies.

Regression guards (no skill code was changed by this audit):

```
pytest tests/test_walk_forward_benchmark_common_window.py \
       tests/test_panel_book_normalization_regression.py \
       tests/test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py -q
→ 49 passed, 1 pre-existing warning (symmetric-quantile flat-signal warning in
  test_panel_book_normalization_regression.py; unrelated to this audit).
```

The warning is pre-existing and documented in the test; the count includes the 48 common-window/book-normalization tests plus the short-capable borrow-cost test.

---

## 10. Files and next task

- `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` — this report.
- `audit_cross_asset_borrow_cost_realism.py` — deterministic reproduction runner (locked grid, manifest, criteria, exposure/selection diagnostics).
- `results/cross_asset_borrow_cost_realism.json` — raw 24 rows plus metadata and per-fixture hashes.
- No skill code, fixtures, thresholds, pins, or CLI defaults were changed. No commit was made (per repo convention).

**One precise next task.** Pre-register, before any measurement, a fixed-selection diagnostic for the commodity fold-3 selection artifact: hold fold 3 at the frictionless lookback 126 (or otherwise freeze the frictionless selection) while sweeping borrow/funding at the locked levels, and pre-register the falsification criteria (e.g., whether the 0.00 → 0.01 Sharpe uptick disappears, and whether the remaining adjacent pairs still decline). Run it on the committed commodity fixtures only, report the result honestly, and classify the c1 failure as either selection-induced or a genuine finite-sample/cost-model effect. Do not alter the locked audit grid or this report's historical results; if the fixed-selection variant is material, record it as a new pre-registration/artifact rather than editing the locked results.

**Constraints preserved:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; no threshold/pin/fixture/CLI-default moves; no `panel_warmup=True`; no weakening of validation; real data only for evaluations; no fabricated results; no commits unless explicitly asked.