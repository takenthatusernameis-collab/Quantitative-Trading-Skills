# Fresh gate evidence — cross-asset TSMOM capacity artifacts regression guard

## What this is

`results/gate_serial_451/manifest.tsv` records a fresh per-file execution of the new
guard `skills/quantitative-backtesting/tests/test_cross_asset_tsmom_capacity_artifacts_regression.py`.

The committed result `results/cross_asset_tsmom_capacity_hypothesis.json` (cross-asset
class TSMOM capacity across sector ETFs, index ETFs, and large-cap single names)
previously had **no regression guard**. This guard adds that coverage without
changing any measured value, threshold, grid, fixture, pin, CLI default, or committed
verdict.

## What the guard pins

- Overall verdict `NOT SUPPORTED`, `overall_all_pass == False`, and the three
  asset classes with their names, verdicts, and `all_pass` structure.
- Per-class reported metrics: final / oos_min / book final / book oos_min capacity,
  capacity-trend min-to-median ratio, binding asset, asset count, walk-forward
  period count, book trend period count, and OOS Sharpe.
- Capacity-analysis parameters (linear impact, 0.1 coefficient, 5 bps max impact,
  10% base participation) and that estimated/cost-adjusted capacity equal the
  final capacity and are bounded by impact capacity.
- Every criterion flag equals the threshold comparison on the recorded metrics,
  the criterion names encode the locked thresholds, `all_pass` equals all criteria
  passing, and the overall verdict follows from the per-class `all_pass` values.
- The participation sweep is locked to 5/10/15/20%, uses the same binding asset,
  has a single flat cost-adjusted capacity equal to the final capacity, and is
  impact-bound (impact capacity < participation capacity at every level, with
  participation capacity strictly increasing as the cap relaxes).
- The example CLI reproduces the committed JSON byte-for-byte when run in a clean
  temporary working directory, so the committed artifact is not stale relative to
  the current example/engine. The subprocess writes only inside `tmp_path`.

## What was actually verified (offline, committed fixtures, `/tmp/quant_venv/bin/python` Python 3.14.4)

| Check | Result | Time |
|---|---|---|
| New cross-asset capacity guard (5 tests) | **5 passed**, 0 failed/errors/skipped | 13.467s |
| Guard set 1 (4 committed-JSON/held-out/benchmark guards) | **36 passed** | 3.37s |
| Guard set 2 (commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA) | **24 passed** | 38.35s |
| Independent full re-run of the cross-asset example into `/tmp` | committed JSON **byte-identical** (`diff` rc=0) | 13.18s |
| `git diff --check` | exit 0 | — |
| `git status --short` | `M HANDOFF_SESSION_CURRENT.md` (live handoff) plus new untracked guard test, gate-451 tree, and `HANDOFF_SESSION_451.md`; no tracked code/test/result modifications | — |

JUnit parsed for gate 451: tests=5, failures=0, errors=0, skipped=0, time=13.467s.

## Scientific status (unchanged)

This is a regression/verification guard only. It does **not** re-open, retune, or
change the cross-asset measurement. The committed result remains a recorded
falsification outcome: all three asset classes are NOT SUPPORTED, each passing only
the capacity-trend criterion and failing the absolute capacity criteria. No
profitability, capacity-threshold, or production-readiness claim is made.

The guard is fast enough for the focused gate set (~13.5s, dominated by the full
13s CLI reproduction). It does not replace the consolidated 568-row
`results/gate_serial_384` manifest or a full continuous ~2800-test run.

## Reproduction

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cross_asset_tsmom_capacity_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short   # 5 passed

/tmp/quant_venv/bin/python \
  skills/quantitative-backtesting/examples/cross_asset_tsmom_capacity_hypothesis.py
# run from a clean directory to avoid overwriting committed results; compare output bytes
```

No commit was made (no commit authorization).