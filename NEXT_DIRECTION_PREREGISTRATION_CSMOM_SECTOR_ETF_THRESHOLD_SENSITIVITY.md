# Pre-Registration: CSMOM Capacity on `sector_etf` — Decision-Threshold Sensitivity (A5 only)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-19
**Type:** Methodological pre-registration for a descriptive threshold sensitivity (NOT a falsification evaluation; no V-number; does not extend the 64/64 chain)
**Parent:** `HANDOFF_SESSION_303.md` (next task: pre-register and run a capacity-threshold sensitivity on the sector ETF CSMOM capacity result, to separate "the impact model binds" from "the $50M/$25M verdict thresholds do the work")
**Source measurement:** `results/sector_etf_csmom_capacity_impact_sensitivity.json` (session 302, sha256 `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`), arm **A5** (`impact_coefficient = 0.10`, `max_impact = 0.0005` / 5 bps), which is the session-301 locked configuration and the session-302 baseline.
**Chronology:** This pre-registration is authored before any threshold-matrix computation. The grid, criteria, classification rule, and deliverables are locked here and are not tuned to any result of this diagnostic. The A5 aggregates are prior session-301/session-302 measurements, not new measurements; this diagnostic re-applies decision thresholds to them and does not re-run the backtest.

---

## 0. Why this diagnostic exists

Session 301 measured CSMOM capacity on the committed `sector_etf` panel (9 ETFs) at the locked configuration (impact 0.10 / 5 bps) and returned **NOT SUPPORTED (1/5 criteria)** with:

- final basket capacity **$18,944,129** (criterion 1 fails vs $50M)
- walk-forward `oos_min_capacity` **$11,040,228** (criterion 2 fails vs $25M)
- capacity trend min/median **0.790** (criterion 3 passes vs 0.5)
- book final capacity **$18,032,549** (criterion 4 fails vs $50M)
- book `oos_min_capacity` **$8,416,534** (criterion 5 fails vs $25M)

Session 302 then swept the impact model (A1–A9) and returned **NOT ROBUST** on its own criteria, with capacity spanning **$4,736,032–$75,776,515** across arms. A3 (0.05 / 10 bps) reaches $75,776,515, above the $50M final-capacity cutoff; A5 remains $18,944,129. That showed the *level* of measured capacity is sensitive to the impact model (roughly proportional to `max_impact / impact_coefficient` in the locked book-mode implementation).

The open question that session 302 did **not** answer: at the baseline A5, is the binary **NOT SUPPORTED** verdict driven by the impact model, or by the choice of decision thresholds ($50M final / $25M oos_min)? The impact sensitivity varied impact, not the decision thresholds; the base experiment locked the thresholds at $50M/$25M and never varied them. This diagnostic isolates the threshold dimension at A5.

Scope limitation, stated up front: this diagnostic varies **only** the two decision thresholds. It does **not** re-estimate capacity, does not test the impact model, and cannot by itself separate "impact-model-tight" from "genuinely low capacity." It measures how the **binary verdict** depends on the cutoffs applied to fixed capacity measurements. The impact-model sensitivity is session 302's separate experiment.

No profitability claim is made. Capacity is not return. A SUPPORTED outcome under any threshold combo is a statement about the cutoffs, not about strategy quality, robustness, or production readiness. Not a V-number.

---

## 1. Chosen direction

**Decision-threshold sensitivity of the A5 capacity verdict on the committed `sector_etf` panel.**

- **In-scope:** the committed `sector_etf` fixtures (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) as represented by the session-302 A5 arm. No new data, no synthetic data, no live network, no carry proxy.
- **Strategy / engine configuration:** exactly the session-302 A5 configuration (`cross_sectional_momentum`, lookback ∈ {63, 126, 252}, top_quantile 0.4, bottom_quantile 0.2, `panel_pricing="book"`, 3 bps round-trip, borrow 3%/yr, funding 3%/yr, 10% max participation, 20-bar ADV, linear impact, leverage 1.0, short exposure 0.5, borrow cap 5%/yr, funding cap 3%/yr, walk-forward train 12 / test 12 / step 12 months, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, `QUANT_ALLOW_HELDOUT` unset). These are fixed inputs copied from the source JSON, not re-measured here.
- **Source of measurements:** `results/sector_etf_csmom_capacity_impact_sensitivity.json`, arm A5 only. The script reads the A5 aggregates: `final_capacity`, `oos_min_capacity`, `final_capacity_book`, `oos_min_capacity_book`, `capacity_trend.min_to_median_ratio`, and the full-panel `impact_capacity` / `participation_capacity` / `binding_asset`. It does not re-run the backtest and does not read any other arm for the verdict matrix (other arms are, at most, cited as session-302 context in the outcome note, clearly labeled as prior measurements).
- **Threshold grid (locked):** `T_final ∈ {10M, 25M, 50M, 100M, 250M}` and `T_oos_min ∈ {5M, 10M, 25M, 50M, 100M}`, a full 5 × 5 = 25-combo grid. The locked base pair is `T_final = $50M`, `T_oos_min = $25M`. All values are whole-dollar nominal capacity cutoffs; comparisons use strict `>`.
- **Why this grid:** it brackets the locked pair and the measured values from below and above, without adding levels after seeing results. The grid is fixed here; no level may be added, removed, or moved after any result.

