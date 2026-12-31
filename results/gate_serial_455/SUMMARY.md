# Gate 455 — recorded green (session 456 secondary task, order-dependency fix)

## What this is

`results/gate_serial_455/manifest.tsv` records the gate run assigned by
`HANDOFF_SESSION_455.md` as its secondary task: re-run/collect the broad test
result and record exact counts. It is **recorded green** below.

Run under `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0, pandas
3.1.2, scipy 1.18.1), offline/committed fixtures only, `QUANT_ALLOW_HELDOUT`
unset. `QUANT_ALLOW_HELDOUT` unset means no held-out 2024-12-31..2025-12-31
measurements are included; this is prerequisite-only verification, not new
research.

## What was actually verified

### Fast matrix (green, 211 passed)

| Set | Files | Passed | Failed/errors/skipped | Seconds |
|---|---|---|---|---|
| Four-guard set | 4 | 36 | 0 | 1.81 |
| Regression guards + `test_2026_oos_sma_crossover` | 5 | 24 | 0 | 20.57 |
| Dimension-attribution + negative controls + decomposition | 3 | 25 | 0 | 0.19 |
| Broader 2026 OOS + data-loader | 6 | 116 | 0 | 37.60 |
| V69 diagnostic + provenance consistency + V70 §4 order guards | 3 | 10 | 0 | 11.70 |
| **Fast subtotal** | **21** | **211** | **0** | **~72** |

### Broad suite (green)

Command:

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests -q \
  -p no:cacheprovider --tb=short \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
  --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
```

Scope: full collected suite minus the four documented long-running integration
suites = 2884 collected tests.

Result (7705.42s, 2:08:25): **2866 passed, 0 failed, 18 skipped**. **Gate green.**

Both failures previously seen in
`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
(`RuntimeError: run_backtest failed with code 1`, "Duplicate dates in index")
were reproduced deterministically on a narrow batch
(`test_2026_oos_sma_crossover.py` + the triple test) before the fix
(`2 failed, 6 passed` in 6.41s) and are green after the fix (`8 passed` in
6.86s). See `logs/order_dependency_456.md` for the full diagnosis.

V69 results JSON sha256:
`6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`
(matches the pinned hash; `test_v70_section4_cell_order_resolution.py` pins the
resolved ascending cell order).

### What changed (session 456)

- Fixed a test-isolation/order dependency:
  `skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
  now loads
  `skills/quantitative-backtesting/examples/simple_momentum_hypothesis.py`
  by explicit file path under the private module name
  `_skill_simple_momentum_under_test`. A plain
  `import simple_momentum_hypothesis` resolved to whichever module already
  occupied that name in `sys.modules` — e.g. the root-level copy imported by
  `test_2026_oos_sma_crossover.py`, which runs alphabetically earlier — so the
  explicit `benchmark_path="MSFT.csv"` fixture never resolved, run_backtest fell
  back to the strategy triple CSV as its benchmark, and the benchmark panel
  failed validation on duplicate dates.
- No threshold, grid, fixture, engine, CLI default, verdict, or committed
  research metric was modified. The test still pins the same metrics and the
  NOT SUPPORTED verdict.

### Side effects reverted

Running the suite regenerated committed artifacts
(`results/simple_momentum_hypothesis.json` `generated_at`/`train_val_test_split`
and timestamps in example outputs). All regenerated tracked artifacts were
restored to `HEAD` to preserve the baseline. Remaining working-tree changes:
the test fix above, `manifest.tsv`/`SUMMARY.md` green records, and
`logs/broad_suite_456.log` plus the new `logs/order_dependency_456.md`.

`git diff --check` exit 0. No commit was made (no commit authorization).

## Interpretation

- Gate 455 is green: 2866 passed, 0 failed, 18 skipped, 2884 collected.
- Neither previously failing test touches any committed research verdict; both
  are benchmark-aware regression guards on committed fixtures (triple panel
  AAPL/MSFT/GOOGL, pinned NOT SUPPORTED metrics). Verdicts unchanged.

## Standing constraints unchanged

- Carry data blocked offline: no `annualized_carry` in committed fixtures;
  momentum fallback invalid; no fabrication or proxy substitution.
- Held-out 2024-12-31..2025-12-31 gated: `QUANT_ALLOW_HELDOUT` unset, no SUPPORTED
  verdict under a fresh pre-registration.
- No V65/V66 authorization; V70 execution authorization-gated (ascending-order
  V69 reproduction ready if authorized).
- `resolution_floor` bisect appears already complete; do not retry without new
  evidence; do not re-open the closed 64/64 falsifications.

## One precise next task (next agent)

Gate 455 is finalized green; no further gate work is needed on it.

Remaining actions for the next agent:
1. Decide whether to commit the uncommitted changes (test fix + gate green
   records) — commit authorization is required; none was given this session.
2. Re-confirm the green baseline on the constrained offline fixture set
   (the 36-pass four-guard set and the 24-pass regression+SMA set from
   `HANDOFF_SESSION_NEXT.md`) before selecting bounded research work once a
   standing constraint lifts (carry sourcing, held-out pre-registration SUPPORTED
   verdict, V65/V66 authorization, or a full clone for `resolution_floor`).
3. Do not weaken validation, tune thresholds/pins/fixtures/CLI defaults, or
   invent measurements to force SUPPORTED.
