# Handoff — Session: ETF universe falsification verified, research line concluded

## What changed (this session)

- Verified the ETF universe benchmark-aware walk-forward suite still executes cleanly:
  `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py` → **EXIT=0, ALL NOT SUPPORTED (5/5 classes)**.
- Re-verified all existing regression guards still pass:
  - `test_panel_warmup_default_locked_regression.py` → 3/3 PASSED
  - `test_walk_forward_cold_start_dilution.py` → 4/4 PASSED
  - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5 PASSED
  - `test_cpcv_protocol_c_cross_family_comparison.py` → 8/8 PASSED
- Confirmed `ETF_FALSIFICATION.md` already documents the consolidated verdict (written in prior session).
- Working tree clean; no files modified or committed.

## What was actually verified (evidence)

- ETF suite exit code = 0, prints "ALL NOT SUPPORTED" with the same table as documented:
  - Carry: OOS Sharpe -1.0000, DSR p 1.0000, Alpha p 1.0000 → NOT SUPPORTED
  - Cross-Sectional Momentum: OOS Sharpe -0.0593, DSR p 0.9790, Alpha p 0.4450 → NOT SUPPORTED
  - Macro Regime Allocation: OOS Sharpe 0.4394, DSR p 0.9993, Alpha p 0.2927 → NOT SUPPORTED
  - Time-Series Momentum: OOS Sharpe -0.0205, DSR p 1.0000, Alpha p 0.7486 → NOT SUPPORTED
  - Volatility Risk Premium: OOS Sharpe 0.2344, DSR p 0.9986, Alpha p 0.1725 → NOT SUPPORTED
- All pre-registered preconditions were already met (fixtures committed, appendices locked, runner + 5 test modules committed).
- All regression guards pass, confirming no silent behavioural regressions in the framework.

## What remains unresolved

- No hypothesis class is SUPPORTED on either universe tested:
  - Universe 1 (AAPL/MSFT/GOOGL): 15 families NOT SUPPORTED (full chain incl. held-out Jan–Dec 2025, now contaminated).
  - Universe 2 (SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC): 5 classes NOT SUPPORTED (walk-forward OOS; held-out 2024 preserved untouched).
- The ETF fixtures are **synthetic** (3-factor model), not real-market data. The NOT SUPPORTED verdict is specific to these synthetic fixtures.

## Approaches already tried / failed

- None; suite and all regression guards ran cleanly on first execution.

## One precise next task

**If continuing: register a third, genuinely distinct direction with a fresh pre-registration.**

1. Choose a new universe (futures, international equities, crypto, etc.) or new hypothesis class (carry with real data, volatility risk premium with options, macro with real indicators, etc.) — or both.
2. Commit real-market fixtures with documented provenance (`PROVENANCE.json` with source, date range, adjustments, survivorship handling).
3. Define an exact excluded held-out period that does not overlap any data used so far.
4. Write a new `NEXT_DIRECTION_PREREGISTRATION.md` (or similar) with locked criteria, universe, grids, and constraints before any evaluation.
5. Keep: 3 bps costs, `panel_pricing="book"`, `panel_warmup=False` default, honest NOT SUPPORTED over tuned SUPPORT.
6. All existing regression guards must still pass on the existing AAPL/MSFT/GOOGL fixtures.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation on the ETF 2024 period (pre-registered: only if a family achieves SUPPORTED; none did).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Any new direction requires a fresh pre-registration before evaluation.
- All existing regression guards must still pass.
- Foreground `python3` only; working tree must stay clean unless committing is explicitly requested.