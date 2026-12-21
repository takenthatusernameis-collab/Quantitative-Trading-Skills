# Handoff — Session 334 (current): HEAD cost-sweep determinism re-capture verified (108/108 rows, max diff 5.3e-15); resolution_floor triage narrowed to October→40c48c2b. Previous commit task already satisfied. Full record: HANDOFF_SESSION_334.md. (The session-333 verification list is retained below as history.)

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

## Session 334 addition — cost-sweep determinism (complete)

- Re-captured the full 108-rung cost sweep at current HEAD `d09b5b8` using the exact 2026-12-18 provenance command and the same environment (python 3.14.4 / numpy 2.5.5 / pandas 3.1.2). Written to `results/resolution_floor_HEAD_20261221/` (scratch, uncommitted).
- Comparison: 108/108 rows matched; max absolute scalar diff **5.329070518200751e-15**; **0** scalars > 1e-9; **0** pre-registration tolerance violations. Only provenance fields (`description`, `measured_at_utc`, `script_commit`) differ; `fixture_construction`, the `measured` grid, and `plausibility_bounds` are identical.
- Interpretation: the HEAD measurement is deterministic, and the current scripts reproduce the 2026-12-18 capture at `40c48c2b` to ~5e-15, so the cost-sweep measurement path is numerically invariant between `40c48c2b` and HEAD. The October original's 0/324 failure is therefore a systematic difference in the interval **(October capture → `40c48c2b`)**, not run-to-run noise and not a post-`40c48c2b` change.
- Regression re-check: focused slice **83 passed, 11 skipped**; normalization/committed-JSON/provenance guards **27 passed**; full `test_walk_forward.py` **269 passed** (10:38, warnings only). The unrelated seeded `trading_costs_sensitivity.json` side effect was reverted to HEAD; see `HANDOFF_SESSION_334.md` for the small candidate follow-up.
- Full details: `HANDOFF_SESSION_334.md`.

## What remains unresolved (unchanged, from session 326)
- The benchmark-aware p-value-only criterion audit is COMPLETE across the batch. 4 already-patched files intentionally match the grep via integration guards — do not "fix" these.
- `test_heldout_evaluation_top2_families.py` (~lines 330, 406) is a held-out harness, out of scope unless re-scoped.
- `REGENERATION_PLAN.md` §18 does NOT exist about resolution_floor (covers TSMOM stale-artifact overwrite); the "187 differing leaves" claim references absent October commits (squashed from this shallow checkout) — see `HANDOFF_SESSION_BLOCKED.md`.
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).
- Session 334 completed the full cost-sweep determinism re-capture (108/108 rows, max 5.3e-15, 0 tolerance violations); the cost-sweep divergence interval is now narrowed to (October capture → `40c48c2b`). The October-era commits are still the blocker for classifying the cause.

## Approaches already failed / avoided (do not repeat)
- Integration guard (real-run alpha<0) on verdict-neutral or significant-positive files — would FAIL; use synthetic unit guard.
- Full multi-hour suite for a batch — unnecessary (focused file ≈ 3 minutes batched).
- Re-opening 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/chronology-locked.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- Assuming environment drift explains the resolution_floor divergence — rejected; the full cost-sweep re-capture at HEAD is deterministic (max 5.3e-15) and reproduces the 2026-12-18 capture, so the divergence is a systematic difference in the October→40c48c2b interval.
- Overwriting the historical October captures — they remain as reference; new captures in dated directories.
- No commits unless explicitly asked.

## One precise next task

The REGENERATION_PLAN commit task is COMPLETE (artifacts normalized in HEAD, tree clean at session start, regression green) — nothing pending from session 333.

The one live but blocked thread is the **resolution_floor code triage**: classify the metric-moving changes between the October captures and the recapture commits in `walk_forward.py` / `measure_resolution_vs_sample_size.py`. **Blocked:** the October commits are unreachable in this single-commit checkout (`git log --all` = `a674ca3` + small handoff commits; `git fsck --unreachable` empty — objects squashed away), so that diff cannot be performed in-repo. numpy/pandas ARE available (system python3 3.14.4 / numpy 2.5.5 / pandas 3.1.2), so the measurement tool runs. Session 334 confirmed the **full cost-sweep determinism** (108/108 rows, max 5.3e-15, 0 tolerance violations) and that current scripts reproduce the 2026-12-18 capture at `40c48c2b`; the WF sweep was confirmed deterministic in a prior session. This narrows the cost-sweep divergence interval to **(October capture → `40c48c2b`)**; for WF, (October capture → `c23c1c0f`).

**Next task:** obtain the October-era commits (full clone or upstream fork), then run:
```
git diff <october-cost-capture> 40c48c2b -- skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py
git diff <october-wf-capture> c23c1c0f -- skills/quantitative-backtesting/scripts/walk_forward.py
```
classify each metric-moving change (intentional / bug fix / regression) with mechanism; if a regression is found, implement the smallest restore in a separate change with its own pre-registration and focused tests. Do NOT modify committed captures under `results/resolution_floor/`.

If the October commits are unobtainable (offline / squashed), the line of work is at **terminal state**: HEAD captures are deterministic and reproducible (WF + full cost sweep both confirmed), the 2026-12-18 recapture stands as the current measurement, the October originals remain the historical reference, and no regeneration decision can be made without the Oct-era code. Do NOT re-run the sweep. Select a new bounded quant task instead; the seeded `trading_costs_sensitivity.json` regeneration (the example is stale after `d09b5b8` added `MC_SEED=42`) is a small unblocked candidate, but prefer a task that improves hypothesis testing, out-of-sample evaluation, cost realism, or reproducibility of a committed measurement.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no threshold/bound/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened; no commit unless explicitly asked.
