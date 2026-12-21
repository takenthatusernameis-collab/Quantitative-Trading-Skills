# Handoff — Session 328: benchmark-aware real-data batch complete (bollinger triple + cross_sectional triple + donchian triple; all 3 at session-325 template, 17 passed)

## What changed

Executed the task assigned in `HANDOFF_SESSION_NEXT.md` (session 327): the benchmark-aware real-data batch's next 3 files — `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`, `test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py`.

- `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py` — ALREADY at the session-325 template (signed `_benchmark_alpha_criterion_passes`, `_falsification_criteria`, consistency assertion, full pinned-metrics test, synthetic unit guard, `__main__` wiring). Verified green.
- `test_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py` — ALREADY at the session-325 template. Verified green.
- `test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` — was on an older template (had `ALPHA_PVALUE_THRESHOLD` + `_benchmark_alpha_criterion_passes` + unit guard, but MISSING `_falsification_criteria(observed)`, the criteria-consistency assertion, and the full pinned-metrics `EXPECTED` test). Brought to the session-325 template:
  - Added `_falsification_criteria(observed)` (4 pre-registered keys preserved: oos_sharpe_gt_zero, oos_total_return_gt_benchmark, deflated_sharpe_pvalue_lt_0.10, benchmark_alpha_pvalue_lt_0.05 via the SIGNED helper).
  - Added `test_benchmark_aware_metrics_pinned_on_triple_real_window` (verdict pinned NOT SUPPORTED, expected_criteria all-False, consistency assertion `criteria == _falsification_criteria(observed)`, full `EXPECTED` metrics dict at `REL_TOL=1e-3`, `benchmark_path` check).
  - Wired all 3 tests into `__main__`.

Observed metrics for cross_sectional_momentum on AAPL vs buy-and-hold MSFT (committed fixtures, 3bp round-trip, n_trials=6): sharpe_ratio -0.06086675336851859, total_return 0.010254526660692376, benchmark_total_return 0.1711375869976839, benchmark_alpha +0.021113008107025825 (p 0.8212721599582535, NOT significant → signed criterion correctly False), correlation_with_benchmark -0.10683874181522092, deflated_sharpe_pvalue 0.9748216227579503. Verdict: NOT SUPPORTED (all 4 criteria FAIL).

Only 1 file modified. `git status` clean otherwise; `git diff --check` clean.

## What was actually verified (evidence)

- `pytest` on the 3 target files + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py`: **17 passed** in 31.32s (`-q -p no:cacheprovider --tb=short`, system python3 numpy 2.5.5 / pandas 3.1.2).
- `python3 tests/test_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py` (`__main__`) → prints "OK" (VERDICT: NOT SUPPORTED).
- `git diff --check`: clean. No `results/` writes (tests use tempdirs only). No commits (per constraint).
- `QUANT_ALLOW_HELDOUT` unset (verified). No held-out evaluation. Falsification tally stays 64/64 NOT SUPPORTED; no V65.

## What remains unresolved

- The real-data batch continues. The session-325 template status across non-walk-forward `*_benchmark_aware_real_*.py` files:

  PATCHED (green): bollinger aapl, bollinger triple, cpcv cross_sectional aapl_googl, cross_sectional aapl_googl, cross_sectional triple, donchian aapl, donchian triple, dual_momentum aapl_googl, ema_cross aapl, kelly aapl, macd aapl, zscore_mean_reversion aapl_googl.

  UNPATCHED (need session-325 template + pinned metrics): dual_momentum triple, ema_cross triple, macd triple, mean_reversion aapl, mean_reversion triple, rsi pair aapl_googl, rsi triple, rsi_mean_reversion aapl, simple_momentum aapl, simple_momentum triple, sma_crossover aapl, sma_crossover triple, volatility_targeting aapl, volatility_targeting triple, zscore triple, zscore_mean_reversion pair aapl_googl, zscore_mean_reversion pair_multi_pair aapl_googl, zscore_mean_reversion triple.

- Commodity directional-claim failure from the cross-asset borrow/cost audit remains an open methodological question (do not re-open unless pursuing a new pre-registration).
- `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage (labelled, do not regenerate in place).

## Approaches already failed / avoided (do not repeat)

- Integration guard (real-run alpha<0) on verdict-neutral files — would FAIL; use the synthetic unit guard.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation — not done.
- No commits unless explicitly asked.
- Do not re-open the 64/64 falsification tally or author V65; `QUANT_ALLOW_HELDOUT` stays unset.
- Offline, committed fixtures only; no live network.

## One precise next task

Continue the real-data batch. Next single file:

`test_macd_benchmark_aware_real_triple_aapl_msft_googl.py` (next in the session-327 sequence after ema_cross aapl + kelly aapl, which are already patched).

Prerequisite (do first): run it to capture observed metrics, e.g.

```
cd skills/quantitative-backtesting && python3 -c "import sys,io,contextlib,tempfile,pandas as pd; from pathlib import Path; sys.path.insert(0,'scripts'); sys.path.insert(0,'examples'); from macd_hypothesis import N_TRIALS, run_benchmark_aware_hypothesis_test; SRC=Path('assets/example_data/real_market_data'); frames=[pd.read_csv(SRC/n).assign(symbol=Path(n).stem) for n in ('AAPL.csv','MSFT.csv','GOOGL.csv')]; import tempfile as t; d=Path(t.mkdtemp()); dp=d/'triple.csv'; pd.concat(frames,ignore_index=True).to_csv(dp,index=False); print(run_benchmark_aware_hypothesis_test(dp, benchmark_path='MSFT.csv', n_trials=N_TRIALS)['observed'])"
```

Then apply the session-325 template exactly as in `test_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py` (add `_falsification_criteria(observed)`, full pinned-metrics test with the captured `EXPECTED` dict at `REL_TOL=1e-3`, consistency assertion, synthetic unit guard, wire into `__main__`). Verify: pytest the file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py` green; `__main__` prints OK; `git diff --check` clean; only intended edits. Do not commit unless explicitly asked.

Continue in batches of 3 through the UNPATCHED list above.

Constraints (preserve): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; tally 64/64; no validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged; all regression guards remain green; real data only for evaluations; no profitability claims; no commits unless explicitly asked.

(End of file)
