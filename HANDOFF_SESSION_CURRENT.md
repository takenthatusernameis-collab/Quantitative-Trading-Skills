# Handoff — time_series_momentum triple-panel falsifiable hypothesis test ADDED (this session)

## Prior assignment executed
The previous `HANDOFF_SESSION_CURRENT.md` left one precise next task: a new
falsifiable hypothesis test on a strategy/fixture not yet covered on the
committed triple panel. HEAD commit `329cffd` added
`test_multi_pair_zscore_mean_reversion_hypothesis_real_triple_aapl_msft_googl.py`
(verified 3/3). Commit `dc70d18` added
`test_time_series_momentum_hypothesis_real_triple_aapl_msft_googl.py`
(verified 3/3). This session executed the remaining sibling:
`test_sma_crossover_hypothesis_real_triple_aapl_msft_googl.py` (3/3). All four
main families (sma_crossover, time_series_momentum, dual_momentum,
multi_pair_zscore_mean_reversion) now have a pinned-protocol falsifiable
hypothesis test on the committed triple panel at identical 24/12/12 footing,
enabling direct cross-family comparison.

## What changed
- **Added one new test file only** (no existing file modified, no default
  changed, no published number repinned):
  `skills/quantitative-backtesting/tests/test_sma_crossover_hypothesis_real_triple_aapl_msft_googl.py`
- Mirrors the committed multi_pair_zscore / time_series_momentum hypothesis
  tests (same 24/12/12 protocol, book pricing, 2bp commission + 1bp slippage,
  deflation on, PIT validation on, `panel_warmup=False` locked off) for the
  `sma_crossover` family with pinned grid `{fast_period: [20], slow_period: [50]}` and asserts:
  1. regression-guard on pinned OOS metrics (n_periods=3,
     periods_with_position=3, oos_sharpe≈0.13154, total_oos_return≈-0.04044,
     deflated_sharpe p≈0.88178, n_trials=3) — tolerance 1e-3, never exact
     equality;
  2. explicit falsification criteria: criterion 1 (net Sharpe>0) passes,
     criteria 2 (net total return>0) and 3 (DSR p<0.10) fail → verdict NOT
     SUPPORTED, consistent with the criterion conjunction;
  3. non-vacuity (periods_with_position>0, finite oos_sharpe) and PIT engaged;
  4. `panel_warmup=False` default recorded in summary (regression guard
     against a silent default flip).
- Verified the four-family regression slice:
  `test_sma_crossover_hypothesis_real_triple_aapl_msft_googl.py`,
  `test_time_series_momentum_hypothesis_real_triple_aapl_msft_googl.py`,
  `test_multi_pair_zscore_mean_reversion_hypothesis_real_triple_aapl_msft_googl.py`,
  `test_dual_momentum_hypothesis_real_triple_aapl_msft_googl.py` → all green
  (3/3 each; dual_momentum prints `OK`).

## Why this is a genuine gap (not duplication)
`sma_crossover` has single-asset hypothesis tests and benchmark-aware
walk-forward triple tests, but had no simple pinned-protocol falsifiable
hypothesis test on the committed triple panel. With this addition, all four
main families are covered on identical 24/12/12 footing, so the verdicts are
directly comparable across families (all NOT SUPPORTED on criteria 2 and 3
failures on this committed window — honest outcomes, not profitability claims).

## What was actually verified (evidence)
- `python3 -m py_compile` on the new file → OK.
- Direct run: `python3 <new file>.py` → **3/3 passed** (all three tests above).
- Four-family regression slice (all four pinned triple-panel hypothesis tests)
  → all green; `git status --short` shows only the new untracked test file.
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
Coverage across the four main families is now complete (triple-panel pinned
falsifiable hypothesis tests on identical 24/12/12 footing). Per the mission,
do NOT add another strategy falsification test. Instead, lock the durable
progress with a bounded committed-regression baseline slice:

Run together, foreground with `python3` (do NOT use `background_process` — repo not visible):
  1. `test_sma_crossover_hypothesis_real_triple_aapl_msft_googl.py`
  2. `test_time_series_momentum_hypothesis_real_triple_aapl_msft_googl.py`
  3. `test_multi_pair_zscore_mean_reversion_hypothesis_real_triple_aapl_msft_googl.py`
  4. `test_dual_momentum_hypothesis_real_triple_aapl_msft_googl.py`
  5. `test_panel_warmup_default_locked.py`
All must pass; report any regression. This confirms the cross-family baseline
(and the `panel_warmup=False` lock) is stable after the new test was added.
Constraints: do not flip `panel_warmup` default, do not repin published verdict
numbers, do not modify existing tests, do not commit unless explicitly asked,
do not retry offline `results/` regeneration (blocked, needs never-committed
2515-row AAPL.csv + matplotlib).
