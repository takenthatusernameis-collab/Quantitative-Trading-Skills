# Handoff — Session 334: assigned task complete (commit + verify all-artifacts capacity guard); new gap found: 18 capacity-bearing artifacts have no guard

## State of play (this session)

The previous agent's assigned task — **commit + verify the new all-artifacts capacity normalization guard** — is complete.

- `skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py` is **committed at HEAD `a674ca3`** (commit also contains this handoff; the guard is 143 lines). Tree was clean at session start.
- Commit message is empty (repo pattern: recent auto-commits `a674ca3`, `a26b68a`, `755faac` all have blank subjects). Do **not** amend/force-push a pushed commit without explicit authorization; branch is up to date with `origin/main`.
- All three capacity guards pass standalone and under pytest:
  - `test_capacity_normalization_all_artifacts_regression.py`: 4/4
  - `test_normalized_book_tsmom_artifacts_regression.py`: 4/4
  - `test_capacity_sensitivity_normalized_regression.py`: 4/4
- Focused regression slice (all three guards + cpcv records/sma crossover/reporting/simple-momentum-real/pit-bias/resolution-floor-head): **95 passed, 11 skipped in 15.60s (green)**.

## What was actually verified (evidence)

- `python3 test_capacity_normalization_all_artifacts_regression.py`: 4/4 passed (standalone `main`).
- `python3 -m pytest <three guard files> -q`: **12 passed** in 0.16s.
- Focused slice: **95 passed, 11 skipped** in 15.60s (the 91/11 figure in the prior handoff was before the new guard's 4 tests were in the slice; 95 is the correct current count).
- Mutation check of the guard's detectors: `3,182,491.0` → stale; `1.0883` → stale; non-numeric (e.g. `"3182491"`) → stale; clean values (`11,200,064.75`, `0.899237473947313`) and `None` → not stale. Detection is real, not a vacuous pass.
- Coverage audit (new): `skills/quantitative-backtesting/results_*/**/walk_forward_summary.json` containing a `summary.capacity_book` key = **42 artifacts**.
  - Covered by the new all-artifacts guard (glob `results_*/walk_forward_summary.json`, one level): **5** (results_cross_sectional_book, results_dual_momentum, results_regime_conditioned_tsmom, results_regime_conditioned_tsmom_wf, results_tsmom).
  - Covered by `test_normalized_book_tsmom_artifacts_regression.py` (`*tsmom*` / `*time_series_momentum*` anywhere): **22**.
  - **GUARD GAP: 18 artifacts are covered by neither guard** (all currently clean/normalized):
    - `results_capacity/cross_sectional_momentum/`
    - `results_capacity/dual_momentum/`
    - `results_capacity_at_scale/cross_sectional_momentum_at_capacity/`
    - `results_capacity_at_scale/dual_momentum_at_capacity/`
    - `results_capacity_impact_cost/cross_sectional_momentum_max_impact/`, `_max_impact_5bps/`, `_maximpact/`, `_maximpact_0005/`, `_regime_impact/`, `_regimeimpact/`
    - `results_capacity_impact_cost/csmom_max_impact_5bps/`, `csmom_regime_impact/`
    - `results_capacity_impact_cost/dual_momentum_max_impact/`, `_max_impact_5bps/`, `_maximpact/`, `_maximpact_0005/`, `_regime_impact/`, `_regimeimpact/`
  - Families: 8 cross_sectional_momentum, 8 dual_momentum, 2 csmom. Current values are normalized (e.g. CS `capacity_book ≈ 11,200,064.75`, DM `≈ 4,989,707.52` / `6,105,434.39`, CSMOM `≈ 13,704,462.69` / `6,105,434.39`), so an extension passes today but locks against future regressions.

## What remains unresolved

- **The 18-artifact guard gap** is the next task below. This is the highest-value open item: it is the exact class of defect the prior two sessions were eliminating (silent return to stale raw-unit TSMOM capacity values), and it currently affects the cross_sectional_momentum / dual_momentum / csmom capacity families.
- This handoff file is **uncommitted** (constraint: no commits unless explicitly asked). The committed guard at `a674ca3` is durable; this gap note is on disk only.
- Chronology-locked / blocked (do NOT reopen): resolution_floor code triage (absent October commits — `git cat-file -t 4d09a205` invalid; see `HANDOFF_SESSION_BLOCKED.md`); §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py` (gated); no V65; falsification tally 64/64 NOT SUPPORTED.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled; do not regenerate in place).

## One precise next task

**Extend the capacity-normalization guard to all 42 capacity-bearing `results_*/**/walk_forward_summary.json` artifacts (or add a sibling guard for the 18 gap files), then prove it fails on a stale mutation and passes on the current tree.**

Concretely:
1. In `skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py`, change `_discovered_artifacts()` from `SKILLS_DIR.rglob("results_*/walk_forward_summary.json")` to `SKILLS_DIR.rglob("results_*/**/walk_forward_summary.json")` (or add a second pattern for the 18 paths). Keep the existing stale detector (`3,182,491.0` / `1.0883`, `REL_TOL=1e-3`) unchanged.
2. Add/adjust one assertion so the discovery count is pinned (expect 42; if the glob pulls in unintended files, scope to `results_capacity*` / `results_capacity_at_scale*` / `results_capacity_impact_cost*` explicitly rather than weakening the detector).
3. Verify:
   - `python3 test_capacity_normalization_all_artifacts_regression.py` → 4/4 (or 5/5 with a pinned-count test).
   - `python3 -m pytest <three guard files> -q` → expect 12 passed (13 if a new test is added).
   - Focused slice: `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py skills/quantitative-backtesting/tests/test_cpcv_records_regime_analysis.py skills/quantitative-backtesting/tests/test_cpcv_sma_crossover_real_aapl.py skills/quantitative-backtesting/tests/test_reporting.py test_root_simple_momentum_real_aapl.py test_root_scripts_pit_bias_controls.py skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py -q -p no:cacheprovider --tb=short` → expect green (~95 passed, 11 skipped baseline).
4. **Mutation proof (required):** back up one gap file (e.g. `results_capacity/cross_sectional_momentum/walk_forward_summary.json`), set its `summary.capacity_book` to `3_182_491.0` (and/or `oos_sharpe` to `1.0883`), confirm the guard fails with a clear path, restore the original bytes, and confirm `git status` shows no diff for that file.
5. Commit only if explicitly authorized; otherwise leave the change uncommitted and report the exact diff.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened; no commits unless explicitly asked. Do **not** reopen resolution_floor / held-out / §8.5 / V65.

## Approaches already failed / avoided (do not repeat)

- Re-doing the 47-file benchmark_aware_real reproducibility sweep (complete, all green).
- Adding another strategy falsification test (batch complete, 64/64 NOT SUPPORTED, no V65).
- Re-opening resolution_floor triage / §8.5 / held-out (chronology-locked or gated).
- Speculative edits to `walk_forward.py` / `measure_resolution_vs_sample_size.py`.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Amending/rewriting the pushed `a674ca3` empty-message commit without authorization.
- Assuming the 5-artifact glob was exhaustive — it was not; the 18-file gap is real.

(End of file)