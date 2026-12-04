# Handoff — next task: regression re-lock across all `*_benchmark_aware_real_triple*.py` tests

## Baseline verified
- CI workflow updated (`.github/workflows/validate-skills.yml`) to run the two PIT violation test files on every push/PR:
  - `test_walk_forward_pit_violation_real_triple_aapl_msft_googl.py`: 7 passed (3 single-asset + 4 multi-asset panel via per-asset validation).
  - `test_walk_forward_pit_violation_panel_real_triple_aapl_msft_googl.py`: 6 passed (3 signal tests + 3 book-mode tests with `panel_pricing="book"`).
- Both test files verified locally: **13 passed** in ~4.4 s.
- No panel PIT defect found in book mode; the strict gate aborts on look-ahead confined to `generate_target_weights` (test `test_strict_pit_aborts_on_real_book_lookahead_but_not_clean_book`).

## Precise next task
Run a focused regression slice across all 13 `*_benchmark_aware_real_triple*.py` walk-forward tests to re-lock the baseline and confirm no silent drift:
- `test_walk_forward_bollinger_bands_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_cross_sectional_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_donchian_breakout_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_dual_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_kelly_criterion_benchmark_aware_real_triple_aapl_msft_googl.py` (if exists)
- `test_walk_forward_macd_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_rsi_mean_reversion_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_time_series_momentum_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_volatility_targeting_benchmark_aware_real_triple_aapl_msft_googl.py`
- `test_walk_forward_zscore_benchmark_aware_real_triple_aapl_msft_googl.py`

Each should be run individually (not as one pytest invocation) to stay within time budget. Record pass/fail per file and any falsification outcome changes.

## Constraints
- Offline, committed fixtures only (AAPL/MSFT/GOOGL CSVs).
- Do not modify engine unless a demonstrable defect is found.
- Keep changes minimal and focused on the quant research objective.
- Use per-file pytest slices; do not run full quant gate as one invocation (~60+ min).

## What remains unresolved
- `results/` stale omega regeneration: blocked offline (needs never-committed 2515-row AAPL.csv + matplotlib).
- `panel_warmup` default flip: still deferred pending user-approved regression-repin.
- `hmm_regime` (examples/hmm_regime_hypothesis.py): zero walk-forward test coverage.
- Expanded-universe (top 10 names): blocked offline — only AAPL/MSFT/GOOGL committed.

## Approaches already failed / cautions (do not repeat)
- Do NOT run the full quant gate as one pytest invocation — it exceeds the in-session time budget.
- `background_process` uses a separate FS namespace where the repo is NOT visible — run `python3` foreground. Default bash timeout 120 s is too short for some walks; raise it.
- Do NOT commit unless the user explicitly asks.

(End of file)