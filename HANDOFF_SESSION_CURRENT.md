# Handoff — cross-window walk-forward determinism guard ADDED (this session)

## Prior assignment executed
The previous `HANDOFF_SESSION_CURRENT.md` left one precise next task: add a
**cross-window walk-forward reproducibility slice** — determinism guard for a
second window (`train24/test12/step12`) and a different family
(`cross_sectional_momentum`) — so the end-to-end determinism guard covers more
than the single `time_series_momentum` train12/test12/step12 slice pinned in
the prior session. This session executed that task.

## What changed
- **Added one new test file only** (no existing file modified, no default
  changed, no published number repinned):
  `skills/quantitative-backtesting/tests/test_walk_forward_determinism_sensitivity_time_series_momentum_train12_test12_family_seed_999.py`
- It mirrors the committed cross-sectional sensitivity slice for the **time_series_momentum** family
  (train12/test12/step12, long-only grid `lookback` [63, 126], `allow_short` [False],
  `apply_deflation=True`, `validate_pit=True`, seeded family bootstrap +
  Romano-Wolf stepdown, `family_n_bootstrap=200`) and asserts:
  1. two runs with `family_seed=999` are bit-identical (summary, every
     period's `test_returns`, concatenated `oos_returns`);
  2. the `family_seed=999` summary differs from the `family_seed=12345`
     summary (negative control — the guard would fail if the engine ignored
     its seed);
  3. both runs are non-vacuous (`periods_with_position>0`, finite
     `oos_sharpe`, recorded `family_reality_check` p∈[0,1] and
     `family_stepdown`), so the difference is real pipeline output.

## Why this is a genuine gap (not duplication)
The cross-sectional determinism guard already had a committed seed-999
sensitivity test, but its sibling — the time_series_momentum train12/test12
slice pinned in `test_walk_forward_end_to_end_determinism_real_triple_aapl_msft_googl.py`
— had only a throwaway sensitivity note, never committed. Without it, that
guard could pass trivially if the engine ignored `family_seed` (unseeded RNG
or unconsumed seed), leaving a published OOS number irreproducible while the
guard stayed green. This slice closes the asymmetry: both determinism guards
are now proven sensitive.

## What was actually verified (evidence)
- `python3 -m py_compile` on the new file → OK.
- Direct run: `python3 tests/<new file>.py` → **2/2 passed**; the negative
  control `test_seed_change_alters_summary_sensitivity` genuinely detected a
  summary difference between seed 12345 and seed 999 (guard is sensitive,
  not vacuous).
- `pytest` on all six determinism-related files together → **13 passed** in
  159.5 s:
  `test_walk_forward_end_to_end_determinism_real_triple_aapl_msft_googl.py`
  (TSMOM baseline), `test_walk_forward_end_to_end_determinism_cross_sectional_train24_test12_real_triple_aapl_msft_googl.py`
  (CSMOM baseline), both seed-999 sensitivity files,
  `test_statistical_engine_determinism_regression.py`,
  `test_deflated_sharpe_reproducibility.py`. Only pre-existing warnings
  (`CrossSectionalMomentum`/`MeanReversionZScore` single-asset fallbacks,
  `pytest-timeout` unknown-config) — none introduced here.
- `git status --short` shows only the new untracked test file.

## What remains unresolved (background, not this task)
- `panel_warmup` default flip: still deferred (keep opt-in `False`; effect is
  family- and window-specific).
- `results/` stale omega regeneration blocked offline (needs never-committed
  2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- Pre-existing `test_reporting.py` skips/failures (matplotlib/backend env).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests;
  retirement cosmetic/deferred.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default.
- Do NOT recover the 2515-row data or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run scripts/tests foreground with `python3`.
- `pytest-timeout` not installed (harmless warnings).
- Do not commit unless explicitly asked.

## One precise next task
The determinism-guard sensitivity stream is now complete for both windows
and both families (TSMOM train12 and CSMOM train24, each with seed-12345
baseline + seed-999 negative control). No further determinism-sensitivity
work is pending. Per the high-value filter, the next bounded task should
target a different methodological item — e.g. the deferred `panel_warmup`
regression-repin (only with explicit user approval), or a new falsification
hypothesis on a strategy/fixture not yet covered — not further determinism
catalogue maintenance. Do not commit unless explicitly asked.

(End of file)