---

## 2. Pre-registered evaluation criteria

The locked base experiment's five criteria are reused with parameterized thresholds. Criteria 1/2/4/5 use the swept thresholds; criterion 3 is fixed at the locked 0.5 trend ratio. A combo is **SUPPORTED** only if all five criteria pass; otherwise **NOT SUPPORTED**. Honest reporting for every combo. No profitability claim.

| # | Criterion | Rule at combo (T_final, T_oos_min) |
|---|-----------|-----------------------------------|
| 1 | Final basket capacity > T_final | `final_capacity > T_final` |
| 2 | Walk-forward `oos_min_capacity` > T_oos_min | `oos_min_capacity > T_oos_min` |
| 3 | Capacity trend min/median > 0.5 | `capacity_trend.min_to_median_ratio > 0.5` (fixed, not swept) |
| 4 | Book final capacity > T_final | `final_capacity_book > T_final` |
| 5 | Book `oos_min_capacity` > T_oos_min | `oos_min_capacity_book > T_oos_min` |

Reported per combo: the five booleans, the failed criterion names, the verdict, and the margin to the binding capacity (the minimum of the relevant basket/book values). The locked base pair is reported explicitly alongside the full grid.

**Regression/validity guard (pre-registered):** the source must contain arm A5 with `impact_coefficient == 0.10`, `max_impact == 0.0005`, and A5 aggregates equal to the session-301 locked values within a $1 whole-dollar tolerance (`final_capacity` rounds to $18,944,129; `oos_min_capacity` to $11,040,228; trend ratio to 0.790; `binding_asset == "XLB"`; `impact_capacity < participation_capacity`). If the source is missing A5 or does not match, the diagnostic aborts rather than silently re-baselining. The source SHA-256 is recorded in the result JSON.

---

## 3. Pre-registered falsification / decision criteria

These govern the **interpretation** of the threshold matrix, not a new profitability test.

| # | Decision criterion | Pre-registered rule |
|---|-------------------|--------------------|
| T1 | Does the binary verdict flip from NOT SUPPORTED to SUPPORTED for any pre-registered combo while impact remains the binding constraint? | Count SUPPORTED combos and list them. A flip ≥ 1 means the binary verdict is threshold-sensitive at A5. |
| T2 | Is the binding constraint still impact at every threshold combo? | Since thresholds do not enter the capacity inputs, verify the source's A5 `impact_capacity < participation_capacity` and `binding_asset` are recorded and unchanged for all combos. If any combo reports a different binding constraint, the re-application is confounded and the result is void. |
| T3 | At what threshold does each criterion flip, and how much of the NOT SUPPORTED verdict is threshold-driven vs impact-driven? | Report per-criterion flip thresholds (the measured value at which the strict `>` flips), the continuous frontier (largest T_final / T_oos_min strictly below the binding aggregates), the grid frontier, and the count of SUPPORTED combos. Decompose: the *flip* is threshold-driven by construction (thresholds are the only varied input); the *location* of the measured capacity is impact-model-driven (session 302 shows the level varies across A1–A9). State both separately; do not claim a unique causal attribution from this diagnostic alone. |
| T4 | Is the locked (50M, 25M) verdict robust to the threshold grid? | Report whether the locked pair is the only NOT SUPPORTED outcome, whether any combo is SUPPORTED, and the size of the SUPPORTED set (count and threshold pairs). |

**Classification rule (locked):**
- If ≥ 1 combo is SUPPORTED and T2 holds → classify the binary verdict as **threshold-sensitive at A5**, with a narrow/wide frontier reported. The locked NOT SUPPORTED is then a statement about the $50M/$25M cutoffs, not a capacity estimate.
- If 0 combos are SUPPORTED and T2 holds → classify the binary verdict as **threshold-robust within this grid** at A5.
- If T2 fails (binding constraint changes) → the result is **invalid/confounded**; do not classify.

