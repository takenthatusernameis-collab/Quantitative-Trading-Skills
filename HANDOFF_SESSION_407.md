# Handoff — session 407 (2026-12-26): strict monotonicity fix for the cross-asset borrow-cost audit + regression guard

## What changed

- Fixed a real criterion-implementation defect in `audit_cross_asset_borrow_cost_realism.py`:
  `_criteria` used non-strict `>=` for c1 (Sharpe) and c2 (total return), so an equal adjacent
  cost level would have passed the pre-registered "decreases at every adjacent level pair"
  requirement. Both comparisons now use strict `>` (`audit_cross_asset_borrow_cost_realism.py:175-176`).
- Added `skills/quantitative-backtesting/tests/test_borrow_cost_audit_strict_monotonic_guard.py`
  (8 checks): ties/increases fail c1/c2; strict thresholds reject DSR p = 0.10 and alpha p = 0.05;
  the committed JSON's per-class verdicts are recomputed strictly from its rows; the audit doc's
  pre-registration/runner/raw-result SHA-256s must match the artifacts; and the runner source must
  not contain the old non-strict comparisons.
- Updated `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`: runner SHA-256 to `6b8e5f99114f3eff8c540c44b677b5f1ba4bf7fa83fc0d0cfe51996e85201502`
  and added §4.1 documenting the strictness fix, the no-tie property of the committed JSON, and the
  full re-run comparison.
- Restored `results/carry_data_gap_356/manifest.tsv` after the carry probe rewrote its final line
  with a CRLF artifact; no net change to that file.
- No commit was made (commit only if explicitly authorized; not authorized).

## What was actually verified

1. New guard: **8/8 passed**, standalone (`python3 skills/quantitative-backtesting/tests/test_borrow_cost_audit_strict_monotonic_guard.py`) and under pytest (`8 passed in 0.65s`).
2. Mutation proof: temporarily restored the old `>=` comparisons. A tie then returned `c1 = True`
   (the bug); the guard failed 4/8 (`strict_sharpe_rejects_tie`, `strict_return_rejects_tie_and_increase`,
   `doc_hashes_match_artifacts`, `runner_source_has_no_non_strict_comparison`). Restored the fixed
   runner; final SHA-256 `6b8e5f99114f3eff8c540c44b677b5f1ba4bf7fa83fc0d0cfe51996e85201502`;
   guard back to **8/8**.
3. Full audit re-run with the fixed runner (`python3 audit_cross_asset_borrow_cost_realism.py --output /tmp/cross_asset_borrow_cost_fixed.json`):
   **24 rows**, identical to the committed `results/cross_asset_borrow_cost_realism.json` after removing
   per-row wall-clock `elapsed_s`; `criteria_by_class` and `directional_claim_pass_classes` identical.
   The committed JSON SHA-256 `7353efdcbf4bfdb4b0bdad38e73a40439187425b1e0ee8cb22fde23db66891a0`
   is unchanged. The 5/6 directional tally and the commodity c1 FAIL are unchanged.
4. Assigned baseline task (session 406) executed: the three panel-warmup tests passed **53/53**
   (48 + 3 + 2) in 279.05s at the current tree; ETF provenance guard **4/4 passed**; carry data
   probe still reports `gap_confirmed: true`, **0 real-market files with carry**, 27 synthetic files
   with carry. `git status --short` shows only the intended paths (audit doc, runner, new test, and
   this handoff); `git diff --check` exit 0.

## What remains unresolved

- No profitability claim: the audit is diagnostic sensitivity only. The commodity c1 FAIL is unchanged
  and remains a candidate selection artifact, not a proven direct cost effect (audit §6).
- Carry remains data-blocked: the probe still finds 0 real-market carry fields. Yahoo/Stooq endpoints
  now return HTTP 200 for price data, but that does not provide the point-in-time carry series the
  carry pre-registration requires; do not synthesize carry from OHLCV.
- Full 2781-test gate still not re-run (~2h deterministic blocker; not re-run unchanged).
- Non-blocking inconsistency left untouched: the orphan draft `run_cross_asset_borrow_audit.py`
  has a per-row `evaluate_criteria` that uses `> 0` for its `c1_sharpe_gt_zero`/`c2_return_gt_zero`
  keys, which do not match the audit's c1/c2 definitions. It is not the committed audit runner, is
  not referenced by the audit doc/JSON, and its printed summary tables use strict `>`; changing it
  was out of scope for this fix.
- No commit (not authorized). The runner, doc, and new test are uncommitted; the next agent must
  inspect `git status`/`git diff` before any commit.

## Next precise task (next agent)

Author a new pre-registration for the **commodity fold-3 fixed-selection diagnostic** described in
`AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6, before any measurement:

1. Scope: commodity only (6 fixtures), `time_series_momentum`, `allow_short=True`, lookback grid
   `[63, 126, 252]`, Protocol C 24/12/12, book pricing, 3 bps round-trip, borrow = funding swept
   `{0.00, 0.01, 0.03, 0.05}`, deflation + PIT validation, `panel_warmup=False`.
2. Pre-register the fixed-selection scheme explicitly: hold fold 3 at the frictionless selection
   (lookback 126) across all cost levels, while leaving other folds on their per-level selections
   (or pre-register an equivalent fixed-selection rule; do not choose it after seeing results).
3. Pre-register c1–c5 with the same strict semantics as the audit, including the exact tie behavior
   (strict decrease; equal fails), and state that null / NOT SUPPORTED / selection-induced are valid
   outcomes. Do not tune to force a result.
4. Write the results to a new artifact (not a rewrite of the committed JSON or the audit matrix), and
   run only the commodity diagnostic plus focused tests. If the uptick disappears under fixed selection,
   report it as selection-induced; if it persists, report it as a finite-sample/cost-model effect.
5. Do not re-open the 64/64 chain, move thresholds/pins/fixtures/CLI defaults, weaken validation, use
   synthetic carry, or commit unless explicitly authorized.

If the next agent prefers a different bounded task, a single full 2781-test gate run in the background
is acceptable as a clean full-gate baseline, but it is lower information than the fold-3 diagnostic.

## Verification commands

```
python3 skills/quantitative-backtesting/tests/test_borrow_cost_audit_strict_monotonic_guard.py  # expect 8/8
python3 -m pytest skills/quantitative-backtesting/tests/test_borrow_cost_audit_strict_monotonic_guard.py -q -p no:cacheprovider --tb=short  # expect 8 passed
python3 audit_cross_asset_borrow_cost_realism.py --output /tmp/cross_asset_borrow_cost_fixed.json
python3 - <<'PY'
import json
old=json.load(open('results/cross_asset_borrow_cost_realism.json'))
new=json.load(open('/tmp/cross_asset_borrow_cost_fixed.json'))
for d in (old,new):
    for r in d['rows']: r.pop('elapsed_s',None)
print('identical ignoring elapsed_s:', old==new)
PY
git status --short && git diff --check
```

## Constraints honored

No threshold/pin/fixture/CLI-default moves; no weakened validation; no full-gate re-run unchanged;
no carry sourcing/ fabrication; no reopening closed falsifications; serial pytest only; commit only if
explicitly authorized (not authorized); no fabricated task; control-marker-only commits not counted
as progress; the session-406 baseline re-verification was executed and recorded above.