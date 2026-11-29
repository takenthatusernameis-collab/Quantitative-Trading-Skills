# Handoff — Session 183 — Monte Carlo parameter selection now regime-aware (268/268 + 28/28)

## Prior assignment executed
HANDOFF_SESSION_CURRENT.md / 182 assigned: audit `estimate_capacity(...)` call
sites for missing `regime_impact_coefficients` forwarding and add a regression
test. The estimate_capacity premise turned out to be already satisfied; the real
defect was one level up (see below).

## What I found (evidence)
- All 11 `estimate_capacity(...)` call sites in `scripts/walk_forward.py` ALREADY
  forward `regime_impact_coefficients` (grep + per-site read). The session-182
  premise ("call sites omit the arg") is false in this tree.
- The actual blind spot: the two `parameter_optimization(...)` calls in the Monte
  Carlo paths did NOT forward `regime_impact_coefficients`, while the sibling
  `_calculate_strategy_returns(...)` calls in the SAME functions did:
  - `_monte_carlo_sweep_coefficient` (call at walk_forward.py:11277) — used by
    every MC sensitivity sweep (impact/borrow/funding/latency/fill/commission/
    slippage).
  - `run_monte_carlo` single-run path (call at walk_forward.py:11768).
  Effect: parameter selection optimised on a FLAT impact coefficient and reported
  a flat-coefficient capacity, while the held-out returns used the regime-aware
  coefficient — an internal inconsistency that biases which params get selected
  and the capacity printed next to them. `regime_impact_coefficients` is in scope
  at both sites (parsed at :11520 / passed into the sweep helper).

## What changed
Two files only. Nothing committed.
- `scripts/walk_forward.py`: +2 lines — added
  `regime_impact_coefficients=regime_impact_coefficients,` to the two
  `parameter_optimization(...)` calls (after `max_participation_rate=...`).
  Default `None` is preserved, so runs without `--regime-impact-coefficients`
  are byte-identical.
- `tests/test_monte_carlo.py`: +139 lines — new test
  `test_monte_carlo_parameter_optimization_forwards_regime_impact` (+ registry
  entry). Patches `walk_forward.parameter_optimization` with a recorder that
  captures kwargs and raises a sentinel (no heavy backtest), then asserts the
  parsed regime dict is forwarded from BOTH entry points
  (`_monte_carlo_sweep_coefficient` and `run_monte_carlo` with `_load_and_validate_data`
  mocked + temp output dir).

## What was actually verified (evidence)
- `python3 -m py_compile scripts/walk_forward.py` → COMPILE_OK.
- `python3 tests/test_monte_carlo.py` → **28/28 passed**, EXIT 0 (was 27/27;
  +1 new test). Registry guard `test_main_registers_every_module_level_test` green.
- Non-vacuity PROVEN: temporarily reverting the sweep-helper forwarding line made
  the new test FAIL (27/28); restored → 28/28. The test genuinely guards the fix.
- Full `timeout 580 python3 tests/test_walk_forward.py` → **268/268 passed**,
  EXIT 0. No regression from the production change.
- `git diff --stat`: `scripts/walk_forward.py` (+2), `tests/test_monte_carlo.py`
  (+139). `git status --short`: only those two files modified.

## What remains unresolved
- PARALLEL GAP (evidence-based next task, same file): the two Monte Carlo
  `parameter_optimization(...)` calls now forward `regime_impact_coefficients`
  but still OMIT `regime_cost_multipliers`, even though `parameter_optimization`
  accepts it (signature walk_forward.py:1602) and the other two call sites
  (:8417, :10984) forward BOTH. `regime_cost_multipliers` is in scope at 11277
  (parsed in helper) and 11768 (parsed at :11521). Same class of defect.
- DATA PROVENANCE (pre-existing, blocked offline): committed `real_market_data`
  CSVs contested (PROVENANCE.json vs HANDOFF_SESSION_164.md). Needs network; do
  NOT fabricate or edit pinned hashes.
- `pytest` not installed; run quant-backtesting tests directly with
  `python3 tests/<file>.py` (foreground; `background_process` hides the repo).
  Full `test_walk_forward.py` needs tool `timeout` 600000 + inner `timeout 580`.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 <file>`.
- Do NOT assert `train_start < test_start` for CPCV folds (leak guard is
  purge/embargo, not chronological order).
- Do NOT re-attempt offline data-provenance restoration.
- `background_process` runs in a separate FS namespace where the repo is NOT
  visible — run tests foreground.

## One precise next task (bounded, evidence-based, this tree)
Close the parallel `regime_cost_multipliers` gap in the SAME two Monte Carlo
`parameter_optimization(...)` calls:
1. Add `regime_cost_multipliers=regime_cost_multipliers,` to the calls at
   `scripts/walk_forward.py:11277` (`_monte_carlo_sweep_coefficient`) and
   `:11768` (`run_monte_carlo`), mirroring the `regime_impact_coefficients` fix.
   Default `None` must leave every published number byte-identical.
2. Extend `test_monte_carlo_parameter_optimization_forwards_regime_impact` (or add
   a sibling) to also assert `regime_cost_multipliers` is forwarded from both entry
   points (the recorder already captures all kwargs — add an assert on
   `captured.get("regime_cost_multipliers")`). Keep it registered.
3. Verify: `python3 tests/test_monte_carlo.py` (expect 28 or 29/29) and full
   `timeout 580 python3 tests/test_walk_forward.py` (expect 268/268). Scope to
   `walk_forward.py` + `test_monte_carlo.py`; do NOT touch the inherited
   marketplace catalog or pinned data hashes. Do NOT commit unless asked.
- Anchor: `parameter_optimization` signature at walk_forward.py:1577 (accepts
  `regime_cost_multipliers` at :1602); reference forwarding pattern at :8417/:10984.