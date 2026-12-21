# Handoff — next agent task: NORMALIZED-BOOK REGRESSION GUARD (bounded, honesty/robustness)

## State of play (this session)

The session-333 assigned task — "Review and commit the uncommitted REGENERATION_PLAN diff (~56 files) then re-run the focused regression slice" — is **already complete**: the working tree is **clean**, all 18 TSMOM capacity artifact dirs + `capacity_sensitivity.json` + doc/handoff annotations are committed and normalized.

### What was verified (evidence)
- Focused regression slice: `test_cpcv_records_regime_analysis.py`, `test_cpcv_sma_crossover_real_aapl.py`, `test_reporting.py`, `test_root_simple_momentum_real_aapl.py`, `test_root_scripts_pit_bias_controls.py`, `test_resolution_floor_head_regression.py`, `test_committed_json_artifacts_strict.py`, `test_panel_book_normalization_regression.py` → **105 passed, 11 skipped** (green, 18.36s).
- Durability scan of every committed `*tsmom*/walk_forward_summary.json` + `*time_series_momentum*/walk_forward_summary.json`: all carry **normalized-book** values, matching `REGENERATION_PLAN.md` §9 exactly (coeff≤5: capacity_book 9,547,472.26 / sharpe 0.8989; regime: 11,682,341.15 / 0.8990; coeff 100: 95,474.72 / 0.8662; coeff 1000: 14,969.12 / **−0.1899** sign change; impact=0 `results_tsmom`: sharpe 0.8992, capacity_book None as expected). **No stale raw-unit values** (≈3.18M capacity / ≈1.0883 sharpe) remain.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no commits made this session (nothing to commit).

## What remains unresolved
- No assigned task is pending. Chronology-locked / blocked items (do NOT reopen): resolution_floor code triage (absent October commits `6415fba1`, `40c48c2b`, `42e7ebda` — see `HANDOFF_SESSION_BLOCKED.md`); §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated, `QUANT_ALLOW_HELDOUT` unset); no V65; falsification tally 64/64 NOT SUPPORTED.

## One precise next task

**Add a regression guard test that locks in the normalized-book regeneration as an executable invariant**, so a future overwrite/regeneration cannot silently reintroduce stale raw-unit TSMOM capacity artifacts.

Create `skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py` that:
1. Discovers every committed `*tsmom*/walk_forward_summary.json` and `*time_series_momentum*/walk_forward_summary.json` under `skills/quantitative-backtesting/`.
2. For each, reads `summary.capacity_book` and `summary.oos_sharpe`.
3. FAILS if any `capacity_book` is in the stale raw-unit range (≈3,182,491 × any integer scale, i.e. ≥ 3,000,000) OR any `oos_sharpe` ≈ 1.0883 (stale raw-unit), since normalized values are ≤ ~11.7M capacity and ≤ ~0.90 sharpe for coeff ≤1000 (high-coeff dirs are legitimately smaller, e.g. coeff 1000 → 14,969 / −0.1899).
4. Passes when all artifacts are normalized (current committed state must pass).

Run it with the focused slice and confirm green. Do NOT change thresholds, pins, fixtures, CLI defaults, or `panel_warmup`; do not weaken validation; `QUANT_ALLOW_HELDOUT` stays unset; no commits unless explicitly asked.

### Constraints (preserve)
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; no new falsification test; tally 64/64.
- Do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults.
- All regression guards must remain green; regression slice command in `HANDOFF_SESSION_CURRENT.md` / `HANDOFF_SESSION_NEXT.md`.

## Approaches already failed / avoided (do not repeat)
- Re-doing the 47-file benchmark_aware_real reproducibility sweep (complete, all green).
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Re-opening resolution_floor triage / §8.5 / held-out (chronology-locked or gated).
- Speculative edits to `walk_forward.py` / `measure_resolution_vs_sample_size.py`.
