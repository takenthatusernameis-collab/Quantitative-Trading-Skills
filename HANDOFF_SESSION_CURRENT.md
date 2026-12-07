# Handoff — V12 COMPLETE (Real Index-ETF Cross-Sectional Low-Volatility → NOT SUPPORTED); Falsification Chain at 12/12

## What changed
- **Fetched & committed** 6 real US index ETFs (SPY, QQQ, IWM, EFA, EEM, VNQ) into `index_etf_real/` with `PROVENANCE_INDEX_ETF_REAL.json` (sha256-pinned, fetch timestamp 2026-12-06T23:16:59Z). Common index verified identical (2765 rows, 2015-01-02..2025-12-30); held-out 2024-01-01..2025-12-31 excluded in code and verified.
- **Implemented & registered** `cross_sectional_low_volatility` builder in `strategy_builder.py` (variant of `CrossSectionalMeanReversion` ranking by trailing realized vol ascending; long bottom quantile / short top quantile; equal notional; monthly rebalance) + added to `STRATEGY_REGISTRY` and `get_strategy_defaults` (short_quantile=0.35 for asymmetric books with 6 assets).
- **Updated pre-registration** `NEXT_DIRECTION_PREREGISTRATION_V12.md`: corrected `short_quantile` from 0.30→0.35 (0.30 yields equal book sizes with 6 assets, net signal zero); filled Section 9 with actual data provenance.
- **Implemented test suite** `test_walk_forward_index_etf_cross_sectional_low_volatility_benchmark_aware.py` (4 tests: basic run, held-out exclusion, falsification criteria, metrics-pinned regression guard).
- **Executed walk-forward** Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`, locked grid (lookback 63/126/252, long_quantile 0.2, short_quantile 0.35).
- **All 4 regression-guard suites pass** (cold-start dilution, panel_warmup default, Protocol C warmup, CPCV cross-family).
- **Produced verdict**: NOT SUPPORTED (all 4 criteria failed). Wrote `V12_COMPLETION_RECORD.md`.

## What was verified
- Fixtures: 6 CSVs + provenance committed; sha256 pins recorded; common index identical; held-out rows present in raw fixtures but excluded in code (verified by `test_held_out_excluded`).
- Builder: `cross_sectional_low_volatility` registered, generates non-zero signals on panel data, tested via walk-forward.
- Walk-forward: 6 periods (2017-01→2022-12), 1,498 OOS observations, 12 total trials (3 lookbacks × 4 periods with position).
- Falsification criteria (all FAIL):
  1. OOS Sharpe: −0.7719 (threshold > 0)
  2. Total OOS Return: −0.1158 vs Benchmark +0.3679 (threshold strategy > benchmark)
  3. DSR p-value: 0.9991 (threshold < 0.10)
  4. Alpha p-value: 0.6065 (threshold < 0.05)
- Regression guards: 23/23 tests pass (no silent infrastructure changes).
- Metrics pinned in test `_EXPECTED` dict for regression guard.

## Why this direction (evidence)
- V11 handoff forbade re-testing sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, and momentum/mean-reversion on already-tested universes.
- Root `SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC` are SYNTHETIC (seed=12345) and already used → not a clean real universe.
- Cross-sectional low-volatility was a genuinely new class (never tested in V1–V11) on a genuinely new universe (real index ETFs, not sector/futures/FX/crypto/commodity/single-name).

## What remains unresolved
- **Held-out (2024-01-01..2025-12-31) NOT run** — pre-registered: only triggered if walk-forward achieves SUPPORTED (it did not).
- The falsification chain now stands at **12 universes, 48 evaluations, 12/12 NOT SUPPORTED** (V1–V12).

## Approaches already failed (do not repeat)
- 12 universes/classes falsified (V1–V12), 48 evaluations, all honest NOT SUPPORTED.
- **Do NOT re-test:** momentum or mean-reversion on any already-tested universe; sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, synthetic root ETF fixtures (seed=12345), single-name equities AAPL/MSFT/GOOGL (real).
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short book strategies.

## One precise next task (for next agent)
**Pre-register V13: a genuinely distinct direction (new universe, new class, or both) differing on at least one axis from all 12 prior directions.**

Constraints for V13 pre-registration:
- Real-market fixtures only (fresh fetch, sha256-pinned, committed to new directory).
- Exact criteria, clean held-out period (distinct from 2024-2025 or disjoint universe).
- Costs/book pricing/`panel_warmup=False`/`apply_deflation=True`/`validate_pit=True`.
- Honest NOT SUPPORTED over tuned SUPPORT; grid locked before evaluation.
- All regression guards must pass before new evaluation runs.

**Candidate axes for distinctness (not pre-registered, for consideration):**
- New universe: real single-name equity cross-section (e.g., S&P 100), or global equity index futures, or real corporate bond ETFs.
- New class on index ETF universe: cross-sectional carry, time-series volatility risk premium, regime-aware allocation.
- Both new: e.g., cross-sectional carry on global futures, or pairs mean-reversion on sector ETFs (but sector ETFs were tested in V6/V11 — check V11 handoff for exact exclusion scope).

The next agent must author `NEXT_DIRECTION_PREREGISTRATION_V13.md` following the V12 template, with Sections 0–10 + Sign-Off complete, before any fetch/implementation/evaluation.

(End of file)