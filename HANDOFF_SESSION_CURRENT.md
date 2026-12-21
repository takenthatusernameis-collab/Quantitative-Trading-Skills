# Handoff — Session 333 (current): REGENERATION_PLAN executed (18 stale TSMOM artifact dirs → normalized book) + regression baseline re-verified green. Working tree CLEAN, nothing pending to commit. Full record: HANDOFF_SESSION_333.md. This session additionally verified: committed-artifact guards (7 passed), look-ahead strict CLI guard (4 passed), trading-costs robustness example reproducible (6 passed), real-data cost sensitivity on AAPL/GOOGL/MSFT (all pass), and HEAD resolution_floor WF-sweep determinism (re-capture identical to `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json` modulo timestamp/script_commit).

## What changed
Completed the signed benchmark-alpha guard across the full benchmark-aware walk-forward family batch. The prior sector_etf 3 files were patched earlier; session 326 patched the remaining 3 files (all under `skills/quantitative-backtesting/tests/`). Per file: added `_benchmark_alpha_criterion_passes(summary)` (signed: alpha>0 AND p<0.05) and `_falsification_criteria(summary, dsr)` (each file's original `oos_sharpe_gt_*` key preserved), replaced the inline p-value-only `benchmark_alpha_pvalue_lt_0.05` criterion with the helper call, routed the `metrics_pinned` verdict through `_benchmark_alpha_criterion_passes(summary)`, added the synthetic unit guard (`test_benchmark_alpha_criterion_requires_positive_alpha`) and wired it into `__main__`.

Files patched in session 326:
- `test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (V12, alpha -0.00894/p 0.60646 → non-significant → SYNTHETIC guard)
- `test_walk_forward_rsi_mean_reversion_benchmark_aware_real_pair_aapl_googl.py` (real_pair RSI MR, alpha +0.00443/p 0.95967 → non-significant → SYNTHETIC guard)
- `test_walk_forward_positive_control_synthetic_trending_panel.py` (positive_control, alpha +0.16093/p 1.77e-14 → significant-positive → SYNTHETIC guard; verdict stays SUPPORTED on this synthetic control)

None of the 3 runs was significant-negative (alpha<0 AND p<0.05), so none qualified for an integration guard; all received the synthetic unit guard per the batch rule. No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits; no verdict changes; no commits (per constraint).

## Resolution_floor HEAD recapture — already complete (subsequent sessions)

The resolution_floor HEAD recapture pre-registration and execution assigned as the "next task" in this handoff were already carried out by later sessions. Evidence:

- Pre-registration locked before measurement: `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md` and `PRE_REGISTRATION_RESOLUTION_FLOOR_HEAD.md` (grid, commands, seeds, cost regimes, series, walk-forward windows, plausibility bounds 2.0/0.10, pass/fail criteria ±5% rel / ±2% rel / exact bound/status match).
- Two recaptures executed at HEAD (numpy 2.5.5, pandas 3.1.2, python 3.14.4), written to dated directories (no overwrite of `results/resolution_floor/`):
  - `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json`
  - `results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json`
  - (Also `results/resolution_floor_HEAD_20261220/` and `results/resolution_floor_HEAD_20261217/`.)
- Outcome: **DIVERGED** for both captures (WF sweep 0/6 scored rungs pass; cost sweep 5/324 rungs pass). Systematic divergence across all paths, series, sizes — far beyond the 5% tolerance, so not environment drift.
- Root cause pinned: commit `4d09a205` shrank the worked example's `PARAM_GRID` (4×4 → 2×2); `measure_resolution_vs_sample_size.py` imports it as `n_parameter_trials`, weakening the deflation penalty and moving all resolution floors. Classification: intentional example/falsification scaffolding, not a regression. No committed artifact, threshold, bound, criterion, pin, fixture, or CLI default changed.
- Regression guard: `skills/quantitative-backtesting/tests/test_resolution_floor_head_regression.py` → **5/5 passed** (strict JSON, complete provenance, locked HEAD metric values, bound flags).
- `git status`: clean; nothing committed (captures are scratch per pre-registration §7).

## What remains unresolved (unchanged, from session 326)
- The benchmark-aware p-value-only criterion audit is COMPLETE across the batch. 4 already-patched files intentionally match the grep via integration guards — do not "fix" these.
- `test_heldout_evaluation_top2_families.py` (~lines 330, 406) is a held-out harness, out of scope unless re-scoped.
- `REGENERATION_PLAN.md` §18 does NOT exist about resolution_floor (covers TSMOM stale-artifact overwrite); the "187 differing leaves" claim references absent October commits (squashed from this shallow checkout) — see `HANDOFF_SESSION_BLOCKED.md`.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral or significant-positive files — would FAIL; use synthetic unit guard.
- Full multi-hour suite for a batch — unnecessary (focused file ≈ 3 minutes batched).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- Assuming environment drift explains the resolution_floor divergence — rejected; divergence is 2–10× the 5% tolerance.
- Overwriting the historical October captures — they remain as reference; new captures in dated directories.
- No commits unless explicitly asked.

## One precise next task

The REGENERATION_PLAN commit task is COMPLETE (tree clean, artifacts normalized, regression green) — nothing pending from session 333.

The one live but blocked thread is the **resolution_floor code triage**: classify the metric-moving changes between the October captures and HEAD in `walk_forward.py` / `measure_resolution_vs_sample_size.py` via `git diff 6415fba1 40c48c2b` (and `42e7ebda` for cost). **Blocked:** the October commits are unreachable in this single-commit checkout (`git log --all` = one commit; `git fsck --unreachable` empty — objects squashed away), so that diff cannot be performed in-repo. numpy/pandas ARE now available (system python3 3.14.4 / numpy 2.5.5 / pandas 3.1.2), so the measurement tool runs; this session confirmed HEAD WF-sweep determinism (re-capture identical to the dated recapture), but the cost sweep was not separately re-captured/bisected.

**Next task:** obtain the October commits (`6415fba1`, `40c48c2b`, `42e7ebda`) from the upstream fork or a fuller clone, then run:
```
git diff 6415fba1 40c48c2b -- skills/quantitative-backtesting/scripts/walk_forward.py skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py
git diff <oct> 42e7ebda -- skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py   # cost-sweep plumbing
```
using current HEAD as the measurement-identical head; classify each metric-moving change (intentional / bug fix / regression) with mechanism; if a regression is found, implement the smallest restore in a separate change with its own pre-registration and focused tests. Do NOT modify committed captures under `results/resolution_floor/`.

If the October commits are unobtainable (offline / squashed), the line of work is at terminal state: HEAD captures are deterministic & reproducible (this session confirmed WF sweep; optional confirmation: re-capture the cost sweep with `capture_resolution_floor.py --sizes 2500,5000,10000 --seeds 7,1,2024 --cost-regimes ... --series both --json` and diff against `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json`), the Oct captures remain the historical reference, and no regeneration decision can be made without the Oct-era code.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no threshold/bound/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened; no commit unless explicitly asked.
