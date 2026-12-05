# Handoff — Session: Next direction pre-registration complete

## What changed (this session)

- Created `NEXT_DIRECTION_PREREGISTRATION.md` at repo root pre-registering the next
  research direction per `HANDOFF_SESSION_NEXT.md` and `FALSIFICATION_CHAIN_REPORT.md`.
- Chosen direction: **Option 2 — Different asset universe (diversified ETF portfolio)**
  with fresh pre-registration and committed fixtures.
- Documented exact pre-registered criteria (DSR p<0.10, alpha p<0.05, total return >
  benchmark, OOS Sharpe > 0), excluded data (no reuse of AAPL/MSFT/GOOGL 2020–2025,
  no reuse of Jan–Dec 2025 held-out), costs (3 bps RT), pricing (`panel_pricing="book"`),
  benchmark (equal-weight ETF buy-and-hold), and constraints (`panel_warmup=False`
  default, honest NOT SUPPORTED).
- Specified 5 hypothesis classes to test (Cross-Sectional Momentum, Time-Series
  Momentum, Carry, Volatility Risk Premium, Macro Regime Allocation) with appendix
  placeholders for parameter grids.
- Defined testing protocol: fixtures → pre-registration complete → walk-forward suite
  → consolidated verdict → held-out evaluation (if any SUPPORTED) → regression guards.

## What was actually verified (evidence)

1. `python3 skills/quantitative-backtesting/tests/test_panel_warmup_default_locked_regression.py` → 3/3 PASSED
2. `python3 skills/quantitative-backtesting/tests/test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5 PASSED
3. `python3 skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py` → 4/4 PASSED
4. `python3 skills/quantitative-backtesting/tests/test_cpcv_protocol_c_cross_family_comparison.py` → 8/8 PASSED
5. `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py` → EXIT=0, ALL NOT SUPPORTED (15/15 families)
6. `python3 skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py` → EXIT=0, BOTH FAMILIES NOT SUPPORTED

All existing regression guards still pass. Working tree clean (no commit).

## What remains unresolved

- ETF universe fixtures not yet committed (requires new CSV data + `PROVENANCE.json`).
- Per-class parameter grids (Appendices A–E) not yet filled — must be locked before any evaluation.
- No evaluation code exists yet for the new universe; runner analogous to
  `run_benchmark_aware_triple_suite.py` needs to be built for the ETF universe.

## Approaches already tried / failed

- None in this session (pre-registration only, no evaluation run).

## One precise next task

**Commit ETF universe fixtures and lock per-class parameter grids**, then build the
walk-forward benchmark-aware runner for the ETF universe.

Specifically:
1. Obtain/commit CSV files for the 8 ETF symbols (SPY, QQQ, IWM, EFA, EEM, TLT, GLD, DBC)
   to `skills/quantitative-backtesting/assets/example_data/real_market_data/` (or new
   subdirectory) with a `PROVENANCE.json` documenting source, date range, adjustments,
   survivorship, and the pre-registered held-out period (final 12 months excluded from
   walk-forward windows).
2. Fill in Appendices A–E of `NEXT_DIRECTION_PREREGISTRATION.md` with exact parameter
   grids for each of the 5 hypothesis classes.
3. Build `run_benchmark_aware_etf_suite.py` (or similar) that imports and executes
   each family's test against the ETF panel with the equal-weight buy-and-hold
   benchmark.
4. Run the suite and produce a consolidated verdict table.
5. If any family achieves SUPPORTED, run a held-out evaluation on the pre-registered
   excluded period.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default.
- Prefer honest NOT SUPPORTED verdicts over tuned SUPPORT.
- Any new evaluation must use pre-registered criteria and excluded data.
- Do not re-use the held-out period (Jan–Dec 2025) or any AAPL/MSFT/GOOGL data.
- All existing regression guards must still pass.
- No evaluation before fixtures committed and appendices locked.

(End of file - total 100 lines)