# Handoff — sensitivity/negative-control test for the walk-forward determinism guard ADDED (this session)

## Prior assignment executed
The previous `HANDOFF_SESSION_CURRENT.md` left one precise next task: add a **negative control / sensitivity check** proving the cross-window walk-forward determinism guard is *sensitive* — i.e. run the same cross-sectional train24/test12/step12 configuration with a different `family_seed` (999) and assert the summary differs from the seed-12345 run, so the guard is shown to catch real change rather than trivially passing. This session executed that task.

## What changed
- **Added one new test file only** (no existing file modified, no default changed, no published number repinned):
  `skills/quantitative-backtesting/tests/test_walk_forward_determinism_sensitivity_cross_sectional_train24_test12_family_seed_999.py`
- It runs the same cross-sectional train24/test12/step12 config (book pricing, `apply_deflation=True`, `validate_pit=True`, seeded family bootstrap + Romano-Wolf stepdown, `family_n_bootstrap=200`) at two seeds:
  1. `family_seed=999` twice → asserts summary, every per-period `test_returns`, and concatenated `oos_returns` are bit-identical (determinism holds under a different seed).
  2. `family_seed=999` vs `family_seed=12345` → asserts the canonical JSON `summary` differs (the guard catches real change).
- Both runs carry non-vacuity assertions (`periods_with_position>0`, finite `oos_sharpe`, recorded `family_reality_check` p∈[0,1] and `family_stepdown`), so the difference is not a degenerate empty-run artifact.
- Mirrors the sibling determinism test's conventions (`_build_panel`, `_family_returns`, `_canon`, `TEST_REGISTRY` + `main()`, direct `python3` runnable).

## What was actually verified (evidence)
- `python3 -m py_compile` on the new file → OK.
- Direct run: `python3 test_walk_forward_determinism_sensitivity_cross_sectional_train24_test12_family_seed_999.py` → **2/2 passed**.
- `pytest` on the new file + both sibling determinism suites → **6 passed** (only known harmless `pytest-timeout` "Unknown config option" warnings plus the pre-existing "CrossSectionalMomentum used with single-asset data" UserWarning that the pre-existing cross-sectional suite also emits — not introduced here).
- `git status --short` shows only the new untracked test file; working tree otherwise clean.

## What remains unresolved (background, not this task)
- `panel_warmup` default flip: still deferred (keep opt-in `False`; effect is family- and window-specific).
- `results/` stale omega regeneration blocked offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- Pre-existing `test_reporting.py` skips/failures (matplotlib/backend env).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests; retirement cosmetic/deferred.

## Approaches already failed / cautions (do not repeat)
- Do NOT flip `panel_warmup=True` by default.
- Do NOT recover the 2515-row data or regenerate `results/` offline.
- `background_process` runs in a separate FS namespace where the repo is NOT visible — run scripts/tests foreground with `python3`.
- `pytest-timeout` not installed (harmless warnings).
- Do not commit unless explicitly asked.

## One precise next task
**Read-only `panel_warmup` protocol sweep across signal families** (SMA crossover, time-series momentum, dual momentum, multi-pair z-score) on the committed triple panel (AAPL/MSFT/GOOGL) at pinned lookbacks, comparing `--panel-warmup` ON vs OFF. Confirm (a) the warmup-delta direction per family and (b) whether any cell flips sign. Report exact numbers; write outputs to `/tmp`; do NOT change defaults or pinned tests. Source pinned configs/verdicts from the `test_walk_forward_*_protocol_sensitivity*` files. See `HANDOFF_SESSION_WARMUP_IMPACT.md`.

This is measurement-only, offline, committed fixtures only, no default/repin changes. It directly serves the quant mission (point-in-time correctness / look-ahead-bias and warmup controls across families). Alternative if warmup data is unavailable: defer warmup and pick another bounded methodological robustness gap (coverage is extensive — prefer honesty/robustness/reproducibility, not another strategy falsification test).

## Constraints
- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Full quant gate cannot complete in-session (~60+ min); use focused slices. `background_process` repo not visible — run foreground.

(End of file)
