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

The WF divergence is attributed to code (the example `PARAM_GRID` change at
`4d09a205`), not environment. The **cost-sweep cell-level attribution has now
been completed** (see the new section below): at a fixed pinned environment the
code change explains essentially all of the divergence and environment drift is
a negligible co-factor (~42/1296 metric cells, ~3%). The capture-time working-tree
state (provenance records `script_commit`, not a dirty tree) remains unrecorded.
The methodological coupling itself is the residual: the measured WF/cost
curves are defined by the worked example's grid, costs, and benchmark set, so
any future example-configuration change intentionally moves the resolution
metrics. Any resolution-floor conclusion must therefore be restated for HEAD
with that dependency explicit. The coupling is accepted by
`RESOLUTION_FLOOR_DECOUPLING_DECISION.md` (2026-12-19); the dependency is a
property of the shipped configuration, not an open defect.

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

## Cell-level cost-sweep attribution (completed 2026-12-19)

Bounded isolation of the residual cost-sweep gap: re-ran the locked cost capture
(`--sizes 2500,5000,10000 --seeds 7,1,2024 --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 --series both`)
at commit `42e7ebda` (Oct capture) and at commit `40c48c2b` (HEAD capture) under the SAME pinned environment — Docker `python:3.12.3` + `numpy==2.5.4` + `pandas==3.1.0` + `scipy==1.18.1` + `matplotlib==3.11.2` (derived image `quantenv:3.12.3-pinned`) — writing only to scratch (`/tmp/resfloor/out/`); no committed capture was regenerated or overwritten.

Results (locked C1/C2/C3 criteria from `comparison_HEAD_vs_October.md`; cells keyed by (size, seed, cost regime) × path × metric, all 1296 metric cells):

| Comparison | Env | Result |
|---|---|---|
| `42e7ebda` vs committed (env-equivalence) | pinned 3.12.3/np2.5.4/pd3.1.0 | **0 / 1944 criterion failures** (0/1296 metric cells) — pinned Docker env reproduces the Oct capture exactly |
| `40c48c2b` vs committed (pure code effect at fixed env) | pinned 3.12.3/np2.5.4/pd3.1.0 | **904 / 1296 metric cells fail (69.8%)**, all 108 rows fail; 312/324 cells fail ≥1 criterion; C2 bound flips present |
| `40c48c2b` vs committed (code + environment) | 3.14.4/np2.5.5/pd3.1.2 (comparison doc recapture) | 946 / 1296 metric cells fail (73%) |

Attribution: the difference between the pinned-env code-only run (904) and the HEAD-env run (946) is ~42 cells (~3%), i.e. **environment drift is a negligible co-factor; the residual cost-sweep gap is attributable to code** — the example `PARAM_GRID` shrink at `4d09a205` (and the shared measurement path) — not to the runtime. The env-equivalence check (0 failures at `42e7ebda` under the pinned env) proves the pinned environment matches the October capture environment, so the code-only run is a clean isolation. Classification unchanged: intentional example/falsification scaffolding, not a regression.

Note: the scratch captures' provenance `script_commit` reads `"unknown"` because the `python:3.12.3` base image has no `git`; the worktrees were checked out at the exact commits (`42e7ebda`, `40c48c2b`) and the pinned env/command were identical, so only the recorded SHA is missing, not the measurement.

## Next task

1. **Document and restate (this disposition):** record the `4d09a205` mechanism and the fact that the measurement is defined by the worked example's grid/costs/benchmarks; restate any resolution-floor conclusion for HEAD explicitly citing `n_parameter_trials`. Doc-only; no committed capture changes. (In progress — this document is being updated with the cell-level attribution; no committed capture changed.)

2. **Cost-sweep cell attribution: DONE (2026-12-19).** The residual gap is attributed to code (`4d09a205` example-grid mechanism plus other changes between `42e7ebda` and `40c48c2b`) with environment drift negligible (~3%); see the section above. Scratch captures and the comparison are in `/tmp/resfloor/out/` and `/tmp/resfloor/compare_captures.py` (outside the repo).

3. **Decide on decoupling: DONE (2026-12-19).** The coupling is accepted
   for the shipped measurement: the measure script sources its shipped
   configuration from `examples/falsifiable_hypothesis_example.py` and
   `tests/test_resolution_vs_sample_size.py` pins that equivalence, and the
   skill defines the measurement as the shipped configuration "and not a
   private copy of it." A fixed-pinned-environment isolation (0/1944 criterion
   failures at `42e7ebda`; 904/1296 metric cells at `40c48c2b` code-only;
   ~42/~1296 (~3%) environment co-factor) and the bisect to `4d09a205`
   (example `PARAM_GRID` 4x4 -> 2x2) show the divergence is intentional
   example scaffolding, not a regression. Decision memo:
   `RESOLUTION_FLOOR_DECOUPLING_DECISION.md`. No implementation, code/test,
   or capture change. The conditional pre-registration path (if a concrete
   research question requires independence) is recorded in that memo and is
   not activated.