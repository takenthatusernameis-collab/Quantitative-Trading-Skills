# Handoff — next agent task: benchmark-aware real-data batch continues (rsi pair aapl_googl DONE in session 330)

## Session 330 result (this session)

`test_rsi_benchmark_aware_real_pair_aapl_googl.py` brought to the session-325 template: thresholds `DSR_PVALUE_THRESHOLD = 0.10` / `ALPHA_PVALUE_THRESHOLD = 0.05`, `_benchmark_alpha_criterion_passes` (signed), `_falsification_criteria`, criteria-consistency assertion, synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha`, `__main__` wiring.

Verified:
- Live run pre-edit reproduced the pinned EXPECTED metrics exactly (sharpe -0.2278, benchmark_alpha -7.57% p 0.6722, verdict NOT SUPPORTED, all 4 criteria FAIL, benchmark = committed MSFT.csv).
- `__main__` prints "OK"; verdict unchanged (NOT SUPPORTED).
- pytest file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py`: **11 passed** in 4.07s.
- `git diff --check` clean; only the 1 intended file modified, uncommitted (+75 lines); `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.

## One precise next task

Continue the real-data batch. Next single file:

`test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py`

Prerequisite (do first): run it to capture observed metrics:

```
cd skills/quantitative-backtesting && python3 -c "import contextlib,io,sys,tempfile; from pathlib import Path; import pandas as pd; sys.path.insert(0,'scripts'); sys.path.insert(0,'examples'); from rsi_hypothesis import N_TRIALS, run_benchmark_aware_hypothesis_test; SRC=Path('assets/example_data/real_market_data'); frames=[pd.read_csv(SRC/n).assign(symbol=Path(n).stem) for n in ('AAPL.csv','MSFT.csv','GOOGL.csv')]; d=Path(tempfile.mkdtemp()); pd.concat(frames,ignore_index=True).to_csv(d/'triple.csv',index=False); r=run_benchmark_aware_hypothesis_test(d/'triple.csv', benchmark_path='MSFT.csv', n_trials=N_TRIALS); import json; print(json.dumps(r['observed'], indent=1)); print('criteria:', r['criteria']); print('verdict:', r['verdict'])"
```

Then apply the session-325 template exactly as in `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py` (add `_falsification_criteria(observed)`, full pinned-metrics test with the captured `EXPECTED` dict at `REL_TOL=1e-3`, consistency assertion, synthetic unit guard, wire into `__main__`). Verify: pytest the file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` green; `__main__` prints OK; `git diff --check` clean; only intended edits. Do not commit unless explicitly asked.

Remaining unpatched after that: rsi_mean_reversion aapl, simple_momentum aapl, sma_crossover aapl, sma_crossover triple, volatility_targeting aapl, volatility_targeting triple, zscore triple, zscore_mean_reversion pair aapl_googl, zscore_mean_reversion pair_multi_pair aapl_googl, zscore_mean_reversion triple.

## Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network
- No V65; falsification tally 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All regression guards remain green; real data only for evaluations; no profitability claims
- No commits unless explicitly asked

(End of file)
