# Handoff — Session — panel-warmup on time_series_momentum (bisect config) verified; NOT SUPPORTED holds

## Prior assignment executed

Verified the `--panel-warmup` effect on **time_series_momentum** using the bisect configuration (train 12/test 6/step 6, impact-coefficient 1.0, initial capital $100K, book pricing, commission 2bps/slippage 1bps, adv-window 20, deflate, param grid lookback [20,60,120] × allow_short [true,false], 9 OOS periods). Both runs exit 0; outputs written to `/tmp` only; working tree clean; no code/test/pinned-number changes.

### Exact numbers (`walk_forward_summary.json` → `summary`)

| | `--panel-warmup` | no flag |
|---|---:|---:|
| `summary.panel_warmup` | True | False |
| `summary.panel_pricing` | book | book |
| OOS Return | +162.91% (1.629071) | +77.20% (0.771991) |
| OOS Sharpe | 0.635998 | 1.088321 |
| OOS Volatility | 0.605555 | 0.211180 |
| Deflated Sharpe ratio | 0.032315 | 0.261657 |
| Deflated Sharpe p-value | 0.967685 | 0.738343 |
| n_trials / n_observations | 54 / 1110 | 52 / 634 |
| min detectable Sharpe | 2.1594 | 2.3698 |

No-warmup numbers exactly reproduce the coeff-1.0 baseline from HANDOFF_SESSION_CURRENT.md prior table (return +77.20%, Sharpe 1.0883, DSR 0.2617, p 0.7383) — run-to-run reproducibility confirmed.

### Checklist (all met)
1. `summary.panel_warmup` True/False recorded correctly.
2. `summary.panel_pricing` == book in both.
3. Warm vs cold differs materially: Sharpe 0.6360 vs 1.0883 (Δ −0.4523), DSR 0.0323 vs 0.2617, test observations 1110 vs 634 (warmup prepends train window, adding early-window bars with defined signals). Direction for TSMOM is adverse vs cross_sectional_momentum (warmup Sharpe worse there it improved) — strategy-dependent, not a code defect.
4. DSR p > 0.10 in both (0.9677, 0.7383) → verdict **NOT SUPPORTED** unchanged; warmup does not flip the conclusion.

## What changed
- No source/test/committed-results changes. New artifacts: `/tmp/tsmom_pw_warmup/` and `/tmp/tsmom_pw_nowarmup/` (outside repo).
- `git status` clean.

## Verified
- Both `python3 scripts/walk_forward.py walk-forward` runs exit 0, offline, committed fixtures only (from `skills/quantitative-backtesting/`).
- DSR non-significant at impact-coefficient 1.0 both with and without warmup.
- Reproducibility: no-warmup run matches prior pinned baseline exactly.

## What remains unresolved
- `results/` stale omega (1.3748) — BLOCKED offline (needs never-committed 2515-row AAPL.csv + matplotlib). Do NOT retry offline.
- `walk_forward.py:970` warmup-restart asymmetry flagged as a real methodological concern but deferred (large/risky; changes every published number, breaks pinned tests) pending a dedicated repin session.
- `pytest`/`matplotlib` absent on PATH (environment only); direct `python3 <file>` is the working convention.

## Approaches already failed / cautions (do not repeat)
- `--max-impact 0.0005` never binds at these capital levels; capital scaling alone does not charge impact.
- `--regime-impact-coefficients` changes capacity measurement only, not returns.
- `background_process` runs in a separate FS namespace — use foreground `python3`.
- Do not commit unless explicitly asked. No profitability claim (all DSR p > 0.10).
- Do NOT make `panel_warmup=True` the default without a full regression-repin plan.

## One precise next task for the next agent

Run broader walk-forward regression coverage directly with `python3` (offline, committed fixtures) and confirm no regressions / no cell flips to SUPPORTED:

From `skills/quantitative-backtesting/`, run each file directly (not pytest):

1. `python3 tests/test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py`
2. `python3 tests/test_walk_forward_cross_sectional_momentum_real_triple.py`
3. `python3 tests/test_walk_forward_time_series_momentum_real_triple.py`
4. `python3 tests/test_walk_forward_dual_momentum_real_triple_aapl_msft_googl.py`
5. `python3 tests/test_walk_forward_zscore_multi_pair_real_triple.py`

Confirm: each file runs to completion, every module-level test prints PASS, exit code 0, every recorded verdict remains NOT SUPPORTED (no cell flips to SUPPORTED). Report exact pass counts per file. Constraints: no modifications to tests/fixtures/engine, no commit, outputs may go to repo test_output dir (already gitignored/empty) or /tmp.
