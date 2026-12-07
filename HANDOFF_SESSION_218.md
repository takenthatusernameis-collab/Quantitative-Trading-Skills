# Handoff — Session 218: Executed V17 (real large-cap single-name equity, volatility-managed time-series momentum); V17 CLOSED NOT SUPPORTED

## Prior assignment executed

The pending high-value task from `NEXT_DIRECTION_PREREGISTRATION_V17.md` / `V16_COMPLETION_RECORD.md`: the 16-universe chain was closed (16/16 NOT SUPPORTED); V17 pre-registration existed (volatility-managed time-series momentum on the committed real large-cap single-name universe) but was not executed.

I executed **V17: volatility-managed time-series momentum (absolute momentum with vol targeting) on the real US large-cap single-name equity universe** (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD). New hypothesis class (time-series momentum + vol scaling) vs V16's unscaled TSMOM and V13/V14/V15's cross-sectional classes; same committed real universe, no new fetch.

## What changed (3 files, additive only — no existing evaluation logic modified)

1. `skills/quantitative-backtesting/scripts/strategy_builder.py` — added `VolatilityManagedMomentumStrategy` (long when trailing N-day return > 0, flat when < 0; per-name position scaled by inverse trailing realized volatility, target_vol=0.15 capped at 2x; long/flat `allow_short=False`); registered in `STRATEGY_REGISTRY` and `get_strategy_defaults`. +104 lines, new class only.
2. `skills/quantitative-backtesting/tests/test_walk_forward_largecap_single_name_volatility_managed_momentum_benchmark_aware.py` — new benchmark-aware walk-forward test. Held-out exclusion enforced in code via `HELD_OUT_START = 2024-01-01` filtered in `_build_panel()`; benchmark from same held-out-excluded panel. Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`. Grid locked: `lookback ∈ {63, 126, 252}`, `vol_lookback ∈ {20, 63}` (6 trials/period, n_trials=24). `_EXPECTED` pinned from first run.
3. `V17_COMPLETION_RECORD.md` — new completion record (V16 template): verdict table, evidence, limitations, next task.

## What was actually verified (evidence)

- `python3 skills/quantitative-backtesting/tests/test_walk_forward_largecap_single_name_volatility_managed_momentum_benchmark_aware.py` → exit 0, "ALL ... NOT SUPPORTED" (4/4 tests). Corrected table:
  - Vol-Managed Time-Series Momentum: OOS Sharpe **+0.9460**, OOS Return **+6.5862**, BM Return **+1.5574**, DSR p **0.2660**, Alpha p **0.1353** → C1 PASS, C2 PASS, C3 FAIL, C4 FAIL → **NOT SUPPORTED** (2/4 criteria failed).
- `pytest test_walk_forward_largecap_single_name_volatility_managed_momentum_benchmark_aware.py` → **4 passed** (18.67s).
- Held-out exclusion confirmed: panel max 2023-12-29; raw fixtures contain held-out rows but code filter drops them (non-vacuous test).
- Regression guards (direct `pytest`, offline): **23/23 pass** across the 5 suites (4+3+3+5+8) in ~3m26s.
- `git status --short`: only `strategy_builder.py` modified (+104 lines, new class + 2 registry entries) plus 2 new files. No published numbers or production logic changed; `panel_warmup` default NOT flipped.

## What remains unresolved

- Held-out 2024-2025 evaluation **not run** (correct: no class SUPPORTED in walk-forward). It remains clean.
- Program total now **17 universes, 56 evaluations, 17/17 NOT SUPPORTED** (16 prior + V17 large-cap single-name vol-managed time-series momentum).
- Known limitation (documented): vol targeting reduced vol (0.54 vs V16's 0.88) and beta (1.08 vs V16's 1.83) but did not produce significant alpha; both V16 and V17 fail DSR and alpha significance.

## Approaches already tried / failed

- None this session; V17 test implemented correctly on the first attempt by adapting the V16 pattern to the vol-managed class with a new builder. The only adjustment was pinning `_EXPECTED` after the first deterministic run.

## One precise next task (for the next agent)

Per `FALSIFICATION_CHAIN_COMPLETE_V3.md` §12 and `V17_COMPLETION_RECORD.md` §10: the 17-universe chain is closed (17/17 NOT SUPPORTED). Do **not** re-open any tested universe/class pair — in particular (large-cap single-name, vol-managed time-series momentum) is now closed.
A continuation requires a **fresh pre-registration (V18)** for a genuinely distinct direction (new universe/class pair) differing on at least one axis from all 17 prior directions, with real-market provenance, an excluded held-out that is **enforced in code and verified**, locked criteria/grid, appropriate costs, `panel_warmup=False`, honest NOT SUPPORTED, and all 23 regression guards green before any evaluation.
Concrete candidates (from `V17_COMPLETION_RECORD.md` §10):
- Time-series momentum on a new real universe (global equity index futures / real commodity futures) with a fresh fetch — distinct universe, same class.
- Dual momentum or cross-sectional carry on the large-cap single-name universe — same universe, distinct class.
- A different real asset class (e.g., real corporate bond ETFs, real FX spot) with a distinct hypothesis class.

## Constraints for the next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except`, CLI validation, cost/multiplicity criteria, or the held-out exclusion.
- Do not flip `panel_warmup=True` by default.
- Run foreground with `python3`; numpy/pandas/scipy/matplotlib are already installed (numpy 2.5.5, pandas 3.1.2, python 3.14).
- All 5 regression guard suites (23 tests) must continue to pass. Note: `test_panel_warmup_default_locked_regression.py`, `test_protocol_c_24_12_12_warmup_true_regression.py`, and `test_cpcv_protocol_c_cross_family_comparison.py` each take 1–3 minutes; use a generous timeout (>300s) when running them.

(End of file)
