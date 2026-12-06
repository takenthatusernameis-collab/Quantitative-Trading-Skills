# Handoff — V9 Pre-Registration Created

## What changed
- Created `NEXT_DIRECTION_PREREGISTRATION_V9.md`: fresh pre-registration for a genuinely distinct direction — real-market US commodity ETFs (GLD, SLV, USO, UNG, DBA, DBC) testing time-series (absolute) momentum under Protocol C 24/12/12, 10 bps round-trip, book pricing, `panel_warmup=False`, held-out 2024-01-01..2025-12-31.
- No evaluation code run. No fixtures committed yet (gating prerequisite).

## What was verified
- Repository clean; V8 complete (38 NOT SUPPORTED). New pre-registration follows V8 template and constraints.

## What remains unresolved
- Fixture acquisition for `commodity_real/` (Yahoo Finance rate limits may apply). Section 4/9 data-specific fields unfilled.
- Grid (Section 8) placeholder; must be locked before evaluation.

## One precise next task (for next agent)
Acquire real commodity ETF fixtures (GLD, SLV, USO, UNG, DBA, DBC) into `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` with `PROVENANCE_COMMODITY_REAL.json` (sha256 pins, common date index, held-out verified clean), then lock the Section 8 grid and implement the benchmark-aware walk-forward runner. No evaluation may run until fixtures and held-out are verified.
