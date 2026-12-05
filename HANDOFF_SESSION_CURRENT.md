# Handoff — time_series_momentum triple-panel falsifiable hypothesis test ADDED (this session)

## Prior assignment executed
The previous `HANDOFF_SESSION_CURRENT.md` left one precise next task: target a
different methodological item — a new falsification hypothesis on a
strategy/fixture not yet covered. The HEAD commit `329cffd` already added
`test_multi_pair_zscore_mean_reversion_hypothesis_real_triple_aapl_msft_googl.py`
(verified 3/3 pass in this session). This session added a sibling test for the
`time_series_momentum` family on the committed triple panel.

## What changed
- **Added one new test file only** (no existing file modified, no default
  changed, no published number repinned):
  `skills/quantitative-backtesting/tests/test_time_series_momentum_hypothesis_real_triple_aapl_msft_googl.py`
- Mirrors the committed multi_pair_zscore hypothesis test (same 24/12/12
  protocol, book pricing, 2bp commission + 1bp slippage, deflation on, PIT
  validation on, `panel_warmup=False` locked off) for the `time_series_momentum`
  family with pinned grid `{lookback: [63], allow_short: [False]}` and asserts:
  1. regression-guard on pinned OOS metrics (n_periods=3,
     periods_with_position=3, oos_sharpe≈0.10118, total_oos_return≈-0.03871,
     deflated_sharpe p≈0.83808, n_trials=3) — tolerance 1e-3, never exact
     equality;
  2. explicit falsification criteria: criterion 1 (net Sharpe>0) passes,
     criteria 2 (net total return>0) and 3 (DSR p<0.10) fail → verdict NOT
     SUPPORTED, consistent with the criterion conjunction;
  3. non-vacuity (periods_with_position>0, finite oos_sharpe) and PIT engaged;
  4. `panel_warmup=False` default recorded in summary (regression guard
     against a silent default flip).

## Why this is a genuine gap (not duplication)
`time_series_momentum` has single-asset simple hypothesis tests and a
benchmark-aware walk-forward triple test, but no simple pinned-protocol
falsifiable hypothesis test on the committed triple panel. It complements the
just-added TSMOM determinism guard (train12 slice) and the benchmark-aware
triple test, using the same 24/12/12 footing as the multi_pair_zscore test so
the two are directly comparable across families.

## What was actually verified (evidence)
- `python3 -m py_compile` on the new file → OK.
- Direct run: `python3 <new file>.py` → **3/3 passed** (all three tests above).
- Re-ran the just-committed multi_pair_zscore hypothesis test → **3/3 passed**
  (HEAD commit `329cffd` confirmed green).
- `git status --short` shows only the new untracked test file.
- Pre-existing UserWarning (`MeanReversionZScore` single-asset fallback) is
  unrelated and pre-existing.

## What remains unresolved (background, not this task)
- `panel_warmup` default flip: still deferred — keep opt-in `False`; the TSMOM
  sweep (24/12/12 sign flip) shows a blanket default change would flip a
  published OOS verdict. Needs explicit user approval + full repin plan.
- `results/` stale omega regeneration blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- Pre-existing `test_reporting.py` skips/failures (matplotlib/backend env).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests;
  retirement cosmetic/deferred.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign
  flip; non-uniform deltas; breaks all pinned panel numbers).
- Do NOT recover the 2515-row data or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run scripts/tests foreground with `python3`.
- `pytest-timeout` not installed / `pytest`/`matplotlib` absent on PATH
  (harmless env warnings).
- Do not commit unless explicitly asked.
- Avoid further determinism-sensitivity catalogue maintenance: both families
  (TSMOM train12, CSMOM train24) already have seed-12345 baseline + seed-999
  negative control.

## One precise next task
**Add a simple pre-registered falsifiable hypothesis test for `sma_crossover` on
the committed triple panel**, train24/test12/step12, pinned grid
`{fast_period: [20], slow_period: [50]}`, book pricing, 2bp commission +
1bp slippage, deflation on, PIT validation on, `panel_warmup=False`, mirroring
the TSMOM/multi_pair_zscore test structure. SMA has a benchmark-aware walk-forward
triple test and a single-asset hypothesis test but no simple pinned-protocol
hypothesis test on the triple panel; using the identical 24/12/12 footing enables
direct cross-family comparison with TSMOM and multi_pair_zscore.
Verification plan:
1. Pilot run `walk_forward_analysis(...)` for SMA 24/12/12 to capture real
   metrics (never guess) — expect seconds.
2. Write the test file mirroring `test_time_series_momentum_hypothesis_real_triple_aapl_msft_googl.py`.
3. Direct `python3` run → all pass; `python3 -m py_compile` OK;
   `git status --short` shows only the new file.
Constraints: do not flip `panel_warmup` default, do not repin published verdict
numbers, do not modify existing tests, do not commit unless explicitly asked.
