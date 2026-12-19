# HANDOFF_SESSION_310 — resolution-floor environment isolation complete (cause: code, not environment)

**Date:** 2026-12-19
**Status:** Task complete. Walk-forward and cost-sweep isolation done with a
pinned 2x2 (code commit × environment). New report and summary JSON are
untracked; no committed artifact was modified and no commit was made.

## Previous task status

The prior handoff (`HANDOFF_SESSION_CURRENT.md`) assigned reconciling seven
stale TSMOM documentation files. That was already completed and committed in
`ca7bb953` (docs: reconcile stale TSMOM figures), and the working tree was
clean at session start. Do not redo it. I selected the next high-value task:
isolating the cause of the `results/resolution_floor/` October/HEAD divergence,
which the disposition left unresolved.

## What changed

- `RESOLUTION_FLOOR_ENV_ISOLATION.md` (new, untracked): the full isolation
  record — method, environment matrix, cell-by-cell results, conclusion,
  constraints, next task.
- `results/resolution_floor_env_isolation/summary.json` (new, untracked):
  machine-readable summary of the same results.
- Scratch outputs in `/tmp/qbt_out/` (not committed; may be ephemeral):
  `wf_oct_6415fba1_pd306.json`, `wf_oct_6415fba1_pd312.json`,
  `wf_head_py312_pd312.json`, `cost_oct_42e7ebda_pd312.json`,
  `cost_head_py312_pd312.json`, `compare_cost.py`.
- No tracked files were modified. No commits were made.

## What was actually verified

**Environments (pinned Docker, exact recorded versions):**
`E_old_wf` = py3.12.3/np2.5.4/pd3.0.6; `E_old_cost` = py3.12.3/np2.5.4/pd3.1.0;
`E_mid` = py3.12.3/np2.5.5/pd3.1.2; `E_new` = py3.14.4/np2.5.5/pd3.1.2.

**Walk-forward** (`wf_window_sweep_real_504.json`, 7 rows, committed captures
at `6415fba1` and `40c48c2b`; current HEAD `ca7bb953` reproduces the HEAD
capture 7/7):

- `6415fba1` + `E_old_wf` vs committed Oct: 7/7 rows exact, max abs diff 0.
- `6415fba1` + `E_mid` vs committed Oct: 7/7 rows exact, max abs diff 0.
- HEAD + `E_new` vs committed HEAD: 7/7 rows exact, max abs diff 0.
- HEAD + `E_mid` vs committed HEAD: 7/7 rows exact, max abs diff 0.
- HEAD + `E_old_wf` (pd 3.0.6): not runnable —
  `pandas.errors.OptionError: No such keys(s): 'future.infer_freq_returns_offset'`
  (code/library compatibility constraint, not a metric).
- Provenance note: the `6415fba1` script emits duplicate `no_effect`/`effect`
  groups when `--data` is used; the committed JSON has one
  `real_history_prefix` group. Row metrics match exactly (7/7, diff 0); the
  group-key difference is a labeling artifact, not a numeric difference.

**Cost sweep** (`cost_sweep_2500_5000_10000.json`, locked command: sizes
2500/5000/10000, seeds 7/1/2024, six cost regimes, `--series both`, three
paths; 1296 compared metric cells per pair):

- `42e7ebda` + `E_mid` vs committed Oct: **1296/1296 pass, 0 fail**.
- HEAD + `E_mid` vs committed HEAD: **1296/1296 pass, 0 fail**.
- `42e7ebda` + `E_mid` vs committed HEAD: 393 pass / 903 fail.
- HEAD + `E_mid` vs committed Oct: 394 pass / 902 fail.

Criteria: C1 relative diff ≤ 5% on finite metrics; C2 bound side
(Sharpe 2.0 / alpha 0.10) not flipped; C3 `sharpe_status`/`alpha_status`
agree; null-in-both not scored.

