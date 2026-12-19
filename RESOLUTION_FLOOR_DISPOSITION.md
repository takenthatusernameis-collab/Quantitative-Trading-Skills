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

**Environment — the remaining candidate.** Oct: python 3.12.3 / numpy 2.5.4 /
pandas 3.1.0. HEAD: python 3.14.4 / numpy 2.5.5 / pandas 3.1.2. The 0/162 and
0/5 pass rates are a systematic shift (HEAD `min_detectable_sharpe` lower in
316/324 cost-sweep cells; `expected_max_sharpe` lower), far beyond the locked
tolerances, consistent with environment/floating-point/aggregation differences
rather than estimator-logic change.

## Residual limitation (stated, not hidden)

The exact cause cannot be fully isolated without (a) the October environment
(python 3.12.3 / numpy 2.5.4 / pandas 3.1.0; the repo flake only provides
nodejs, and python 3.12 is not installed here) and (b) the working-tree state
at the October capture time (provenance records `script_commit`, not a dirty
tree or uncommitted changes). Environment drift and any unrecorded
capture-time working-tree difference therefore remain separable only by the
re-run below. The disposition does not depend on that separation: the estimator
formulas are unchanged, so the October artifacts are historical and the HEAD
recaptures are current.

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

## Next task (to isolate the residual cause)

Provision an environment with python 3.12.3 / numpy 2.5.4 / pandas 3.1.0 (or
an equivalent pinned container) and re-run the Oct-era captures at commits
`42e7ebda` (cost sweep) and `6415fba1` (WF window sweep) under that
environment, alongside the HEAD captures under HEAD, using the locked commands
and `env -u QUANT_ALLOW_HELDOUT`. Compare per-rung metrics to both the committed
October and HEAD captures. If the Oct-era code under the Oct environment
reproduces the committed October captures, dependency/environment drift is
confirmed and this disposition is final. If it does not, the working-tree/capture-state
or upstream-input explanation must be investigated; do not regenerate or
overwrite any committed artifact in either case. If provisioning is impossible,
record that limitation explicitly and leave the disposition as above.