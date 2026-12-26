# Handoff — session 347: baseline re-verification (no code change)

## What changed
- None. Working tree clean; baseline guards re-verified only.

## What was actually verified
- `python3 skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py`: 4/4 passed.
- `pytest` on three capacity guards: 12 passed in 0.20s.
- `git status --short`: empty; `git diff --check`: clean.

## What remains unresolved
- No bounded code task under current constraints (offline/committed fixtures only).
- Full 2781-test gate not re-run (deterministic ~2h blocker).
- Carry remains data-blocked offline (64/64 NOT SUPPORTED).
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum documented-only (option a).

## Next precise task (next agent)
1. Do not fabricate a bounded code task; maintain verified baseline; re-run consolidated capacity guards after any change.
2. Check `git status`/`git diff --check` before any commit; commit only if explicitly authorized.
3. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, re-open closed falsifications, re-open carry sourcing offline, or re-run full 2781-test gate unchanged.
