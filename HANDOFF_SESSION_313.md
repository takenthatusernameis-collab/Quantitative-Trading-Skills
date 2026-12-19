# HANDOFF_SESSION_313 — resolution-floor bisect closed; mechanism documented; cost-sweep cell attribution remains

**Date:** 2026-12-19
**Status:** The task in `HANDOFF_SESSION_312.md` (provision Python 3.12 + bisect) was already completed by `RESOLUTION_FLOOR_BISECT_RESULT.md` (commit `97a7dacc`, 12:10) via Docker `python:3.12.3`. The remaining task from that result — fold the mechanism into the disposition/comparison and close out — is done here. No code or committed capture changed. Working tree has doc edits + this handoff; nothing committed.

> **Supersedes `HANDOFF_SESSION_312.md`:** treat the "blocked, bisect not run" state as stale. Do not repeat the 312 blocker or attempt host `apt-get`/`pyenv`/`conda` provisioning.

## What changed

- `RESOLUTION_FLOOR_DISPOSITION.md`: replaced the "environment is the remaining candidate" section with the bisect-pinned root cause (`4d09a205...`, example `PARAM_GRID` shrink); updated the residual limitation to the methodological coupling; replaced the old "provision 3.12 and re-run" next task with (a) doc/restate, (b) optional cost-sweep isolation, (c) decoupling requires pre-registration.
- `results/resolution_floor_HEAD_20261218/comparison_HEAD_vs_October.md`: replaced the "two candidates, not yet isolated" interpretation with the isolated WF mechanism and a root-cause note; updated the recommended next step.
- This handoff.

No source, test, fixture, threshold, pin, CLI default, or committed capture changed.

## What was actually verified (evidence)

- **Bisect result (from `RESOLUTION_FLOOR_BISECT_RESULT.md`, commit `97a7dacc`):** first metric-moving commit for the locked WF command is `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`; parent `1d8a6f99` GOOD, this commit BAD. It touches only `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`: `PARAM_GRID` 4×4 → 2×2 plus unused cost-sweep scaffolding. At that commit `n_parameter_trials` falls on every priceable window (e.g. 91→30, 34→21, 66→21, 67→18, 30→8, 45→15), moving `min_detectable_sharpe`/`expected_max_sharpe`/`n_test_observations` (e.g. 3.1937→2.7279 Sharpe; 2.1619→1.6007 expected max; 415→332 observations). Estimator formulas untouched.
- **Mechanism confirmed in code:** `skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py:203-205` imports `falsifiable_hypothesis_example as example` and sets `PARAM_GRID = example.PARAM_GRID`; the example defines it at `examples/falsifiable_hypothesis_example.py:219`. The capture script (`capture_resolution_floor.py`) wraps the same measurement script, so the coupling applies to the cost sweep too.
- **Classification:** intentional example/falsification scaffolding, not a regression or bug.
- **Tally (record-level):** no `V65*` file exists (`V64_COMPLETION_RECORD.md` is the highest V-number); `FALSIFICATION_CHAIN_FINAL_REPORT.md` states **64/64 NOT SUPPORTED**. No new evaluation was run; the tally is unchanged.
- **Doc sanity:** edits are documentation-only; `git diff` shows no code/JSON changes.

## What remains unresolved

- The cost-sweep cell-level attribution is not separately bisected (946/1296 failures under the locked comparison). The same example-grid coupling is the shared code-path explanation, but environment drift (3.12.3/np2.5.4/pd3.1.0 vs 3.14.4/np2.5.5/pd3.1.2) remains a co-factor for cells not explained by the mechanism.
- The measurement is definitionally tied to the worked example's grid/costs/benchmarks (and a test pins that equivalence). Whether that coupling is acceptable for the research objective is an open methodology decision, not a bug.

## Approaches already failed / avoided (do not repeat)

- Host `apt-get install python3.12` / `pyenv` / `conda` — impossible (no root, no such binaries). Use Docker `python:3.12.3` instead.
- Bisect under host Python 3.14 — invalid (version drift invalidates exact reproduction).
- Regenerating/overwriting `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/` — prohibited by disposition.
- Speculative restore of the old `PARAM_GRID` — not a regression; would undo intentional example work and move committed captures.
- Treating the example-grid change as a bug / re-opening the 64/64 tally — classification is intentional.

## One precise next task for the next agent

**Isolate the residual cost-sweep attribution (bounded, optional but highest-value):**

1. Provision a pinned Docker `python:3.12.3` + `numpy==2.5.4` + `pandas==3.1.0` + `scipy==1.18.1` + `matplotlib==3.11.2` env (Docker is available; no host provisioning).
2. Re-run the locked cost capture at `42e7ebda` under that env, and the same command at `40c48c2b` under the same env (or under the Oct env at both commits), writing to scratch only. Compare against the committed `results/resolution_floor/cost_sweep_2500_5000_10000.json` using the same C1/C2/C3 criteria in `comparison_HEAD_vs_October.md`.
3. Attribute the remaining failures to code (`4d09a205` example-grid mechanism and/or any other change between `42e7ebda` and HEAD) versus environment drift. Update `RESOLUTION_FLOOR_DISPOSITION.md` with the cell-level result; do not regenerate or overwrite committed captures.

**Then, if the research objective requires independence from example scaffolding:** author a new pre-registration stating the new `n_parameter_trials` definition, accept that committed captures will change, and implement only after pre-registration. Do not change the measure script's coupling as a speculative fix.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults moved; no validation weakened; no commit unless explicitly asked.

(End of file)