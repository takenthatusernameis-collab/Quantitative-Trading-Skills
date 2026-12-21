# Handoff — Session 330: rsi pair real benchmark-aware pinned to session-325 template

## What changed

Continued the benchmark-aware real-data batch (session-325 template) on the next genuinely-unpatched file:

- `skills/quantitative-backtesting/tests/test_rsi_benchmark_aware_real_pair_aapl_googl.py`:
  - Added pre-registered thresholds `DSR_PVALUE_THRESHOLD = 0.10`, `ALPHA_PVALUE_THRESHOLD = 0.05`.
  - Added `_benchmark_alpha_criterion_passes(observed)` (signed: alpha > 0 AND p < 0.05).
  - Added `_falsification_criteria(observed)` (4 pre-registered keys: oos_sharpe_gt_zero, oos_total_return_gt_benchmark, deflated_sharpe_pvalue_lt_0.10, benchmark_alpha_pvalue_lt_0.05 via the signed helper).
  - Added criteria-consistency assertion (`criteria == _falsification_criteria(observed)`; `benchmark_alpha_pvalue_lt_0.05 == _benchmark_alpha_criterion_passes(observed)`) in `test_benchmark_metrics_pinned_on_aapl_googl_real_window_rsi_mean_reversion`, plus an all-False `expected_criteria` dict and per-criterion passed checks.
  - Added synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha` and wired it into `__main__`.

No production code, thresholds, pins, fixtures, or CLI defaults changed. Only this 1 file modified (+75 lines).

## What was actually verified (evidence)

- Prerequisite run first (pre-edit): live run reproduced the already-pinned EXPECTED metrics exactly — sharpe -0.2278, total_return -5.62%, benchmark_total_return +17.11%, benchmark_alpha -7.57% (p 0.6722), deflated_sharpe_pvalue 0.9775 (N_TRIALS=5), benchmark = committed MSFT.csv; verdict NOT SUPPORTED, all 4 criteria FAIL. Pinned values are real observed numbers, not invented.
- `python3 tests/test_rsi_benchmark_aware_real_pair_aapl_googl.py` (`__main__`) → prints "OK"; VERDICT: NOT SUPPORTED (unchanged from pre-edit).
- `pytest test_rsi_benchmark_aware_real_pair_aapl_googl.py + test_anti_vacuous_collection_guard.py + test_falsification_chain_inventory_regression.py`: **11 passed** in 4.07s (`-q -p no:cacheprovider --tb=short`, system python3 numpy 2.5.5 / pandas 3.1.2).
- `git diff --check`: clean. `git status`: only the 1 intended file modified, uncommitted (no commits per constraint). `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network.

## What remains unresolved

- The real-data batch continues. Per handoff 329's UNPATCHED list, remaining unpatched files (lack `_falsification_criteria`):
  1. test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py
  2. test_rsi_mean_reversion_benchmark_aware_real_aapl.py
  3. test_simple_momentum_benchmark_aware_real_aapl.py
  4. test_sma_crossover_benchmark_aware_real_aapl.py
  5. test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py
  6. test_volatility_targeting_benchmark_aware_real_aapl.py
  7. test_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py
  8. test_zscore_benchmark_aware_real_triple_aapl_msft_googl.py
  9. test_zscore_mean_reversion_benchmark_aware_real_pair_aapl_googl.py
  10. test_zscore_mean_reversion_benchmark_aware_real_pair_multi_pair_aapl_googl.py
  11. test_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py
- Already patched (green, do not redo): bollinger triple, cross_sectional triple, donchian triple, dual_momentum triple, ema_cross triple, macd triple, macd aapl, kelly aapl, mean_reversion aapl, mean_reversion triple, simple_momentum triple, rsi pair aapl_googl (DONE this session), zscore_mean_reversion aapl_googl.

## Approaches already failed / avoided (do not repeat)

- Re-doing any already-patched file — already green; wasteful.
- Integration guard (real-run alpha<0) on verdict-neutral files — would FAIL; synthetic unit guard used instead.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- Re-opening the 64/64 falsification tally or authoring V65; `QUANT_ALLOW_HELDOUT` stays unset.
- No commits unless explicitly asked.

## One precise next task

Continue the real-data batch. Next single file:

`test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py`

Prerequisite (do first): run it to capture observed metrics, e.g. from repo root:

```
cd skills/quantitative-backtesting && python3 -c "import contextlib,io,sys,tempfile; from pathlib import Path; import pandas as pd; sys.path.insert(0,'scripts'); sys.path.insert(0,'examples'); from rsi_hypothesis import N_TRIALS, run_benchmark_aware_hypothesis_test; SRC=Path('assets/example_data/real_market_data'); frames=[pd.read_csv(SRC/n).assign(symbol=Path(n).stem) for n in ('AAPL.csv','MSFT.csv','GOOGL.csv')]; d=Path(tempfile.mkdtemp()); pd.concat(frames,ignore_index=True).to_csv(d/'triple.csv',index=False); r=run_benchmark_aware_hypothesis_test(d/'triple.csv', benchmark_path='MSFT.csv', n_trials=N_TRIALS); import json; print(json.dumps(r['observed'], indent=1)); print('criteria:', r['criteria']); print('verdict:', r['verdict'])"
```

Then apply the session-325 template exactly as in `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py` (add `_falsification_criteria(observed)`, full pinned-metrics test with the captured `EXPECTED` dict at `REL_TOL=1e-3`, consistency assertion, synthetic unit guard, wire into `__main__`). Verify: pytest the file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` green; `__main__` prints OK; `git diff --check` clean; only intended edits. Do not commit unless explicitly asked.

Continue in batches of 3 through the UNPATCHED list above.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally 64/64; no validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged; all regression guards remain green; real data only for evaluations; no profitability claims; no commits unless explicitly asked.

(End of file)
