# Handoff — next agent task: finish session-325 template on zscore_mean_reversion files (session 331 DONE)

## Session 331 result (this session)

`test_rsi_benchmark_aware_real_triple_aapl_msft_googl.py` completed and verified.

- Prerequisite run captured observed metrics via the handoff command; they match the pinned `EXPECTED` dict exactly:
  sharpe -0.31749066403329423, total_return -0.05570369996170266, benchmark_total_return 0.1711375869976839,
  benchmark_alpha -0.07675310508834075 (p 0.5958023778108765), correlation 0.37495017998904245,
  deflated_sharpe_pvalue 0.9798395154991554, n_trials 5. All 4 criteria FAIL, verdict NOT SUPPORTED.
- Session-325 template already present: `_benchmark_alpha_criterion_passes` (signed), `_falsification_criteria`,
  criteria-consistency assertion, synthetic unit guard `test_benchmark_alpha_criterion_requires_positive_alpha`,
  `__main__` wiring printing OK. Docstring finding corrected to the verified numbers (-5.57% vs MSFT +17.11%).
- Verified: pytest file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py`:
  **11 passed** in 3.45s (after edit); `__main__` prints OK; `git diff --check` clean; only the 1 intended file
  modified (uncommitted, +docstring fix); `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only.

## One precise next task

Complete the session-325 template on the two zscore_mean_reversion files that still lack it:

1. `test_zscore_mean_reversion_benchmark_aware_real_pair_multi_pair_aapl_googl.py`
2. `test_zscore_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`

Both already have `EXPECTED = {}` and `__main__` but lack `_falsification_criteria` and
`test_benchmark_alpha_criterion_requires_positive_alpha` (confirmed by grep: unit-guard count 0).

For each file, in order:
1. Run the live capture (analogous prerequisite, `benchmark_path='MSFT.csv'`, `n_trials=N_TRIALS`) to verify/adjust
   the pinned `EXPECTED` dict at `REL_TOL=1e-3`.
2. Add `_falsification_criteria(observed)` (4 criteria, signed alpha), the criteria-consistency assertion,
   the synthetic unit guard, and wire all three tests into `__main__` printing OK.
3. Verify: pytest file + `test_anti_vacuous_collection_guard.py` + `test_falsification_chain_inventory_regression.py`
   green; `__main__` prints OK; `git diff --check` clean; only intended edits. Do not commit unless explicitly asked.

After that, audit the rest of the batch (rsi_mean_reversion aapl, simple_momentum aapl, sma_crossover aapl/triple,
volatility_targeting aapl/triple, zscore triple): most already carry the template — confirm each pinned `EXPECTED`
matches a live run, then pytest green.

## Constraints (preserve)

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network
- No V65; falsification tally 64/64 unchanged
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All regression guards remain green; real data only for evaluations; no profitability claims
- No commits unless explicitly asked

(End of file)
