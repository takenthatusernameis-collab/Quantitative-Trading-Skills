# Handoff — Session: Consolidated falsification chain report complete

## What changed (this session)

- Generated `FALSIFICATION_CHAIN_REPORT.md` at repo root documenting the full
  falsification chain for all 15 families:
  - In-sample hypothesis → pinned walk-forward benchmark-aware OOS results → held-out (top-2 only)
  - Honest conclusion: no family survives the full chain; all verdicts NOT SUPPORTED
  - Methodological lessons: pre-registration, multiple-testing correction (DSR),
    held-out evaluation, benchmark-aware comparison, opt-in warmup
  - Pre-registered next research direction decision: pause new hypothesis testing
    on AAPL/MSFT/GOOGL; options for a future fresh pre-registration (capacity/
    turnover diagnostics on a fresh split, new asset universe, new hypothesis class)

## What was actually verified (evidence)

1. `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py`
   → EXIT=0, ALL NOT SUPPORTED (all 15 families pinned; table in report).
2. `python3 skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`
   → EXIT=0, BOTH FAMILIES: NOT SUPPORTED (Dual Momentum Sharpe 0.95→0.35;
   Z-Score MR grid +0.49→−0.49; held-out Jan–Dec 2025).
3. Regression guards re-verified:
   - `test_panel_warmup_default_locked_regression.py` → 3/3
   - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5
   - (Prior session also green: cold-start dilution 4/4, CPCV cross-family 8/8)

## What remains unresolved

- `panel_warmup` default stays `False` (opt-in); blanket flip would change a
  published OOS verdict (TSMOM 24/12/12 sign flip). Keep opt-in pending a
  per-family repin plan (if ever).
- No profitability/capacity claim; all committed verdicts remain NOT SUPPORTED.
- Held-out period (Jan–Dec 2025) is now contaminated by inspection and must not
  be re-used for any further testing or tuning.
- No family warrants further optimization on this universe; next research
  direction requires a fresh pre-registration (new universe / new hypothesis
  class / fresh held-out split).

## Approaches already tried / failed

- Capacity/turnover diagnostics on the held-out period: blocked — held-out data
  is contaminated; would require a fresh held-out window or different split.
- New hypothesis on AAPL/MSFT/GOOGL: not justified after full falsification chain.

## One precise next task

**Pre-register the next research direction** in a new pre-registration file
(e.g., `NEXT_DIRECTION_PREREGISTRATION.md`), choosing one of the report's three
pre-registered options:

1. Capacity/turnover diagnostics for the top-2 on a **fresh** held-out split
   (not Jan–Dec 2025 — contaminated), measurement only, no optimization.
2. A different asset universe (futures, ETFs, international equities) with a
   fresh pre-registration and committed fixtures.
3. A different hypothesis class (carry, volatility risk premium, macro) with a
   fresh pre-registration.

Record the decision, the exact criteria, the excluded data, and constraints.
Do not run any evaluation until the pre-registration is written.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default.
- Prefer honest NOT SUPPORTED verdicts over tuned SUPPORT.
- Any new evaluation must use pre-registered criteria and excluded data.
- Do not re-use the held-out period (Jan–Dec 2025) for any further testing — it
  is contaminated by inspection.
- All existing regression guards must still pass.

(End of file - total 100 lines)
