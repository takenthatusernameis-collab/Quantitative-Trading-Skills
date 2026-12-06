# V11 Completion Record — Real-Market Sector-ETF Cross-Sectional Mean Reversion (Closed)

## Status

**CLOSED — honest NOT SUPPORTED for the Sector-ETF Cross-Sectional Mean Reversion (relative-strength reversal) hypothesis class; no held-out run; no further optimization.**

The V11 pre-registered research direction (`NEXT_DIRECTION_PREREGISTRATION_V11.md`) is complete across its full protocol: real-market fixtures already committed with provenance (V6), pre-registration locked, held-out exclusion **enforced in code** and verified, benchmark-aware walk-forward suite executed, and the verdict recorded. Per the decision rule (no class SUPPORTED → no held-out; no post-hoc tuning), the sector-ETF mean-reversion direction is closed.

## Evidence attached

- `NEXT_DIRECTION_PREREGISTRATION_V11.md` — pre-registration: criteria, excluded held-out period (2024-01-01..2025-12-31), universe (9 sector SPDR ETFs), class (cross-sectional mean reversion), locked grid (Section 8: lookback 63/126/252, long_quantile 0.2, short_quantile 0.3, rebalance_freq M → 3 trials/period).
- `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/PROVENANCE_SECTOR_ETF.json` — real Yahoo Finance source, sha256 pins, date range, survivorship handling, held-out documented.
- `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_cross_sectional_mean_reversion_benchmark_aware.py` — the walk-forward test (4 tests: basic run, **held-out-excluded integrity**, falsification criteria, metrics-pinned regression guard).

## Consolidated verdict table

Benchmark-aware walk-forward OOS, Protocol C 24/12/12, 3 bps round-trip (2 bps commission + 1 bps slippage) per notional, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, benchmark = equal-weight buy-and-hold of all 9 sector ETFs (daily rebalanced), held-out 2024-01-01..2025-12-31 **EXCLUDED in code** from all walk-forward windows (panel truncated to `< 2024-01-01`; max loaded date 2023-12-29; raw fixtures confirmed to still contain the held-out rows so the filter is not vacuous).

| # | Criterion (pre-registered, `NEXT_DIRECTION_PREREGISTRATION_V11.md` §2) | Threshold |
|---|---|---|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

**All criteria must pass for SUPPORTED; any failure → honest NOT SUPPORTED.**

| Hypothesis Class | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | C1 Sharpe>0 | C2 Ret>BM | C3 DSR p<0.10 | C4 Alpha p<0.05 | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Sector-ETF Cross-Sectional Mean Reversion | -0.2405 | 0.0595 | 0.6730 | 0.9625 | 0.4212 | FAIL | FAIL | FAIL | FAIL | NOT SUPPORTED |

The class fails all four criteria: the OOS Sharpe is negative (-0.2405), the total OOS return (0.0595) is far below equal-weight buy-and-hold (0.6730), and both multiple-testing (DSR p=0.9625 ≥ 0.10) and benchmark-alpha (α p=0.4212 ≥ 0.05) corrections fail net of 3 bps costs. No class warrants held-out evaluation.

Pinned metrics (regression guard, relative tolerance): oos_volatility 0.03953, benchmark_annualized_return 0.09043, alpha 0.01297, correlation_with_benchmark -0.11586, beta -0.02337, r_squared 0.01342, deflated_sharpe_ratio 0.03746, expected_max_sharpe 0.49586, n_periods 6, periods_with_position 6, n_observations 1498, n_trials 12.

## What was verified (this session)

- `python3 -m pytest tests/test_walk_forward_sector_etf_cross_sectional_mean_reversion_benchmark_aware.py` → **4 passed** (basic run, held-out-excluded, falsification criteria, metrics-pinned).
- Held-out exclusion **enforced in code and verified**: `_build_panel` filters the common index to `< 2024-01-01`; the `*_held_out_excluded` test asserts max panel date 2023-12-29 < 2024-01-01, asserts the raw fixture still contains held-out rows (non-vacuous), and asserts the latest OOS window ends before the held-out start. This avoids the docstring-vs-code mismatch previously fixed in V8.
- Benchmark derived from the same held-out-excluded panel as the strategy (identical date range).
- Regression guards re-run and green: 23 passed across 4 suites (cold-start dilution, panel_warmup default ×2, Protocol C warmup, CPCV cross-family). Shared code untouched; only the new V11 test file changed.
- `git diff --stat`: only the V11 test file modified (added metrics-pinned guard on top of the committed run/held-out/criteria tests).

## Documented limitations

- Prices are Yahoo Finance daily close (no dividend adjustment), consistent with the committed root real-equity and V6 sector-ETF fixtures. Daily frequency (business days).
- Continuous equal-weight benchmark; no dividends. Both strategy and benchmark see the identical held-out-excluded date range.
- Costs: 3 bps round-trip per notional applied per trade (2 bps commission + 1 bps slippage) — the committed real-sector-ETF convention; a pre-registered assumption, not a tuned parameter.
- `panel_warmup=False` default honored (no override).
- n_periods=6 after the held-out exclusion; the OOS record covers 2015-01-02..2023-12-29.
- The single-asset `UserWarning` from `walk_forward.py:884` originates in the point-in-time validation diagnostic path (`generate_signals` on a single-asset slice); the actual book-pricing return path uses full-panel `generate_target_weights`. Benign and identical to V6/V10.

## Conclusion

Sector-ETF Cross-Sectional Mean Reversion (relative-strength reversal) on real-market US sector SPDR ETFs does **not** beat equal-weight buy-and-hold after multiple-testing correction (DSR p≥0.10) and benchmark alpha correction (α p≥0.05), net of 3 bps round-trip costs. The verdict is honest NOT SUPPORTED. Per V11 pre-registration Section 6 step 5: no held-out run, no post-hoc parameter tuning, no further optimization on this universe/class. Direction closed.

## Constraints honored (and to remain honored)

- Held-out (2024-01-01..2025-12-31) evaluation NOT run — no class SUPPORTED in walk-forward.
- Held-out exclusion **enforced in code** (panel truncation) and verified by a dedicated test; not docstring-only.
- `panel_warmup=False` default not flipped; validation and costs not weakened; criteria not changed.
- All regression guards continue to pass (23/23).
- No commit made (working tree left as-is unless explicitly asked).
- Pre-registration grid locked (Section 8) before evaluation; no tuning after seeing results.

## One precise next task (for the next agent)

Per the decision rule (every direction → NOT SUPPORTED; 11 universes/classes now falsified), continuation requires a **fresh pre-registration** (`NEXT_DIRECTION_PREREGISTRATION_V12.md`) for a genuinely distinct direction (new universe, new hypothesis class, or both) differing on at least one axis from all 11 prior directions, with:
- Real-market fixtures with documented provenance (sha256-pinned) and a **held-out exclusion enforced in code and verified by a dedicated test** (do not repeat a docstring-vs-code mismatch).
- Exact pre-registered criteria and a locked grid before any evaluation.
- Costs, book pricing, `panel_warmup=False` default appropriate to the universe.
- Honest NOT SUPPORTED over tuned SUPPORT; all regression guards passing.

Do NOT re-test sector ETFs, real futures, real FX spot, real crypto spot, real commodity ETFs, or time-series/cross-sectional momentum or mean-reversion on those universes. Candidate genuinely-new axes to consider: a different asset universe (e.g., real sovereign-bond / interest-rate futures, or a broad real equity index cross-section) paired with a new hypothesis class (e.g., carry/term-structure, low-volatility/defensive, or calendar/seasonal) not yet tested. No evaluation may run until that pre-registration is complete and committed.