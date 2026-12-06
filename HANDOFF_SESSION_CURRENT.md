# Handoff — Session: ETF universe walk-forward suite executed (ALL NOT SUPPORTED)

## What changed (this session)

- Executed the pre-registered ETF universe benchmark-aware walk-forward suite:
  `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py` → **EXIT=0, ALL NOT SUPPORTED (5/5 classes)**.
- Produced the consolidated ETF OOS comparison table:
  - Carry: OOS Sharpe -1.0000, OOS Return -0.1000, BM Return 0.0000, DSR p 1.0000, Alpha p 1.0000 → NOT SUPPORTED
  - Cross Sectional Momentum: OOS Sharpe -0.0593, OOS Return 0.1231, BM Return 0.2161, DSR p 0.9790, Alpha p 0.4450 → NOT SUPPORTED
  - Macro Regime Allocation: OOS Sharpe 0.4394, OOS Return 1.3121, BM Return 0.2161, DSR p 0.9993, Alpha p 0.2927 → NOT SUPPORTED
  - Time Series Momentum: OOS Sharpe -0.0205, OOS Return -0.4491, BM Return 0.1299, DSR p 1.0000, Alpha p 0.7486 → NOT SUPPORTED
  - Volatility Risk Premium: OOS Sharpe 0.2344, OOS Return -0.1077, BM Return 0.4518, DSR p 0.9986, Alpha p 0.1725 → NOT SUPPORTED
- Confirmed all pre-registered preconditions were already met (no code changes needed):
  - ETF fixtures committed (8 CSVs + `PROVENANCE_ETF.json`, 2015-01-02 to 2024-12-31, held-out 2024 excluded).
  - Appendices A–E locked in `NEXT_DIRECTION_PREREGISTRATION.md`.
  - Runner + 5 class test modules committed.
- Re-verified regression guard `test_panel_warmup_default_locked_regression.py` → 3/3 PASSED.
- Working tree clean; no files modified or committed.

## What was actually verified (evidence)

- ETF suite exit code = 0, prints "ALL NOT SUPPORTED".
- Every hypothesis class ran against committed synthetic ETF fixtures only, 3 bps RT, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, Protocol C 24/12/12, equal-weight buy-and-hold benchmark.
- Held-out period (2024-01-01 to 2024-12-31) was NOT inspected, tuned on, or used (correct, since no class achieved SUPPORTED).
- Regression guard still passes.

## What remains unresolved

- No hypothesis class is SUPPORTED on the ETF universe (matching the AAPL/MSFT/GOOGL falsification). Per the pre-registration protocol, the held-out evaluation (step 5) is SKIPPED because no family achieved SUPPORTED.
- The ETF research direction is now fully executed and falsified (honest NOT SUPPORTED across all 5 classes on a second universe).

## Approaches already tried / failed

- None; suite ran cleanly on first execution.

## One precise next task

**Document the consolidated ETF falsification verdict and decide the research line's fate.**

1. Write up the consolidated ETF OOS verdict table (above) as a falsification record (e.g., append to `FALSIFICATION_CHAIN_REPORT.md` or a new `ETF_FALSIFICATION.md`), clearly separating hypothesis / implementation / verified result / unresolved assumption, with the honest NOT SUPPORTED conclusion net of 3 bps costs.
2. Preserve the held-out 2024 period untouched — do NOT run held-out evaluation (no class SUPPORTED).
3. Decide: conclude this research line (two universes falsified, all honest NOT SUPPORTED) or register a third, genuinely distinct direction with a fresh pre-registration.
4. Do NOT commit unless explicitly asked; do NOT tune parameters to force SUPPORT; all existing regression guards must still pass.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation (pre-registered: only if a family achieves SUPPORTED; none did).
- Do not weaken existing `try/except` or CLI validation; do not flip `panel_warmup=True`.
- Foreground `python3` only; working tree must stay clean unless committing is explicitly requested.
- Any new direction requires a fresh pre-registration before evaluation.

(End of file)
