# Handoff — Session 329: mean_reversion real-triple pinned to session-325 template

## What changed

Continued the benchmark-aware real-data batch (session-325 template) on the next genuinely-unpatched file:

- `skills/quantitative-backtesting/tests/test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`:
  - Added pre-registered thresholds `DSR_PVALUE_THRESHOLD = 0.10`, `ALPHA_PVALUE_THRESHOLD = 0.05`.
  - Added `_benchmark_alpha_criterion_passes(observed)` (signed: alpha > 0 AND p < 0.05).
  - Added `_falsification_criteria(observed)` (4 pre-registered keys: oos_sharpe_gt_zero, oos_total_return_gt_benchmark, deflated_sharpe_pvalue_lt_0.10, benchmark_alpha_pvalue_lt_0.05 via the signed helper).
  - Added criteria-consistency assertion (`criteria == _falsification_criteria(observed)`; `benchmark_alpha_pvalue_lt_0.05 == _benchmark_alpha_criterion_passes(observed)`) in `test_benchmark_aware_metrics_pinned_on_triple_real_window`.
  - Added synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha` and wired it into `__main__`.

No production code, thresholds, pins, fixtures, or CLI defaults changed. Only this 1 file modified.

## What was actually verified (evidence)

- Prerequisite run first: existing EXPECTED metrics dict matched the live run (test was green before the edit), confirming the pinned values are real observed numbers, not invented.
- `pytest test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py + test_anti_vacuous_collection_guard.py + test_falsification_chain_inventory_regression.py`: **11 passed** in ~12s (`-q -p no:cacheprovider --tb=short`, system python3 numpy 2.5.5 / pandas 3.1.2).
- `python3 tests/test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py` (`__main__`) → prints "OK"; VERDICT: NOT SUPPORTED (all 4 criteria FAIL; alpha −7.21%, p 0.7292 → signed criterion False; DSR p 0.9783, 6 trials). Elevated cost sweep stable NOT SUPPORTED.
- `git diff --check`: clean. `git status`: only the 1 intended file modified, uncommitted (no commits per constraint). `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.

Prior session's assigned task (handoff 328: `test_macd_benchmark_aware_real_triple_aapl_msft_googl.py`) confirmed already complete & green (11 passed) — did not redo it.

## What remains unresolved

- The real-data batch continues. Per handoff 328's UNPATCHED list, remaining unpatched files (lack `_falsification_criteria`):
  test_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py (DONE this session),
  test_rsi_benchmark_aware_real_pair_aapl_googl.py, test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py,
  test_rsi_mean_reversion_benchmark_aware_real_aapl.py, test_simple_momentum_benchmark_aware_real_aapl.py,
  test_sma_crossover_benchmark_aware_real_aapl.py, test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py,
  test_volatility_targeting_benchmark_aware_real_aapl.py, test_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py,
  test_zscore_benchmark_aware_real_triple_aapl_msft_googl.py,
  test_zscore_mean_reversion_benchmark_aware_real_pair_aapl_googl.py,
  test_zscore_mean_reversion_benchmark_aware_real_pair_multi_pair_aapl_googl.py,
  test_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py.
- Already patched (green, do not redo): bollinger triple, cross_sectional triple, donchian triple, dual_momentum triple, ema_cross triple, macd triple, macd aapl, kelly aapl, mean_reversion aapl, simple_momentum triple, zscore_mean_reversion aapl_googl.

## Approaches already failed / avoided (do not repeat)

- Re-doing macd triple / any already-patched file — already green; wasteful.
- Integration guard (real-run alpha<0) on verdict-neutral files — would FAIL; synthetic unit guard used instead.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- Re-opening the 64/64 falsification tally or authoring V65; `QUANT_ALLOW_HELDOUT` stays unset.

## One precise next task

Continue the real-data batch. Next single file:

`test_rsi_benchmark_aware_real_pair_aapl_googl.py`

Prerequisite (do first): run it to capture observed metrics, e.g. from repo root:
```
cd skills/quantitative-backtesting && python3 -c "import contextlib,io,sys,tempfile; from pathlib import Path; import pandas as pd; sys.path.insert(0,'scripts'); sys.path.insert(0,'examples'); from rsi_hypothesis import N_TRIALS, run_benchmark_aware_hypothesis_test; SRC=Path('assets/example_data/real_market_data'); frames=[pd.read_csv(SRC/n).assign(symbol=Path(n).stem) for n in ('AAPL.csv','GOOGL.csv')]; d=Path(tempfile.mkdtemp()); pd.concat(frames,ignore_index=True).to_csv(d/'pair.csv',index=False); import json; r=run_benchmark_aware_hypothesis_test(d/'pair.csv', benchmark_path='GOOGL.csv', n_trials=N_TRIALS); print(json.dumps(r['observed'], indent=1)); print('criteria:', r['criteria']); print('verdict:', r['verdict'])"
```
(benchmark = GOOGL per the pair file's convention; confirm the benchmark path the file's `__main__`/helper actually uses before pinning.)

Then apply the session-325 template exactly as in `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py` (add `_falsification_criteria(observed)`, full pinned-metrics test with the captured `EXPECTED` dict at `REL_TOL=1e-3`, consistency assertion, synthetic unit guard, wire into `__main__`). Verify: pytest the file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` green; `__main__` prints OK; `git diff --check` clean; only intended edits. Do not commit unless explicitly asked.

Continue in batches of 3 through the UNPATCHED list above.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally 64/64; no validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged; all regression guards remain green; real data only for evaluations; no profitability claims; no commits unless explicitly asked.

(End of file)
