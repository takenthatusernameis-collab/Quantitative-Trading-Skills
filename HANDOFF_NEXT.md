# Handoff — Next Session: V41 candidate

## State
- V40 (index_etf_real + dual_momentum) implemented and verified: 4 tests pass; pinned _EXPECTED; verdict NOT SUPPORTED (DSR p≈0.977, alpha p≈0.519).
- Cross-sectional low-volatility index_etf_real test also passing.

## One precise next task
Pre-register and implement one new open universe/hypothesis-class pair (not previously tested), mirroring V40 scaffold: build panel with held-out exclusion, Protocol C 24/12/12, 1 bps costs, book pricing, panel_warmup=False, apply_deflation=True, validate_pit=True, lock grid, run, pin _EXPECTED, confirm regression guards. Candidate: sector_etf + time_series_momentum (if untested) or fx_real + cross_sectional_momentum; verify distinctness first.

## Constraints
- Do not commit unless explicitly asked.
- Foreground python3 only.
