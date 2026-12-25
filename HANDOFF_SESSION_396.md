# Handoff — session 396 (2026-12-25): cost/capacity comparability guard added; pricing caveat withdrawn

## What changed
- Added `skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py` (3 tests).
  - Asserts all three cost/capacity comparators (`cross_sectional_momentum`, `dual_momentum`,
    `time_series_momentum`) have `summary.panel_pricing == "book"`.
  - Asserts any present `config.panel_pricing` equals `book` (or is absent, as in two
    committed artifacts).
  - Asserts each comparator's `total_oos_return`, `oos_sharpe`, and `capacity_book` exactly
    match the locked `results_capacity/capacity_sensitivity.json` coeff=1.0 point
    (rel_tol 1e-9).
  - Fails if a comparator is regenerated under a different pricing mode or drifts from the
    locked cross-check.
- Appended a dated correction to
  `skills/quantitative-backtesting/results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md`:
  the old "Baseline pricing inconsistency persists: Committed `results/` (CSMOM) is
  `net-exposure`..." caveat is stale/withdrawn. Verified inventory: all three comparator
  baselines are book-priced and match the locked coeff=1.0 cross-check exactly. The only
  committed net-exposure JSONs are three non-comparator files:
  - `skills/quantitative-backtesting/test_output/tear_sheet_summary.json` (sma_crossover example output)
  - `skills/quantitative-backtesting/results_capacity/regime_conditioned_tsmom_wf24/walk_forward_summary.json`
  - `skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet_summary.json` (sma_crossover example output)
  Also documented: `config.panel_pricing` is absent for the dual/CSMOM artifacts while
  `summary.panel_pricing` is `book`; the summary is authoritative for walk-forward, and
  this is a metadata omission only, not a result difference.
- No source code, fixture, threshold, pin, CLI default, or committed result was changed.
  The original stale caveat line remains in the doc as chronology history and is explicitly
  withdrawn in the addendum.
- Recreated `/tmp/quant_venv` after the environment reset (it was absent): Python 3.14.4,
  numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, matplotlib 3.11.2.

## What was actually verified (current HEAD `d8ef0b6`)
- New guard: **3 passed, 0 failed, 0 skipped in 0.08s**.
- New guard + existing `test_capacity_sensitivity_normalized_regression.py` +
  `test_normalized_book_tsmom_artifacts_regression.py`: **11 passed, 0 failed** (0.30s).
- Focused cost-path/carry slice on HEAD (session-394 command):
  **20 passed, 0 failed, 0 skipped in 27.46s**. The 3 `UserWarning`s are intentional
  carry-opt-in proxy warnings (they test the opt-in path, not a carry verdict).
- `git diff --check` clean. Working tree diff: one new test file, one doc append/addendum,
  plus this handoff and the CURRENT addendum.
- Prior consolidated baseline still applies: durable gate 380 passed (271 WF / 30 CPCV /
  79 resolution), focused 116 passed, panel-warmup diagnostic 4 passed.

## What remains unresolved
- Full 2781-test gate final aggregate counts still unavailable (background instances exited,
  `/tmp/quant_gate.log` lost). Do not re-run unchanged (~2h deterministic runtime blocker).
  The suite is now 569 test files (568 in the historical manifest + this new guard);
  manifests are per-file green, not one uninterrupted run.
- Carry remains data-blocked offline (no real `annualized_carry` source; synthetic inadmissible).
- `config.panel_pricing` metadata omission for the dual/CSMOM artifacts is documented, not
  fixed. Options for a future session: (a) leave as-is with the summary as authoritative
  (current choice, lowest risk), or (b) regenerate those two summaries with the current CLI
  to populate `config.panel_pricing` and re-run the comparator guard + capacity regressions,
  verifying metrics are numerically identical before/after. Option (b) rewrites committed
  artifacts and needs explicit justification/authorization.
- No fresh real-market data; the 64/64 NOT SUPPORTED tally, `crypto_real_expanded` 7/7, and
  the synthetic ETF line are unchanged. No V65.

## Next precise task (next agent)
1. Do **not** re-run the full 2781-test gate unchanged. If a gate summary is required, rely
   on the consolidated current-HEAD evidence (20 fresh + 380 durable + 116 focused + 4
   panel-warmup + this session's 3/11) or run only selected files.
2. Decide the `config.panel_pricing` metadata question explicitly. Default recommendation:
   leave it documented and do not regenerate committed artifacts; if regenerating, first
   snapshot the two summaries, run the current CLI into `/tmp`, diff all metric leaves, and
   only commit metadata-only changes with evidence. Do not change CLI defaults or thresholds.
3. Otherwise take a new bounded quant task that is **not** on the exhausted fixture space:
   acquire real carry/ETF data with provenance (offline-blocked) or author a new
   pre-registered methodological task with explicit falsification criteria. Do not re-open
   carry sourcing offline, do not re-run closed falsifications, do not author V65, and do
   not treat synthetic ETF fixtures as real-market evidence.
4. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, or weaken
   validation. Serial pytest only. Commit only if explicitly authorized.
5. Update `HANDOFF_SESSION_CURRENT.md` with any new verification and leave this file as the
   detailed handoff. Check `git status`/`git diff` before committing; do not commit secrets,
   caches, or generated runtime data.

## Constraints
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no
  threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only;
  commit only if explicitly authorized.
- Working tree was clean at `d8ef0b6` before this session; new/unconditional files are the
  new test, the doc correction, this handoff, and the CURRENT addendum.

## Approaches already failed / avoided (do not repeat)
- Full 2781-test gate unchanged (~2h; deterministic runtime blocker; will not finish in-session).
- Re-running closed falsifications (64/64 NOT SUPPORTED; exhausted fixtures).
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Treating synthetic ETF fixtures as real-market evidence.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Adding another falsification test or V65.
- Recovering the lost aggregate gate log by re-running the gate.
- Assuming the stale pricing caveat in `REAL_IMPACT_COST_COMPARISON.md` was still true
  (it was not; all comparators are book).

## Verification commands
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_strategy_comparators_share_book_pricing.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short
  # observed: 11 passed in 0.30s

/tmp/quant_venv/bin/python -m pytest \
  test_root_simple_momentum_cost_real_aapl.py \
  test_root_simple_momentum_cost_real_googl.py \
  test_root_simple_momentum_cost_real_msft.py \
  skills/quantitative-backtesting/tests/test_carry_strategy_requires_explicit_carry.py \
  skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py \
  -q -p no:cacheprovider --tb=short
  # observed: 20 passed, 3 warnings (intentional opt-in proxy warnings) in 27.46s

git diff --check
python3 - <<'PY'
import json, pathlib
root = pathlib.Path('skills/quantitative-backtesting')
for s in ['cross_sectional_momentum','dual_momentum','time_series_momentum']:
    d = json.loads((root/'results_capacity'/s/'walk_forward_summary.json').read_text())
    print(s, d['summary']['panel_pricing'], d['summary']['capacity_book'])
PY
```

(End of file)