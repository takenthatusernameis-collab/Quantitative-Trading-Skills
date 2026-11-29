# Handoff — Session Next — Add executable guard for the panel-composition verdict flip

## Context
The worked example `cross_sectional_momentum_panel_composition.md` (committed) and its README
index entry document that adding AAPL flips the cross-sectional momentum verdict from
SUPPORTED (MSFT/GOOGL pair, Sharpe 0.7699) to NOT SUPPORTED (AAPL/MSFT/GOOGL triple,
Sharpe -0.0609). These numbers are currently only asserted by two separate test files; there
is no single guard that pins the *flip* itself.

## One precise next task (bounded, evidence-based, this tree)
Create `skills/quantitative-backtesting/tests/test_panel_composition_verdict_flip.py`:
1. Build the pair (MSFT.csv, GOOGL.csv) and triple (AAPL.csv, MSFT.csv, GOOGL.csv) panels from
   committed fixtures under `assets/example_data/real_market_data/` (reuse the `_build_triple_csv`
   pattern in `tests/test_examples_coverage.py`).
2. Call `run_hypothesis_test` (from `examples/cross_sectional_momentum_hypothesis.py`) for each.
3. Assert: pair verdict == "SUPPORTED"; triple verdict == "NOT SUPPORTED"; pair Sharpe ≈ 0.7699
   and triple Sharpe ≈ -0.0609 within 1e-3; triple fails `oos_sharpe_gt_zero` and passes
   `oos_total_return_positive`.
4. Run: `python3 skills/quantitative-backtesting/tests/test_panel_composition_verdict_flip.py`
   (must print OK, exit 0).

## Constraints / evidence
- Offline only; committed fixtures; no fabricated data; do not edit pinned hashes.
- `pytest` absent — run test files directly with `python3`.
- Verified baseline numbers (this session): pair SUPPORTED 0.7699/+16.04%; triple NOT SUPPORTED
  -0.0609/+1.03%. See HANDOFF_SESSION_CURRENT.md.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- `tests/test_examples_coverage.py` is a long end-to-end runner, not a README-index check.