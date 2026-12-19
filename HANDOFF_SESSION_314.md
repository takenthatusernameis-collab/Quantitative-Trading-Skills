# HANDOFF_SESSION_314 — cost-sweep cell attribution closed: residual gap is code, not environment

**Date:** 2026-12-19
**Status:** The task in `HANDOFF_SESSION_313.md` (isolate the residual cost-sweep cell attribution) is **COMPLETE**. The isolated result: at a fixed pinned environment the code change explains essentially all of the cost-sweep divergence (904/1296 metric cells); environment drift is a negligible co-factor (~42/1296, ~3%). Only `RESOLUTION_FLOOR_DISPOSITION.md` was edited (doc-only). No source, test, fixture, threshold, pin, CLI default, or committed capture changed. Nothing committed.

## What changed

- `RESOLUTION_FLOOR_DISPOSITION.md`: added a "Cell-level cost-sweep attribution (completed 2026-12-19)" section with the isolation table and the code-vs-environment attribution; updated the "Residual limitation" and "Next task" sections to record the result and mark item 2 DONE. Doc-only edit; no committed capture regenerated or overwritten.

## What was actually verified (evidence)

- **Environment equivalence:** re-ran the locked cost capture at commit `42e7ebda` (the Oct capture commit) under the SAME pinned environment as the October capture — Docker `python:3.12.3` + `numpy==2.5.4` + `pandas==3.1.0` + `scipy==1.18.1` + `matplotlib==3.11.2` (derived image `quantenv:3.12.3-pinned`). Result: **0 / 1944 criterion failures (0/1296 metric cells)** vs the committed `results/resolution_floor/cost_sweep_2500_5000_10000.json`. The pinned Docker env reproduces the October capture exactly, so the isolated code-only run is clean.
- **Pure code effect at fixed environment:** re-ran the identical locked capture at commit `40c48c2b` (the HEAD capture commit) under the same pinned env: **904 / 1296 metric cells fail (69.8%)**, all 108 rows fail; 312/324 cells fail ≥1 criterion; C2 bound flips present (e.g. `min_detectable_sharpe` crossing the 2.0 bound).
- **Code + environment (for contrast):** the already-recorded HEAD recapture at 3.14.4/np2.5.5/pd3.1.2 (`comparison_HEAD_vs_October.md`) gives 946/1296 (73%). Delta = ~42 cells (~3%) → **environment drift is negligible; the residual gap is attributable to code** (the example `PARAM_GRID` shrink at `4d09a205` and other changes between `42e7ebda` and `40c48c2b`), not to the runtime.
- **Isolation method:** detached worktrees at `42e7ebda` and `40c48c2b`; `capture_resolution_floor.py` with the locked command, writing only to `/tmp/resfloor/out/`; comparison script `/tmp/resfloor/compare_captures.py` applying locked C1/C2/C3 criteria. Both scratch captures are deterministic (single re-run each; the Oct one matched committed exactly, which is itself a determinism check).
- **Caveat recorded:** the scratch captures' provenance `script_commit` reads `"unknown"` because the `python:3.12.3` base image has no `git`; the worktrees were checked out at the exact commits, so only the recorded SHA is missing, not the measurement.

## What remains unresolved

- None from the assigned task. The methodological coupling itself remains the documented residual: the resolution measurement is defined by the worked example's `PARAM_GRID`/costs/benchmarks, so example-configuration changes intentionally move the metrics.
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked.
- `data_provenance.json` / `benchmark_provenance.json` dead-vintage files remain untouched and labelled.
- Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset.
- Scratch JSONs live in `/tmp/resfloor/out/` (ephemeral, outside the repo). They can be regenerated with the exact locked command recorded in `RESOLUTION_FLOOR_DISPOSITION.md`.

## Approaches already failed / avoided (do not repeat unchanged)

- Attempting the `40c48c2b` run under the host Python 3.14 / unpinned env first — invalid for isolation (would confound code with environment); corrected by using Docker `python:3.12.3` with the exact Oct pins.
- Regenerating or overwriting `results/resolution_floor/` — prohibited by disposition; not done. Scratch only.
- Speculative restore of the old `PARAM_GRID` — not a regression; would undo intentional example work and move committed captures; not done.
- Re-opening the 64/64 falsification tally or authoring V65 — classification is intentional example/falsification scaffolding; not done.

## One precise next task for the next agent

**Author a methodological pre-registration (grid + criteria locked BEFORE any measurement) for decoupling the resolution-floor measurement from the worked example's `PARAM_GRID`/costs/benchmarks — or an explicit decision memo that the coupling is acceptable. Do not implement before pre-registration.**

- Rationale/evidence: the cost sweep moves 904/1296 metric cells at fixed environment purely from example-configuration changes (`4d09a205` `PARAM_GRID` 4×4→2×2 via the shared measurement path); the measurement is therefore definitionally tied to the worked example.
- The pre-registration must specify: (a) the new `n_parameter_trials` definition and the new measurement entry point that does NOT import `falsifiable_hypothesis_example` (or an explicit statement that the coupling is intentional and will be documented as such); (b) the exact command(s), sample sizes, seeds, cost regimes, series, walk-forward windows, and plausibility bounds; (c) pass/fail criteria for any re-capture (e.g. max allowable divergence per rung); (d) an explicit acceptance that committed captures will change.
- Frame as pre-registration/decision, not an overwrite. The October captures remain historical reference.
- If the decision is "coupling is acceptable", write a short decision memo recording that, with the fixed-env evidence above, and close the item.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults moved; no validation weakened; no commit unless explicitly asked; real data only for evaluations; do not touch the labelled dead-vintage `data_provenance.json`/`benchmark_provenance.json` or re-open the §8.5 funding-rate lines.

(End of file)
