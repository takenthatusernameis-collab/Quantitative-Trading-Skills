# Handoff — Cross-asset borrow/cost audit report complete; resolution_floor HEAD recapture pre-registration ALREADY COMPLETE

## Session 327 addendum (2026-12-20): real-data batch advanced from 3/28 to 6/28

- Patched the next 3 of the 28 allowlisted pytest-collected `*_benchmark_aware_real_*.py` files (committed state had 3/28 from e11d94c): `test_macd_benchmark_aware_real_aapl.py`, `test_zscore_mean_reversion_benchmark_aware_real_aapl_googl.py`, `test_dual_momentum_benchmark_aware_real_aapl_googl.py`.
- Applied the session-325 template: `ALPHA_PVALUE_THRESHOLD`, `_benchmark_alpha_criterion_passes(observed)` (signed: alpha>0 AND p<0.05), `_falsification_criteria(observed)` (original 4 keys preserved), consistency assertion in the pinned test, synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha`, and `__main__` wiring.
- All three remain NOT SUPPORTED / verdict-neutral (macd alpha -0.2557 p 0.2979; zscore MR alpha +0.0766 p 0.3354; dual momentum alpha +0.1781 p 0.1339). No threshold/pin/JSON/CLI-default changes.
- Verified: py_compile clean; 3 patched files × 3 tests + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` = 17 passed in 34.46s (`/tmp/quantenv2/bin/python`); `git diff --check` clean; diff = 3 files, +189/-0; `git status --short -- results/` empty. No commits (constraint).
- Remaining: 22 of 28. Next batch of 3: bollinger triple, cross_sectional triple, donchian triple. Then ema_cross aapl, kelly aapl, macd triple, etc. (full list in the session-326 handoff).

## What changed

- **Audit report already committed**: `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` (commit 1d33914) contains the full per-class results table, directional-claim pass/fail, commodity failure highlighted, and explicit "no profitability claim."
- **Resolution_floor HEAD recapture pre-registration already complete** (subsequent sessions): pre-registration locked (`NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`, `PRE_REGISTRATION_RESOLUTION_FLOOR_HEAD.md`), both captures executed at HEAD (`results/resolution_floor_HEAD_20261218/` and `results/resolution_floor_HEAD_20261220/`), outcome DIVERGED for both, root cause pinned to commit `4d09a205` (worked-example `PARAM_GRID` 4×4→2×2 → `n_parameter_trials`; intentional scaffolding, not a regression), regression test `test_resolution_floor_head_regression.py` → 5/5 passed. No committed artifact, threshold, bound, criterion, pin, fixture, or CLI default changed. October captures in `results/resolution_floor/` untouched.
- Working tree clean (`git status` clean). No uncommitted changes.
- All regression guards green (22/22 tests pass: 3 `test_committed_json_artifacts_strict.py` + 19 `test_panel_book_normalization_regression.py`).

## What was actually verified (evidence)

- Cross-asset borrow/cost audit executed per pre-registration `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md` (chronology respected).
- 6 asset classes × 4 cost levels = 24 walk-forwards completed on committed real fixtures only.
- Directional claim (higher cost → lower Sharpe & return) holds for **5/6 classes**; **FAILS for commodity** (Sharpe rises −0.2834 → −0.2751 at 0.00→0.01).
- No class passes c4 (DSR p < 0.10) or c5 (alpha p < 0.05) at any level; consistent with equity baseline.
- No profitability claim made; honest sensitivity analysis on committed fixtures only.
- Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset; crypto funding-rate limitation chronology-locked.
- Resolution_floor regression: 5/5 tests pass (`test_resolution_floor_head_regression.py`).

## What remains unresolved

- Commodity directional-claim failure remains an open methodological question (could warrant a follow-up pre-registration if pursued).
- `REGENERATION_PLAN.md` covers TSMOM stale-artifact overwrite (18 dirs + `capacity_sensitivity.json` + doc annotations) — a separate strand; §18 does NOT exist about resolution_floor.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).

## Approaches already failed / avoided (do not repeat)

- No code changes were needed for the audit (measurement-only); report generation already complete.
- Do not re-open the 64/64 falsification tally or author V65.
- Do not weaken validation, flip `panel_warmup=True`, or move thresholds/pins/fixtures/CLI defaults.
- Do not run held-out evaluation (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED class exists).
- Do not touch the labelled dead-vintage provenance files.
- Do not re-run the resolution_floor recaptures; strand is complete (DIVERGED, root cause found, regression test green). No overwrite of October captures.

## One precise next task

Continue the real-data batch from 6/28. Next 3:
1. `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py`
2. `test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
3. `test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py`

Apply the same session-325 template, run pytest with `/tmp/quantenv2/bin/python`, confirm green + allowlist/inventory guards green + no JSON drift + only intended edits, then continue in batches of 3. Do not commit unless explicitly asked.

## Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset
- Offline, committed fixtures only; no live network
- No V65; falsification chain 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All regression guards remain green
- Real data only for evaluations; no profitability claims
- No commits unless explicitly asked

(End of file)