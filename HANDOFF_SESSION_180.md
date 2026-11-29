# Handoff — Session 180 — Fixed vacuous CPCV determinism guard (268/268)

## Prior assignment executed
HANDOFF_SESSION_CURRENT.md / 179 assigned: "Add a repeated-runs determinism test
for the CPCV path (`walk_forward.cpcv_analysis`) ... expect 268/268."

## What I found (assignment already partly done, but defective)
HEAD commit `69053ed` (committed 7s before this session) had already added
`test_cpcv_analysis_deterministic` to
`skills/quantitative-backtesting/tests/test_walk_forward.py`. I verified it
passes and that `summary` equality is non-vacuous (differs across seeds). BUT the
per-fold block was **vacuous / a no-op guard**:
- `cpcv_analysis` returns the fold list under key `"folds"` (scripts/walk_forward.py:5504).
  There is NO `"fold_results"` key.
- The committed test read `r1.get("fold_results", [])` → always `[]`, so
  `len([])==len([])` and the `zip(...)` loop iterated zero times. The entire
  per-fold determinism claim checked nothing; only `summary` was really pinned.
- The CPCV-*defining* structure (per-fold purge/embargo boundaries =
  `train_indices`/`test_indices` + `train_start`/`test_start`, i.e. the look-ahead
  leak guard) and per-fold `best_params` were untested. A regression that shifted a
  purge boundary would have left the test green.

## What changed
One file only: `skills/quantitative-backtesting/tests/test_walk_forward.py`
(+68 / -5). Rewrote `test_cpcv_analysis_deterministic` (same name, registry count
unchanged at 268) to:
- read the real `res["folds"]`;
- pin a scalar `_fold_signature` per fold (fold idx, test_group, string
  train/test start/end, `tuple(train_indices)`, `tuple(test_indices)`,
  `best_params`, `best_sharpe`, `test_sharpe`) — avoids comparing the embedded
  pandas DataFrames;
- assert `best_params_per_fold` identical + length == n_splits;
- add explicit NON-VACUITY guards: `len(folds)==n_splits`, `n_splits` distinct
  `test_group`s, non-empty train/test index sets, `len(test_indices) <
  len(train_indices)`;
- assert `_signatures(r1) == _signatures(r2)`.
No production code, data, fixtures, hashes, catalog, or PROVENANCE.json touched.
Nothing committed.

## What was actually verified (evidence)
- `python3 -m py_compile tests/test_walk_forward.py` → COMPILE_OK.
- Direct run of the fixed test → `FIXED_TEST_PASS`.
- Defect proof: old check `len(empty.get('fold_results',[]))==...` PASSES on a
  degenerate `{'summary':{}, 'folds':[]}` return (`OLD_VACUOUS_CHECK_PASSES_ON_EMPTY:
  True`); new guard REJECTS it (`NEW_GUARD_REJECTS_EMPTY: True`).
- Non-vacuity of summary: seed 11 vs 99 → `SUMMARY_DIFFERS_ACROSS_SEEDS: True`;
  `best_params_per_fold` = [{5,20},{10,30},{10,30},{10,30}].
- Full suite `timeout 580 python3 tests/test_walk_forward.py` → **268/268 passed**.
- `git status` → only `skills/quantitative-backtesting/tests/test_walk_forward.py`
  modified; `git diff --stat` = 1 file changed, 68 insertions(+), 5 deletions(-).
- Grep for other `fold_results` misuse: the only other hits are unrelated LOCAL
  variables inside `test_walk_forward_sma_crossover_real_pair/triple_*.py` (they
  build their own dict); NOT the `cpcv_analysis` return. Defect was isolated.

## What remains unresolved
- DATA PROVENANCE (blocked offline, unchanged): committed `real_market_data` CSVs
  are synthetic/placeholder; do NOT fabricate/edit pinned hashes.
- Determinism coverage now genuinely pinned (with non-vacuity): walk-forward,
  parameter-optimization, OOS split+test, CPCV folds+summary. Monte-carlo
  intentionally excluded (distribution output).
- `pytest` not installed; ~287 test files use bare `def test_*` + `pytest.raises`
  and cannot run via `python3 tests/<file>.py`. The `TEST_REGISTRY` files (~53)
  run standalone.

## Approaches already tried / failed (do not repeat)
- Do NOT assert `train_start < test_start` for CPCV folds: CPCV trains on the
  *other* groups (which can be in the FUTURE), so train_start is often AFTER
  test_start by design. My first draft asserted chronological order and failed on
  fold 0 (train_start 2020-07-29 > test_start 2020-01-01). The CPCV leak guard is
  purge/embargo, not chronological ordering.
- Full `test_walk_forward.py` exceeds the Bash 120s default cap — pass tool
  `timeout` 600000 with inner `timeout 580` (~5–6 min).
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run tests foreground.
- Do NOT re-attempt offline data-provenance restoration.

## One precise next task (bounded, high-value, no network)
Audit the THREE sibling determinism tests in
`skills/quantitative-backtesting/tests/test_walk_forward.py` for the SAME
vacuous-guard anti-pattern just fixed in CPCV (assertions that read a nonexistent
key, compare empty/degenerate structures, or otherwise check nothing):
- `test_walk_forward_determinism_across_repeated_runs` (~line 11543)
- `test_parameter_optimization_determinism_across_repeated_runs` (~line 11620)
- `test_out_of_sample_split_and_test_performance_deterministic` (~line 11664)
For each: confirm the asserted keys actually exist on the returned dict and that a
degenerate/empty return would FAIL the test (non-vacuity). Fix any vacuous guard
in place (same file only, no production/data changes). Verify with
`python3 tests/test_walk_forward.py` (tool `timeout` 600000, inner `timeout 580`);
expect 268/268. Anchor: the CPCV fix this session is the template; the OOS test's
`separation_check`/`test_performance` assertions are the likely-real ones to
preserve.