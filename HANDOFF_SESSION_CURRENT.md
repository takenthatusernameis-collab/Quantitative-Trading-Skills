# Handoff — Session Next — Pin the panel-composition borrow/funding sweep stability contrast (DONE this session)

## Prior assignment executed
HANDOFF_SESSION_NEXT.md task: Create
`skills/quantitative-backtesting/tests/test_panel_composition_borrow_funding_sweep_flip.py`
that builds the pair and triple panels from committed fixtures, calls
`run_borrow_funding_cost_sweep` once per panel, reads the returned rows, and
asserts the documented borrow/funding stability contrast. DONE.

## What changed
- Added `skills/quantitative-backtesting/tests/test_panel_composition_borrow_funding_sweep_flip.py`
  (new file, standalone, follows `test_panel_composition_param_sweep_flip.py`
  conventions: `SKILLS_DIR`/`SRC` paths, `contextlib.redirect_stdout`, `__main__`
  prints OK).
- No code, fixture, schema, or doc changes. Reversible (single new file).

## What was actually verified (evidence)
- `python3 skills/quantitative-backtesting/tests/test_panel_composition_borrow_funding_sweep_flip.py`
  → prints `OK`, exit 0.
- Baseline independently re-probed from committed fixtures (matches handoff):
  - `BORROW_FUNDING_COST_SWEEP_LEVELS = [(0.0,0.0),(0.01,0.01),(0.03,0.03),(0.05,0.05)]` (len 4).
  - PAIR (MSFT/GOOGL) verdicts: `['SUPPORTED']*4`.
  - TRIPLE (AAPL/MSFT/GOOGL) verdicts: `['NOT SUPPORTED']*4`.
  - Triple advertised (frictionless) Sharpe -0.06087; pair 0.76995.
  - Row keys include `borrow_cost`, `funding_cost`, `borrow_cost_bps_per_year`,
    `funding_cost_bps_per_year`, `sharpe_ratio`, `total_return`, `criteria`,
    `verdict`, `all_pass`.
- Guard pins: pair verdicts == `["SUPPORTED"]*4`; triple verdicts ==
  `["NOT SUPPORTED"]*4`; both lengths == len(`BORROW_FUNDING_COST_SWEEP_LEVELS`);
  triple advertised Sharpe within 1e-3 of -0.0609.
- Negative control run (in-memory override, file untouched): overriding
  `EXPECTED_TRIPLE_VERDICTS` to all-SUPPORTED makes the guard raise AssertionError
  → genuine executable check, not a vacuous pass.
- `git status --porcelain` shows only the new test file; no stray artifacts.

## What remains unresolved
- Data provenance for `real_market_data` CSVs still blocked offline (methodologically
  correct: committed-fixture SUPPORTED verdicts are falsification outcomes, not
  profitability).
- 11 pre-existing reporting test failures (matplotlib/backend env), unrelated.
- The worked example's remaining sensitivity claim (benchmark-aware, elevated
  cost) is covered by per-panel test files but not yet by a single
  panel-composition flip/stability guard. Baseline, cost-sweep, parameter-sweep,
  and borrow/funding-sweep contrasts are now pinned.

## Approaches that already failed (do not repeat)
- `pytest` absent; run tests as `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- Do not fabricate or edit pinned data hashes.

## One precise next task (bounded, evidence-based, this tree)
Pin the panel-composition elevated-cost sensitivity contrast with a single guard.
The worked example documents (Sensitivity summary) that the elevated-cost
scenario keeps the pair SUPPORTED and the triple NOT SUPPORTED. Create
`skills/quantitative-backtesting/tests/test_panel_composition_elevated_cost_flip.py`
that builds both panels (reuse `_build_panel_csv`), calls the elevated-cost path
once per panel (anchor: `run_hypothesis_test` elevated-cost branch or the
dedicated elevated-cost runner in `cross_sectional_momentum_hypothesis.py`), and
asserts the documented pair/triple contrast plus the pinned triple advertised
Sharpe. Verify with `python3 tests/<file>.py` (must print OK, exit 0) and an
in-memory negative control. Anchor:
`examples/cross_sectional_momentum_panel_composition.md` (Sensitivity summary).

(End of file - total 62 lines)