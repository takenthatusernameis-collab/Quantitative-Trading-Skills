# Handoff — CSLV borrow/funding sweep executed (gate 450)

## What changed
- Ran `run_cslv_borrow_funding_cost_sweep.py` (pre-registered). Output: `results/cslv_borrow_funding_cost_sweep/record.json` + `summary.md`.
- Guard `test_cslv_borrow_funding_cost_sweep_guard.py`: 3 passed.

## Verified
- Rungs (borrow/funding): (0,0) Sharpe -1.2995, TR -31.89%; (0.01) -1.3552/-33.19%; (0.03) -1.4666/-35.71%; (0.05) -1.5779/-38.14%. Positioned periods 925 each.
- K1 PASS, K2 PASS (drag up to 6.24%), K3 PASS, K4 FAIL (base rung net negative).
- Verdict: NOT SUPPORTED. First failure: rung 0 / K4.

## Next task
No further pre-registered CSLV sweep pending. Candidate: cross-asset TSMOM capacity guard re-verification or held-out gating review under `QUANT_ALLOW_HELDOUT`. Keep offline.