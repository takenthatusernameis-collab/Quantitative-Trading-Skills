# Handoff — CURRENT: cross-asset TSMOM capacity regression guard added + ledgered (gate 451); next task pre-registration proposed (impact-model sensitivity)

## What changed

- New regression guard:
  `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_capacity_artifacts_regression.py`
  (5 tests). It pins the committed cross-asset class TSMOM capacity result
  (`results/cross_asset_tsmom_capacity_hypothesis.json`), recomputes every
  criterion flag from recorded metrics/thresholds, verifies the locked 5/10/15/20%
  participation sweep and impact-binding, and asserts the example CLI reproduces
  the committed JSON byte-for-byte in a clean temp cwd.
- Fresh gate evidence: `results/gate_serial_451/{manifest.tsv,SUMMARY.md,junit/...}`
  (1 row, 5 tests, 0 failed/errors/skipped, 13.467s).
- No changes to the committed result JSON, example script, engine, fixtures,
  thresholds, pins, grids, CLI defaults, or any other artifact. No commit was made
  (no commit authorization).
- The previous assignment (CSLV borrow/funding sweep, gate 450) is complete and
  committed in `9b5f0ae`; this session did not duplicate it. The 446 candidate
  "cross-asset capacity guard re-verification" was executed as a new guard; the
  held-out gating review was not chosen because held-out is gated and no
  SUPPORTED verdict exists.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

- New cross-asset capacity guard: **5 passed in 13.467s** (fresh run, JUnit parsed: 5/0/0/0).
- Guard set 1 (4 committed-JSON/held-out/benchmark guards): **36 passed** (3.37s).
- Guard set 2 (commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA): **24 passed**
  (38.35s).
- Independent full re-run of the cross-asset example into `/tmp`: committed JSON
  **byte-identical** (`diff` rc=0, 13.18s).
- `git diff --check`: exit 0. `git status --short`: only the new guard test and
  `results/gate_serial_451/` are untracked; no tracked modifications. No commit.

The committed cross-asset result remains a recorded falsification outcome: all three
asset classes are NOT SUPPORTED, each passing only the capacity-trend criterion and
failing the four absolute-capacity criteria (sector $18.94M final / $11.04M oos_min;
index $9.85M / $9.33M; large-cap $79.52M / $28.62M, against $50M/$25M or
$100M/$50M thresholds). This is a regression guard, not a new measurement and not a
profitability claim.

## What remains unresolved

- The next task (cross-asset TSMOM impact-model sensitivity) is **specified in
  `HANDOFF_SESSION_451.md` but not pre-registered, implemented, or run**. Its
  expected outcome is deliberately not assumed; the design includes a base-row
  reproduction check and a pre-committed robustness decision rule.
- Standing constraints unchanged: carry data blocked offline (`real_carry_paths: []`);
  held-out gated (`QUANT_ALLOW_HELDOUT` unset); V70 execution not authorized;
  frozen V69 untouched; falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT
  SUPPORTED (DAR 0.2597 < 0.5); `resolution_floor` bisect terminal in the shallow
  clone.
- The gate-451 row covers only the new guard; it does not replace the 568-row 384
  consolidated manifest or a full ~2781-test continuous run.
- No commit was made; the working tree has the modified `HANDOFF_SESSION_CURRENT.md`
  (live handoff) plus the new guard test, gate-451 tree, and `HANDOFF_SESSION_451.md`
  untracked. No tracked code/test/result modifications.

## Approaches already failed / avoided

- No engine, fixture, metric, threshold, grid, pin, or existing-test modifications
  (additive only). No committed JSON or example-script edits.
- No commits; no weakening of multiplicity/cost/capacity criteria; no
  threshold/pin/fixture tuning to force SUPPORTED; no re-opening closed
  falsifications; no re-running V66–V69 with different seeds/estimators.
- The low-vol and CSLV tasks were not re-implemented because they already existed
  and were committed; re-adding them would have duplicated committed work.
- The held-out review was not run because the gate is intentionally closed without
  a SUPPORTED verdict.

## One precise next task (next agent)

Pre-register, then run, an **impact-model sensitivity for the cross-asset TSMOM
capacity result** (details, proposed grid, decision rule, and constraints are in
`HANDOFF_SESSION_451.md`):

1. Freeze `PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md` before any run:
   impact coefficient ∈ {0.05, 0.10, 0.20} × max impact ∈ {3, 5, 10} bps; base
   (0.10, 5 bps) must reproduce the committed JSON; hold 10% participation, 20-bar
   ADV, 2 bps commission + 1 bps slippage, 3%/yr borrow/funding, book pricing,
   12/12/12 walk-forward, and the six TSMOM combinations. Pre-commit the decision
   rule for ROBUST vs SENSITIVE and whether any class could clear its absolute
   thresholds anywhere in the grid.
2. Implement a deterministic offline runner reusing the cross-asset example helpers;
   write only to a new `results/cross_asset_tsmom_impact_sensitivity/`. Do not
   modify the committed JSON.
3. If committed, add a guard pinning the base row to the committed JSON, the
   grid/parameters, recomputed criteria, and byte-for-byte CLI reproduction.
4. Verify: runner re-run matches; new guard passes (if added); guard sets 1 (36) +
   2 (24) pass; `git diff --check` exit 0; `git status --short` shows only intended
   new files. Record measured cells, binding assets, and the ROBUST/SENSITIVE label
   with the first failure. Do not commit unless explicitly authorized.

Evidence/constraints: offline/committed fixtures only; no new data; no held-out;
no change to the committed cross-asset verdict or artifacts; P2/P3 outcomes are
results, not errors.