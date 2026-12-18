# Handoff — n_trials diagnostic complete; provenance fix applied; original config unrecoverable

**Status:** The n_trials diagnostic (`NEXT_DIRECTION_PREREGISTRATION_N_TRIALS_DIAGNOSTIC.md`) was executed and its results committed in `30c720e` (files in `results/n_trials_diag/`). The provenance bug in `capture_resolution_floor.py:_measured_block` (draws_per_configuration = 0 for real-data WF captures) was already fixed in `3b3bd1a` and verified by re-capturing the WF artifact to `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504_provenance_fixed.json`. No tracked files modified, no commits made this session.

## What changed

- **Diagnostic results verified (untracked re-run):**
  - Baseline HEAD config (2500 bars, seed 7, no_effect, shipped, OOS): `n_parameter_trials = 78` (31 periods, matches new cost sweep seed 7).
  - TSMOM grid (lookback {20,60,120} × allow_short {T,F}): 57 trials — **fewer** than baseline despite more declared combos.
  - WF window train 3 / test 2: 122 trials (55 windows).
  - WF window train 12 / test 2: 138 trials (51 windows).
  - Panel warmup: not measurable (`_run_validation` does not accept `panel_warmup`; it is a CLI-layer flag for `walk_forward_analysis`, not used by the OOS path).

- **WF provenance fix re-capture:**
  - New file: `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504_provenance_fixed.json`
  - Payload identical to prior HEAD capture (deterministic).
  - `provenance.measured.draws_per_configuration` = 1 (was 0).
  - `provenance.measured.series` = ["real_history_prefix"] (added).
  - `script_commit` updated to `30c720e`; environment unchanged (Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2).

- **No commits.** `git status` shows only the new provenance-fixed WF file as untracked.

## What was actually verified (evidence)

- Original committed 2500 OOS trials (seed 7): no_effect 233, effect 189 (from `results/resolution_floor/cost_sweep_2500_5000_10000.json`, script commit `42e7ebda` absent from shallow history).
- HEAD baseline (seed 7): 78 / 62 (ratio ~0.33). Median ratio across all 324 cost-sweep rung-paths: 0.327.
- TSMOM 6-config grid yields **fewer** trials (57) → grid size alone cannot explain higher original count.
- Train-12 window yields 138 trials (0.59× original) → window config alone cannot explain.
- Panel warmup not in play for trial enumeration on OOS path.
- **Conclusion:** No single variant reproduces the original 233/189 trials. The original configuration (strategy/param grid, validation window, warmup) is **not recoverable from available evidence**.

## What remains unresolved

1. The exact original parameter grid and validation configuration that produced 233/189 trials at 2500 bars. A combined-variant experiment (e.g., 12-config sma grid × train-12 window) could be tested but requires its own pre-registration; it is not part of the completed diagnostic.
2. The diagnostic summary (`diag_summary.md`) states "Outputs are untracked scratch ... nothing committed" but the files were committed in `30c720e` — stale text.
3. The `resolution_floor` HEAD recapture gate remains **DIVERGED** for both WF sweep and cost sweep (pre-registration `RESOLUTION_FLOOR_HEAD_RECAPTURE_OUTCOME.md`).
4. Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset.
5. The October captures in `results/resolution_floor/` remain historical reference; HEAD captures are dated snapshots in `results/resolution_floor_HEAD_20261218/`.

## Approaches already failed / avoided (do not repeat unchanged)

- Testing grid size alone (tsm 6 configs) → fewer trials.
- Testing window config alone (train 12 / test 2) → 138, still far short of 233.
- Testing `panel_warmup` → not applicable to OOS path trial enumeration.
- Re-running full multi-hour cost sweep before isolating the ~3× trial-count change → wasteful.
- Treating the new HEAD captures as replacements for October captures → prohibited by pre-registration and dated-snapshot convention.
- Expecting to recover original config from shallow history → original script commits (`6415fba…`, `42e7ebda…`) absent; `git cat-file` fails.
- Mutating environment to original Python 3.12.3 / numpy 2.5.4 / pandas 3.0.6 → not available in this environment.

## One precise next task

**Formulate the next methodological pre-registration for a new testable quantitative trading hypothesis and execute its falsifiable evaluation, following the established pre-registration → measurement → outcome pattern.** The `resolution_floor` divergence is documented as an unresolved provenance gap; the n_trials diagnostic has exhausted single-variant explanations. If a combined-variant n_trials experiment is desired, author a new pre-registration (e.g., 12-config sma grid × train-12 window at 2500 bars) before any measurement. Otherwise, pivot to the next quant research direction (e.g., a regime-conditioned signal, a different strategy class, or a capacity/liquidity hypothesis) with a fresh pre-registration.

**Constraints (preserve):**
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No V65; falsification tally unchanged (64/64 NOT SUPPORTED).
- No validation weakening, no `panel_warmup` default flip, no threshold/pin/fixture/CLI default changes.
- Real data only for evaluations; synthetic fixtures for machinery checks.
- No commits unless explicitly asked; keep `results/resolution_floor/` untouched.
- The provenance-fixed WF capture is an untracked artifact; do not overwrite the October captures.

---

End of handoff.