**Conclusion:** with Python 3.12.3 and numpy 2.5.5/pandas 3.1.2 held at
`E_mid`, each commit reproduces its own committed capture exactly, and the
commits differ from each other. The divergence is framework code (the WF
engine `walk_forward.py`: 4,310 insertions / 170 deletions between
`6415fba1` and HEAD, plus measure-script cost plumbing and WF grouping), not
Python 3.12→3.14.4 or numpy/pandas patch drift. The deflation estimator
functions were previously verified formula-identical; the divergence is
downstream in run/cost/period handling. The disposition's decision stands:
October captures are historical reference, HEAD recaptures are current,
restate conclusions for HEAD.

## Unresolved / for the next agent

1. **Triage the code change** (the real next task): identify which
   `walk_forward.py`/measure-script changes between the October commits and
   HEAD cause the metric movement and classify each as intentional, bug fix,
   or regression. If regression, the smallest fix is to restore prior
   run/cost/period behavior in a separate change with its own pre-registration
   and focused tests — do not rewrite/regenerate the captures. If intentional,
   document and re-state resolution-floor conclusions for HEAD.
2. **Optional durability:** add a small pinned-environment regression test
   (one WF window and one cost cell, or a checksum of the committed captures
   under `E_mid`) so the code-vs-environment distinction is enforceable. Keep
   full sweeps out of fast test paths; use the locked full-grid commands only
   for captures.
3. **Scratch outputs may be ephemeral** (`/tmp/qbt_out`). The report/summary
   carry the evidence and the exact commands; re-run with the locked commands
   if the raw JSONs are needed.
4. The HEAD + pandas 3.0.6 cell cannot run (OptionError above); do not treat
   that as a metric divergence. The October commit under Python 3.14 also fails
   at argparse (`badly formed help string`) — a code/interpreter compatibility
   constraint, not a measured result.

## Approaches already tried / avoided

- Assuming environment drift from the headline 73%/100% failure rates: refuted
  by the 2x2; each commit reproduces under the new dependency set.
- Re-running the full grid without a 2x2: inconclusive for code vs env.
- Regenerating or overwriting `results/resolution_floor/`: prohibited by the
  disposition and the pre-registration; not done.
- Using the uncommitted dirty-tree state as the explanation: the working tree
  was clean; provenance differences are `script_commit`/environment, not a
  dirty tree.
- Treating the unrunnable compatibility cells (HEAD+pandas 3.0.6,
  Oct+Python 3.14 argparse) as divergences: they are import/argparse
  constraints, not measured metric differences.

## Constraints preserved

- No committed artifact under `results/resolution_floor/` or
  `results/resolution_floor_HEAD_20261218/` modified, deleted, or regenerated.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.
- No thresholds, plausibility bounds, criteria, pins, fixtures, CLI defaults,
  or validation changed.
- No V65; falsification tally remains 64/64.
- No commits unless explicitly asked.

## Next task (precise)

Triage the framework code changes that cause the resolution-floor divergence:

- Files/commits: `skills/quantitative-backtesting/scripts/walk_forward.py` and
  `measure_resolution_vs_sample_size.py`; diff
  `git diff 6415fba1 40c48c2b -- <files>` (and `42e7ebda` for cost), with
  current HEAD `ca7bb953` as the measurement-identical head.
- Deliverable: a classification of the specific changes that move the WF and
  cost metrics (intentional / bug fix / regression), with the mechanism for
  each, and a recommendation. If a regression is found, implement the
  smallest restore in a separate change with its own pre-registration and
  focused tests; do not modify the committed captures.
- Optional follow-up: a pinned-env regression test (one WF window + one cost
  cell, or a checksum under `E_mid`), keeping full sweeps out of fast paths.
- Constraints: no regeneration/overwrite of `results/resolution_floor/`;
  no V65; no held-out; no threshold/bound/pin/fixture/CLI-default changes;
  no commit unless explicitly asked.