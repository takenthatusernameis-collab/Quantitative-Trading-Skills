# Fresh gate evidence — CSLV borrow/funding cost sensitivity guard

## What this is

`results/gate_serial_450/manifest.tsv` records a fresh per-file execution of the
pre-registered CSLV borrow/funding cost sensitivity guard
`skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py`
(the CSLV counterpart of the cross-sectional momentum borrow/funding sweep guard).
The sweep and guard were added and committed in `181307b`; this manifest is a
delta row, not a replacement for `results/gate_serial_384` (568 rows, 2800 tests).

Everything was run offline with committed fixtures using
`/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1,
pytest 9.2.0). No existing test, fixture, metric, threshold, grid, pin, or CLI
default was modified. The guard test's `per_lookback` count assertion was
corrected from `== 3` to `== 4 * len(lookbacks)` (= 12) to match the
implementation's fold x lookback secondary-metrics recording; no validation was
weakened and no criterion was relaxed. No existing results JSON was regenerated
or edited.

## Manifest totals

| Mode | Rows | Tests | Failed | Errors | Skipped | Nonzero rc |
|---|---:|---:|---:|---:|---:|---:|
| pytest | 1 | 3 | 0 | 0 | 0 | 0 |

## What was actually verified in this session

Independently re-run (not taken on prior-session report):

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py \
  -q -p no:cacheprovider --tb=short --junitxml=results/gate_serial_450/junit/....xml
# 3 passed in 6.72s
```

Parsed JUnit: tests=3, failures=0, errors=0, skipped=0, time=6.723s, rc=0.

Sweep verdict recorded in `results/cslv_borrow_funding_cost_sweep/record.json`:
**NOT SUPPORTED** — K1 non-vacuity PASS, K2 discriminating power PASS,
K3 directional non-improvement PASS, K4 advertised-level sign FAIL (base CSLV
book is net negative on the three-asset sample: Sharpe -1.2995, total return
-31.8930%). The sweep is discriminating (drag 1.2968% / 3.8168% / 6.2420% at
the 1%/3%/5% rungs) and monotone (higher borrow/funding never improves net OOS
performance); only the advertised-level sign check fails. This is a recorded
falsification outcome, not a profitability claim, and is not converted to
SUPPORTED.

Baseline guard sets re-run alongside (not taken on prior-session report):

| Set | Files | Result | Time |
|---|---|---|---|
| Guard set 1 | 4 committed-JSON/held-out/benchmark guards | 36 passed | 3.35s |
| Guard set 2 | commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA | 24 passed | 38.30s |

## Reproduction

```
/tmp/quant_venv/bin/python run_cslv_borrow_funding_cost_sweep.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py \
  -q -p no:cacheprovider --tb=short   # 3 passed
git diff --check                      # exit 0
git status --short                    # uncommitted working-tree changes only
/tmp/quant_venv/bin/python results/cslv_borrow_funding_cost_sweep/...  (see record.json)
```

No commit was made (no commit authorization).
