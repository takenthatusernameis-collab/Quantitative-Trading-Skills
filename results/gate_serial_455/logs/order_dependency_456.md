# Order-dependency evidence for gate 456 (session 456)

## Diagnosis

`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` used a
plain `from simple_momentum_hypothesis import ...`. An earlier collected test
(`test_2026_oos_sma_crossover.py`) inserts the repo root on `sys.path` and
imports the root-level `simple_momentum_hypothesis` module, which Python caches
under that name in `sys.modules`. The triple test then imported the root copy
instead of `skills/quantitative-backtesting/examples/simple_momentum_hypothesis.py`.

The root copy does not resolve the explicit relative benchmark `MSFT.csv` to
the committed skill fixture and silently falls back to the strategy data
(triple CSV) as the benchmark. The triple CSV has duplicate dates, so
`run_backtest.py` fails data validation (`Duplicate dates in index`) and the
test raises `RuntimeError: run_backtest failed with code 1`. Running the test
alone passes because no earlier test has populated `sys.modules` with the root
module.

## Pre-fix reproduction (narrow batch, before the fix)

Command (broad-suite file order: 2026 OOS guard first, then the triple guard):

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short
```

Observed: `2 failed, 6 passed in 6.41s`. Both failures were
`RuntimeError: run_backtest failed with code 1` in
`test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`, with
captured stdout showing:

```
Data: /tmp/.../aapl_msft_googl_triple.csv
Benchmarks (1): ['/tmp/.../aapl_msft_googl_triple.csv']
...
Loaded benchmark: 4521 rows (checksum 816e831b051f201f, total_return_type: price)
Benchmark data validation failed!
STDERR: ... data_loader.py:530: UserWarning: Data validation failed:
  - Duplicate dates in index
```

The traceback's `simple_momentum_hypothesis.py:1346` is the root-level copy's
`run_benchmark_aware_hypothesis_test` (line 1331 in the root file), not the
skill example (line 1141).

## Fix

The triple test now loads the skill example by explicit path under the private
module name `_skill_simple_momentum_under_test`, so it cannot pick up a
`sys.modules` entry left by an earlier test. The loader is documented in the
test file.

## Post-fix verification (same narrow batch, after the fix)

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short
```

Observed: `8 passed in 6.86s`.

## Not done

- No source/threshold/grid/fixture/verdict change outside this test's module
  loading. The test still pins the same metrics and NOT SUPPORTED verdict.
- No commit made (commit not authorized).