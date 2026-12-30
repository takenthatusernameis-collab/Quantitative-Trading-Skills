# Fresh gate evidence — files omitted from `gate_serial_384` (session 443)

## What this is

`manifest.tsv` records a fresh, per-file execution of the **35 `test_*.py` files that
were absent from `results/gate_serial_384/manifest.tsv`**, plus the **3 direct-execution
common-window parity verifiers** (`verify_etf_...`, `verify_crypto_...`,
`verify_futures_...`) that were also absent from 384. It is a delta manifest, not a
replacement for 384: 384 remains the historical consolidated evidence for the other
568 rows.

Everything was run offline with committed fixtures using
`/tmp/quant_venv/bin/python` (Python 3.14.4). No test source, fixture, metric,
threshold, grid, pin, or CLI default was modified. No existing `results/*.json` was
regenerated or edited.

## Manifest totals

| Mode | Rows | Tests | Failed | Errors | Skipped | Nonzero rc |
|---|---:|---:|---:|---:|---:|---:|
| pytest | 35 | 370 | 0 | 0 | 5 | 0 |
| script (direct execution) | 3 | — | — | — | — | 0 |
| **total** | **38** | **370** | **0** | **0** | **5** | **0** |

The 5 skips are all in
`test_2025_heldout_sma_reproduction.py` and are the intended held-out precondition
gate: each reports `2025 held-out reproduction is gated: set QUANT_ALLOW_HELDOUT=1 to run it`.
`QUANT_ALLOW_HELDOUT` is unset, so those tests correctly did not run. No skip was
forced or hidden.

The 3 script rows are the ETF parity verifier (78s, 4/5 implemented classes NOT
SUPPORTED, common-window parity holds), the crypto parity verifier (13s, parity passed),
and the futures parity verifier (181s, 5/5 classes NOT SUPPORTED, common-window parity
holds within 1e-12).

## Coverage

- 384 + 443 now cover every pytest-collected `test_*.py` and `verify_*.py` gate in
  `skills/quantitative-backtesting/tests`.
- The 12 skill `.py` files still not in either manifest are not test gates:
  4 helper modules (`_cli_pit_lookahead.py`, `_multiplicity_control_harness.py`,
  `_probe_panel_walk_forward_warmup_dilution.py`,
  `_probe_walk_forward_warmup_dilution.py`) and 8 `run_benchmark_aware_*` runner
  harnesses. They are utilities/executables, not collected test gates.
- Root-level `test_*.py` files are covered by 384 (12 rows).

## What this does and does not establish

Establishes: every file that 384 omitted executes green in a fresh per-file run; the
V66–V70 guards, the 2026 OOS sensitivity files, the panel-warmup doc-freshness probe,
and the three parity verifiers are current and green; the held-out gate remains
correctly skipped.

Does not establish: a single continuous pass of all 568 384 rows plus these 38 rows.
The 384 rows are a consolidated historical manifest (batches 354/383); the 41 slow
files in 384 were not re-run fresh in this session. A full continuous pass remains
the only way to replace that historical status, and it is ~1.4h for the 41 slow files
alone (manifest sum 5103s) before the other rows.

## Reproduce

From the repository root:

```bash
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_v66_dsr_size_calibration.py \
  skills/quantitative-backtesting/tests/test_v67_dsr_size_calibration.py \
  skills/quantitative-backtesting/tests/test_v68_dsr_mechanism_decomposition.py \
  skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py \
  skills/quantitative-backtesting/tests/test_v69_provenance_record_consistency.py \
  skills/quantitative-backtesting/tests/test_v70_preregistration_correction_contract.py \
  -q -p no:cacheprovider --tb=short            # 26 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py \
  skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  skills/quantitative-backtesting/tests/test_data_loader.py \
  -q -p no:cacheprovider --tb=short            # 116 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py \
  -q -p no:cacheprovider --tb=short            # 48 passed

/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py
# gap_confirmed: true, real_carry_paths: []
```

The per-file logs and JUnit XML are in `logs/` and `junit/`; `manifest.tsv` uses the
same columns as `gate_serial_384/manifest.tsv`.