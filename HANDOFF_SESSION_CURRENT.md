# Handoff — V40 EXECUTED (Index ETF Real + Dual Momentum); NOT SUPPORTED

## What changed
- V40 executed: `NEXT_DIRECTION_PREREGISTRATION_V40.md` (index_etf_real + dual_momentum). Test `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_index_etf_real.py` — 4 tests pass, `_EXPECTED` pinned (oos_sharpe 0.20515140431056383, total_oos_return 0.24411515567071929, benchmark_total_return 0.3679286844324432, DSR p 0.9767241711470963, alpha p 0.5193250525433383, n_periods 6, n_trials 12). Verdict NOT SUPPORTED. DualMomentumStrategy falls back to absolute momentum (single-asset), same caveat as V39.

## What remains unresolved
- V41 pre-registration + execution pending. Candidate: index_etf_real + carry (new hypothesis class on index_etf_real; carry not tested on index_etf_real). Or any other pair not in closed list.

## One precise next task
Author `NEXT_DIRECTION_PREREGISTRATION_V41.md` then execute per V24–V40 cadence. Do not re-test closed pairs. Held-out stays excluded. Regression guards must pass.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF