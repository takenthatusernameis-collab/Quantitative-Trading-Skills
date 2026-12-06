# Handoff — V11 Sector-ETF Cross-Sectional Mean Reversion Evaluated (NOT SUPPORTED)

## What changed
- **V11 evaluation executed**: `skills/quantitative-backtesting/tests/test_walk_forward_sector_etf_cross_sectional_mean_reversion_benchmark_aware.py` now has 4 tests (basic run, **held-out-excluded integrity**, falsification criteria, **metrics-pinned regression guard** added this session on top of the prior agent's committed run/held-out/criteria tests).
- **Held-out exclusion enforced in code** (not docstring-only): `_build_panel` truncates the common index to `< 2024-01-01`; a dedicated test asserts max panel date 2023-12-29 < 2024-01-01, asserts the raw fixture still contains held-out rows (non-vacuous), and asserts the latest OOS window ends before the held-out start.
- **Completion record written**: `V11_COMPLETION_RECORD.md` (verdict table, pinned metrics, limitations, constraints honored).

## What was verified
- `python3 -m pytest tests/test_walk_forward_sector_etf_cross_sectional_mean_reversion_benchmark_aware.py` → **4 passed**.
- Regression guards re-run: **23 passed** across 4 suites (cold-start dilution, panel_warmup default ×2, Protocol C warmup, CPCV cross-family). Shared code untouched.
- `git diff --stat`: only the V11 test file modified + new `V11_COMPLETION_RECORD.md`.

## Evaluation results (V11 Sector-ETF Cross-Sectional Mean Reversion — Protocol C 24/12/12, 3 bps, book pricing, panel_warmup=False, held-out 2024-01-01..2025-12-31 excluded)

| Criterion | Threshold | Result | Status |
|-----------|-----------|--------|--------|
| 1. OOS Sharpe Ratio | > 0 | -0.2405 | **FAIL** |
| 2. Total OOS Return > Benchmark | Strategy > Benchmark | 0.0595 vs 0.6730 | **FAIL** |
| 3. DSR p-value (multiple-testing corrected) | < 0.10 | 0.9625 | **FAIL** |
| 4. Benchmark Alpha p-value | < 0.05 | 0.4212 | **FAIL** |

**Overall verdict: NOT SUPPORTED** (honest, no tuning). n_periods=6, periods_with_position=6, n_trials (DSR)=12, n_observations=1498.

## What remains unresolved
- Held-out evaluation (2024-01-01..2025-12-31) is NOT RUN — only triggered if walk-forward achieves SUPPORTED (it did not).
- No further parameter tuning permitted (grid locked in Section 8).
- This direction (sector ETFs, cross-sectional mean reversion) is falsified.

## Approaches already failed (do not repeat)
- 11 universes/classes now falsified (V1–V11): equities/ETFs/futures/crypto/FX synthetic; real sector ETFs (momentum V6, mean reversion V11); real FX spot; real crypto spot; real commodity ETFs; real futures. Every direction → honest NOT SUPPORTED.
- Do NOT re-test momentum or mean-reversion on any already-tested universe.

## One precise next task (for next agent)
Per the decision rule, create `NEXT_DIRECTION_PREREGISTRATION_V12.md` for a **genuinely distinct direction** (new universe, new hypothesis class, or both) differing on at least one axis from all 11 prior directions. Requirements: real-market fixtures (sha256-pinned provenance), **held-out exclusion enforced in code AND verified by a dedicated test**, exact pre-registered criteria, locked grid before evaluation, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, all regression guards passing. Candidate new axes: real sovereign-bond/interest-rate futures or a broad real equity-index cross-section, paired with a new class (carry/term-structure, low-volatility/defensive, or calendar/seasonal). No evaluation may run until that pre-registration is complete and committed.