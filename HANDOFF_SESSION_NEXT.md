# Handoff — Session Next — Pin the panel-composition borrow/funding sweep stability contrast

## Context
The worked example `cross_sectional_momentum_panel_composition.md` (committed)
documents in its "Sensitivity summary" that the cross-sectional momentum
borrow/funding cost sweep (0..5%/yr) is stable SUPPORTED for the MSFT/GOOGL pair
but stable NOT SUPPORTED for the AAPL/MSFT/GOOGL triple (degrades further).
The baseline verdict flip, cost-sweep flip, and parameter-sweep flip are now
guarded by `tests/test_panel_composition_verdict_flip.py`,
`tests/test_panel_composition_cost_sweep_flip.py`, and
`tests/test_panel_composition_param_sweep_flip.py` (added this session), but the
borrow/funding stability contrast is not yet pinned by a single guard.

Key fact: `run_borrow_funding_cost_sweep` in the hypothesis module already runs
the sweep across `BORROW_FUNDING_COST_SWEEP_LEVELS` and returns per-setting
verdicts. A companion guard needs only ONE call per panel.

## One precise next task (bounded, evidence-based, this tree)
Create `skills/quantitative-backtesting/tests/test_panel_composition_borrow_funding_sweep_flip.py`
(follow the `test_panel_composition_param_sweep_flip.py` conventions):
1. Build the pair (MSFT.csv, GOOGL.csv) and triple (AAPL.csv, MSFT.csv,
   GOOGL.csv) panels from committed fixtures under
   `assets/example_data/real_market_data/` (reuse `_build_panel_csv`).
2. Call `run_borrow_funding_cost_sweep` once for each panel; read the returned rows.
3. Assert:
   - pair verdicts == `["SUPPORTED"] * 4` (all levels);
   - triple verdicts == `["NOT SUPPORTED"] * 4` (all levels);
   - both lengths == len(`BORROW_FUNDING_COST_SWEEP_LEVELS`) == 4.
4. Run: `python3 skills/quantitative-backtesting/tests/test_panel_composition_borrow_funding_sweep_flip.py`
   (must print OK, exit 0). Do a quick negative control (in-memory override) to
   confirm the guard fails on wrong verdicts.

## Constraints / evidence
- Offline only; committed fixtures; no fabricated data; do not edit pinned hashes.
- `pytest` absent — run test files directly with `python3`.
- `background_process` hides the repo — run tests in foreground.
- Verified baseline (this session, this tree, committed fixtures):
  `BORROW_FUNDING_COST_SWEEP_LEVELS = [(0.0,0.0),(0.01,0.01),(0.03,0.03),(0.05,0.05)]`;
  pair all SUPPORTED; triple all NOT SUPPORTED. Row keys include `borrow_cost`,
  `funding_cost`, `sharpe_ratio`, `total_return`, `verdict`, `all_pass`.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- `tests/test_examples_coverage.py` is a long end-to-end runner, not a README-index check.

(End of file - total 40 lines)