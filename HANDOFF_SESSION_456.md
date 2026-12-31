# Handoff — session 456: broad-suite gate collected, NOT green (2 order-dependent flakiness failures); fast matrix green (211)

## What changed (this session)

- No source code, test, result JSON, threshold, grid, fixture, engine, CLI
  default, or committed verdict was modified. No commit was made.
- Added `results/gate_serial_455/README.md`, `manifest.tsv`, `SUMMARY.md`, and
  `logs/broad_suite.log` (untracked): fresh gate evidence for session 455's
  secondary task (collect/re-run the broad-suite result).
- Running the broad suite regenerated 5 committed artifacts
  (`results/simple_momentum_hypothesis.json` `generated_at` plus a new
  `train_val_test_split` block; example-output timestamps). All 5 were reverted
  to `HEAD` to preserve the baseline; no source, test, result JSON, threshold,
  grid, fixture, engine, CLI default, or committed verdict was changed.
- Re-confirmed the fast matrix: 211 passed (36 + 24 + 25 + 116 + 10 across the
  five guard sets), ~72s.
- Completed the broad suite (full collected suite minus the four documented
  slow files = 2884 tests): 2864 passed, 2 failed, 18 skipped, 7496.36s.
  Logged at `results/gate_serial_455/logs/broad_suite.log`.

## What was actually verified

Environment: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.6.0, pandas
3.1.2, scipy 1.18.1), offline/committed fixtures only, `QUANT_ALLOW_HELDOUT`
unset.

- Fast matrix: **211 passed**, 0 failed/errors/skipped (per-set counts above;
  supersedes the `204` fast subtotal quoted in `HANDOFF_SESSION_455.md`, which
  does not reconcile with its own per-set counts).
- Broad suite finished: **2864 passed, 2 failed, 18 skipped**.
  Both failures are in
  `test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
  (`RuntimeError: run_backtest failed with code 1`) at ~64% through the long run.
- **Re-running that file alone: 3 passed in 2.14s** — the failures are
  order/load-dependent flakiness under the 2-hour run, not a logic regression
  and not a research-verdict change.
- V69 results JSON sha256
  `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`
  matches the pinned hash; `test_v70_section4_cell_order_resolution.py` pins the
  resolved ascending cell order.
- `git diff --check`: exit 0. `git status --short`: only
  `?? HANDOFF_SESSION_456.md` and `?? results/gate_serial_455/` (untracked).
- Observation from the run: tests regenerated 5 committed artifacts during the
  broad suite (timestamps/`generated_at` and a `train_val_test_split` block in
  `results/simple_momentum_hypothesis.json`; timestamps in example outputs).
  All 5 were reverted to `HEAD` to preserve the baseline. Test side-effects that
  rewrite committed artifacts during a run can mask genuine JSON nondeterminism
  and should be investigated before the next full gate run.

## What remains unresolved

- Gate 455 is **not confirmed green**: 2 broad-suite failures remain. They pass
  deterministically in isolation, so the next agent should re-run the broad suite
  once more (alone, ~2 hours) and finalize the gate (green or isolate the
  shared-state trigger).
- Standing blockers unchanged: carry data blocked offline; held-out 2024-12-31
  ..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); no
  V65/V66 authorization; V70 execution authorization-gated (ascending-order V69
  reproduction ready if authorized); `resolution_floor` bisect appears complete
  (do not retry without new evidence); 64/64 falsifications closed (do not
  re-open).
- Verdicts unchanged: isolation `ISOLATION_SENSITIVE`
  (`overall_first_failure = c3_no_class_arm_would_support`); base capacity
  hypothesis `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` on
  criterion 3 (deflated alpha ratio 0.2597 < 0.5).

## Approaches already failed / avoided (do not repeat)

- Claiming gate 455 green on 2864/2884 passed while 2 failures stand.
- Editing/weakening/skipping the two failing tests or tuning any threshold,
  pin, grid, fixture, CLI default, or committed verdict to force green.
- Re-running the four excluded slow files (already green per gate 453).
- Re-opening closed falsifications (64/64) or re-running V66–V69 with
  different seeds/estimators.

## One precise next task (next agent)

**Finalize gate 455.** Re-run the broad suite once more under
`/tmp/quant_venv/bin/python`, alone (no other heavy suites batched with it),
allowing ~2 hours:

```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests -q \
  -p no:cacheprovider --tb=short \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward.py \
  --ignore=skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py \
  --ignore=skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py \
  --ignore=skills/quantitative-backtesting/tests/test_cross_asset_tsmom_backtest_impact_isolation_artifacts_regression.py
```

- If green: update `results/gate_serial_455/manifest.tsv`/`SUMMARY.md` to green,
  record final counts/timing, keep the V69 sha and exclusion list; hand off with
  baseline green.
- If red again on the same file: narrow the ordering dependency (progressively
  larger batches ending around that file) to find the shared-state trigger; fix
  or document it; do not force green.

Either way: do not commit unless explicitly authorized.
