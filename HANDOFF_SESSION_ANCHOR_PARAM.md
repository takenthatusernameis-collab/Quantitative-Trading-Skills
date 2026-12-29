# Handoff — align_data explicit `anchor` parameter (uncommitted)

## What changed

Additive, backward-compatible change only; no committed file was modified. Two untracked modifications:

- `skills/quantitative-backtesting/scripts/data_loader.py:904` — `align_data(data_dict, method="inner", anchor=None)`: new optional `anchor` parameter. When `method="left"`, `anchor` selects the symbol whose index is used as the left anchor; omitted `anchor` preserves the legacy first-key (dict insertion order) behavior exactly. `anchor` is ignored for `inner`/`outer` but validated: an unknown anchor name raises `ValueError("align_data: unknown anchor ...; not a key of data_dict ...")`. Method validation still runs first (unknown `method` incl. empty mapping raises as before). Docstring updated. `Optional` was already imported.
- `skills/quantitative-backtesting/tests/test_data_loader.py` — 3 new tests, all registered in `TEST_REGISTRY` (67 → 70 tests):
  - `test_align_data_anchor_explicit_key` — anchor="LATE" reindexes every symbol onto LATE's index; value fidelity, no invented/shifted values; anchor frame untouched.
  - `test_align_data_anchor_invalid_key_raises` — unknown/empty anchor raises ValueError, including for the empty mapping.
  - `test_align_data_anchor_migration_guard` — legacy `method="left"` without `anchor` equals explicit `anchor="SURV"` on the first key; result is dict-order independent once `anchor` is explicit.

No committed metric, threshold, pin, fixture, grid, CLI default, or JSON artifact was changed. No commit made (no commit authorization given).

## What was actually verified (evidence)

- `test_data_loader.py`: **70/70 passed** standalone runner and **70 passed** under pytest (2.85s), including `test_main_registers_every_module_level_test` (no dead/phantom registry entries).
- Four-guard set: **36 passed** (2.16s).
- Regression guards + `test_2026_oos_sma_crossover`: **24 passed** (26.30s).
- `python3 -m py_compile` on both changed files: OK. `git diff --check`: exit 0.
- `git status --short`: only ` M scripts/data_loader.py` and ` M tests/test_data_loader.py`; nothing else touched, nothing committed.
- `align_data` has no production callers outside `test_data_loader.py` (grep over repo), so the change is contained.

## What remains unresolved

Standing blockers unchanged (per prior handoffs, not altered by this session):

- Carry data-blocked offline (no `annualized_carry`; momentum fallback invalid; `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []`).
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); 2025 held-out SMA already ran NOT SUPPORTED on C3.
- `resolution_floor` bisect is terminal here (endpoint commits not on origin; shallow boundary `3e18d1e`; do not retry).
- Full 2781-test gate (~2h) deferred. No V65/V66. Falsification tally 64/64 NOT SUPPORTED. 2026 OOS SMA crossover remains NOT SUPPORTED on criterion 3 (DAR 0.2597 < 0.5).

Nothing in this session changes any committed verdict, threshold, pin, fixture, or CLI default.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked.
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited.
- Re-running the full 2781-test gate unchanged — ~2h blocker, not a session task.
- Re-opening closed 64/64 falsifications — closed.
- Retrying the resolution_floor bisect — terminal in this clone.

## One precise next task (next agent)

1. If commit authorization is given: commit exactly the two modified files (`skills/quantitative-backtesting/scripts/data_loader.py`, `skills/quantitative-backtesting/tests/test_data_loader.py`) with a concise message matching repo style (kilo-autonomous), then re-confirm: `git diff --check` exit 0, `git status --short` clean, and the 70 + 36 + 24 test sets still green.
2. If commit is not authorized: report baseline green (this session's verification above) and state that **no bounded research task is available under current constraints** — a new task becomes available only if carry sourcing is resolved, `QUANT_ALLOW_HELDOUT` is set with a SUPPORTED verdict, V65/V66 is authorized, or the resolution_floor bisect becomes runnable. Do not invent measurements or weaken verification.

Verification commands (repo root, `/tmp/quant_venv/bin/python`):
```
python3 -m py_compile skills/quantitative-backtesting/scripts/data_loader.py skills/quantitative-backtesting/tests/test_data_loader.py
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_data_loader.py -q -p no:cacheprovider --tb=short   # 70 passed
/tmp/quant_venv/bin/python -m pytest <four-guard files> -q -p no:cacheprovider --tb=short                                  # 36 passed
/tmp/quant_venv/bin/python -m pytest <regression files> test_2026_oos_sma_crossover.py -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check && git status --short
```
Do not commit unless explicitly authorized.
