# Handoff — session 387: pre-registration criterion #4 confirmed; ETF direction complete (all NOT SUPPORTED)

## What changed
- `NEXT_DIRECTION_PREREGISTRATION.md`: success criterion #4 checked; "No evaluation code executed for the new universe before all above are complete" checked (evaluation already executed in session 386 after all prerequisites were met).
- `HANDOFF_SESSION_CURRENT.md` (this handoff).
- No code/test changes. Tree was clean before this edit; only these two document edits.

## What was verified
- Focused regression slice command from session 386 handoff, run with `python3 -m pytest ... -q -p no:cacheprovider --tb=short`:
  **95 passed, 11 skipped in 19.83s**, exit 0.
- Pre-registration status is now fully complete: direction (diversified ETF portfolio), criteria locked, excluded period 2024-01-01..2024-12-31, universe fixed, 5 hypothesis classes, fixtures with `PROVENANCE_ETF.json`, appendices A-E locked.
- Session 386 result stands: all implemented classes NOT SUPPORTED (4/5), Carry NOT IMPLEMENTED; no class beats equal-weight ETF buy-and-hold after DSR (p>=0.10) and benchmark-alpha (p>=0.05) correction, net of 3 bps round-trip costs. Held-out evaluation not applicable.

## What remains unresolved
- Carry strategy not implemented (pre-registered Appendix C; no offline implementation decision yet).
- `/tmp/quant_venv` absent; system python3 has numpy/pandas/scipy but no matplotlib. Full-suite re-run would need venv recreation.
- No code change in this session, so criterion #4 was verified against the unchanged codebase (baseline session 384 gate: 568/568 rows green, 2800 tests).

## Next precise task (next agent)
The ETF direction is complete and pre-registration success criteria are all checked. Remaining quant work is a decision, not a bug: whether to implement the pre-registered Carry strategy in Appendix C for the ETF universe, or defer it and record the decision. If implementing: follow the locked Appendix C grid and fixtures, apply the same pre-registered Protocol C (train 24m/test 12m/step 12m), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, 3 bps round-trip, and report a verdict only with DSR (p>=0.10) and benchmark-alpha (p>=0.05) correction and honest NOT SUPPORTED / SUPPORTED outcomes. Do not re-run or re-open carried evaluations: resolution_floor, held-out, §8.5, V65, or the 64/64 falsification chain (complete).

Constraints: `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live network; do not flip `panel_warmup=True`; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized.

## Approaches already failed / avoided (do not repeat)
- Re-doing the 47-file benchmark sweep; adding another falsification test; re-opening resolution_floor / §8.5 / held-out / V65; speculative edits to walk_forward.py; flipping panel_warmup; amending pushed commits; speculatively editing pre-registration criteria after evaluation.
