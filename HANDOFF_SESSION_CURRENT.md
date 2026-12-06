# Handoff — Session: Futures Universe Pre-Registration Complete (v3)

## What changed (this session)

- Created **`NEXT_DIRECTION_PREREGISTRATION_V3.md`** — a fresh pre-registration for a third, genuinely distinct research direction: a **futures universe** (17 liquid contracts across Equity, Rates, Commodity, FX sectors).
- Generated **synthetic futures fixtures** via `scripts/generate_futures_universe.py` (seed=12345) — 17 CSV files + `PROVENANCE_FUTURES.json` committed to `skills/quantitative-backtesting/assets/example_data/real_market_data/futures/`.
- Verified **all existing regression guards still pass** on the original AAPL/MSFT/GOOGL fixtures:
  - `test_panel_warmup_default_locked_regression.py` → 3/3 PASSED
  - `test_walk_forward_cold_start_dilution.py` → 4/4 PASSED
  - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5 PASSED
  - `test_cpcv_protocol_c_cross_family_comparison.py` → 8/8 PASSED
- Re-verified **ETF universe suite still executes cleanly**: `run_benchmark_aware_etf_suite.py` → EXIT=0, ALL NOT SUPPORTED (5/5 classes).
- Working tree clean except for new files (pre-registration v3, generation script, futures fixtures).

## What was actually verified (evidence)

- Futures fixtures: 17 contracts × 2608 rows (2015-01-02 to 2024-12-31), 4-factor model (equity, rates, commodity, FX), SHA256 hashes recorded in `PROVENANCE_FUTURES.json`.
- Held-out period: 2024-01-01 to 2024-12-31 (excluded from walk-forward, untouched, documented in provenance).
- Pre-registration v3: Locked criteria (OOS Sharpe > 0, return > benchmark, DSR p < 0.10, alpha p < 0.05), 3 bps costs, book pricing, Protocol C (24/12/12), `panel_warmup=False` default, honest NOT SUPPORTED.
- 5 pre-registered hypothesis classes with locked parameter grids (Appendices A–E):
  1. Time-Series Momentum (Trend-Following) — 18 trials/period
  2. Cross-Sectional Momentum (Futures Rotation) — 18 trials/period
  3. Carry (Term Structure Carry) — 27 trials/period
  4. Volatility Risk Premium — 36 trials/period
  5. Macro Regime Allocation — 72 trials/period
- All 17 regression guard tests pass — no silent behavioural regressions in the framework.

## What remains unresolved

- **No evaluation code exists yet for the futures universe.** The pre-registration and fixtures are ready, but the benchmark-aware walk-forward test modules and consolidated runner (analogous to `test_walk_forward_etf_*_benchmark_aware.py` and `run_benchmark_aware_etf_suite.py`) must be implemented.
- The futures universe fixtures are **synthetic** (4-factor model), not real-market data. The eventual NOT SUPPORTED verdict will be specific to these synthetic fixtures.
- Three universes now exist in the repository:
  1. AAPL/MSFT/GOOGL (equities): 15 families NOT SUPPORTED, held-out 2025 contaminated
  2. SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC (ETFs): 5 classes NOT SUPPORTED, held-out 2024 preserved
  3. ES/NQ/RTY/ZB/ZN/ZF/CL/NG/GC/SI/HG/ZC/ZW/ZS/6E/6J/6B (futures): **Ready for evaluation**, held-out 2024 preserved

## Approaches already tried / failed

- None; all generation and verification steps succeeded on first execution.

## One precise next task

**Implement the futures universe benchmark-aware walk-forward test suite.**

1. Create 5 test modules in `skills/quantitative-backtesting/tests/` following the pattern of `test_walk_forward_etf_*_benchmark_aware.py`:
   - `test_walk_forward_futures_time_series_momentum_benchmark_aware.py`
   - `test_walk_forward_futures_cross_sectional_momentum_benchmark_aware.py`
   - `test_walk_forward_futures_carry_benchmark_aware.py`
   - `test_walk_forward_futures_volatility_risk_premium_benchmark_aware.py`
   - `test_walk_forward_futures_macro_regime_allocation_benchmark_aware.py`
2. Each test must:
   - Load the futures fixtures from `skills/quantitative-backtesting/assets/example_data/real_market_data/futures/`
   - Use the pre-registered parameter grids from `NEXT_DIRECTION_PREREGISTRATION_V3.md` Appendices A–E
   - Apply 3 bps round-trip costs (per contract notional), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
   - Run Protocol C walk-forward (train 24m / test 12m / step 12m) on data **excluding the held-out 2024 period**
   - Compute OOS Sharpe, total OOS return, benchmark total return, DSR p-value, alpha p-value
   - Expose a `_run()` function returning `(result_dict, metadata)` compatible with the ETF suite runner
3. Create consolidated runner `run_benchmark_aware_futures_suite.py` (analogous to `run_benchmark_aware_etf_suite.py`) that executes all 5 tests and prints the comparison table with "ALL NOT SUPPORTED" exit condition.
4. **Before any evaluation runs**: Re-verify all 4 regression guard suites still pass on the AAPL/MSFT/GOOGL fixtures.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation on the 2024 period (pre-registered: only if a family achieves SUPPORTED; none has yet).
- Do not weaken existing validation or flip `panel_warmup=True`.
- All existing regression guards must still pass on the AAPL/MSFT/GOOGL fixtures before and after adding futures tests.
- Foreground `python3` only; working tree must stay clean unless committing is explicitly requested.
- Costs: 3 bps per contract notional — must be implemented correctly for futures (different from equity/ETF per-share costs).
- Benchmark: Equal-weight buy-and-hold of the 17 futures contracts (rolled monthly, equal notional).

(End of file - total 55 lines)