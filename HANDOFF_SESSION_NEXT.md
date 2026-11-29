# Handoff — Session Next — Pin the panel-composition parameter-sweep flip

## Context
The worked example `cross_sectional_momentum_panel_composition.md` (committed)
documents in its "Parameter sensitivity summary" that the cross-sectional
momentum parameter sweep is stable SUPPORTED for the MSFT/GOOGL pair but shows
verdict instability for the AAPL/MSFT/GOOGL triple across the pre-registered
grid. The baseline verdict flip and cost-sweep flip are now guarded by
`tests/test_panel_composition_verdict_flip.py` and
`tests/test_panel_composition_cost_sweep_flip.py` (added this session), but the
parameter-sweep flip is not yet pinned by a single guard.

Key fact: `run_param_sensitivity_sweep` in the hypothesis module already runs
the sweep across `PARAM_SENSITIVITY_GRID` and returns per-setting verdicts with
failing criteria. A companion guard needs only ONE call per panel.

## One precise next task (bounded, evidence-based, this tree)
Create `skills/quantitative-backtesting/tests/test_panel_composition_param_sweep_flip.py`
(or extend an existing flip guard):
1. Build the pair (MSFT.csv, GOOGL.csv) and triple (AAPL.csv, MSFT.csv,
   GOOGL.csv) panels from committed fixtures under
   `assets/example_data/real_market_data/` (reuse `_build_panel_csv`).
2. Call `run_param_sensitivity_sweep` once for each panel; read the returned
   rows.
3. Assert:
   - pair parameter sweep verdicts are all "SUPPORTED" across the 6 settings;
   - triple parameter sweep verdicts show at least one "NOT SUPPORTED" (the
     worked example documents instability); pin the exact verdict sequence from
     the committed run.
   - Monotonicity/robustness assertions already inside `run_param_sensitivity_sweep`
     are re-verified by the call.
4. Run: `python3 skills/quantitative-backtesting/tests/test_panel_composition_param_sweep_flip.py`
   (must print OK, exit 0).

## Constraints / evidence
- Offline only; committed fixtures; no fabricated data; do not edit pinned hashes.
- `pytest` absent — run test files directly with `python3`.
- `background_process` hides the repo — run tests in foreground.
- Verified baseline (this session, this tree): pair cost_sweep all SUPPORTED;
  triple cost_sweep [SUPPORTED, SUPPORTED, NOT SUPPORTED, NOT SUPPORTED,
  NOT SUPPORTED]; triple 2+1bp Sharpe -0.0609.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- `tests/test_examples_coverage.py` is a long end-to-end runner, not a README-index check.

(End of file - total 37 lines)