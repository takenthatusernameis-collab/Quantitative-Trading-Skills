# Resolution-floor environment isolation: code, not dependency drift, explains the walk-forward divergence

**Date:** 2026-12-19
**Status:** walk-forward isolation complete; cost-sweep isolation completed in the
same run (see §4). This note refines the cause recorded in
`RESOLUTION_FLOOR_DISPOSITION.md`; it does not change that note's decision or
constraints.

**Question.** The committed October `results/resolution_floor/` captures do not
reproduce at current HEAD (73% of cost cells and 100% of WF metric cells fail
the locked 5% tolerance). The disposition listed two candidates: dependency/
environment drift (Python 3.12.3/3.14.4, numpy 2.5.4/2.5.5, pandas 3.1.0/3.1.2)
or a framework logic change between the October script commits and HEAD. This
note isolates the cause by re-running each capture at its own commit under a
matrix of pinned environments, without regenerating or overwriting any committed
artifact.

**Answer (walk-forward and cost):** framework code, not environment. The October commit
reproduces its committed capture under both the recorded old environment and
the new dependency set; the HEAD commit reproduces its committed capture under
both the recorded new environment and the old Python. The residual difference
between the two commits is therefore code, not the interpreter or library
versions. This was verified at the 1296-cell cost level and the 7-row WF level.

---

## 1. Method

Each capture was re-run with the exact command recorded in its provenance (or
the locked equivalent), from a detached `git worktree` at the recorded commit,
with `QUANT_ALLOW_HELDOUT` unset and committed fixtures only. Outputs were
written to `/tmp` and compared offline; no file under `results/resolution_floor/`
or `results/resolution_floor_HEAD_20261218/` was modified, deleted, or
regenerated.

Pinned Docker environments (all Python 3.12.3 unless noted):

| Label | Python | numpy | pandas | Use |
|---|---|---|---|---|
| `E_old_wf` | 3.12.3 | 2.5.4 | 3.0.6 | committed Oct WF provenance |
| `E_old_cost` | 3.12.3 | 2.5.4 | 3.1.0 | committed Oct cost provenance |
| `E_mid` | 3.12.3 | 2.5.5 | 3.1.2 | new dependency set, old interpreter |
| `E_new` | 3.14.4 | 2.5.5 | 3.1.2 | committed HEAD provenance |

The `E_mid` cell is the key control: it holds the dependency set at HEAD's
versions while keeping Python 3.12.3, so it separates the interpreter change
from the library change. `E_new` is the committed HEAD environment.

Comparison applies the locked criteria from the HEAD recapture
pre-registration: C1 relative difference ≤ 5% on each finite metric;
C2 the side of the plausibility bound (Sharpe 2.0, alpha 0.10) does not flip;
C3 `sharpe_status`/`alpha_status` agree. Null-in-both cells are not scored.

---

## 2. Walk-forward sweep (`wf_window_sweep_real_504.json`)

Committed captures:

- October: commit `6415fba193513fc7890ef14dede858937bd69271`, py 3.12.3 /
  numpy 2.5.4 / pandas 3.0.6, measured 2026-10-22.
- HEAD: commit `40c48c2b3145782ee3c69b67ba5afaf25c611738`, py 3.14.4 /
  numpy 2.5.5 / pandas 3.1.2, measured 2026-12-18. Current HEAD
  (`ca7bb953`) reproduces this capture exactly (7/7 rows, excluding provenance).

Cells run:

| Code | Environment | Compared to | Result |
|---|---|---|---|
| `6415fba1` (Oct) | `E_old_wf` | committed Oct | 7/7 rows exact, max abs diff 0 |
| `6415fba1` (Oct) | `E_mid` | committed Oct | 7/7 rows exact, max abs diff 0 |
| HEAD (current) | `E_new` | committed HEAD | 7/7 rows exact, max abs diff 0 |
| HEAD (current) | `E_mid` | committed HEAD | 7/7 rows exact, max abs diff 0 |
| HEAD (current) | `E_old_wf` (pandas 3.0.6) | — | **not runnable**: pandas `OptionError: No such keys(s): 'future.infer_freq_returns_offset'` |

Interpretation:

1. The October code is invariant across pandas 3.0.6 → 3.1.2 and reproduces its
   committed capture under both. The library patch is not the cause of the
   October-vs-HEAD WF difference.
2. The HEAD code is invariant across Python 3.12.3 → 3.14.4 and reproduces its
   committed capture under both. The interpreter change is not the cause either.
3. The only untested cell, HEAD + pandas 3.0.6, cannot execute: the HEAD code
   sets a pandas option that 3.0.6 does not provide. That is a code/library
   compatibility constraint, not a measured metric difference, and it does not
   affect the three cells that do run.
4. Therefore the WF divergence is caused by code changes between `6415fba1` and
   HEAD. The diff is large in the WF engine: `walk_forward.py` shows 4,310
   insertions / 170 deletions between the two commits, including changes in
   `_calculate_strategy_returns`, the cost plumbing, and the WF window/data
   handling; the measure script adds cost-regime plumbing and changes the WF
   sweep's single-series grouping. The resolution/deflation estimator functions
   themselves were previously verified formula-identical, so the divergence is
   downstream of the estimator (run/cost/period handling), not in the
   deflation math.

