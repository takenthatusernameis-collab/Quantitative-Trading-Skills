# Handoff — session 451: cross-asset TSMOM capacity regression guard added (gate 451)

## What changed

- Added `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_capacity_artifacts_regression.py`
  (5 tests). It pins the committed cross-asset class TSMOM capacity result
  (`results/cross_asset_tsmom_capacity_hypothesis.json`), recomputes every
  criterion flag from the recorded metrics/thresholds, verifies the locked
  participation sweep and impact-binding, and asserts the example CLI reproduces
  the committed JSON byte-for-byte in a clean temp cwd.
- Added `results/gate_serial_451/{manifest.tsv,SUMMARY.md,junit/...}` with fresh
  gate evidence for the new guard.
- No changes to the committed result JSON, the example script, the engine,
  fixtures, thresholds, pins, grids, CLI defaults, or any other artifact.
- No commit was made (no commit authorization). Working tree has the modified
  `HANDOFF_SESSION_CURRENT.md` (live handoff) plus new untracked files: the guard
  test, `results/gate_serial_451/`, and this handoff. No tracked code/test/result
  modifications.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

| Check | Result | Time |
|---|---|---|
| New cross-asset capacity guard | **5 passed**, 0 failed/errors/skipped | 13.467s |
| Guard set 1 (4 committed-JSON/held-out/benchmark guards) | **36 passed** | 3.37s |
| Guard set 2 (commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA) | **24 passed** | 38.35s |
| Independent full re-run of the cross-asset example into `/tmp` | committed JSON **byte-identical** (`diff` rc=0) | 13.18s |
| `git diff --check` | exit 0 | — |

JUnit parsed for gate 451: tests=5, failures=0, errors=0, skipped=0, time=13.467s.
`git status --short` shows only the new guard test and `results/gate_serial_451/`
as untracked; no tracked modifications.

## Scientific status (unchanged, deliberately)

This is regression/verification coverage only. It does **not** re-open, retune, or
change the cross-asset measurement. The committed result remains a recorded
falsification outcome: all three asset classes are NOT SUPPORTED, each passing only
the capacity-trend criterion and failing the four absolute-capacity criteria.
No profitability, capacity-threshold, or production-readiness claim is made.

## Approaches already failed / avoided

- No re-measurement to chase a different verdict; no editing of committed JSON,
  example script, engine, fixtures, thresholds, pins, or CLI defaults.
- No commits (not authorized).
- The held-out gating review was not chosen as the primary task: `QUANT_ALLOW_HELDOUT`
  is unset and no SUPPORTED verdict exists, so held-out evaluation remains
  unevaluated and a review would be documentation-only.

## One precise next task (next agent)

**Pre-register, then run, an impact-model sensitivity for the cross-asset TSMOM
capacity result** (the open methodological question left by the sector-ETF CSMOM
capacity result: capacity is impact-bound at the locked 0.1 coefficient / 5 bps max
despite large ADV — XLB $421.0M, VNQ, PG — so is the $18.94M / $9.85M / $79.52M
capacity an artifact of a tight impact model?).

1. Before any run, write and freeze a pre-registration (new file, e.g.
   `PREREGISTRATION_CROSS_ASSET_TSMOM_IMPACT_SENSITIVITY.md`) with the grid,
   asset classes, cost/borrow/funding/participation parameters, thresholds, and
   pre-committed decision rules. Do not measure first and tune later.
2. Proposed grid (adjust only by writing it into the pre-registration first, not
   after seeing results): impact coefficient ∈ {0.05, 0.10, 0.20} × max impact
   ∈ {3, 5, 10} bps, base row (0.10, 5 bps) must reproduce the committed JSON;
   hold 10% participation, 20-bar ADV window, 2 bps commission + 1 bps slippage,
   3%/yr borrow, 3%/yr funding, book pricing, 12/12/12 walk-forward, and the
   same six TSMOM parameter combinations. Report per class: final/oos_min/book
   capacity, binding asset, whether impact or participation binds, and whether any
   class could clear its pre-registered absolute thresholds anywhere in the grid.
3. Pre-commit the decision rule for the overall conclusion (e.g. the committed
   NOT SUPPORTED verdict is robust if no grid point clears the absolute thresholds
   for a class and impact remains binding at the base; otherwise report the
   sensitivity and do not retroactively change the committed verdict).
4. Implement a runner reusing
   `skills/quantitative-backtesting/examples/cross_asset_tsmom_capacity_hypothesis.py`
   helpers (`_estimate_capacity_for_period`, `_run_participation_sweep`,
   `_evaluate_asset_class`) or the existing engine, deterministic and offline.
   Write outputs only under a new `results/cross_asset_tsmom_impact_sensitivity/`
   (record.json + summary.md). Do not modify the committed cross-asset JSON.
5. Add a guard for the sensitivity output if it is committed: pin the base row
   equal to the committed JSON, pin the grid/parameters, recompute criteria, and
   assert CLI reproducibility byte-for-byte in a temp cwd.
6. Verify: runner re-run matches committed output; new guard passes (if added);
   guard set 1 (36) + guard set 2 (24) still pass; `git diff --check` exit 0;
   `git status --short` shows only intended new files. Record the measured grid,
   binding asset per cell, and the SUPPORTED / NOT SUPPORTED / ROBUST / SENSITIVE
   label with the first failure. Do not commit unless explicitly authorized.

Constraints: offline/committed fixtures only; no new data; no held-out
(`QUANT_ALLOW_HELDOUT` unset); no change to the committed cross-asset verdict or
artifacts; P2/P3 outcomes are results, not errors; do not tune the grid or
thresholds to manufacture a different verdict.

Evidence/constraints: the committed cross-asset JSON is bit-reproducible in ~13s;
the new guard and gate 451 are the only changes this session.