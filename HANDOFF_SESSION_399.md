# Handoff — session 399: fixed Romano-Wolf benchmark accumulation bug (K× scaling) across 13 multiplicity-control studies + added a regression guard

## What changed
Real statistical bug found and fixed (not a control marker). In every
walk-forward multiplicity-control study, the harness/test built the Romano-Wolf
strategy matrix but accumulated the **config-independent** benchmark across all
parameter combos and passed `K * benchmark` to `utils.romano_wolf_stepdown`:

- `skills/quantitative-backtesting/tests/_multiplicity_control_harness.py` (shared by 6 studies)
- 7 local `_run_family` implementations: bollinger, cross_sectional_momentum,
  dual_momentum, rsi, simple_momentum, sma_crossover, time_series_momentum

`romano_wolf_stepdown` computes `performance - benchmark`, so the excess returns
were `strategy - K*benchmark` instead of `strategy - benchmark`. The benchmark is
config-independent (built from each fold's test_data only, never from params), so
the correct call passes ONE copy. The accumulation inflated the Romano-Wolf
adjusted p-values (overly conservative) and invalidated the reported FWER
statistics. The per-cell Benjamini-Hochberg results were unaffected (they compare
Sharpe differences directly).

Fix: removed the `bench_ref.add(...)` accumulation; keep the first (single,
config-independent) benchmark and pass it as `benchmark`. Added a concise comment
recording the invariant.

New regression guard:
`skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py`
- static: scans the harness + all 13 multiplicity-control sources for the
  accumulation idioms (`bench_ref.add`, ternary accumulation) and asserts they are gone;
- dynamic: monkeypatches `romano_wolf_stepdown`, runs the harness with a 2-combo
  grid, and asserts every fold receives the single config-independent benchmark
  (not K×).

## Evidence (before → after, SMA family, corrected vs buggy benchmark)
- fold 0 adjusted p: buggy [0.776…0.796] → correct [0.652…0.758]
- fold 1 adjusted p: buggy [0.956…0.960] → correct [0.881…0.924]
- fold 2 adjusted p: buggy [0.490…0.505] → correct [0.497…0.582]
- All folds: n_rejected=0, verdict NOT SUPPORTED (unchanged). The bug was
  conservative; the corrected numbers are lower/more accurate and still > 0.05.

## Verified
- All 13 multiplicity-control studies: 26/26 passed with the corrected benchmark
  (0 rejections, NOT SUPPORTED in every study — verdicts unchanged).
- New guard: 2/2 passed.
- `test_romano_wolf_stepdown.py` + `test_protocol_multiplicity.py`: green (utils untouched).
- Combined: 58/58 passed.
- Capacity guards: 12/12 passed (collateral).
- `git diff --check` clean. No committed artifact encoded the buggy RW adjusted
  p-values (grep: no `romano_wolf_by_fold` under `results/`), so no committed
  result is stale; the studies are test-only printouts.

## What remains unresolved / next task
1. The fix + guard are in the working tree but **uncommitted** (commit only if
   explicitly authorized). Next agent: review `git diff`, then commit only if authorized.
2. Do NOT re-run the full continuous 2781-test gate unchanged (~2h deterministic
   blocker); run the focused multiplicity set after any further edit.
3. If a new multiplicity-control study or harness consumer is added, extend the
   guard's file list / rely on its dynamic harness check.
4. Other open items unchanged: full gate not re-run; carry data-blocked offline
   (64/64 NOT SUPPORTED); `config.panel_pricing` metadata omission documented-only
   (option a); do not re-open resolution_floor / held-out / §8.5 / V65/V66.

## Constraints honored
No threshold/pin/fixture/CLI-default moves; no weakened validation (the fix
corrects the statistic and does not alter verdicts or assertions); no re-run of
the full gate; no carry sourcing or closed-falsification reopen.

## Verification commands
```
python3 -m pytest skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py -q -p no:cacheprovider --tb=short   # 2 passed
python3 -m pytest <the 13 *multiplicity_control* files> skills/quantitative-backtesting/tests/test_multiplicity_romano_wolf_single_benchmark_guard.py skills/quantitative-backtesting/tests/test_romano_wolf_stepdown.py skills/quantitative-backtesting/tests/test_protocol_multiplicity.py -q -p no:cacheprovider --tb=short  # 58 passed
git diff --check && git status --short