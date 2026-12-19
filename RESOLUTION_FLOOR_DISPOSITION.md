# Resolution-floor disposition: committed October artifacts remain historical reference; HEAD recaptures are current

**Decision (pre-registration §9.4):** Accept the finding. Do **not** regenerate
or overwrite `results/resolution_floor/`. The committed October captures remain
the historical reference; the `results/resolution_floor_HEAD_20261218/`
recaptures stand as the current measurement. Any resolution-floor-based
conclusion must be re-stated for HEAD rather than assumed to carry over from
October.

No artifact, threshold, plausibility bound, criterion, pin, fixture, or CLI
default was changed. `QUANT_ALLOW_HELDOUT` was left unset; offline/committed
fixtures only.

## What was verified

**Determinism — PASS.** Both HEAD captures were re-run twice each via the
locked commands (`capture_resolution_floor.py`, `env -u QUANT_ALLOW_HELDOUT`,
offline/committed fixtures only). Each pair is byte-identical excluding
`measured_at_utc` (cost sweep runA==runB; WF sweep runA==runB). The HEAD
measurement is deterministic, not a one-off.

**Committed HEAD-capture reproducibility — CONFIRMED.** A fresh recapture at
current HEAD (`540a7de6`) reproduces the committed
`results/resolution_floor_HEAD_20261218/` measurements exactly; the only
provenance difference is `script_commit` (the committed capture was taken at
`40c48c2b`; environment, fixture construction, plausibility bounds, and the
full payload are identical). Current HEAD adds no measurement-affecting change
for this resolution floor.

**Ancestry — confirmed.** `42e7ebda` (Oct cost capture), `6415fba1` (Oct WF
capture), and `40c48c2b` (HEAD cost capture) are ancestors of current HEAD
`540a7de6`. The Oct-era framework code is inspectable in-repo, contrary to the
earlier claim in `HANDOFF_SESSION_307.md`/OUTCOME.md that those commits were
unavailable.

**Estimator logic — formula-identical between the Oct capture commit and HEAD.**
Extracted and compared the top-level functions of
`skills/quantitative-backtesting/scripts/walk_forward.py` at `42e7ebda` and
HEAD:

| Function | Status |
|----------|--------|
| `_build_test_resolution` | identical |
| `_solve_minimum_effect` | identical |
| `_normal_quantile` | identical |
| `_deflation_z_score` | identical |
| `_annualization_factor` | identical |
| `deflated_sharpe_ratio` | identical |
| `minimum_detectable_sharpe` | identical |
| `minimum_detectable_alpha` | identical |
| `deflated_alpha_ratio` | formula identical; an input-validation guard was added (raises when `len(trial_alphas) != n_benchmarks`), which did not trigger in the capture |

**Correction to the record:** `HANDOFF_SESSION_308.md` stated that
`deflated_alpha_ratio` had 0 changed lines. That is not exact: the function
gained an input-validation guard (18 added lines), but its estimator formula
is byte-identical. The guard is not the cause of the divergence because the
HEAD capture ran to completion and the formula is unchanged.

**Capture-script change — metadata only.** Commit `3b3bd1a` (between the Oct
capture and HEAD) adds `series: ["real_history_prefix"]` to the measured block
for real-data captures so `draws_per_configuration` is computed correctly. It
does not alter the resolution metrics.

**Measure-script change — does not affect the capture grids.**
`measure_resolution_vs_sample_size.py` gained `--extrapolate`; `_cost_payload`
now routes through `_resolved_costs` (identity for `_cost_regime_record`
inputs, which carry every decimal field); `_observed_by_size` changed its JSON
key from int to string. None changes the synthetic/real grids or the reported
metrics for the locked captures.

