# Handoff — dimension attribution of the largecap A3 book-capacity flip (completed)

## What changed

- Added pre-registration `PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_DIMENSION_ATTRIBUTION.md`,
  locked before measurement with a 10-point decision rule (D1-D10).
- Added runner
  `skills/quantitative-backtesting/examples/cross_asset_tsmom_backtest_dimension_attribution.py`
  (stdlib-only, read-only, CLI-configurable, deterministic).
- Ran it on committed records only and wrote
  `results/cross_asset_tsmom_backtest_dimension_attribution/{record.json,summary.md}`
  (record 86,000 bytes; summary 12,419 bytes).
- Added guard
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py`
  (10 tests, stdlib-only, plus a byte-for-byte CLI reproducibility check).
- No committed JSON, threshold, grid, fixture, engine, CLI default, or verdict
  was modified. No commit was made (not authorized).

## What was actually verified

- New attribution guard: **10/10 passed**.
- Prior decomposition guard (regression): **9/9 passed**.
- `python3 -m py_compile` on both new files: OK. `git diff --check`: OK
  (exit 0).
- Byte-for-byte CLI reproducibility: a fresh run into a temp directory produced
  `record.json` and `summary.md` identical to the committed outputs (guard test
  passes).
- `git status --short` shows only the four intended new paths; no tracked file
  was modified.

### Result (pre-registered decision rule)

Classification: **joint_reparameterization_threshold_artifact**.

- Largecap A3 (0.05 / 10 bps) final book capacity $225,034,502.97 vs A5
  (0.10 / 5 bps) $56,258,625.74; delta $168,775,877.2290344; observed ratio 4,
  formula factor 4, book factor 1.
- Dimension factors: coef (A3/A6) = 2, max-impact (A3/A2) = 2, total (A3/A5) =
  4; log shares coef 0.5 / max-impact 0.5.
- Sequential attribution, both paths sum exactly to the delta with residual 0:
  - max-then-coef (A5->A6->A3): max-impact $56,258,625.74 + coef
    $112,517,251.49 = $168,775,877.2290344.
  - coef-then-max (A5->A2->A3): coef $56,258,625.74 + max-impact
    $112,517,251.49 = $168,775,877.2290344.
  - The additive dollar split is path-dependent; only the 2 x 2 factors and the
    50/50 log shares are order-invariant. No additive split is privileged.
- Sharpe (largecap): max-only steps (A5->A6, A2->A3) exactly 0.0;
  coef-only steps (A5->A2, A6->A3) both +2.9211116567062767e-05. sector_etf
  coef-only effect 9.50457460158e-05; index_etf 8.04513350213e-05.
- Held book/ADV: binding asset PG and ADV $1,590,556,198.446579 identical across
  all 27 arms; ADV relative spread 0; implied turnover = 1/n (relative spread
  1.11e-16 largecap, 2.22e-16 index, 0 sector). Largecap rectangle:
  final and OOS-min book capacity satisfy A3 = 2 x A2 = 2 x A6 = 4 x A5.
- Would-support label: largecap A3 is the only arm among all 27 with
  `c8_would_support_all_five = true`. A2 and A6 (single-dimension arms) fail
  only `book_oos_min` at $29,259,124.576454155 (< $50M threshold); A3 passes
  all five at $58,518,249.15290831 (> $50M); A3/A2/A6 ratio 2. The marginal
  criterion is the book OOS-min threshold, crossed only by the joint factor 4.
- Fixed record: every rectangle arm's book and OOS Sharpe equal the A5 base for
  all three classes; fixed largecap A3 book equals fixed A5 book; the isolation
  A3-minus-fixed A3 gap equals the formula component exactly
  ($168,775,877.2290344).
- Prior-decomposition cross-check: recomputed largecap A3-A5
  `final_capacity_book` decomposition matches the committed decomposition record
  (formula $168,775,877.2290344, book/ADV $0.00, residual $0.00, ok true).
- Committed verdicts unchanged: isolation `ISOLATION_SENSITIVE` with
  `overall_first_failure = c3_no_class_arm_would_support`; base capacity
  hypothesis `NOT SUPPORTED`.

## Unresolved / limitations

- No re-run, no new data, no held-out (`QUANT_ALLOW_HELDOUT` unset); no
  profitability, capacity-threshold adequacy, or production-readiness claim.
- The additive dollar split is path-dependent by construction; only the
  multiplicative factors and log shares are order-invariant. Both paths are
  reported with residuals and the path-dependence is documented in the record
  and summary.
- The numpy-dependent isolation artifacts guard
  (`test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py`)
  was not run: this environment has no `numpy` (import fails). It was not
  modified by this work; its non-CLI tests import numpy. The stdlib-only
  decomposition guard passes 9/9.
- The A3 "would support" label remains a capacity-estimate/label artifact, not
  evidence of a backtest response, profitability, or production readiness.

## Approaches already failed / avoided

- No re-run of the backtest to chase a different verdict; no edits to committed
  JSON, thresholds, grid, fixtures, engine, or CLI defaults; no commits.
- The isolation full-grid CLI reproducibility check is not needed for this
  follow-up (the new guard's byte-for-byte CLI check is fast and record-based).
- One guard-authoring mismatch occurred on the first run: the test expected a
  nested `steps` key inside the flat `finding.additive_attribution` path objects.
  The result was correct; the guard was fixed to read the flat keys and to
  additionally assert the per-key `sequential_paths` step detail. No tolerance,
  grid, threshold, or committed artifact was changed to accommodate it.
- Carry data sourcing, held-out 2024-12-31..2025-12-31 trigger, V65/V66
  authorization, and resolution_floor bisect (shallow clone) remain blocked.

## One precise next task (next agent)

Negative-control validation of the dimension-attribution diagnostic. Do not
re-run the real grid, add data, change thresholds/verdicts, or tune tolerances
after seeing results.

1. Build synthetic committed-record-shaped fixtures (in-test temp records or
   `tests/fixtures/dimension_attribution/`) for the same four-arm rectangle
   (A5/A6/A2/A3) and the four capacity keys, and run the diagnostic through its
   existing CLI (`--isolation-record`, `--fixed-record`,
   `--decomposition-record`, `--capacity-hypothesis`, `--output-dir`).
2. Three fixtures, each with a pre-registered expected classification before
   running:
   - (a) cap-binding: max_impact changes the held book/ADV, so the A2->A3 step
     has a nonzero book/ADV component and a nonzero Sharpe delta; the
     diagnostic must not classify it as estimator-only / joint
     reparameterization.
   - (b) ADV-growth: ADV differs across arms; the diagnostic must report a
     nonzero ADV component and must not classify it as estimator-only.
   - (c) genuine coef-cost with constant ADV: book/ADV zero, max-only Sharpe
     delta zero, coef-only nonzero; must reproduce the real
     `joint_reparameterization_threshold_artifact` classification.
3. If the classification logic cannot be exercised on synthetic records without
   touching the real committed records, make the smallest refactor that
   isolates the classification/decision rule into a testable pure function; the
   real CLI outputs must remain byte-for-byte identical (the existing guard
   enforces this).
4. Add assertions/tests for all three fixtures (new test module or additions to
   the dimension-attribution guard). Deliverable: passing negative-control
   tests plus a short table mapping each fixture to the diagnostic branch it
   exercises (cap binding, ADV growth, coef-only cost, estimator-only).

Evidence: `results/cross_asset_tsmom_backtest_dimension_attribution/{record.json,summary.md}`;
guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py`
(10/10); prior decomposition guard 9/9.

Constraints: offline/committed fixtures only; no new data; no held-out; no
changes to committed verdicts, thresholds, JSON, grid, fixtures, engine, or CLI
defaults for the real records; P2/P3 outcomes are results, not errors; do not
tune tolerances/grid after seeing results; do not commit unless explicitly
authorized.