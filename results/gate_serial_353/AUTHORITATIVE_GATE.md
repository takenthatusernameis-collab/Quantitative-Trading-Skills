# Serial quant gate — authoritative coverage (session 353)

Scope: all 536 files matching `skills/quantitative-backtesting/tests/test_*.py`.

## Evidence sources

- `results/gate_serial_349/junit/*.py.xml` — 514 pytest-style files, parsed from JUnit XML.
- `results/gate_serial_353/manifest.tsv` + `logs/*.log` — 22 script-style NOHELPER files
  (no `def test_`, has `__main__`), run with `python3 <file>` because pytest returns rc=5.

## Totals

| Evidence | Files | Tests | Failures | Errors | Skipped |
|---|---:|---:|---:|---:|---:|
| pytest JUnit XML (514 files) | 514 | 2719 | 0 | 0 | 13 |
| script-style runs (22 files) | 22 | - | 0 (rc=0) | 0 (rc=0) | - |
| **Total** | **536** | **2719** | **0** | **0** | **13** |

Script-style verdicts: 21 `NOT SUPPORTED`, 1 `NOT IMPLEMENTED`
(`test_walk_forward_etf_carry_benchmark_aware.py`, exit 0 by design; the carry strategy
is not implemented in `strategy_builder.py`). No script-style run returned nonzero.

`authoritative_coverage.tsv` is the per-file merge: 536 rows, 0 gaps, 514 junit + 22 script.

## Merged 349 manifest status (not authoritative)

`results/gate_serial_349/manifest.tsv` has 738 data rows / 539 unique names, 736 rc=0 and
2 rc=1. The two rc=1 rows are the trading-costs guards and have **no junit path**; each
file also has a green rc=0 row with a junit path, so the rc=1 rows are superseded/stale.
211 green rows lack a junit path (22 are script-style by design; the rest have junit XML
on disk that the row simply does not cite). Do not treat the merged manifest as the
single authoritative record.

## Trading-costs reproducibility checks (session 353)

Environment: `/tmp/quant_venv` — Python 3.14.4, numpy 2.5.5, pandas 3.1.2, pytest 9.2.0.
The system `python3` has no numpy/pytest; always use `/tmp/quant_venv/bin/python` here.

- `test_trading_costs_sensitivity_json_reproducible.py`: 100/100 green.
- `test_trading_costs_sensitivity_json_whole_artifact_determinism.py`: 5/5 green
  (~52s per run).
- Fast focused slice (5 guards): 80 passed, 11 skipped in 0.77s.
- The `...000846` value cited in session 350 is a constant in
  `test_walk_forward_cross_family_reality_check_*` (e.g. `means=[..., 0.000846, ...]`),
  not the committed MC artifact. The committed `combined=15bp` `mean_total_return` is
  `-0.04481429699700017` and matches fresh regeneration.
- No determinism fix was needed; no artifact, pin, threshold, or fixture was changed.

## Caveats

- No tracked files were modified. Evidence under `results/` is untracked (not gitignored);
  no commit was made (repo convention / no authorization).
- `/tmp/quant_venv` is ephemeral; recreate it in a fresh environment if absent.
- This is a green regression/evidence baseline, not a profitability or robustness claim.