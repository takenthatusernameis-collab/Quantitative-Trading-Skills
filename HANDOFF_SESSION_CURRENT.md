# Handoff — CURRENT: cross-asset TSMOM backtest-impact isolation completed; next task TBD

## What changed
- Wrote pre-registration `PREREGISTRATION_CROSS_ASSET_TSMOM_BACKTEST_IMPACT_ISOLATION.md`
  (locked before measurement): 9-arm impact grid x 3 classes, walk-forward
  recomputed per arm at arm impact params, decision rule, A5 base-reproduction
  contract, comparison to the fixed-backtest record.
- Wrote runner `skills/quantitative-backtesting/examples/cross_asset_tsmom_backtest_impact_isolation.py`
  (walk-forward recomputed per arm at arm impact_coefficient/max_impact,
  panel_pricing="book", max_impact cap active; per-arm isolation deltas vs
  the fixed-backtest record).
- Ran the full 27-arm grid (offline/committed fixtures only; no held-out) and
  generated `results/cross_asset_tsmom_backtest_impact_isolation/{record.json,summary.md}`.
- Wrote guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py` (7 tests).
- Fixed a pre-existing trailing-whitespace mismatch in
  `cross_asset_tsmom_impact_sensitivity.py` and its committed summary.md so the
  existing sensitivity guard passes.
- No committed base JSON, threshold, grid, fixture, engine, or CLI default was
  modified; committed NOT SUPPORTED verdict unchanged.

## What was actually verified
- New isolation guard: **7 passed** (structural 6 + CLI byte-for-byte in 885.6s).
- Existing sensitivity guard: **6 passed** (incl. CLI byte-for-byte after the
  trailing-space fix).
- git diff --check exit 0; git status --short shows only intended new/modified files.
- A5 reproduces the committed base JSON per class (c1 True for all 3 classes).
- A5 recomputed walk-forward matches the fixed-backtest record exactly (c1b True
  for all 3 classes) — validates recompute == hold-fixed at base.
- Impact binds in every arm (c2 True for all 27); monotonicity holds for all
  classes (c4 True).
- sector_etf: ISOLATION_ROBUST; index_etf: ISOLATION_ROBUST.
- largecap: ISOLATION_SENSITIVE — c3_no_arm_would_support False; arm A3
  (coef=0.05 / 10 bps) recomputes to final capacity $318,092,306 and book
  capacity $225,034,503, both above the largecap $100M thresholds, so it would
  support the hypothesis. Isolation delta vs fixed record: +$168,775,877 book.
- Overall: ISOLATION_SENSITIVE, overall_first_failure = c3_no_class_arm_would_support.
- Independent full re-run into /tmp: record.json and summary.md byte-identical
  (CLI reproducibility confirmed).

## Result (pre-registered decision rule)
Overall **ISOLATION_SENSITIVE**, `overall_first_failure = c3_no_class_arm_would_support`.
The isolation assumption (holding the walk-forward fixed at base impact params)
is NOT benign for largecap: recomputing the backtest at looser impact
parameters (0.05 coeff / 10 bps) raises largecap book capacity above the
$100M threshold, so the committed NOT SUPPORTED conclusion is configuration-
sensitive for largecap. sector_etf and index_etf remain ISOLATION_ROBUST.
Committed verdict remains NOT SUPPORTED; an ISOLATION_SENSITIVE label is not
profitability, capacity-threshold adequacy, or production readiness.

## Unresolved / open
- Capacity-threshold adequacy is out of scope by pre-registration; no held-out
  evaluation, no new data, no profitability/production claim.
- Whether the largecap A3 sensitivity reflects a genuine regime-dependent
  capacity or a max_impact-cap artifact in the book-mode backtest warrants
  further investigation (e.g., a capacity-threshold adequacy study), but is
  out of scope of this isolation test.
- The fixed-backtest sensitivity and the isolation sensitivity now bracket the
  capacity conclusion: fixed-backtest ROBUST overall, isolation SENSITIVE
  (largecap only).

## One precise next task (next agent)
TBD — candidates (pick one, bounded, evidence-based):
1. Investigate largecap A3 (coef=0.05 / 10 bps) book-capacity inflation:
   determine whether the $225M recomputed book capacity is driven by the
   max_impact position cap binding in the backtest or by a genuine ADV
   increase; compare against the fixed-backtest arm (book capacity $56M held
   at base) and report the delta decomposition. Do not change thresholds.
2. Or: a capacity-threshold adequacy study (separate pre-registration) for the
   largecap class, since largecap is the only class that flips under isolation.
3. Or: re-confirm baseline / run the four-guard set + regression guards and
   report standing state if no bounded research task is authorized.

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no change to committed verdicts or artifacts;
P2/P3 outcomes are results, not errors; do not tune tolerances/grid after
seeing results; do not commit unless explicitly authorized.

## Approaches already failed / avoided
- No re-measurement to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults beyond the trailing-space
  consistency fix; no commits (not authorized).
- The isolation CLI test would have been ~15 min; ran it once to confirm
  byte-for-byte reproducibility.
- Carry data sourcing, held-out 2024-12-31..2025-12-31 trigger, V65/V66
  authorization, resolution_floor bisect (shallow clone) remain blocked.
