# Handoff — Cross-asset borrow/cost audit report complete; resolution_floor HEAD recapture pre-registration ALREADY COMPLETE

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

Run a focused regression slice to lock the baseline, then select the next bounded methodological gap:

```
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_walk_forward.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short
```

Expect green. After that, inspect `REGENERATION_PLAN.md` (TSMOM stale-artifact overwrite) and `NEXT_DIRECTION_PREREGISTRATION_*` files for the next preregistered direction. Do not commit unless explicitly asked.

## Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset
- Offline, committed fixtures only; no live network
- No V65; falsification chain 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All regression guards remain green
- Real data only for evaluations; no profitability claims
- No commits unless explicitly asked

(End of file)