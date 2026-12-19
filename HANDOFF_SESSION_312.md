# HANDOFF_SESSION_312 — resolution-floor bisect still blocked (Python 3.12 unavailable); env provisioned + code verified runnable under Python 3.14

**Date:** 2026-12-19
**Status:** Blocked on the same prerequisite as HANDOFF_SESSION_311 (Python 3.12.3 + numpy 2.5.4 + pandas 3.1.0 for exact Oct-capture reproduction). No project code or committed artifact changed; no commit made; working tree clean.

## What changed

Nothing in the project repository changed. Outside the repo, provisioned `/tmp/quantenv` (a Python 3.14.4 venv) with the exact requirements.txt pins:
- numpy==2.5.4, pandas==3.1.1, scipy==1.18.1, matplotlib==3.11.2 (installed via pip; internet available, wheels present for cp314).

## What was actually verified (evidence)

**Environment blocker is absolute for Python 3.12.**
- `apt-get install python3.12` → permission denied (not root, no sudo).
- No `/usr/bin/python3.12*`, no `pyenv`, no `conda` on this host.
- System interpreter is Python 3.14.4 only. → Python 3.12.3 cannot be provisioned here; the bisect predicate (exact reproduction of the Oct capture under py3.12.3/np2.5.5/pd3.1.2 per session 310's 2x2 isolation) cannot run on this host.

**Python 3.14 quant environment works (materially different from the blocked bisect approach).**
- `test_import.py` → imports `strategy_builder` and `build_strategy` OK.
- `walk_forward`, `measure_resolution_vs_sample_size`, `run_backtest`, `performance` all import cleanly.
- `measure_resolution_vs_sample_size.py --sizes 504 --seeds 1 --paths out_of_sample --json` ran end-to-end and emitted valid JSON (resolution block, alpha floor, benchmark alphas, `identity_holds: true`) → the framework executes under Python 3.14 with the pinned deps.

**Not done (and correctly not done):** did NOT run the git bisect under Python 3.14 — version drift (3.14 vs 3.12 / np2.5.4 vs 2.5.5 / pd3.1.1 vs 3.1.2) means any cell difference could be environment, not code, so it would not satisfy the predicate and would be misleading. Did NOT regenerate or overwrite anything under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/`.

## What remains unresolved

Which specific `walk_forward.py` / `measure_resolution_vs_sample_size.py` change (between the Oct capture commits `6415fba1`/`42e7ebda` and HEAD `40c48c2b`) moves `min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations`, and whether it is intentional, a bug fix, or a regression. The static triage (session 310/311) found no regression — all added levers are opt-in with `None` defaults and estimator formulas are formula-identical — but the exact first metric-moving commit was never pinned because the bisect requires Python 3.12.3, which is unavailable on this host.

## Approaches already failed / avoided (do not repeat)

- `git bisect` requiring Python 3.12.3 — **prerequisite impossible on this host** (no root, no pyenv/conda, no python3.12 binary). Do not re-attempt apt/pyenv/conda provisioning.
- Running the bisect under Python 3.14 — **invalid**: version drift invalidates exact-reproduction predicate; do not substitute.
- Re-running the full grid / `capture_resolution_floor.py` — ~1510 tests / ~60+ min; not the assigned task; not done.
- Regenerating or overwriting committed captures — prohibited by disposition; not done.

## Disposition that stands (unchanged)

- `results/resolution_floor/` (October) = historical reference, untouched.
- `results/resolution_floor_HEAD_20261218/` = current measurement (deterministic under its own env).
- Any resolution-floor conclusion must be re-stated for HEAD.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no held-out; no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults changed; no validation weakened; no commit unless explicitly asked.

## One precise next task for the next agent

The bisect cannot run on this host (Python 3.12.3 unavailable, no root to install it). Next task:

1. **Obtain a Python 3.12.3 environment** with numpy 2.5.4 + pandas 3.1.0 (Docker image `python:3.12.3`, a host with pyenv, or any machine where the next agent has install privileges), `QUANT_ALLOW_HELDOUT` unset, committed fixtures only, offline.
2. **Run the bisect predicate** (per `RESOLUTION_FLOOR_CODE_TRIAGE.md`): base-good `6415fba1` (reproduces committed Oct WF capture exactly), base-bad `40c48c2b` (HEAD cost capture, differs from Oct). At commit C, checkout C in a detached worktree and run the locked Oct WF command:
   ```
   python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
     --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
     --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
   ```
   Compare `sweeps[].min_detectable_sharpe`/`expected_max_sharpe`/per-window `n_test_observations` to the committed Oct capture (`results/resolution_floor/wf_window_sweep_real_504.json`). The first commit where any cell differs is the metric-moving commit; inspect that commit's diff only.
3. **Classify** that change (intentional / bug fix / regression). If regression → implement the smallest restore in a separate change with its own pre-registration + focused tests; do not modify committed captures. If intentional → document the mechanism and restate resolution-floor conclusions for HEAD.
4. **If Python 3.12.3 is also unobtainable elsewhere:** accept `RESOLUTION_FLOOR_DISPOSITION.md` as final — October captures = historical reference, HEAD recaptures = current measurement; restate any resolution-floor conclusion for HEAD; record the limitation explicitly; no speculative code change.

**Constraint:** do not regenerate or overwrite any committed artifact under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/`; no commit unless explicitly asked; no V65; `QUANT_ALLOW_HELDOUT` stays unset; falsification tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults changed; no validation weakened.

(End of file)