**Root cause — first metric-moving commit (bisect, complete).**
`git bisect` over `6415fba1..40c48c2b` using the locked October WF command
(base-good `6415fba1` reproduces the committed October capture exactly;
base-bad `40c48c2b` diverges on all six priceable windows) pinned the first
metric-moving commit to `4d09a205f49e6ccb16ca0a28c8c3fd3b82577166`
(parent `1d8a6f99` GOOD, `4d09a205` BAD). That commit touches exactly one
file, `skills/quantitative-backtesting/examples/falsifiable_hypothesis_example.py`:
it shrinks `PARAM_GRID` from
`{"fast_period": [5, 10, 15, 20], "slow_period": [20, 30, 40, 50]}` to
`{"fast_period": [10, 20], "slow_period": [30, 40]}` and adds unused
cost-sweep scaffolding.

Mechanism: `measure_resolution_vs_sample_size.py` imports that example and
uses `example.PARAM_GRID` (plus its costs and benchmark set) as the shipped
configuration. At `4d09a205`, `n_parameter_trials` falls on every priceable
window (e.g. 91→30, 34→21, 66→21, 67→18, 30→8, 45→15; the 24-month window
stays unpriceable), weakening the deflation penalty and moving
`min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations`
(e.g. first window 3.1937→2.7279 Sharpe, 2.1619→1.6007 expected max;
415→332 observations). Estimator formulas are untouched in this commit, and
`walk_forward.py` / `measure_resolution_vs_sample_size.py` estimator logic is
identical between October and HEAD (see code triage). Because the capture
script wraps the same measurement script, the same example-grid coupling
applies to the committed cost-sweep capture as well; the bisect pinned the
mechanism for the WF command, and the cost-sweep divergence is the same
shared code path at HEAD.

Classification: **intentional example/falsification scaffolding, not a
regression or a bug.** It is not an unintended change to the walk-forward
engine. No speculative restore or capture regeneration is made. The
environment is therefore not the cause of the WF divergence; the earlier
0/162 / 0/5 pass-rate gap is a combined code+environment shift whose WF
component is now pinned to the example-grid change.

## Residual limitation (stated, not hidden)

The WF divergence is now attributed to code (the example `PARAM_GRID` change at
`4d09a205`), not environment. The cost-sweep cell-level attribution has not
been independently re-run per cell, and the capture-time working-tree state
(provenance records `script_commit`, not a dirty tree) remains unrecorded.
The methodological coupling itself is the residual: the measured WF/cost
curves are defined by the worked example's grid, costs, and benchmark set, so
any future example-configuration change intentionally moves the resolution
metrics. Any resolution-floor conclusion must therefore be restated for HEAD
with that dependency explicit.

## Decision and constraints preserved

- Do not regenerate or overwrite `results/resolution_floor/`.
- The committed October captures remain the historical reference.
- The HEAD recaptures in `results/resolution_floor_HEAD_20261218/` stand as the
  current measurement.
- Any resolution-floor-based conclusion (e.g., how much data criterion 2/5
  needs) must be re-stated for HEAD.
- No V65; falsification tally stays 64/64; no held-out evaluation; no
  thresholds/bounds/criteria/pins/fixtures/CLI defaults moved; no validation
  weakened.
- The earlier `data_provenance.json` / `benchmark_provenance.json` dead-vintage
  files remain untouched and labelled.

## Next task

1. **Document and restate (this disposition):** record the `4d09a205` mechanism
   and the fact that the measurement is defined by the worked example's
   configuration; restate any resolution-floor conclusion for HEAD explicitly
   citing `n_parameter_trials`. Doc-only; no committed capture changes.
2. **Isolate the remaining cost-sweep cell attribution (optional, bounded):**
   with Docker `python:3.12.3` now known to run the quant scripts (per the
   bisect), re-run the cost capture at `42e7ebda` under that pinned
   environment alongside HEAD to determine whether the residual cost-sweep gap
   beyond the example-grid mechanism is code, environment, or both. Write to
   scratch; do not overwrite `results/resolution_floor/`.
3. **Decide on decoupling (new pre-registration, not here):** the measure
   script sources its shipped configuration from
   `examples/falsifiable_hypothesis_example.py` and a test pins that
   equivalence. If the research objective requires a WF/cost measurement
   independent of example scaffolding, that is a methodological change:
   pre-register it, state the new `n_parameter_trials` definition, and accept
   that committed captures will change. Not done in this session.