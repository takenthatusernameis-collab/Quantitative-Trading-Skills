# Handoff — Session 181 — De-vacuumed the 3 sibling determinism tests (268/268)

## Prior assignment executed
HANDOFF_SESSION_CURRENT.md / 180 assigned: "Audit the THREE sibling determinism
tests in `skills/quantitative-backtesting/tests/test_walk_forward.py` for the
SAME vacuous-guard anti-pattern fixed in CPCV; fix any in place; verify 268/268."

## What I found (evidence)
- `test_walk_forward_determinism_across_repeated_runs` (test_walk_forward.py:11543)
  was **VACUOUS**. Probe proof: the assertion block PASSES on a degenerate return
  `{"periods": [], "summary": {}}` / `{"folds": [], "summary": {}}`
  (`VACUITY_CONFIRMED`). Two distinct vacuities:
  1. empty `periods`/`folds` lists → list-comprehension comparisons are `[]==[]`;
  2. the OOS line `oos1["summary"].get("oos_sharpe") == oos2[...]` is `None==None`
     **even on real data** — `out_of_sample_validation` puts the held-out result
     under `summary["test_sharpe"]` (-0.5786…), and `summary["oos_sharpe"]` is
     `None` on that path. So that line checked nothing.
- `test_parameter_optimization_determinism_across_repeated_runs` (:11638) reads
  real keys and `opt1[0]` raises IndexError on empty → already non-vacuous, but
  had no explicit grid-size guard.
- `test_out_of_sample_split_and_test_performance_deterministic` (:11691) reads
  real keys and asserts a genuine `separation_check` (disjoint/chronological/
  zero overlaps) → already non-vacuous; added an explicit non-degenerate-size guard.
- `test_cpcv_analysis_deterministic` (:11769) was fixed last session; left as the
  template, unchanged.

## What changed
One file only: `skills/quantitative-backtesting/tests/test_walk_forward.py`
(+35 / -1). No production/data/fixtures/hashes/catalog/PROVENANCE.json touched.
Registry count unchanged (268); no tests added/removed.
- Test 1: replaced the vacuous `oos_sharpe` (None==None) line with real pins —
  `summary["test_sharpe"] is not None` + equality, and
  `validation_performance["selected_params"]` equality; added a non-vacuity block
  (`len(periods)>0`, `summary oos_sharpe is not None`, `len(inner periods)>0`,
  `len(folds)>0`).
- Test 2: added `len(opt1)==len(opt2)==len(fast)*len(slow)` (==9) grid-size guard.
- Test 3: added `train_size>0 and val_size>0 and test_size>0` non-degenerate guard.

## What was actually verified (evidence)
- `python3 -m py_compile tests/test_walk_forward.py` → COMPILE_OK.
- Direct run of all four determinism tests → all PASS.
- Non-vacuity proof: empty `periods` now rejected (`NONVACUITY_OK`).
- Full suite `timeout 580 python3 tests/test_walk_forward.py` → **268/268 passed**,
  EXIT=0.
- `git status --short` → only `skills/quantitative-backtesting/tests/test_walk_forward.py`
  modified; `git diff --stat` = 1 file changed, 35 insertions(+), 1 deletion(-).
- Nothing committed.

## What remains unresolved
- DATA PROVENANCE (blocked offline, unchanged): committed `real_market_data` CSVs
  are synthetic/placeholder; do NOT fabricate/edit pinned hashes; offline
  restoration is blocked.
- Determinism coverage now genuinely pinned (with non-vacuity): walk-forward,
  parameter-optimization, OOS split+test, CPCV folds+summary.
- `pytest` not installed; ~287 test files use bare `def test_*` + `pytest.raises`
  and cannot run via `python3 tests/<file>.py`. The `TEST_REGISTRY` files (~53)
  run standalone.

## Approaches already tried / failed (do not repeat)
- Do NOT assert `train_start < test_start` for CPCV folds (CPCV trains on other,
  possibly-future groups; leak guard is purge/embargo, not chronological order).
- Full `test_walk_forward.py` exceeds the Bash 120s default cap — pass tool
  `timeout` 600000 with inner `timeout 580` (~5–6 min).
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run tests foreground.
- Do NOT re-attempt offline data-provenance restoration.

## One precise next task (bounded, high-value, no network)
Close the LAST determinism gap: the **monte-carlo path has no repeated-runs
full-output pin**. `tests/test_monte_carlo.py:200
test_monte_carlo_auto_block_size_reproducible` only pins the single scalar
`block_size_used`; the `metric_distributions` arrays and `summary` are unpinned.
Add a SEEDED reproducibility test (monte-carlo IS reproducible with an explicit
`seed=`; see the existing comment at test_monte_carlo.py:243-247):
- Scope: `skills/quantitative-backtesting/tests/test_monte_carlo.py` ONLY.
- Call `monte_carlo_simulation(base_returns=_make_returns(periods=252, seed=42),
  n_simulations=..., block_size="auto", seed=11)` twice and assert identical
  `block_size_used`, identical `metric_distributions` arrays (e.g.
  `sharpe_ratio`, `annualized_return`, `total_return`, `max_drawdown`) via
  `np.array_equal`, and identical `summary` scalars. Add a non-vacuity guard
  (`len(distribution) == n_simulations`). Register in that file's TEST_REGISTRY
  before its `__main__` guard.
- Do NOT touch data/fixtures/hashes/catalog/PROVENANCE.json. Do NOT commit unless
  asked. Verify with `python3 tests/test_monte_carlo.py` (run foreground; raise
  tool timeout if needed); expect all-pass (currently 606-line file, ~N tests).
- Anchor: `monte_carlo_simulation` in `scripts/walk_forward.py`; the seeded
  pattern already used at test_monte_carlo.py:247.