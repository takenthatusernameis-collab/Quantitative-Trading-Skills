# Fresh gate evidence — session 449: low-volatility multiplicity-control test

## What this is

`results/gate_serial_449/manifest.tsv` records a fresh per-file execution of the
session-445/448-era deliverable
`test_walk_forward_cross_sectional_low_volatility_multiplicity_control_real_triple_aapl_msft_googl.py`,
which was committed in `3d300f9` (the previous agent's completion of the assignment in
`HANDOFF_SESSION_CURRENT.md`). This manifest is a delta row, not a replacement for
`results/gate_serial_384` (568 rows, 2800 tests).

Everything was run offline with committed fixtures using `/tmp/quant_venv/bin/python`
(Python 3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, pytest 9.2.0). No test source,
fixture, metric, threshold, grid, pin, or CLI default was modified. No existing results
JSON was regenerated or edited.

## Manifest totals

| Mode | Rows | Tests | Failed | Errors | Skipped | Nonzero rc |
|---|---:|---:|---:|---:|---:|---:|
| pytest | 1 | 2 | 0 | 0 | 0 | 0 |

## What was actually verified in this session

Independently re-run (not taken on prior-session report):

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_low_volatility_multiplicity_control_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short --junitxml=results/gate_serial_449/junit/....xml
# 2 passed in 21.41s
```

Parsed JUnit: tests=2, failures=0, errors=0, skipped=0, time=21.416s, rc=0.

Baseline guard sets re-run alongside (not taken on prior-session report):

| Set | Files | Result | Time |
|---|---|---|---|
| Guard set 1 | 4 committed-JSON/held-out/benchmark guards | 36 passed | 3.35s |
| Guard set 2 | commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA | 24 passed | 38.91s |

`git diff --check`: exit 0. `git status --short`: clean tree at the start of this
session (the low-vol test and its commit are already present; no new tracked edits were
made by this verification).

## Why this test matters

The low-vol family previously had a single-configuration, benchmark-aware study with a
Deflated Sharpe Ratio correction but no fold x lookback family-wise / false-discovery
control. This test closes that gap with BH-FDR across all 12 fold x lookback cells,
Bonferroni as a FWER reference, and Romano-Wolf stepdown FWER within each fold. Its
honest, pre-registered outcome is NOT SUPPORTED (no cell survives BH; no lookback
survives RW in any fold). That is a falsification outcome, not a profitability claim.

## Coverage / limitations

- This is one file (2 tests). It does not replace a continuous pass of the 568-row 384
  manifest or a full ~2781-test gate; those remain historical/deferred (~2h).
- The test uses the committed three-asset panel only. It is not evidence about any
  broader universe, and it makes no capacity or profitability claim.
- The low-vol borrow/funding cost sweep is not covered by this manifest; it is the next
  pre-registered task (see `PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md`).

## Standing constraints (unchanged)

- Real-market carry data absent offline (`real_carry_paths: []`); carry tests DATA-BLOCKED.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset).
- `resolution_floor` bisect not runnable in the shallow clone.
- Falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT SUPPORTED (DAR 0.2597 < 0.5).
- V70 execution authorization-gated; V69 frozen.

## Reproduce

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_low_volatility_multiplicity_control_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short
```

## What this does and does not establish

Establishes: the committed low-vol multiplicity-control test is green in a fresh per-file
run, and the two standing baseline guard sets remain green (36 + 24 passed).

Does not establish: a full-ledger rerun, any change to a committed verdict, or any
result on an uncommitted/unavailable dataset.