# Handoff — Session Next — Pin the panel-composition cost-sweep flip

## Context
The worked example `cross_sectional_momentum_panel_composition.md` (committed) documents in its
"Sensitivity summary" that the cross-sectional momentum cost sweep is stable SUPPORTED for the
MSFT/GOOGL pair but flips to NOT SUPPORTED for the AAPL/MSFT/GOOGL triple at the advertised
3 bps round-trip (2 comm + 1 slip). The baseline verdict flip is now guarded by
`tests/test_panel_composition_verdict_flip.py` (added last session), but the cost-sweep flip is
not yet pinned by a single guard.

Key fact: `run_hypothesis_test` ALREADY returns `cost_sweep` (list of per-level dicts with
`commission_bps`, `slippage_bps`, `sharpe_ratio`, `total_return`, `criteria`, `verdict`), so a
companion guard needs only ONE `run_hypothesis_test` call per panel — no extra subprocess cost.

## One precise next task (bounded, evidence-based, this tree)
Create `skills/quantitative-backtesting/tests/test_panel_composition_cost_sweep_flip.py`
(or extend `test_panel_composition_verdict_flip.py`):
1. Build the pair (MSFT.csv, GOOGL.csv) and triple (AAPL.csv, MSFT.csv, GOOGL.csv) panels from
   committed fixtures under `assets/example_data/real_market_data/` (reuse `_build_panel_csv`).
2. Call `run_hypothesis_test` once for each; read `result["cost_sweep"]`.
3. Assert:
   - pair cost_sweep verdicts are all "SUPPORTED";
   - triple cost_sweep verdicts == [SUPPORTED, SUPPORTED, NOT SUPPORTED, NOT SUPPORTED,
     NOT SUPPORTED] for commission_bps [0, 1, 2, 5, 10];
   - triple net Sharpe at the advertised 2+1 bp level is negative (≈ -0.0609, within 1e-3).
4. Run: `python3 skills/quantitative-backtesting/tests/test_panel_composition_cost_sweep_flip.py`
   (must print OK, exit 0).

## Constraints / evidence
- Offline only; committed fixtures; no fabricated data; do not edit pinned hashes.
- `pytest` absent — run test files directly with `python3`.
- `background_process` hides the repo — run tests in foreground.
- Verified baseline (last session, this tree): pair cost_sweep all SUPPORTED; triple
  [SUPPORTED, SUPPORTED, NOT SUPPORTED, NOT SUPPORTED, NOT SUPPORTED]; triple 2+1bp Sharpe -0.0609.

## Approaches that already failed (do not repeat)
- `pytest` absent; use `python3 tests/<file>.py`.
- `background_process` hides the repo; run tests in foreground.
- `tests/test_examples_coverage.py` is a long end-to-end runner, not a README-index check.