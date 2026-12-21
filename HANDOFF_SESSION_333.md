# Handoff — Session 333: REGENERATION_PLAN executed (18 stale TSMOM artifact dirs → normalized book) + regression baseline re-verified green

## What changed

Executed the pre-registered `REGENERATION_PLAN.md` honesty fix: all 18 committed `time_series_momentum` capacity artifacts were regenerated from stale pre-normalization (raw-unit book, per-period max gross_book = 3.0) to the current normalized book (per-period max gross_book = 1.0). Working tree is left **dirty and uncommitted** (~56 files) per the constraint "no commits unless explicitly asked."

Regenerated artifact directories (all under `skills/quantitative-backtesting/`):
- `results_capacity/time_series_momentum` (coeff ≤5, baseline; produces capacity_book = 9,547,472.26)
- `results_capacity_at_scale/time_series_momentum_at_capacity` (coeff ≤5, initial-capital re-derived from dir 1 = 9,547,472.26, not rescaled)
- `results_capacity_impact_cost/time_series_momentum_maximpact`, `_maximpact_0005` (duplicates of baseline)
- `results_tsmom` (impact=0 baseline)
- `results_capacity_impact_cost/time_series_momentum_max_impact`, `_max_impact_5bps`, `tsmom_max_impact_5bps` (max_impact 0.0005)
- `results_capacity_impact_cost/time_series_momentum_regime_impact`, `_regimeimpact`, `tsmom_regime_impact` (regime impact coeffs)
- `results_capacity_at_scale/tsmom_coeff{100,200,400,500,600,800,1000}_at_100k` (non-linear coefficient sweep, each fully re-run)

Annotations (honesty: mark stale figures so they are not misread as current):
- 8 live docs, 27 lines annotated with ` [STALE — see REGENERATION_PLAN.md]` (results_capacity/README.md, results_capacity_at_scale/README.md, results_capacity_impact_cost/{README.md,comparison.md,COMPARISON_REAL_IMPACT_COST.md,REAL_IMPACT_COST_COMPARISON.md}, results_cross_sectional_book/BASELINE_CONVENTION.md)
- 6 historical handoffs annotated: HANDOFF_SESSION_190, 193, 194, 284, 285, 286.

Not changed (verified already current): `results_capacity/capacity_sensitivity.json` — all 4 TSMOM coeff points (0.5, 1.0, 2.0, 5.0) match independent fresh regenerations exactly (e.g. coeff 1.0 capacity_book 9,547,472.26), so it did NOT need regeneration; the plan's "19th stale artifact" claim is outdated for this file.

Also this session re-ran the assigned focused regression slice: **83 passed, 11 skipped** (quick files) and **269 passed** (`test_walk_forward.py`, ~5 min; only expected flat-signal UserWarnings). Baseline green.

## What was actually verified (evidence)

- `python3 -m pytest <6 quick regression files> -q -p no:cacheprovider --tb=short`: 83 passed, 11 skipped in 16.68s.
- `python3 -m pytest skills/quantitative-backtesting/tests/test_walk_forward.py -q ...`: 269 passed in 4m54s (warnings only).
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py`: 3/3 PASS (strict parse, finite values, repaired field conventions).
- `python3 -m pytest skills/quantitative-backtesting/tests/test_panel_book_normalization_regression.py -q ...`: 19 passed (normalization fix correct).
- `skills/quantitative-backtesting/tests/test_real_market_data_provenance.py`: 5/5 passed (fixtures match PROVENANCE manifest; not stale).
- Regenerated dir 1 `walk_forward_summary.json`: `capacity_book = 9,547,472.25947056`, `oos_sharpe = 0.8989088625231337` — matches `capacity_sensitivity.json` coeff 1.0 exactly and the REGENERATION_PLAN's expected normalized $9,547,473.
- All runs used system `python3` (numpy 2.5.5 / pandas 3.1.2), `QUANT_ALLOW_HELDOUT` unset, offline/committed fixtures only, no live network. Each walk-forward ~2.3s.
- `git status --short`: 56 files modified, all unstaged, no commits.

## What remains unresolved

- Working tree is dirty (~56 files) and **nothing committed** (per constraint "no commits unless explicitly asked"). The regeneration fix is not durable until committed.
- `HANDOFF_SESSION_BLOCKED.md` (resolution_floor code triage) remains blocked: the October commits `6415fba1`, `40c48c2b`, `42e7ebda` are absent from this single-commit checkout (squashed away), so `git diff` on `walk_forward.py`/`measure_resolution_vs_sample_size.py` cannot be performed. numpy/pandas ARE available (system python3), but the missing commits are the hard blocker. No speculative edits to those scripts (prohibited without pre-registered restore experiment).
- No new pre-registration / no V65 / no held-out (`QUANT_ALLOW_HELDOUT` stays unset).

## Approaches already failed / avoided (do not repeat)

- Re-doing already-green reproducibility files (47-file sweep complete in prior sessions).
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED).
- Regenerating `capacity_sensitivity.json` — verified already current (4/4 points match fresh regen); re-running would be a no-op.
- Speculative edits to `walk_forward.py` / `measure_resolution_vs_sample_size.py` (resolution_floor triage blocked on absent commits).
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.

## One precise next task

**Review and commit the uncommitted REGENERATION_PLAN diff (~56 files: 18 normalized TSMOM artifact dirs + annotated docs/handoffs), then re-run the focused regression slice to confirm the baseline is still green.**

```
# From repo root:
git status --short                         # inspect: expect 56 M, all results_* + annotated .md
git diff --stat                            # review scope
# (only if explicitly authorized to commit)
git add skills/quantitative-backtesting/results_capacity skills/quantitative-backtesting/results_capacity_at_scale skills/quantitative-backtesting/results_capacity_impact_cost skills/quantitative-backtesting/results_tsmom skills/quantitative-backtesting/results_cross_sectional_book HANDOFF_SESSION_190.md HANDOFF_SESSION_193.md HANDOFF_SESSION_194.md HANDOFF_SESSION_284.md HANDOFF_SESSION_285.md HANDOFF_SESSION_286.md
git commit -m "chore(quant): regenerate stale TSMOM capacity artifacts to normalized book"
python3 -m pytest skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py skills/quantitative-backtesting/tests/test_walk_forward.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short   # expect green
```

Requires explicit commit authorization (constraint: no commits unless asked). If not authorized, leave the tree dirty and select a new bounded methodological gap (honesty/robustness/reproducibility, not another falsification test) — e.g. unblocking the resolution_floor triage requires obtaining the absent October commits from upstream first.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no threshold/bound/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened; all regression guards remain green.

(End of file)
