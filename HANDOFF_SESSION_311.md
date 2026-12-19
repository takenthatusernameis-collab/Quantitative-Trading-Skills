# HANDOFF_SESSION_311 — resolution-floor code triage BLOCKED (missing prerequisites)

**Date:** 2026-12-19
**Status:** Blocked; no code changed; no commit made; working tree clean.
**Inherited task (from HANDOFF_SESSION_310.md / RESOLUTION_FLOOR_CODE_TRIAGE.md):** triage the framework code changes between the October capture commits and HEAD that cause the resolution-floor divergence, via `git bisect` under a pinned Docker environment; classify each metric-moving change (intentional / bug fix / regression) and, if a regression is found, implement the smallest restore with its own pre-registration + focused tests.

## What changed

Nothing. Read-only inspection only. No tracked file modified, no commit made.

## What was actually verified (evidence)

**Blocker 1 — historical commits unavailable.**
- `git rev-list --count HEAD` = 1; `git log --all --oneline` = only `5d7319b`.
- `git cat-file -t` returns "Not a valid object name" for every referenced commit: `6415fba1` (Oct WF capture), `40c48c2b` (HEAD cost capture), `42e7ebda` (Oct cost capture), `ca7bb953`, `540a7de6`, `3b3bd1a`, `09a8168a`, `cc7457bb` (HEAD recapture commit cited in OUTCOME.md).
- `remotes/origin/main` is also a single commit; `git fetch` cannot recover squashed history.
- Consequence: `git diff 6415fba1 ca7bb953 -- <files>` and `git bisect` (per RESOLUTION_FLOOR_CODE_TRIAGE.md §"Definitive next step") cannot run. The framework diff between capture-time and HEAD cannot be inspected in-repo. This matches OUTCOME.md §"Cause: undeterminable in-repo."

**Blocker 2 — Python quant dependencies not installed.**
- System interpreter: Python 3.14.4.
- `numpy`, `pandas`, `pytest` all `ModuleNotFoundError`. `requirements.txt` pins `numpy==2.5.4`, `pandas==3.1.1`, `scipy==1.18.1`, `matplotlib==3.11.2`; wheels for Python 3.14 are unlikely/uncertain.
- Full quant suite is ~1510 tests / ~60+ min even if deps installed.
- Consequence: no test run, no `capture_resolution_floor.py` execution, no deterministic re-check is possible in this session.

**What is already established (does NOT need repeating):**
- Session 310 environment isolation (`RESOLUTION_FLOOR_ENV_ISOLATION.md`): each commit reproduces its own committed capture under pinned `E_mid` (py3.12.3/np2.5.5/pd3.1.2), yet commits still differ → divergence is **code, not environment**. (Cannot be re-run here due to missing commits + missing deps.)
- Disposition (`RESOLUTION_FLOOR_DISPOSITION.md` §3): all estimator functions (`_build_test_resolution`, `_solve_minimum_effect`, `deflated_sharpe_ratio`, `deflated_alpha_ratio`, etc.) are formula-identical between Oct and HEAD → divergence is downstream of the estimator, in run/cost/period handling or measure-script aggregation.
- Code-reading triage (`RESOLUTION_FLOOR_CODE_TRIAGE.md`): every code-read candidate (opt-in regime/impact/participation levers, panel-alignment fix, parameter_optimization refactor, measure-script cost routing, deflated_alpha_ratio guard, CPCV summarize growth) is behavior-preserving / opt-in no-op / intentional for the locked captures. **No regression identified.** All changes map to documented features/fixes/refactors.
- Comparison (`results/resolution_floor_HEAD_20261218/comparison_HEAD_vs_October.md`, `OUTCOME.md`): HEAD recapture diverges from Oct capture (cost sweep 946/1296 cells fail; WF sweep 20/20 cells fail; HEAD `min_detectable_sharpe`/`expected_max_sharpe` consistently lower). HEAD measurement is deterministic (re-ran one cell → exact match). Oct captures untouched.

## What remains unresolved

Which specific `walk_forward.py` / `measure_resolution_vs_sample_size.py` change (between the Oct capture commits and HEAD) moves the `min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations` metrics, and whether it is intentional, a bug fix, or a regression. This requires the Oct-era code + a pinned Python 3.12 environment — neither available here.

## Approaches already failed / avoided (do not repeat)

- `git bisect` to find the metric-moving commit — **prerequisite missing** (historical commits not in this clone or its remote). Do not retry.
- Re-running the full grid / `capture_resolution_floor.py` — **prerequisite missing** (numpy/pandas not installed; Python 3.14 vs Oct 3.12 mismatch).
- Regenerating or overwriting `results/resolution_floor/` — prohibited by disposition; not done.
- Treating environment drift as proven cause — refuted by session 310's 2x2 isolation (but that isolation cannot be re-run here).

## Disposition that stands (unchanged)

- `results/resolution_floor/` (October) = historical reference, untouched.
- `results/resolution_floor_HEAD_20261218/` = current measurement (deterministic).
- Any resolution-floor conclusion (e.g. how much data criterion 2/5 needs) must be re-stated for HEAD.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no held-out; no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults changed; no validation weakened; no commit unless explicitly asked.

## One precise next task for the next agent

Obtain the historical Oct-era commits and a pinned environment, then complete the bisect:

1. **Provision the Oct-era commits** (`42e7ebda` cost sweep, `6415fba1` WF sweep) — e.g., from a fuller clone / upstream fork / GitHub objects — into this repo (or a worktree) so `git diff`/`git bisect` can operate.
2. **Provision pinned env:** Python 3.12.3 + numpy 2.5.4 + pandas 3.1.0 (matching Oct capture env) under Docker/`E_mid`-equivalent, with `QUANT_ALLOW_HELDOUT` unset and committed fixtures only.
3. **Run the bisect predicate** (per RESOLUTION_FLOOR_CODE_TRIAGE.md):
   ```
   python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
     --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
     --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
   ```
   Compare `sweeps[].min_detectable_sharpe`/`expected_max_sharpe`/per-window `n_test_observations` to the committed Oct capture (`results/resolution_floor/wf_window_sweep_real_504.json`). First commit where any cell differs = the metric-moving commit; inspect that commit's diff only.
4. **Classify** that change (intentional / bug fix / regression). If regression → smallest restore with its own pre-registration + focused tests; do not modify committed captures. If intentional → document and restate resolution-floor conclusions for HEAD.
5. **If the commits cannot be obtained:** accept the disposition as final, record the limitation explicitly, and restate resolution-floor conclusions for HEAD (no code change).

**Constraint:** do not regenerate or overwrite any committed artifact under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/`; no commit unless explicitly asked.

(End of file)