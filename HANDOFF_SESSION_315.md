# HANDOFF_SESSION_315 — decoupling decision recorded: coupling accepted, no implementation

**Date:** 2026-12-19
**Status:** The task in `HANDOFF_SESSION_314.md` (author a decoupling
pre-registration for the resolution-floor measurement, or an explicit decision
memo that the coupling is acceptable) is **COMPLETE** via a **decision memo**,
not a pre-registration. `RESOLUTION_FLOOR_DECOUPLING_DECISION.md` records the
decision; `RESOLUTION_FLOOR_DISPOSITION.md` item 3 is marked DONE and the
residual limitation now cites the memo. No source, test, fixture, threshold,
pin, CLI default, or committed capture changed. Nothing committed (the only
commits in this repo are control-marker commits with empty subjects; do not
count them as project progress).

## What changed

- **`RESOLUTION_FLOOR_DECOUPLING_DECISION.md` (new, 119 lines):** decision
  memo. Decision: the measurement's coupling to the worked example's
  `PARAM_GRID`/`COMMISSION`/`SLIPPAGE`/`BENCHMARK_FILES` is intentional and
  acceptable for the shipped measurement. It includes the fixed-pinned-env
  evidence, the operational meaning of the coupling (what
  `n_parameter_trials` is and why any example config change is a new
  measurement definition, not a regression), guardrails, residual limitations,
  and a clearly-marked **NOT activated** conditional pre-registration path for
  the case where a concrete research question requires example independence.
- **`RESOLUTION_FLOOR_DISPOSITION.md`:** item 3 changed from "Not done in this
  session" to "DONE (2026-12-19)" with the decision memo reference and the
  evidence summary; the residual limitation now states the coupling is accepted
  by the memo and is a property of the shipped configuration, not an open
  defect. Doc-only.

## What was actually verified (evidence)

- **Decision path chosen and why:** the measurement is explicitly defined as
  "the shipped configuration," and the shipped configuration is the worked
  example. `SKILL.md:377-387` says the measurement "measures the shipped
  configuration and not a private copy of it"; `test_resolution_vs_sample_size.py:298-331`
  pins the measurement to the example's own shipped path (`min_detectable_sharpe`,
  `n_test_observations`, `n_parameter_trials`, `n_benchmarks`). Decoupling by
  copying the config would create the private copy the design forbids; a
  shared-config refactor is a separate, capture-changing change, not a repair.
- **Evidence carried into the memo (from `HANDOFF_SESSION_314.md` /
  `RESOLUTION_FLOOR_DISPOSITION.md`, not re-run here):**
  - `42e7ebda` under pinned Docker 3.12.3/numpy 2.5.4/pandas 3.1.0 vs committed:
    **0 / 1944 criterion failures (0 / 1296 metric cells)** — env equivalence.
  - `40c48c2b` under the same pinned env (code-only): **904 / 1296 metric cells
    (69.8%)**, all 108 rows, 312/324 cells fail >=1 criterion.
  - `40c48c2b` with host env 3.14.4/numpy 2.5.5/pandas 3.1.2: **946 / 1296
    (73%)**. Delta ~42 cells (~3%) => environment drift negligible; residual
    attributable to code.
  - Bisect: first metric-moving commit `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`
    (parent `1d8a6f99` GOOD), touches only the example, `PARAM_GRID` 4x4 -> 2x2,
    `n_parameter_trials` falls (e.g. 91 -> 30). Estimator formulas byte-identical;
    `deflated_alpha_ratio` gained only an input-validation guard (18 lines).
- **Doc-only check:** `git status --short` shows only the new memo and the two
  disposition edits; `git diff --check` clean; no whitespace errors in the new
  memo. No code/JSON/capture paths touched.

## What remains unresolved

- None from the assigned task. The coupling is **accepted**, not left open.
- The methodological coupling remains a documented property of the shipped
  configuration (accepted by the memo), not a defect.
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains
  open but chronology-locked; not re-opened.
- `data_provenance.json` / `benchmark_provenance.json` dead-vintage files remain
  untouched and labelled.
- Capture-time working-tree state is unrecorded (provenance records
  `script_commit`, not a dirty tree).
- The cell attribution is a bounded isolation (one re-run per commit under a
  pinned env), not an exhaustive Monte Carlo; scratch provenance `script_commit`
  reads "unknown" because the base image has no git (worktrees were at the exact
  commits, so only the recorded SHA is missing).

## Approaches already failed / avoided (do not repeat unchanged)

- Pre-registering and implementing a decoupling as a "fix" for the October/HEAD
  divergence — rejected: the coupling is intentional, the divergence is not a
  regression, and a copy-based decoupling would violate the skill's "not a
  private copy" invariant. A shared-config refactor is a separate
  pre-registered change.
- Speculative restore of the old 4x4 `PARAM_GRID` — not a regression; would
  undo intentional example work and move committed captures. Not done.
- Regenerating/overwriting `results/resolution_floor/` or
  `results/resolution_floor_HEAD_20261218/` — prohibited by disposition. Not done.
- Re-opening the 64/64 falsification tally or authoring V65 — classification is
  intentional example/falsification scaffolding. Not done.
- Host Python 3.14 isolation of the code-vs-environment question — invalid
  (confounds code with environment); the pinned Docker isolation was correct
  and was used. Do not repeat the host isolation.
- Attempting host `apt-get`/`pyenv`/`conda` provisioning for Python 3.12 — not
  possible; use Docker `python:3.12.3`. Not repeated.

## One precise next task for the next agent

**Name the concrete research question, if any, that requires a walk-forward or
cost measurement independent of the worked example's scaffolding.** If one
exists, author and sign the separate pre-registration specified under
"Conditional path" in `RESOLUTION_FLOOR_DECOUPLING_DECISION.md` **before any
measurement** (new `n_parameter_trials` definition; single-source shared config
entry point that does not import `falsifiable_hypothesis_example`; exact
commands/sizes/seeds/cost regimes/series/WF windows/CPCV splits/bounds; C1-C4
pass/fail criteria; explicit acceptance that committed captures change), then
implement only after sign-off. If no such question exists, leave the coupling
closed and take no further action on it.

**Constraints:** `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only;
no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI
defaults moved; no validation weakened; no commit unless explicitly asked; real
data only for evaluations; do not touch the labelled dead-vintage
`data_provenance.json`/`benchmark_provenance.json` or re-open the §8.5
funding-rate lines; do not regenerate or overwrite the committed resolution
captures.

(End of file)