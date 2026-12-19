# Handoff — cross-asset borrow/cost audit executed and reported (2026-12-18)

## What changed

The previous session's assigned task — regenerate the cross-asset-class borrow/funding realism audit on committed fixtures and consolidate it into a durable report — is complete. No skill code, fixtures, thresholds, pins, or CLI defaults were changed; no commit was made.

New durable artifacts:

- `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` — full audit report: locked grid, 24 results, criteria matrix, cost-mechanism evidence, commodity selection-artifact diagnosis, chronology/held-out disclosure, prior-table discrepancy, limitations, reproduction, and next task.
- `audit_cross_asset_borrow_cost_realism.py` — deterministic reproduction runner (locked grid, manifest, per-fixture SHA-256, criteria, exposure/selection diagnostics). sha256 `c7b72b7e158213fdf6ae90870a73b8e3e3d8aebb2a18058be8da0204352eebc0`.
- `results/cross_asset_borrow_cost_realism.json` — 24 rows plus metadata; sha256 `7353efdcbf4bfdb4b0bdad38e73a40439187425b1e0ee8cb22fde23db66891a0`.

The pre-registration sha256 is `80500a88fc16eb1e5922c46e8a53cb3e9a659bb8b76a61ae10593699e1702922`.

## What was actually verified (evidence)

Executed the locked grid exactly: 6 classes × 4 levels = **24 walk-forwards**, 184 period-folds, all finite/non-NaN, all PIT-passed, all periods with position. Runtime ~50 s.

- **Determinism:** a second full run to `/tmp/repro_check2.json` had **0 non-timing diffs** across all 24 rows and identical criteria, selection, and exposure blocks. `py_compile` passes.
- **Regression guards:** `test_walk_forward_benchmark_common_window.py` + `test_panel_book_normalization_regression.py` + the short-capable borrow-cost test → **49 passed, 1 pre-existing warning** (symmetric-quantile flat-signal warning; unrelated).
- **Cost mechanism:** 0/184 folds with `gross_book > 1` beyond 1e-12 (max `1.0000000000000002`); 48/184 folds with negative net exposure. The funding leg (gross > 1x) is inert; borrow has short exposure in 48 folds. Per class (summed over levels): futures 4, fx 12, commodity 16, sector 4, index 8, largecap 4.
- **Commodity selection:** the only class with cost-level parameter-selection changes. Fold index 3 switches lookback 126 (0.00) → 63 (≥0.01); all other classes are selection-stable. The switch coincides exactly with the 0.00 → 0.01 Sharpe uptick (−0.2834 → −0.2751); at 0.03/0.05 the selection remains 63 and Sharpe declines (−0.3435, −0.4119). This is a strong candidate mechanism, not proof.
- **Criteria:** directional 5/6 (commodity fails c1 only; all pass c2). DSR p ∈ [0.7421, 0.9988] and alpha p ∈ [0.0900, 0.9591]; every class fails c4 (p < 0.10) and c5 (p < 0.05). Only futures (0.4033) and largecap (0.6854) have positive frictionless Sharpe. No profitability claim.
- **Prior-table discrepancy:** the prior handoff's futures alpha p (0.1278 → 0.2335) differs from the reproducible run (0.1260 → 0.2308) in the 4th decimal; all strategy metrics match the prior table exactly and the other five classes match to 4 decimals. The report uses the reproducible values and flags the prior cells as a documentation inconsistency. Cause not established; no verdict changes (alpha p far above 0.05).
- **Chronology:** the locked grid has no held-out carve-out (`held_out_start: null`); results use full history through 2025-12-30. The audit is diagnostic, not a SUPPORTED/NOT SUPPORTED evaluation; no selection/verdict used the final window. A futures-only ad hoc spot check with 2024-12-30 excluded (5 folds) gives Sharpe 0.6208 → 0.4769, return 0.3628 → 0.2762, DSR p 0.9267 → 0.9814, alpha p 0.0751 → 0.1387 — still monotone and non-significant. Not part of the locked grid.

## Falsification chain status

The numbered falsification chain is **64/64 NOT SUPPORTED (V1–V64)**; there is no V65. The capacity tests executed in sessions 300–302 (futures TSMOM, sector ETF TSMOM/CSMOM, and the sector ETF impact-model sensitivity) are separate pre-registered strands and are **not** counted in the numbered chain. Some earlier handoffs used the phrase "65/65"; that was a miscount that added separate capacity strands to the chain total. The authoritative tally is 64/64.

## What remains unresolved / next task

**One precise next task:** Pre-register, before any measurement, a fixed-selection diagnostic for the commodity fold-3 selection artifact. Hold fold 3 at the frictionless lookback 126 (or otherwise freeze the frictionless selection) while sweeping borrow/funding at the locked levels, on the committed commodity fixtures only. Pre-register the falsification criteria before running (e.g., whether the 0.00 → 0.01 Sharpe uptick disappears; whether the remaining adjacent pairs still decline; whether the result is selection-induced or a genuine finite-sample/cost-model effect). Run it, report honestly, and record it as a new pre-registration/artifact if material. Do not alter the locked audit grid or this report's historical results.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; no threshold/pin/fixture/CLI-default moves; no `panel_warmup=True`; no weakening of validation; real data only for evaluations; no fabricated results; no commits unless explicitly asked.

**Other known pending item (separate from this audit, not a substitute for the next task):** the seven stale TSMOM documentation files from session 287's follow-up still carry pre-normalization figures (+77.20%, Sharpe 1.0883, $3,182,491, etc.) and `[STALE]` markers; that doc reconciliation remains unexecuted. Do not bulk-regenerate; use the current normalized 18-dir table in `HANDOFF_SESSION_287.md` (return +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26 for the c=1 baseline, etc.).

**Chronology caveat for any follow-up:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not document one. A held-out-excluded variant needs a new pre-registration and explicit adoption of a uniform window; do not present it as a replication of the locked results.

## Approaches already failed / avoided (do not repeat)

- No code was changed for this session (measurement/documentation only), so there are no failed-code approaches.
- Do not re-run the identical 24-run grid and call it new evidence; the result is deterministic and already recorded.
- Do not "fix" the commodity non-monotonicity by changing the locked grid, thresholds, or selection after seeing results; that would violate the pre-registration. The next step is a separate pre-registration.
- Do not treat the commodity selection coincidence as proven causation; the fixed-selection diagnostic is required.
- Do not re-open the chronology-locked crypto funding-rate limitation or author V65.
- Do not fabricate the prior scratch data or the absent `/tmp/borrow_cost_audit_results.json`; the committed JSON is the durable record.

## One precise next task (restated)

**Pre-register and run the commodity fixed-selection diagnostic** (fold 3 held at lookback 126; locked cost levels; committed commodity fixtures only; falsification criteria written before measurement). Deliver the pre-registration, the fixed-selection results table, and an honest classification: selection-induced c1 failure vs genuine finite-sample/cost-model effect. If the uptick persists under fixed selection, that is a new methodological finding; if it disappears, the locked audit's c1 FAIL should be annotated as selection-induced without rewriting the locked historical results.

(End of file)