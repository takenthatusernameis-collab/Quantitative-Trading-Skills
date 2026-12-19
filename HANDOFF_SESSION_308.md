# Handoff — Session 308: resolution_floor HEAD recapture determinism confirmed; root cause isolated to environment/upstream data, not resolution logic

## What changed

Nothing in the working tree. All measurement output was written to `/tmp` scratch only; `git status` is clean; no commits made (standing constraint). `results/resolution_floor/` committed October captures untouched; `results/resolution_floor_HEAD_20261218/` untouched.

## What was actually verified (evidence)

**Determinism (pre-registration §4) — PASSED.** Re-ran both HEAD captures twice each via `capture_resolution_floor.py` (locked commands from `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`, `env -u QUANT_ALLOW_HELDOUT`, offline/committed fixtures only) to `/tmp/det_cost_run{A,B}.json` and `/tmp/det_run{A,B}_wf.json`. Both pairs are **byte-identical excluding `measured_at_utc`** (cost sweep runA==runB, WF sweep runA==runB). The HEAD measurement is deterministic, not one-off.

**Committed HEAD-capture reproducibility at current HEAD — CONFIRMED.** A fresh recapture at current HEAD (`540a7de6`) reproduces the committed `results/resolution_floor_HEAD_20261218/` capture measurements exactly; the only provenance difference is `script_commit` (committed capture was taken at `40c48c2b`; environment, fixture_construction, plausibility_bounds, and full payload identical). So the committed HEAD captures are faithful at their commit, and current HEAD adds no measurement-affecting change for this resolution output.

**Root-cause isolation (Oct → HEAD divergence):**
- The Oct-era commits `42e7ebda` (cost sweep) and `6415fba1` (WF sweep) **ARE ancestors of current HEAD** (contrary to `HANDOFF_SESSION_307.md`/OUTCOME.md, which claimed they were unavailable). So the Oct-era framework code IS inspectable in-repo.
- `walk_forward.py` resolution/deflation functions — `_build_test_resolution`, `minimum_detectable_sharpe`, `minimum_detectable_alpha`, `_solve_minimum_effect`, `_normal_quantile`, `_deflation_z_score`, `_annualization_factor`, `deflated_sharpe_ratio`, `deflated_alpha_ratio`, `PLAUSIBLE_MAX_ANNUALIZED_*`, `TEST_RESOLUTION_TARGET_P_VALUE` — have **0 changed lines between the Oct-era commit and current HEAD** (`git diff 42e7ebda 540a7de6`). So the minimum-detectable-effect computation logic itself did NOT change between Oct and HEAD.
- The environment DID change: python 3.12.3/numpy 2.5.4/pandas 3.1.0 (Oct) → 3.14.4/2.5.5/3.1.2 (HEAD). `walk_forward.py` also has 112 added lines between capture commit `40c48c2b` and HEAD (none in resolution functions).
- `scipy` 1.18.1 is installed; the resolution measurement itself does not import scipy (only `regime_detection.py`/`utils.py` do), so scipy was never a blocker for this measurement.

**Conclusion:** the Oct→HEAD divergence (cost sweep 0/162 passing, WF sweep 0/5 passing per OUTCOME.md) is NOT explained by the resolution-computation logic changing. It is attributable to environment drift (numpy/pandas version behavior affecting upstream returns/trial statistics) and/or other `walk_forward.py` changes affecting the data fed into resolution. The two cannot be separated without re-running the Oct-era code under the Oct environment (python 3.12 not available in this session).

## Decision (pre-registration §9.4)

Do NOT regenerate or overwrite `results/resolution_floor/`. The committed October captures remain the historical reference; the HEAD recaptures in `results/resolution_floor_HEAD_20261218/` stand as the current measurement. Any resolution-floor-based conclusion (e.g. "how much data criterion 2/5 needs") must be re-stated for HEAD rather than assumed to carry over from October. No V65; falsification tally stays 64/64; `QUANT_ALLOW_HELDOUT` unset; no commits unless explicitly asked.

## Approaches already failed / avoided (do not repeat)

- Do not re-open the 64/64 falsification tally or author V65.
- Do not modify `results/resolution_floor/`, `data_provenance.json`/`benchmark_provenance.json` (dead vintage), thresholds, plausibility bounds, criteria, pins, fixtures, or CLI defaults.
- Do not run held-out evaluation (`QUANT_ALLOW_HELDOUT` unset).
- Do not check out Oct-era `walk_forward.py` into the working tree to re-run under the Oct environment — too invasive, risks the working baseline, and the Oct environment (python 3.12) is not available anyway; record the limitation instead.

## One precise next task

Decide the final disposition of the resolution_floor measurements and record it:

1. Accept the finding that the committed October `results/resolution_floor/` captures remain the historical reference and the `results/resolution_floor_HEAD_20261218/` recaptures stand as the current measurement (no regeneration), OR
2. If python 3.12.3/numpy 2.5.4/pandas 3.1.0 can be provisioned, re-run the Oct-era captures (at commits `42e7ebda`/`6415fba1`) under that environment to isolate whether environment drift alone explains the divergence; report the result.

Either way, document that any resolution-floor-based conclusion must be re-stated for HEAD, and leave `results/resolution_floor/` unmodified. Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally 64/64; no validation weakened; no commits unless explicitly asked; all focused capacity + broader reporting regression slices must stay green.
