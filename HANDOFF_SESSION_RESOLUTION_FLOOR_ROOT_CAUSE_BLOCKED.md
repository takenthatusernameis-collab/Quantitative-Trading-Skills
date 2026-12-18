# Handoff — resolution_floor root-cause trace blocked (October commits absent from shallow clone)

## What changed (committed, prior session)
- Pre-registration locked (before measurement): `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` — grid, commands, seeds, cost regimes, series, walk-forward windows, plausibility bounds, pass/fail criteria (5% relative tolerance, bound agreement, measured-status agreement).
- Two HEAD recaptures executed and committed in `results/resolution_floor_HEAD_20261218/`:
  - `cost_sweep_2500_5000_10000.json` (valid JSON, 25 min runtime)
  - `wf_window_sweep_real_504.json` (valid JSON, 1 min runtime)
- October captures in `results/resolution_floor/` untouched (historical reference).
- `OUTCOME.md` and `comparison_HEAD_vs_October.md` document the divergence.

## What was actually verified (evidence)
- Both recapture files parse as valid JSON (`python3 -c json.load` OK).
- Comparison vs committed October captures:
  - Cost sweep: 946/1296 metric cells fail (73%) — fails across all 6 cost regimes, all sizes, all seeds, both series, all 3 paths.
  - WF window sweep: 20/20 metric cells fail (100%); bound flip (min_detectable_sharpe crosses 2.0) and status change (6:1 resolvable → not_applicable) observed.
- Verdict: **FAIL** per pre-registration criteria — divergence is systematic (6–25% on resolution floors, 30–165% on observed statistics, sign flips), not environment noise.
- Working tree clean; all recapture work committed.

## What remains unresolved
- Root cause of the resolution-floor divergence unknown (code change vs dependency drift).
- Whether to regenerate committed `results/resolution_floor/` artifacts — blocked on root cause; no regeneration decision made.
- HEAD captures stand as the current measurement; October captures remain historical reference; any resolution-floor-based conclusion (criterion 2/5 data requirements) may need re-stating for HEAD.

## Approaches already failed (do not repeat)
- **git trace between October commits and HEAD — BLOCKED, deterministic.**
  - `git cat-file -t 42e7ebda` → `fatal: Not a valid object name`
  - `git cat-file -t 6415fba` → `fatal: Not a valid object name`
  - `git log --oneline --all` → only 3 commits: `c65b106`, `40c48c2`, `477932f` (shallow clone).
  - October-era scripts/environment not obtainable in-repo (per `OUTCOME.md` investigation addendum).
- Cannot separate code change from environment drift (python 3.12.3→3.14.4, numpy 2.5.4→2.5.5, pandas 3.1.0→3.1.2) without Oct-era code.

## One precise next task
Obtain the October-era scripts/environment (commits `42e7ebda` for the cost sweep, `6415fba` for the WF sweep) and re-run both measurements under the current environment — or HEAD under the October environment — to isolate whether the divergence is code-driven or environment-driven. Then decide: (a) commit the HEAD recaptures as the new baseline under a new pre-registration, or (b) treat the October captures as historical reference only and re-state any resolution-floor-based conclusions for HEAD. Until Oct-era code is available, this task cannot progress.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; falsification tally 64/64 unchanged; October captures untouched; no validation weakened; no commits unless explicitly asked.

(End of file)
