# Handoff — Session 212: committed regression guard locks panel_warmup=False default

## What changed

- Added committed regression guard
  `skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py`
  (sibling style: `_build_panel`, `_factory`, `TEST_REGISTRY` + `main()`, direct
  `python3` runnable, offline, committed fixtures only, writes nothing).
- Regenerated sweep evidence `/tmp/wf_warmup_sweep/results.json` (and results.md)
  for the 8 baseline cells: 4 families × {cold=default, warm=True} at each
  family's pinned baseline protocol. The script lives at
  `/tmp/wf_warmup_sweep/sweep_panel_warmup.py` (outside the repo, deletable).

## What was actually verified

- `python3 tests/test_panel_warmup_default_locked_regression.py` → **3/3 passed**:
  1. `test_panel_warmup_default_is_false`: `summary["panel_warmup"] is False`
     when no `panel_warmup` argument is passed (default locked off; covers
     `walk_forward.py:660` and `:1587`) for all four families.
  2. `test_warmup_delta_matches_sweep_snapshot`: warm-vs-cold OOS-Sharpe delta
     at each pinned baseline cell matches `/tmp/wf_warmup_sweep/results.json`
     within 1e-3:
     - sma_crossover        24/12/12: delta -0.0713
     - time_series_momentum 24/12/12: delta +0.5534 (sign flip:
       cold -0.1241 → warm +0.4294 — matches session-211 sweep exactly,
       harness reproduces published protocol numbers)
     - dual_momentum        12/12/12: delta -0.2004
     - multi_pair_zscore... 24/12/12: delta +0.1139
  3. `test_warmup_baseline_cells_non_vacuous`: all 8 cells have
     `periods_with_position > 0` and finite `oos_sharpe`.
- `git status --short` shows only the new test file; no existing logic or
  published numbers modified; `panel_warmup` default NOT flipped.

## What remains unresolved

- The guard reads `/tmp/wf_warmup_sweep/results.json`; if /tmp is cleared it
  must be regenerated with `/tmp/wf_warmup_sweep/sweep_panel_warmup.py` before
  the guard can run (clear error message raised otherwise).
- `panel_warmup` default flip remains **rejected on evidence** (TSMOM 24/12/12
  sign flip; non-uniform deltas across families); no repin plan pursued.
- No profitability/capacity claim; committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- None new this session; session 211's warmup sweep evidence is reused.

## One precise next task

None required for this guard — it is complete and verified. Future sessions
should reference the locked default + pinned deltas when evaluating any
`panel_warmup` change, and must not reopen the default flip without
re-examining the TSMOM 24/12/12 sign-flip evidence.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip).
