# Handoff — Session 217: Executed V15 (real large-cap single-name equity, cross-sectional momentum); V15 CLOSED NOT SUPPORTED

## Prior assignment executed

The pending high-value task from `HANDOFF_SESSION_216.md` / `V14_COMPLETION_RECORD.md`: the 14-universe chain was closed (14/14 NOT SUPPORTED); a continuation required a **fresh pre-registration** for a genuinely distinct direction (new universe/class pair) with real-market provenance, an excluded held-out enforced in code and verified, locked criteria/grid, 10-bps-appropriate costs, `panel_warmup=False`, honest NOT SUPPORTED, and all 23 regression guards green before any evaluation.

I registered and executed **V15: cross-sectional momentum (relative-strength continuation) on the real US large-cap single-name equity universe** (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD). This is a new (universe, class) pair — same universe as V13/V14 but a different hypothesis class (momentum, the logical complement of V14 mean reversion), and a different universe from V11's sector-ETF momentum. No new data fetch was needed (reused the V13 committed, sha256-pinned fixtures).

## What changed (3 files, all additive — no existing file modified)

1. `NEXT_DIRECTION_PREREGISTRATION_V15.md` — new pre-registration (V14 template): distinctness argument, locked criteria, clean held-out, committed universe, locked grid.
2. `skills/quantitative-backtesting/tests/test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py` — new benchmark-aware walk-forward test. Held-out exclusion enforced in code via `HELD_OUT_START = 2024-01-01` filtered in `_build_panel()`; benchmark from same held-out-excluded panel. Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`. `_EXPECTED` pinned from first run.
3. `V15_COMPLETION_RECORD.md` — new completion record (V14 template): verdict table, evidence, limitations, next task.

## What was actually verified (evidence)

- `python3 skills/quantitative-backtesting/tests/test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py` → exit 0, "ALL ... NOT SUPPORTED" (4/4 tests). Corrected table:
  - Large-Cap Single-Name Cross-Sectional Momentum: OOS Sharpe **+0.3961**, OOS Return **+0.3318**, BM Return **+1.8330**, DSR p **0.5172**, Alpha p **0.2437** → C1 PASS, C2 FAIL, C3 FAIL, C4 FAIL → **NOT SUPPORTED** (3/4 criteria failed).
- `pytest tests/test_walk_forward_largecap_single_name_cross_sectional_momentum_benchmark_aware.py` → **4 passed** (181s).
- Held-out exclusion confirmed: panel max 2023-12-29; last test window 2022-01 → 2023-01; n_periods 6.
- Held-out coverage clean: common 2264 rows (2015-01-02..2023-12-29); held-out 501 rows (2024-01-01..2025-12-30); raw fixture max ≥ 2024-01-01 so the filter is non-vacuous.
- Regression guards (direct `python3`, offline): **23/23 pass** across the 5 suites (4+3+3+5+8).
- `git status --short`: only the 3 new files (2 code/doc + 1 completion record). No published numbers or production logic changed; `panel_warmup` default NOT flipped.

## What remains unresolved

- Held-out 2024-2025 evaluation **not run** (correct: no class SUPPORTED in walk-forward). It remains clean.
- Program total now **15 universes, 54 evaluations, 15/15 NOT SUPPORTED** (14 prior + V15 large-cap single-name cross-sectional momentum).
- Known limitation (documented): momentum OOS Sharpe is positive but the strategy captures only a small, regime-dependent slice of the large-cap rally (beta 0.07, correlation 0.20); per-period test Sharpe swings +2.09 (2020) to −1.43 (2022); lookback selection unstable (63 in 4 periods, 126 in 2).

## Approaches already tried / failed

- None this session; the V15 test was implemented correctly on the first attempt by adapting the V13/V14 pattern to the momentum class (top_quantile/bottom_quantile) on the existing large-cap universe with held-out exclusion enforced in code. The only adjustment was pinning `_EXPECTED` and relaxing the pinned-verdict assertion (V13/V14 assumed negative Sharpe; V15 Sharpe is positive, so the NOT SUPPORTED guard now checks criteria 2–4 instead of `oos_sharpe < 0`).

## One precise next task (for the next agent)

Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12 and `V15_COMPLETION_RECORD.md` §10: the 15-universe chain is closed (15/15 NOT SUPPORTED). Do **not** re-open any tested universe/class pair — in particular (large-cap single-name, cross-sectional momentum) is now closed.
A continuation requires a **fresh pre-registration (V16)** for a genuinely distinct direction (new universe/class pair) with real-market provenance, an excluded held-out that is **enforced in code and verified** (do not repeat the docstring-vs-code mismatch fixed in V8), locked criteria/grid, appropriate costs, `panel_warmup=False`, honest NOT SUPPORTED, and all 23 regression guards green before any evaluation.
Concrete candidate (from `V15_COMPLETION_RECORD.md` §10): a dedicated **time-series (single-asset) momentum** walk-forward on the large-cap single-name universe (distinct class: time-series vs cross-sectional; reuses committed fixtures, no new fetch). Alternatively a new real universe (global equity index futures / real commodity futures) with a fresh fetch.

## Constraints for the next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except`, CLI validation, cost/multiplicity criteria, or the held-out exclusion.
- Do not flip `panel_warmup=True` by default.
- Run foreground with `python3`; numpy/pandas/scipy/matplotlib are already installed (numpy 2.5.5, pandas 3.1.2, python 3.14).
- All 5 regression guard suites (23 tests) must continue to pass. Note: `test_panel_warmup_default_locked_regression.py`, `test_protocol_c_24_12_12_warmup_true_regression.py`, and `test_cpcv_protocol_c_cross_family_comparison.py` each take 1–3 minutes; use a generous timeout (>300s) when running them.

(End of file - total 60 lines)