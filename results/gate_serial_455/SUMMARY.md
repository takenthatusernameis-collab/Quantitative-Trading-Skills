# Gate 455 — fresh gate evidence (session 455 secondary task)

## What this is

`results/gate_serial_455/manifest.tsv` records the gate run assigned by
`HANDOFF_SESSION_455.md` as its secondary task: re-run/collect the broad test
result and record exact counts. It is **not** recorded green yet (see below).

Run under `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0, pandas 3.1.2,
scipy 1.18.1), offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset.
`QUANT_ALLOW_HELDOUT` unset means no held-out 2024-12-31..2025-12-31 measurements
are included; this is prerequisite-only verification, not new research.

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

This supersedes the `204` fast subtotal quoted in `HANDOFF_SESSION_455.md`: the
five per-set counts sum to 211 (36 + 24 + 25 + 116 + 10), so the `204` figure is
treated as an arithmetic slip; the per-set counts and the committed baseline are
unchanged.

### Broad suite (completed, NOT green)

Command:

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests -q \
  -p no:cacheprovider --tb=short \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
  --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
```

Scope: full collected suite minus the four files documented as long-running
integration suites in `skills/quantitative-backtesting/tests/README.md`
(`test_walk_forward.py` ~271, protocol sensitivity ~5,
`test_resolution_vs_sample_size.py` ~79, isolation-artifacts guard ~7) =
2884 collected tests.

Result (7496.36s, 2:04:56): **2864 passed, 2 failed, 18 skipped**.

Both failures are in
`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
(`RuntimeError: run_backtest failed with code 1`) and occurred at ~64% through the
long run.

**Re-running that file alone: 3 passed in 2.14s.** The two failures are therefore
order/load-dependent flakiness under the 2-hour run, not a logic regression and
not a research-verdict change. Committed verdicts are unchanged (standing state
below).

V69 results JSON sha256:
`6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`
(matches the pinned hash; `test_v70_section4_cell_order_resolution.py` pins the
resolved ascending cell order).

No source code, test, result JSON, threshold, grid, fixture, engine, CLI default,
or committed verdict was modified. **However**, running the broad suite regenerated
5 committed artifacts (timestamps/`generated_at` and a `train_val_test_split`
block in `results/simple_momentum_hypothesis.json`; timestamps in the example
outputs). All 5 were reverted to `HEAD` to preserve the baseline; `git status
--short` now shows only the new untracked `results/gate_serial_455/` directory.
Test side-effects that rewrite committed artifacts during a run are a real
observation: they can mask genuine JSON nondeterminism and should be investigated
before the next full gate run.

`git diff --check` exit 0; `git status --short` shows only the new untracked
`results/gate_serial_455/` directory. No commit was made (no commit authorization).

## Interpretation

- Do **not** claim gate 455 green on the strength of 2864/2884 passed; 2 failures
  remain unreproduced-in-isolation only.
- Neither failing test touches any committed research verdict; both are
  benchmark-aware regression guards on committed fixtures (triple panel AAPL/MSFT/
  GOOGL, pinned NOT SUPPORTED metrics).
- The failures likely stem from shared state/resource accumulation over a 2-hour
  session (e.g., subprocess/file-descriptor pressure); no root-cause fix was
  attempted this session (would require another ~2-hour full run to reproduce).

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

**Finalize gate 455.** Re-run the broad suite once more under `/tmp/quant_venv`
with the exact command and exclusions above (run it alone; do not batch other
heavy suites alongside it; allow ~2 hours).

- If green: mark `manifest.tsv`/`SUMMARY.md` green, record the final counts and
  timing, keep the V69 sha and exclusion list, and hand off with baseline green.
- If red again on the same file: narrow the ordering dependency by running
  progressively larger batches ending around that file to find the shared-state
  trigger; fix or document it; do not force green.

Either way: do not commit unless explicitly authorized.
