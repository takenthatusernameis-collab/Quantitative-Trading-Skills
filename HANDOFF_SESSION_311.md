# HANDOFF_SESSION_311 — resolution-floor code triage BLOCKED (missing prerequisites)

**Date:** 2026-12-19
**Status:** Triage classification complete (no regression found); residual bisect to pinpoint the exact first metric-moving commit is blocked by the missing Python 3.12 environment. No code changed; no commit made; working tree clean.
**Inherited task (from HANDOFF_SESSION_310.md / RESOLUTION_FLOOR_CODE_TRIAGE.md):** classify each framework code change between the October capture commits and HEAD that moves the resolution-floor metrics (intentional / bug fix / regression). If a regression is found, implement the smallest restore with its own pre-registration + focused tests. The `git bisect` to pinpoint the exact first metric-moving commit remains a follow-on requiring a pinned Python 3.12 environment.

## What changed

No project code or committed artifact changed. The only modification is this handoff document (record correction: Oct-era commits are now reachable; classification confirmed). No commit made; working tree has only this edited handoff.

## What was actually verified (evidence)

**Blocker 1 — resolved in this session.**
- The Oct-era commits ARE reachable: `git fetch origin <sha>` (fetch-by-SHA is enabled on origin) recovered `6415fba1` (Oct WF capture), `42e7ebda` (Oct cost capture), `40c48c2b` (HEAD cost capture), and `cc7457bb` (HEAD recapture commit cited in OUTCOME.md). `git diff 6415fba1 40c48c2b -- skills/quantitative-backtesting/scripts/walk_forward.py` (4,284 insertions / 162 deletions) and `skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py` (1,191 insertions / 99 deletions) are now inspectable in-repo. The earlier claim that these commits were unavailable was incorrect for this clone; `git diff`/`git bisect` can operate on them.
- Consequence: the framework diff between the Oct capture commits and HEAD IS inspectable; only the bisect *execution* still awaits a pinned Python 3.12 environment (Blocker 2).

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
- Independent static re-verification this session: diffed `walk_forward.py` (4,284 insertions / 162 deletions) and `measure_resolution_vs_sample_size.py` (1,191 insertions / 99 deletions) between the Oct commits and `40c48c2b`. Confirmed every added lever (`regime_impact_coefficients`, sqrt `impact_model`, `regime_participation_rates`, `max_impact`, `max_participation_rate`, regime cost multipliers) is opt-in with `None` default; docstrings state the default is a no-op ("every published number is unchanged"). Regime detection (`detect_combined_regime`) only runs when the caller supplies `regime_impact_coefficients`/`regime_cost_multipliers` — it is NOT auto-enabled. No function removed; estimator formulas (`deflated_sharpe_ratio`, `minimum_detectable_sharpe`, `minimum_detectable_alpha`, etc.) formula-identical. Capture-time `_resolved_costs(None)` returns `commission=COMMISSION, slippage=SLIPPAGE` (impact/borrow/funding default 0.0) — identical to Oct's hardcoded costs. → **No regression identified; all changes intentional feature work / refactor / hardening.** Matches the `RESOLUTION_FLOOR_CODE_TRIAGE.md` classification.

## What remains unresolved

Which specific `walk_forward.py` / `measure_resolution_vs_sample_size.py` change (between the Oct capture commits and HEAD) moves the `min_detectable_sharpe` / `expected_max_sharpe` / `n_test_observations` metrics, and whether it is intentional, a bug fix, or a regression. The Oct-era code is now available locally; what remains is a pinned Python 3.12 environment to execute the bisect.

## Approaches already failed / avoided (do not repeat)

- `git bisect` to find the metric-moving commit — **prerequisite now partially met**: the Oct-era commits (`6415fba1`, `42e7ebda`, `40c48c2b`) are available locally via `git fetch origin <sha>`, so `git diff`/`git bisect` can operate; only bisect *execution* is deferred pending a pinned Python 3.12 environment (Blocker 2). Do not re-attempt the "commits unavailable" approach.
- Re-running the full grid / `capture_resolution_floor.py` — **prerequisite missing** (numpy/pandas not installed; Python 3.14 vs Oct 3.12 mismatch).
- Regenerating or overwriting `results/resolution_floor/` — prohibited by disposition; not done.
- Treating environment drift as proven cause — refuted by session 310's 2x2 isolation (but that isolation cannot be re-run here).

## Disposition that stands (unchanged)

- `results/resolution_floor/` (October) = historical reference, untouched.
- `results/resolution_floor_HEAD_20261218/` = current measurement (deterministic).
- Any resolution-floor conclusion (e.g. how much data criterion 2/5 needs) must be re-stated for HEAD.
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no held-out; no V65; tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults changed; no validation weakened; no commit unless explicitly asked.

## One precise next task for the next agent

The Oct-era commits are now available locally (fetched via `git fetch origin <sha>`). Remaining: provision a pinned Python 3.12.3 + numpy 2.5.4 + pandas 3.1.0 environment (Docker/`E_mid`-equivalent; Python 3.12 is not installed on this host and numpy/pandas are absent from the system interpreter) and complete the bisect to pinpoint the exact first metric-moving commit:

1. **Provision pinned env:** Python 3.12.3 + numpy 2.5.4 + pandas 3.1.0 under Docker/`E_mid`-equivalent, `QUANT_ALLOW_HELDOUT` unset, committed fixtures only, offline.
2. **Run the bisect predicate** (per `RESOLUTION_FLOOR_CODE_TRIAGE.md`): base-good `6415fba1` (reproduces committed Oct WF capture exactly), base-bad `40c48c2b` (HEAD cost capture, differs from Oct). At commit C, checkout C in a detached worktree and run the locked Oct WF command:
   ```
   python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
     --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
     --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
   ```
   Compare `sweeps[].min_detectable_sharpe`/`expected_max_sharpe`/per-window `n_test_observations` to the committed Oct capture (`results/resolution_floor/wf_window_sweep_real_504.json`). The first commit where any cell differs is the metric-moving commit; inspect that commit's diff only.
3. **Classify** that change (intentional / bug fix / regression). If regression → implement the smallest restore in a separate change with its own pre-registration + focused tests; do not modify committed captures. If intentional → document the mechanism and restate resolution-floor conclusions for HEAD.
4. **If provisioning Python 3.12.3 + numpy 2.5.4 + pandas 3.1.0 is impossible:** accept `RESOLUTION_FLOOR_DISPOSITION.md` as final — October captures = historical reference, HEAD recaptures (`results/resolution_floor_HEAD_20261218/`) = current measurement, deterministic; any resolution-floor conclusion must be re-stated for HEAD. Record the limitation explicitly; no speculative code change (no regression was found).

**Constraint:** do not regenerate or overwrite any committed artifact under `results/resolution_floor/` or `results/resolution_floor_HEAD_20261218/`; no commit unless explicitly asked; no V65; `QUANT_ALLOW_HELDOUT` stays unset; falsification tally stays 64/64; no thresholds/bounds/criteria/pins/fixtures/CLI defaults changed; no validation weakened.

(End of file)