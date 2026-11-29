# Handoff — Session 182 — Seeded monte-carlo full-output reproducibility (27/27)

## Task
Execute the session-181 next task: add a SEEDED repeated-runs full-output
reproducibility test for the monte-carlo path in
`skills/quantitative-backtesting/tests/test_monte_carlo.py` (previously only
`block_size_used` was pinned at :200).

## What changed
One file only:
`skills/quantitative-backtesting/tests/test_monte_carlo.py` (+45 lines / 1 new test / 1 registry entry).
No production/data/fixtures/hashes/catalog touched. Nothing committed.

- Added `test_monte_carlo_seeded_repeated_runs_reproducible`:
  calls `monte_carlo_simulation(base_returns=_make_returns(periods=252, seed=42),
  n_simulations=100, block_size="auto", seed=11)` twice and asserts identical
  `block_size_used`, identical `metric_distributions` arrays
  (`sharpe_ratio`, `annualized_return`, `total_return`, `max_drawdown`) via
  `np.array_equal`, identical `summary` scalars, plus a non-vacuity guard
  (`len(distribution) == n_simulations`).
- Registered it in `TEST_REGISTRY` (required by `test_main_registers_every_module_level_test`).

## What was actually verified (evidence)
- Baseline before change: `python3 skills/quantitative-backtesting/tests/test_monte_carlo.py` → **26/26 passed** (~3s).
- After change: **27/27 passed**, EXIT=0; `test_main_registers_every_module_level_test` passes (registration correct, no duplicates).
- New test prints `PASS  monte_carlo_seeded_repeated_runs_reproducible`.
- Non-vacuity / genuine-guard control (offline, no file change): unseeded repeated runs produce DIFFERENT sharpe distributions (`np.array_equal` → False); seeded runs produce IDENTICAL (`True`); `block_size_used=11` (deterministic, non-None). Proves the seed is what makes output reproducible and the test is not vacuous.
- `python3 -m py_compile` implicitly clean (direct run succeeded).

## What remains unresolved
- DATA PROVENANCE (pre-existing, blocked offline): committed `real_market_data`
  CSVs are contested (PROVENANCE.json vs HANDOFF_SESSION_164.md). Needs network;
  do NOT fabricate or edit pinned hashes.
- `pytest` not installed; run quant-backtesting tests directly with
  `python3 <file>` (foreground; `background_process` hides the repo). Full
  `test_walk_forward.py` (~5–6 min) needs raised timeout.
- CPCV chronological-order pitfall: do NOT assert `train_start < test_start` for
  CPCV folds (leak guard is purge/embargo, not chronological order).

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 <file>`.
- Asserting capped-vs-uncapped `test_total_return` does not guard a cpcv forward;
  use `selected_params` with a sensitive grid instead (diverged root-layout state,
  not this tree).
- Do not re-attempt offline data-provenance restoration.

## One precise next task (bounded, evidence-based, this tree)
`estimate_capacity()` in
`skills/quantitative-backtesting/scripts/walk_forward.py:3787` accepts and
internally uses `regime_impact_coefficients` (`_parse_regime_impact_coefficients`
at :10042), and grep shows many call sites already forward it
(:1007/:1023/:1148/:1372/:1818/:1849/:3686/:3737/:4942/:4958/:5080/:5310/…), but
reported `capacity`/`capacity_book` in cpcv/optimize/OOS/monte-carlo summaries may
still use a flat coefficient where call sites omit the arg.

1. Verify which `estimate_capacity(...)` call sites accept
   `regime_impact_coefficients` but do NOT forward it (grep `estimate_capacity(` in
   `walk_forward.py`, compare against the signature at :3800).
2. Forward `regime_impact_coefficients` at the missing sites (parse from args via
   `_parse_regime_impact_coefficients` where needed). Default `None` must leave
   every published number byte-identical.
3. Add a regression test in `test_walk_forward.py`: run `walk_forward cpcv`
   twice at the same flat `--impact-coefficient`, once with
   `--regime-impact-coefficients` unset and once with a dict raising the
   stressed-regime coefficient; assert reported `capacity` is currently IDENTICAL
   (proves the blind spot), then flip to assert it differs after forwarding;
   keep default-path invariance. Register it.
4. Verify: new test + cap tests + full `test_walk_forward.py`. Scope to
   `walk_forward.py` + `test_walk_forward.py`; do NOT touch the inherited
   marketplace catalog or pinned data hashes. Do NOT commit unless asked.
