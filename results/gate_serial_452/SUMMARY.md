# Fresh gate evidence — cross-asset TSMOM impact-model sensitivity (gate 452)

## What this is

`results/gate_serial_452/manifest.tsv` records a fresh per-file execution of the
new sensitivity guard
`skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_sensitivity_artifacts_regression.py`
together with the guard sets referenced by the prior handoff.

This session completed the pre-registered cross-asset TSMOM impact-model
sensitivity:

- fixed a deterministic runner defect (`_run_grid` omitted the required `wf`
  argument, so every arm-run raised `TypeError`);
- re-ran the full 9-arm x 3-class grid (27 arm-runs) after the fix;
- generated `results/cross_asset_tsmom_impact_sensitivity/record.json` and
  `summary.md`;
- added the regression guard pinned by the pre-registration.

No committed result JSON, threshold, grid, fixture, engine, example default, or
CLI default was modified. The committed cross-asset base result remains
`NOT SUPPORTED`; the sensitivity verdict is a separate capacity-robustness
label.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

| Check | Result | Time |
|---|---|---|
| New sensitivity guard, standalone | **6 passed**, 0 failed/errors/skipped | 81.45s |
| New sensitivity guard, inside combined gate | **6 passed** | 80.772s |
| Cross-asset capacity base-artifact guard | **5 passed** | 13.240s |
| Guard set 1 (2025 held-out SMA, held-out durable verdicts, held-out training precondition, benchmark alpha sign) | **67 passed** | 1.118s |
| Guard set 2 (commodity fold3 pin, commodity fold3 only, 2 capacity regressions, 2026 OOS impact, 2026 OOS SMA) | **38 passed** | 60.323s |
| Combined gate (all 12 files, including the new guard) | **116 passed**, 0 failed/errors/skipped | 156.164s |
| Independent full re-run into `/tmp` | committed `record.json` and `summary.md` **byte-identical** (`cmp` rc=0) | — |
| Base-arm reproduction (A5, all three classes) | `c1_baseline_reproduces_base_json == True`; A5 metrics equal the committed JSON exactly | — |
| Monotonicity | 12 checked adjacent pairs per class, all non-decreasing in `max_impact` and non-increasing in `impact_coefficient` | — |
| `git diff --check` | exit 0 | — |

The combined JUnit XML is `results/gate_serial_452/junit/gate452.xml`.

## Result (pre-registered decision rule)

Overall verdict: **ROBUST**; `overall_first_failure = None`.

- All three classes are ROBUST: A5 reproduces the committed JSON, impact binds
  in every arm, no arm would support the hypothesis, and monotonicity holds.
- Committed A5 base values are reproduced exactly, e.g. sector_etf
  $18,944,128.66 final / $11,040,227.83 oos_min; index_etf $9,848,204.53 /
  $9,333,752.54; largecap $79,523,076.41 / $28,619,168.71.
- Across the grid, the tightest arm (A7, 0.20 / 3 bps) gives the lowest final
  capacity (sector $5,683,238.60; index $2,954,461.36; largecap
  $23,856,922.92), and the loosest tested arm (A3/A6/A9, 10 bps max impact)
  remains below the relevant absolute thresholds for sector_etf and index_etf.
  For largecap, A3/A6/A9 exceed the $100M final threshold, but no arm clears
  all five committed criteria (the book-based criteria and/or oos_min fail),
  so `c8_would_support_all_five` is false everywhere.
- The sensitivity does not change the committed `NOT SUPPORTED` verdict. A
  ROBUST capacity label is not a profitability, capacity-threshold-adequacy, or
  production-readiness result.

## Scientific status and limits

Capacity/liquidity robustness only. No held-out evaluation (`QUANT_ALLOW_HELDOUT`
is unset), no new data, no carry proxy or fabricated data, and no V-number. The
walk-forward backtest was deliberately held at the committed base impact
parameters so the grid isolates the capacity estimate; that isolation assumption
is the main open methodological question for the next task.

## Approaches already failed / avoided

- First runner execution failed with `TypeError: _run_arm() missing 1 required
  positional argument: 'wf'`; fixed by computing the committed-base walk-forward
  once per class and passing it into every arm. The identical call was not
  retried unchanged after the failure.
- No re-measurement to chase a different verdict; no edits to committed JSON,
  thresholds, grids, fixtures, engine, or CLI defaults; no commits (no commit
  authorization).

## Reproduction

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_impact_sensitivity_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short

/tmp/quant_venv/bin/python \
  skills/quantitative-backtesting/examples/cross_asset_tsmom_impact_sensitivity.py \
  --output-dir /tmp/cat_verify --quiet
cmp results/cross_asset_tsmom_impact_sensitivity/record.json /tmp/cat_verify/record.json
```

No commit was made (no commit authorization).