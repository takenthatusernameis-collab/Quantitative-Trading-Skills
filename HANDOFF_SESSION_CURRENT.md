# Handoff — V12 Pre-Registration Authored (Real Index-ETF Cross-Section + Low-Volatility/Defensive); Awaiting Fetch + Builder + Evaluation

## What changed
- **Authored `NEXT_DIRECTION_PREREGISTRATION_V12.md`** (new file, 198 lines, sections 0–10 + Sign-Off) for a genuinely distinct direction differing on **both** axes from all 11 prior directions:
  - **New universe:** 6 real US index ETFs (SPY, QQQ, IWM, EFA, EEM, VNQ) to be fetched fresh into a NEW dir `index_etf_real/` with `PROVENANCE_INDEX_ETF_REAL.json` (sha256-pinned). Explicitly NOT the synthetic root `real_market_data/*.csv` (seed=12345, already used for ETF carry/regime), NOT sector ETFs, NOT real futures/FX/crypto/commodity, NOT single-name equities.
  - **New class:** Cross-Sectional Low-Volatility (Defensive) — long bottom-vol-quantile / short top-vol-quantile by trailing realized vol, monthly rebalance. Distinct from momentum (V6/V10), mean reversion (V11), vol-managed momentum (V6), and carry.
- **No code touched.** Only the new doc added (`git status`: `?? NEXT_DIRECTION_PREREGISTRATION_V12.md`); working tree otherwise clean.

## What was verified
- `git status --short` → only `NEXT_DIRECTION_PREREGISTRATION_V12.md` untracked; no existing files modified.
- Document section structure confirmed (sections 0–10 + Sign-Off present).
- No regression run needed/claimed: this session changed zero code (doc-only), so the 23/23 regression guards are unaffected by construction. Do not claim they were re-run.

## Why this direction (evidence)
- V11 handoff forbids re-testing sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, and momentum/mean-reversion on already-tested universes.
- Root `SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC` are SYNTHETIC per `PROVENANCE_ETF.json` and already used (ETF carry, macro-regime) → not a clean real universe.
- Strategy registry (`strategy_builder.STRATEGY_REGISTRY`) has no low-vol cross-sectional builder → V12 pre-registration specifies a new `cross_sectional_low_volatility` builder as a gated prerequisite.

## What remains unresolved
- **Fixtures NOT fetched/committed** (network-gated). If fetch fails after bounded retry, record the exact limitation + reproducible command and STOP — no synthetic/stale fallback (pre-registered).
- **`cross_sectional_low_volatility` builder NOT implemented** (gated prerequisite before evaluation).
- **Held-out (2024-01-01..2025-12-31) NOT run** — only triggered if walk-forward achieves SUPPORTED.
- Section 9 data-specific fields (common date range, row counts, sha256) are TBD until fetch.

## Approaches already failed (do not repeat)
- 11 universes/classes falsified (V1–V11), 45 evaluations, all honest NOT SUPPORTED. Do NOT re-test momentum or mean-reversion on any already-tested universe; do NOT touch sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, or the synthetic root ETF fixtures.

## One precise next task (for next agent)
Execute the V12 protocol in `NEXT_DIRECTION_PREREGISTRATION_V12.md`, in order, as gated steps:
1. **Fetch** SPY, QQQ, IWM, EFA, EEM, VNQ via `data_loader.fetch_ohlcv_yahoo(symbol, "2015-01-01", "2025-12-31")` into `skills/quantitative-backtesting/assets/example_data/real_market_data/index_etf_real/`. Bounded retry; on failure record limitation and stop.
2. **Commit** `PROVENANCE_INDEX_ETF_REAL.json` (real source, fetch timestamp, per-symbol sha256, rows, date range, survivorship, held-out 2024-01-01..2025-12-31); verify identical common index; fill Section 9.
3. **Implement** `cross_sectional_low_volatility` in `strategy_builder.py` (variant of `CrossSectionalMeanReversion` ranking by trailing realized vol ascending; long bottom quantile / short top quantile; equal notional; monthly rebalance) + register + focused unit test.
4. **Implement** `tests/test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` mirroring the V11 test: `_build_panel` truncates to `< 2024-01-01` (held-out enforced in code), `_build_benchmark` = equal-weight buy-and-hold of the 6 ETFs on the same panel, 3 bps (commission 0.0002 + slippage 0.0001), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, Protocol C 24/12/12, locked grid (lookback 63/126/252, long_quantile 0.2, short_quantile 0.3, rebalance M). Include basic-run, `*_held_out_excluded` (assert max panel date < 2024-01-01, raw fixture contains held-out rows, latest OOS window ends before held-out), falsification-criteria, and metrics-pinned regression-guard tests.
5. **Run** the new suite + the 4 regression-guard suites; produce the consolidated 4-criteria verdict table; honest NOT SUPPORTED unless all pass. Write `V12_COMPLETION_RECORD.md`.
Constraints: real fixtures only (no synthetic reuse), held-out excluded in code AND verified, grid locked before evaluation, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, all regression guards green.