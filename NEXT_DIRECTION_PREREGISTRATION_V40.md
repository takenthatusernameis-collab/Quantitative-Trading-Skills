# NEXT DIRECTION PREREGISTRATION V40 — index_etf_real + cross_sectional_low_volatility

## Section 0 — Distinctness
Genuinely distinct from V1–V39: index_etf_real universe (SPY, QQQ, IWM, EFA, EEM, VNQ) with cross_sectional_low_volatility hypothesis class has not been tested on this universe (only synthetic index_etf low_vol test exists). Not in closed list.

## Section 1 — Direction
Universe: committed index_etf_real fixtures. Hypothesis: low-volatility defensive tilt (long low-vol, short high-vol) earns risk-adjusted excess vs equal-weight benchmark.

## Section 2 — Falsification criteria
1. OOS Sharpe > 0
2. Total OOS return > benchmark
3. DSR p < 0.10
4. Alpha p < 0.05

## Section 3 — Held-out
2024-01-01..2025-12-31 excluded in code.

## Section 4 — Fixtures
assets/example_data/real_market_data/index_etf_real/*.csv

## Section 5 — Controls
Protocol C 24/12/12, 3 bps round-trip, book pricing, panel_warmup=False, apply_deflation=True, validate_pit=True.

## Section 6 — Implementation notes
Mirror V21 CSM test, strategy cross_sectional_low_volatility.

## Section 7 — Locked grid (Section 8)
lookback [63,126,252] x long_quantile [0.2] x short_quantile [0.35] = 3 configs, 18 DSR trials.

## Section 8 — Provenance
index_etf_real fixtures committed.

## Section 9 — Sign-off
V40 pre-registered.
" filePath="/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/NEXT_DIRECTION_PREREGISTRATION_V40.md"