**Provenance note (not a metric discrepancy).** The committed October WF JSON
is grouped under a single `real_history_prefix` key, while the `6415fba1`
measure script emits two duplicate groups (`no_effect`, `effect`) whose rows
are identical when `--data` is used. The committed row metrics match the
script's rows exactly (7/7, max diff 0), so the measurement is reproducible;
the group key/structure difference is a labeling/provenance artifact of the
capture, not a numerical difference. The `no_effect` and `effect` WF rows are
identical because the WF window sweep does not inject an effect.

---

## 3. Cost sweep (`cost_sweep_2500_5000_10000.json`)

Committed captures:

- October: commit `42e7ebda6f5c78582e9cb066c85ae61d6064c2dc`, py 3.12.3 /
  numpy 2.5.4 / pandas 3.1.0, measured 2026-10-23.
- HEAD: commit `40c48c2b3145782ee3c69b67ba5afaf25c611738`, py 3.14.4 /
  numpy 2.5.5 / pandas 3.1.2, measured 2026-12-18.

Cells run (same locked command: sizes 2500/5000/10000, seeds 7/1/2024, six
cost regimes, `--series both`, three paths):

| Code | Environment | Compared to | Result |
|---|---|---|---|
| `42e7ebda` (Oct) | `E_mid` (py 3.12.3 / np 2.5.5 / pd 3.1.2) | committed Oct (`E_old_cost`) | **1296/1296 pass, 0 fail** |
| HEAD (current) | `E_mid` (py 3.12.3 / np 2.5.5 / pd 3.1.2) | committed HEAD (`E_new`) | **1296/1296 pass, 0 fail** |
| `42e7ebda` (Oct) | `E_mid` | committed HEAD | 393/1296 pass, 903 fail |
| HEAD (current) | `E_mid` | committed Oct | 394/1296 pass, 902 fail |

---

## 4. Result

**Both sweeps are complete and the cause is code, not environment.**

- **Walk-forward:** `6415fba1` + `E_mid` reproduces committed Oct exactly (7/7
  rows, max diff 0); HEAD + `E_mid` reproduces committed HEAD exactly (7/7,
  max diff 0); `6415fba1` + `E_old_wf` also reproduces committed Oct exactly
  (7/7). The two commits differ on every WF metric cell.
- **Cost:** `42e7ebda` + `E_mid` reproduces committed Oct exactly (1296/1296,
  0 failures); HEAD + `E_mid` reproduces committed HEAD exactly (1296/1296,
  0 failures); the two commits differ in ~903/1296 cells.

With Python 3.12.3 and numpy 2.5.5 / pandas 3.1.2 held constant at `E_mid`,
each commit reproduces its own committed capture, and the commits differ from
each other. Therefore the resolution-floor divergence is caused by framework
code changes between the October commits and HEAD — the walk-forward engine
(`walk_forward.py`: 4,310 insertions / 170 deletions, including
`_calculate_strategy_returns`, cost plumbing, and WF window/data handling) and
the measurement script (cost-regime plumbing, WF single-series grouping) — not
by Python 3.12 → 3.14.4 or numpy 2.5.4/2.5.5 → pandas 3.1.0/3.1.2. The
deflation estimator functions themselves were previously verified
formula-identical, so the divergence is downstream of the estimator (run/cost/
period handling), not in the deflation math.

The only unrunnable cell, HEAD + pandas 3.0.6, fails at import on
`pandas.errors.OptionError: No such keys(s): 'future.infer_freq_returns_offset'`;
that is a code/library compatibility constraint, not a measured difference.

The disposition's decision stands and is now supported by a measured cause:
the committed October captures are the historical reference, the HEAD
recaptures are the current measurement, and any resolution-floor conclusion
must be restated for HEAD.

---

## 5. Constraints preserved

- No committed artifact under `results/resolution_floor/` or
  `results/resolution_floor_HEAD_20261218/` was modified, deleted, or
  regenerated.
- `QUANT_ALLOW_HELDOUT` remained unset; offline/committed fixtures only.
- No thresholds, plausibility bounds, criteria, pins, fixtures, CLI defaults, or
  validation were changed.
- No V65; the falsification tally remains 64/64.
- No commits unless explicitly asked.

## 6. Next task

Triage the framework code changes between the October commits and HEAD that
cause the resolution-floor divergence, and decide the response:

1. Identify the specific `walk_forward.py` / measure-script changes between
   `42e7ebda`/`6415fba1` and `40c48c2b` that move the WF and cost metrics
   (the diff is large: 4,310 insertions / 170 deletions in `walk_forward.py`,
   plus measure-script cost-plumbing and grouping changes). Determine whether
   each is an intentional improvement, a bug fix, or a regression.
2. If a regression is found, the smallest fix is to restore the prior
   run/cost/period behavior in a separate change with its own pre-registration
   and focused tests — not to rewrite or regenerate the committed captures.
   If the changes are intentional, record that the October captures are
   historical and that HEAD is the current measurement, and re-state any
   resolution-floor conclusion for HEAD (already required by the disposition).
3. Consider adding a small pinned-environment regression test (one WF window
   and one cost cell, or a checksum of the committed captures under
   `E_mid`) so the code-vs-environment distinction is enforceable and future
   changes cannot silently move these measurements. Keep the full sweeps out
   of any fast test path; use the locked full-grid commands only for captures.