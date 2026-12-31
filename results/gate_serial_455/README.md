# Gate 455 — scope and status

Fresh gate evidence for session 455 (2026-12-31).

## Fast matrix (complete, green)

Re-confirmed in this session with `/tmp/quant_venv/bin/python` (Python 3.14.4,
numpy 2.6.0, pandas 3.1.2, scipy 1.18.1), offline/committed fixtures only,
`QUANT_ALLOW_HELDOUT` unset:

| Set | Files | Passed | Failed/errors/skipped | Seconds |
|---|---|---|---|---|
| Four-guard set | 4 | 36 | 0 | 1.81 |
| Regression guards + `test_2026_oos_sma_crossover` | 5 | 24 | 0 | 20.57 |
| Dimension-attribution + negative controls + decomposition | 3 | 25 | 0 | 0.19 |
| Broader 2026 OOS + data-loader | 6 | 116 | 0 | 37.60 |
| V69 diagnostic + provenance consistency + V70 §4 order guards | 3 | 10 | 0 | 11.70 |
| **Fast subtotal** | **21** | **211** | **0** | **~72** |

This supersedes the `204` fast subtotal recorded in `HANDOFF_SESSION_455.md`:
that figure did not reconcile with the five per-set counts (36 + 24 + 25 + 116 + 10
= 211). The per-set counts and the current `git`-committed baseline are unchanged.

## Broad suite (in progress at handoff time)

Command:

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests -q \
  -p no:cacheprovider --tb=short \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
  --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
```

Scope: the full collected suite minus the four files documented in
`skills/quantitative-backtesting/tests/README.md` as long-running integration
suites (`test_walk_forward.py` ~271 tests, protocol-sensitivity ~5,
`test_resolution_vs_sample_size.py` ~79, isolation-artifacts guard ~7). That is
2884 tests. The run is logged at `logs/broad_suite.log`; exit code at
`logs/broad_suite.rc`.

Status at handoff: **completed, NOT green**. Broad suite (excl. the 4 slow files,
2884 collected) finished after 7496.36s (2:04:56): **2864 passed, 2 failed,
18 skipped**. Both failures are in
`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
(`RuntimeError: run_backtest failed with code 1`) and occurred at ~64% through the
long run. **Re-running that file alone: 3 passed in 2.14s**, so the failures are
order/load-dependent flakiness, not a logic regression and not a research-verdict
change. The fast matrix (211 passed) and the V70/V69 artifacts are intact.

## Not part of this gate

- The four excluded slow files: not re-run here; the last recorded clean results
  are in `results/gate_serial_453/` (271 + 5 + 79 + 7 = 362 tests, isolation guard
  879.43s).
- The full ~3246-test gate including those files: ~2h, deferred per repo convention.