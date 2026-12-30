# Fresh gate evidence — re-run of the 41 slow files from `gate_serial_384` (session 445)

## What this is

`manifest.tsv` records a fresh, per-file re-execution of the **41 slow `test_*.py` files from
`results/gate_serial_384/manifest.tsv` that were `rc=0` but were not re-run fresh in session
443**. It is a delta manifest, not a replacement for 384: 384 remains the historical
consolidated evidence for its rows, and 445 supplies fresh per-file evidence for these 41 slow
rows.

Everything was run offline with committed fixtures using
`/tmp/quant_venv/bin/python` (Python 3.14.4). No test source, fixture, metric, threshold,
grid, pin, or CLI default was modified. No existing `results/*.json` was regenerated or
edited.

## Manifest totals

| Mode | Rows | Tests | Failed | Errors | Skipped | Nonzero rc |
|---|---:|---:|---:|---:|---:|---:|
| pytest | 38 | 620 | 0 | 0 | 0 | 0 |
| script (direct execution) | 3 | — | — | — | — | 0 |
| **total** | **41** | **620** | **0** | **0** | **0** | **0** |

All 41 slow files re-run fresh with `rc=0`: a continuous fresh pass of the 41 slow gates
(manifest sum 7938.47s across the fresh runs).

## Coverage

- These 41 files are the slowest rows of `results/gate_serial_384/manifest.tsv` (cumulative
  historical sum ~5103s, ~1.4h serial). They were the only 384 rows not re-run fresh in
  session 443.
- `384 + 443 + 445` now cover every gate with fresh per-file evidence where 443/445 applied;
  384 remains the historical consolidated manifest for the remaining rows.
- The 3 script rows are direct-execution benchmark-aware walk-forward runners (futures,
  FX, ETF cross-sectional momentum), each exiting 0 and printing benchmark/DSR/Alpha output.

## What this does and does not establish

Establishes: the 41 slow gates from 384 execute green in a fresh per-file run; no source,
fixture, metric, threshold, grid, pin, or CLI default was touched; `git diff --check` exit 0.

Does not establish: a single continuous pass of all 568 384 rows plus the 443/445 delta
rows in one invocation; any profitability or strategy claim (these are regression gates, not
backtest verdicts); or any held-out/carry/bisect outcome (those remain standing constraints).

## Reproduce

From the repository root, run each file individually with
`/tmp/quant_venv/bin/python -m pytest <file> -q -p no:cacheprovider --tb=short` (pytest mode)
or `/tmp/quant_venv/bin/python <file>` (script mode), e.g.:

```bash
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  skills/quantitative-backtesting/tests/test_walk_forward.py \
  -q -p no:cacheprovider --tb=short
```

The per-file logs and JUnit XML are in `logs/` and `junit/`; `manifest.tsv` uses the same
columns as `gate_serial_384/manifest.tsv` (`file mode rc tests failed errors skipped
file_seconds junit`).
