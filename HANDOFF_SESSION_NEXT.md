# Handoff — Next Session

## Prior assignment executed (see HANDOFF_SESSION_CURRENT.md for full evidence)
The broader walk-forward family regression guard was executed and verified complete:
4/4 existing base tests on the AAPL/MSFT/GOOGL triple panel pass (NOT SUPPORTED, EXIT 0).
Dual-momentum triple-panel base test does not exist (pre-existing coverage gap).

## One precise next task (bounded, evidence-based, this tree)
**Add missing dual-momentum triple-panel base walk-forward test.**

Create `test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py` mirroring the
pattern of the other three triple-panel base tests (SMA, CSM, TSMOM, zscore). Use the
committed AAPL/MSFT/GOOGL fixtures. Verify it passes (NOT SUPPORTED, EXIT 0) and
registers the missing coverage.

Constraint: Committed fixtures only; offline only; run test as `python3 <file>`
foreground. No commit unless explicitly asked.

## Alternative high-value tasks (if dual-momentum triple test not preferred)
1. **Deflated alpha multiple-testing robustness**: Romano-Wolf stepdown test for the
   cross-sectional momentum DAR pipeline (note:
   `test_walk_forward_cross_sectional_momentum_multiplicity_control_real_triple_aapl_msft_googl.py`
   already applies `romano_wolf_stepdown` to CSM — verify whether a separate DAR
   pipeline test adds coverage or is redundant).
2. **Borrow cost realism sweep**: `test_cross_sectional_momentum_borrow_funding_cost_sweep_real_triple_aapl_msft_googl.py`
   already exists — verify coverage before adding a new sweep.

(End of file)