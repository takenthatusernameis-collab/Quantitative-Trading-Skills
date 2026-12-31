# Handoff — CURRENT: cross-asset TSMOM backtest-impact isolation completed; largecap A3 decomposition completed; next task dimension attribution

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

## This session — largecap A3 decomposition (completed)

The previous handoff's candidate 1 was executed and is complete. Artifacts:
`results/cross_asset_tsmom_impact_isolation_decomposition/{record.json,summary.md}`,
runner `skills/quantitative-backtesting/examples/cross_asset_tsmom_impact_isolation_decomposition.py`,
and guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py` (9/9 passing, stdlib-only, fast, plus byte-for-byte CLI reproducibility).

- Largecap A3 (0.05 / 10 bps) final book capacity $225,034,502.97 vs A5 (0.10 / 5 bps) $56,258,625.74. Observed ratio 4.0, formula factor 4.0, book factor 1.0.
- Delta $168,775,877.23 = formula component $168,775,877.23 + book component $0.00 + ADV component $0.00 (residual $0.00).
- Across all 27 arms/classes, every capacity measure — including the full per-period book series min/median/max/last — is exactly proportional to max_impact / impact_coefficient (max relative spread 2.22e-16); participation capacity is constant.
- OOS Sharpe is exactly invariant across max_impact within each coef (max diff 0), while coef changes Sharpe (impact cost). The max_impact cap never binds; the held book and ADV are identical across arms (implied basket turnover 1/n; binding asset and ADV constant across arms).
- Fixed record: A3 book == A5 book (book held at base), full-panel A3 == isolation A3, isolation A3 book == fixed A5 book × 4; the gap equals the formula component. Fixed A3 Sharpe == fixed A5 Sharpe (backtest held at base); isolation A3 Sharpe == isolation A2 (same coef) and != A5.
- Cap slack at $100k: largecap A5 basket 795.278x, A3 3181.11x; book capacity per $100k 562.586x / 2250.35x (scale indicators; final-equity-adjusted slack is not recorded in the committed summary).
- Interpretation: the largecap A3 "would support" label under the pre-registration is a joint coef x max_impact reparameterization artifact, not a backtest-response or ADV effect. No profitability, capacity-threshold adequacy, or production-readiness claim.
- Supersedes the previous Result section's phrasing: recomputing the backtest did not change the held book; the book-capacity increase is the capacity estimator's reparameterization, not a backtest response. The pre-registered ISOLATION_SENSITIVE label stands as recorded, but its largecap c3 failure is a joint-grid reparameterization artifact, not evidence that the base NOT SUPPORTED conclusion is fragile to backtest mechanics.

## Unresolved / open
- Capacity-threshold adequacy is out of scope by pre-registration; no held-out
  evaluation, no new data, no profitability/production claim.
- The max_impact-cap-binding and genuine-ADV-increase hypotheses are resolved
  (neither applies). The remaining question is dimension attribution between
  coef and max_impact in the joint grid, and how to report the largecap c3
  "would support" label given the reparameterization artifact. This is the next
  task (dimension attribution), not a new capacity-threshold study.
- The fixed-backtest sensitivity and the isolation sensitivity still bracket
  the capacity conclusion: fixed-backtest ROBUST overall, isolation SENSITIVE
  (largecap only), with the largecap flip now understood as estimator
  reparameterization.

## One precise next task (next agent)

The negative-control validation candidate above is **completed** by this
session; do not repeat it. See
`HANDOFF_SESSION_NEGATIVE_CONTROL_COMPLETE.md` for the original task and
`HANDOFF_SESSION_453.md` for the re-confirmation results (36 / 24 / 10 / 6 /
9 / 7 / 116 passed across the baseline matrix, `git diff --check` exit 0, clean
tree) and the state correction about commits `ef07c6e` and `a0eefbf`.

The precise next task is a **bounded evidence-row task only**: create
`results/gate_serial_453/` with `manifest.tsv`, `SUMMARY.md`, and `junit/`
using the existing gate format, record the green baseline matrix and the
state correction, verify `git diff --check` and that only the new gate row
plus the handoffs are untracked, then report. Do not start new research unless
one of the unblocking conditions in `HANDOFF_SESSION_453.md` is met: carry
sourcing resolved, `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, V65/V66
authorized, or a full clone with explicit bisect authorization (the
`resolution_floor` bisect appears already complete — do not retry blindly).

Evidence: `results/cross_asset_tsmom_backtest_dimension_attribution/{record.json,summary.md}`;
guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py`
(10/10); prior decomposition guard
`skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py`
(9/9); negative-control guard
`skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_negative_controls.py`
(6/6); isolation artifacts guard (7/7, 879.43s under `/tmp/quant_venv`).

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no changes to committed verdicts, thresholds,
JSON, grid, fixtures, engine, or CLI defaults for the real records; P2/P3
outcomes are results, not errors; do not tune tolerances/grid after seeing
results; do not commit unless explicitly authorized.

Evidence: `results/cross_asset_tsmom_backtest_dimension_attribution/{record.json,summary.md}`;
guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_dimension_attribution_regression.py`
(10/10); prior decomposition guard
`skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_isolation_decomposition_regression.py`
(9/9).

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no changes to committed verdicts, thresholds,
JSON, grid, fixtures, engine, or CLI defaults for the real records; P2/P3
outcomes are results, not errors; do not tune tolerances/grid after seeing
results; do not commit unless explicitly authorized.

## Approaches already failed / avoided
- No re-measurement to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults beyond the trailing-space
  consistency fix; no commits (not authorized).
- The isolation CLI test would have been ~15 min; ran it once to confirm
  byte-for-byte reproducibility. The new decomposition guard is record-based
  and fast (9/9 in well under a second) and includes a byte-for-byte CLI
  reproducibility check; the full 27-arm isolation CLI is not needed for this
  follow-up.
- Carry data sourcing, held-out 2024-12-31..2025-12-31 trigger, V65/V66
  authorization, resolution_floor bisect (shallow clone) remain blocked.
