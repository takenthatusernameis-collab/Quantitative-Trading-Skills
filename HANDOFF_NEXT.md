# Handoff — Next Session: V40 index_etf_real + cross_sectional_low_volatility

## State
- Pre-registration V40 written: NEXT_DIRECTION_PREREGISTRATION_V40.md
- Verified distinctness: index_etf_real has no low-volatility benchmark-aware test.

## One precise next task
Implement test_walk_forward_cross_sectional_low_volatility_benchmark_aware_index_etf_real.py mirroring V21 CSM test (panel build, held-out filter, Protocol C 24/12/12, 3 bps costs, book pricing, panel_warmup=False, apply_deflation=True, validate_pit=True), strategy cross_sectional_low_volatility, locked grid lookback [63,126,252] x long_quantile [0.2] x short_quantile [0.35], run, pin _EXPECTED, confirm regression guards.

## Constraints
- Do not commit unless explicitly asked.
- Foreground python3 only.
" filePath="/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/HANDOFF_NEXT.md"