In all cases, the classification is about the binary verdict and thresholds only. It is not a SUPPORTED/NOT SUPPORTED evaluation of the strategy, not a profitability result, and not a claim that the strategy is production-ready.

---

## 4. Continuous and grid frontier (derivation rule, not the result)

The pre-registration fixes the derivation rule; the script computes the numbers.

- For SUPPORTED, the binding conditions are `T_final < min(final_capacity, final_capacity_book)` and `T_oos_min < min(oos_min_capacity, oos_min_capacity_book)`, with the trend criterion independent of thresholds. The continuous frontier is therefore the open box below those two minima (strict inequality).
- The grid frontier is the subset of the locked 25 combos satisfying the same strict inequalities. The script reports both, plus the per-criterion flip thresholds.
- The script must not tune the grid or the classification after seeing the matrix. If the computed frontier differs from the derivation rule's expectation, that is a bug or a source-data mismatch, not a reason to change the grid.

---

## 5. Chronology / honesty disclosure

- The A5 aggregates are prior measurements from sessions 301–302 and are copied, not re-measured. The source SHA-256 is recorded.
- This pre-registration does not modify the locked audit, the session-301 capacity result, the session-302 impact-sensitivity result, any fixture, threshold pin, CLI default, or the 64/64 chain.
- The threshold matrix is a re-analysis of already-measured aggregates. It is not a new backtest and does not create new out-of-sample evidence. Any statement about the strategy's capacity level remains conditional on the session-302 A5 impact model.
- No number in this pre-registration is tuned to a result of this diagnostic; the A5 values cited in §0 are prior published measurements.

---

## 6. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data; no carry proxy; no fabricated data.
- No V65; this diagnostic does not extend the falsification evaluation chain (64/64 NOT SUPPORTED unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults on the locked grids.
- Real data only for evaluations; no profitability/production-readiness claim.
- Do not alter `results/sector_etf_csmom_capacity_impact_sensitivity.json`, its A5 arm, or the session-301/302 artifacts. This is a separate artifact.
- No commits unless explicitly asked.

---

## 7. Deliverables

1. This pre-registration (locked before computation).
2. `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py` — deterministic re-application script: loads the source JSON, validates the A5 baseline guard, builds the 25-combo matrix, computes per-combo criteria/verdicts, the continuous and grid frontiers, per-criterion flip thresholds, and the classification. It must not re-run the backtest.
3. `results/sector_etf_csmom_capacity_threshold_sensitivity.json` — full matrix, summary, source provenance/SHA-256, fixed parameters, classification, and the validity guard status. Deterministic (no wall-clock fields; reruns must be byte-identical except explicitly excluded runtime fields, which this script will not include).
4. `CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY_OUTCOME.md` — short outcome note: the matrix summary, the locked pair, the frontier, the T1–T4 results, the classification, the impact-model cross-reference from session 302 (clearly labeled prior context), limitations, reproduction command, and the next task.
5. A focused regression test in `skills/quantitative-backtesting/tests/` that encodes the derivation rule and the source-A5 consistency guard (e.g., 25 combos, SUPPORTED set equals the grid points strictly below the binding minima, locked pair NOT SUPPORTED, T2 invariant). The test must not assert a specific SUPPORTED count beyond what the locked grid and source values determine.

---

## 8. Approaches already avoided / do not repeat

- Do not re-run the identical session-301 or session-302 backtests and call this new evidence; the capacity measurements are deterministic and already recorded.
- Do not vary the impact model in this diagnostic; that is session 302's dimension. A5-only is the point.
- Do not loosen the locked $50M/$25M cutoffs or relabel a loose-threshold pass as a SUPPORTED strategy evaluation; a pass under swept thresholds is a threshold sensitivity result, not a strategy verdict.
- Do not edit the source JSON, its A5 arm, the locked audit, or the 64/64 chain.
- Do not treat the threshold sensitivity as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates.
- Do not commit unless explicitly asked.

---

## 9. One precise next task after this diagnostic

If the threshold sensitivity completes and the classification is recorded, the next bounded task is to **integrate the capacity frontier into the reporting convention** for future capacity experiments: require every capacity pre-registration/results to report (a) the point estimates at locked thresholds, (b) the threshold frontier at which the verdict would flip, and (c) the impact-grid range of the capacity level, so a binary SUPPORTED/NOT SUPPORTED label is never the only capacity claim. That is a methodology/reporting task, not a new strategy test. It should be scoped to the documentation and any shared reporting helper, without changing locked results or adding a V-number.

(End of file)