# Handoff — cross-asset borrow/cost audit executed and reported (2026-12-18)

> **Active handoff: `HANDOFF_SESSION_310.md` (2026-12-19).** This file is
> superseded by 310; read 310 for the current task, evidence, and next task.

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

**This session's assigned task is complete:** the commodity fixed-selection diagnostic was executed and verified (see §Completed below). No threshold/pin/fixture/CLI-default moves; locked audit grid and `results/cross_asset_borrow_cost_realism.json` untouched; `QUANT_ALLOW_HELDOUT` remains unset; no V65; nothing committed.

**Completed this session (verified):**
- Pre-registration `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md` (sha256 `d72b85df1acc0e01cfb4d4fa697efd2e2b70ece581ddabbcacf9b8fb53c1fb0e`) and runner `audit_commodity_fixed_selection.py` already existed; the runner was executed against committed `commodity_real/` fixtures (DBA, DBC, GLD, SLV, UNG, USO), Protocol C 24/12/12, book pricing, 3 bps round-trip, borrow==funding ∈ {0.00, 0.01, 0.03, 0.05}, all folds frozen at the frictionless selection (folds 0–1 lookback 63; folds 2–7 lookback 126 — fold 3 held at 126 at every level).
- Determinism: two full runs identical excluding wall-clock `elapsed_s`.
- Normal rows reproduce the locked audit commodity rows exactly: Sharpe −0.2834 → −0.2751 → −0.3435 → −0.4119 (the 0.00 → 0.01 uptick, c1 FAIL); all PIT-passed, gross_book never > 1, 3–4 net-negative folds per level.
- Fixed rows: Sharpe −0.2834 → −0.3192 → −0.3906 → −0.4620, strictly decreasing at every step; total return −0.1134 → −0.1321 → −0.1684 → −0.2032, strictly decreasing. Uptick disappears → **F3 PASS**.
- Classification: **selection-induced** — the cost change altered fold 3's selected lookback (126 → 63 at ≥ 0.01), and lookback 63's fold-3 OOS return masked the borrow-cost degradation. The c1 FAIL is annotated as selection-induced; locked historical results are NOT rewritten.
- Regression guards: `test_import.py`, `test_root_fixed_selection_all_classes.py`, `test_root_simple_momentum_real_{aapl,googl,msft}.py`, `test_root_simple_momentum_cost_real_aapl.py` → **13 passed, 0 failed**.
- Artifacts: `results/commodity_fixed_selection_fold3.json` regenerated (the previously committed copy was stale — it did not match current code; sha256 now `258825e2e2e6b0190814bd148f7bb81a8703f0c6e05831214f1310301995af768f`); the sibling stitching-design artifact `results/commodity_fixed_selection.json` (sha256 `1c3aaaacef6181eceda6dbda49aacbe81c3b28aafc49e06ccd94e2dcab5374b0`) matches `COMMODITY_FIXED_SELECTION_DIAGNOSTIC.md` exactly and reports the same fixed sequence (−0.2834 → −0.3192 → −0.3906 → −0.4620).
- No profitability claim: every diagnostic Sharpe is negative; DSR p ∈ [0.8624, 0.9916], alpha p ∈ [0.5079, 0.7751] — all non-significant.

**Next task for the next agent (separate from this diagnostic):** reconcile the seven stale TSMOM documentation files from session 287's follow-up that still carry pre-normalization figures (+77.20%, Sharpe 1.0883, $3,182,491, etc.) and `[STALE]` markers (locate via `grep -rl "\[STALE\]" --include="*.md" .`). Use the current normalized 18-dir table in `HANDOFF_SESSION_287.md` (return +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26 for the c=1 baseline, etc.) as the reference. Doc-text/marker updates only; do not bulk-regenerate committed result directories and do not present stale figures as current. No commits unless explicitly asked.

**Chronology caveat for any follow-up:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not document one. A held-out-excluded variant needs a new pre-registration and explicit adoption of a uniform window; do not present it as a replication of the locked results.

## Approaches already failed / avoided (do not repeat)

- Do not re-run the identical 24-run locked grid and call it new evidence; the result is deterministic and already recorded.
- Do not "fix" the commodity non-monotonicity by changing the locked grid, thresholds, or selection after seeing results; that would violate the pre-registration's locking rule.
- Do not treat the commodity selection coincidence as proven causation without the fixed-selection diagnostic (now done: selection-induced).
- Do not re-open the chronology-locked crypto funding-rate limitation or author V65.
- Do not fabricate scratch data; committed JSONs are the durable records. The stale `results/commodity_fixed_selection_fold3.json` was regenerated rather than trusted or left inconsistent with current code.

(End of file)