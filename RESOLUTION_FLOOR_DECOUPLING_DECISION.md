# Resolution-floor decoupling: decision record (coupling accepted)

**Date:** 2026-12-19
**Status:** DECISION RECORDED. The coupling is accepted for the shipped
resolution-floor measurement; no decoupling implementation, no code/test/capture
change.
**Closes:** `RESOLUTION_FLOOR_DISPOSITION.md` item 3 ("Decide on decoupling");
`HANDOFF_SESSION_314.md` next task.

## Decision

The resolution-floor measurement's coupling to the worked example's
`PARAM_GRID` / `COMMISSION` / `SLIPPAGE` / `BENCHMARK_FILES` is intentional
and acceptable for the shipped measurement. It is not a bug and not a
regression. Do not decouple now, and do not change the measure script, the
example, or any committed capture as a "fix" for the October/HEAD divergence.

Why this and not a pre-registered decoupling: the measurement is explicitly
defined as "the shipped configuration," and the shipped configuration is the
worked example. The equivalence test pins that the measurement reports the
example's own shipped path rather than a private copy
(`SKILL.md:377-387`; `tests/test_resolution_vs_sample_size.py:298-331`).
Decoupling by copying the config into the measure script would create the
private copy that design forbids; a shared-config refactor is a real change
that moves committed captures, so it belongs in a separate pre-registration,
not in a repair.

## Evidence (fixed-pinned-environment isolation + bisect, 2026-12-19)

| Comparison | Environment | Result |
|---|---|---|
| `42e7ebda` (October capture) vs committed, pinned Docker 3.12.3/numpy 2.5.4/pandas 3.1.0 | pinned | 0 / 1944 criterion failures (0 / 1296 metric cells) — the pinned env reproduces the October capture |
| `40c48c2b` (HEAD capture) vs committed, same pinned env | pinned | 904 / 1296 metric cells fail (69.8%); all 108 rows fail; 312 / 324 cells fail >=1 criterion |
| `40c48c2b` vs committed, host env 3.14.4/numpy 2.5.5/pandas 3.1.2 | unpinned | 946 / 1296 (73%) |

The code-only vs code+environment delta is ~42 cells (~3%): environment drift
is a negligible co-factor. The residual is attributable to code, specifically
the example `PARAM_GRID` shrink at
`4d09a205f49e6ccb16ca0a28c8c3fd3b82577166` (parent `1d8a6f99` GOOD) and other
changes between `42e7ebda` and `40c48c2b`. That commit touches only
`skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`,
shrinking `PARAM_GRID` from 4x4 to 2x2; `n_parameter_trials` falls on every
priceable walk-forward window (e.g. 91 -> 30). Estimator formulas are
byte-identical between October and HEAD; `deflated_alpha_ratio` gained only an
input-validation guard (18 added lines), not a formula change. Classification:
intentional example/falsification scaffolding, not a regression.

## What the coupling means operationally

- The measurement's unit of analysis is the shipped configuration: the example's
  `PARAM_GRID`, `COMMISSION`, `SLIPPAGE`, `BENCHMARK_FILES`, split, and shipped
  walk-forward/CPCV configurations.
- `n_parameter_trials` is the framework's actual count of finite
  training-window Sharpes evaluated across walk-forward periods
  (`walk_forward.py:1253-1254`, `1514-1518`), typically `|PARAM_GRID|` per
  priceable period. It is not a combinatorial product, and the measurement does
  not invent it.
- Any example config change — including falsification scaffolding — is a new
  measurement definition, not a framework regression. A resolution-floor
  conclusion must be restated with the exact config, `script_commit`, and
  `n_parameter_trials`; it must not be described as framework-general without
  that scope.
- The equivalence test is the guardrail, not a liability: if the example's
  shipped path changes, it fails until the measurement is re-derived or
  re-stated. That prevents silent drift between the example and the measurement.

## Guardrails preserved

- No threshold, plausibility bound, criterion, pin, fixture, or CLI default
  moved; no validation weakened; `QUANT_ALLOW_HELDOUT` unset; offline/committed
  fixtures only; no held-out evaluation.
- Do not regenerate or overwrite `results/resolution_floor/` or
  `results/resolution_floor_HEAD_20261218/`. October captures remain historical
  reference; HEAD recaptures remain the current measurement.
- No V65; the falsification tally stays 64/64.
- Do not describe a resolution-floor result as if it were measured at a
  configuration other than the one stated.

## Residual limitations (accepted by this decision, not hidden)

- The measurement is not independent of example scaffolding. That is accepted:
  the shipped configuration is the example, and the equivalence test is the
  guardrail.
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains
  open but chronology-locked; not re-opened here.
- `data_provenance.json` / `benchmark_provenance.json` dead-vintage files remain
  untouched and labelled.
- Capture-time working-tree state is unrecorded: provenance records
  `script_commit`, not a dirty tree.
- The cell attribution is a bounded isolation (one re-run per commit under a
  pinned environment), not an exhaustive Monte Carlo. Scratch provenance
  `script_commit` reads "unknown" because the base image has no git; the
  worktrees were checked out at the exact commits, so only the recorded SHA is
  missing, not the measurement.

## Conditional path (NOT activated)

If a concrete research question requires a walk-forward/cost measurement
independent of the example's scaffolding, the correct design is a single
canonical configuration object shared by the example and the measurement (single
source of truth), not a copy. A separate pre-registration must then be authored
and signed before any measurement, specifying: (a) the new `n_parameter_trials`
definition (report both the framework's actual evaluated-trial count and an
explicit grid/periods breakdown; the entry point must import the shared config,
not `falsifiable_hypothesis_example`, and must reject or record any explicit
config override); (b) exact commands, sizes, seeds, cost regimes, series,
walk-forward windows, CPCV splits, and plausibility bounds; (c) pass/fail
criteria for any re-capture — C1 <=5% relative on the four metrics where finite
in both, C2 no bound-side flip, C3 status agreement, C4
`n_parameter_trials`/grid/periods match the new definition exactly; and (d)
explicit acceptance that committed captures will change and that October
captures remain historical. This appendix is a contingency, not an authorization.

## Closure

Item 3 is closed: the decision is recorded; no implementation, code/test, or
capture change. Do not re-open the coupling unless a concrete research question
requires independence. If one does, author and sign the separate pre-registration
above before any measurement and implement only after sign-off. If none does,
leave the coupling closed and take no further action on it.