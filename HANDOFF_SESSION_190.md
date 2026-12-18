# Handoff — Session 190 — Impact-as-real-cost Parts (a)+(b) complete; two methodology findings

## Prior assignment executed
Completed the handoff task from `HANDOFF_SESSION_CURRENT.md`: *re-measure capacity with
impact as a REAL cost (not measurement-only) and state whether any strategy's edge
survives realistic impact.* Part (a) (`--max-impact 0.0005`) was already committed by
the prior agent as `7d02e2d`; this session completed **Part (b)**
(`--regime-impact-coefficients`) for all three panel strategies and documented both.

## What changed (all under `skills/quantitative-backtesting/results_capacity_impact_cost/`)
- New `*_regimeimpact/` dirs for cross_sectional_momentum, dual_momentum,
  time_series_momentum (full walk-forward artifacts each).
- `comparison.md`: appended a Part (b) section + two evidence-based methodology findings.
- New `README.md`: method, headline table, conclusions, reproduction, caveats.
- **No code changed. No defaults/pinned tests changed.** `walk_forward.py` untouched.

## Verified (exact, book pricing, triple_panel, 9 OOS periods)
Part (b) results are IDENTICAL to the measurement-only baseline (impact negligible at
coefficient ~1.0 for this liquid universe):
| Strategy | OOS return | OOS Sharpe | DSR (p) | Book capacity | Worst OOS window |
|---|---:|---:|---:|---:|---:|
| cross_sectional_momentum | -1.84% | -1.4631 | 0.0000 (1.0000) | $11,200,065 | $2,983,344 |
| dual_momentum | -3.97% | -0.3519 | 0.0006 (0.9994) | $4,989,708 | $1,761,972 |
| time_series_momentum | +77.20% | +1.0883 | 0.2617 (0.7383) | $3,182,491 | $1,352,134 |
- Tests: `pytest tests/test_panel_reference_pinned.py tests/test_regime_aware_capacity_real_triple_aapl_msft_googl.py tests/test_run_backtest_regime_impact_capacity_forwarding.py tests/test_cross_sectional_momentum_capacity_sensitivity_real_triple_aapl_msft_googl.py tests/test_run_backtest_max_impact_optin_guard.py` → 7 passed.
- `pytest tests/test_walk_forward.py -k "capacity or impact or print"` → 78 passed (warnings pre-existing, symmetric-quantile flat-signal).
- Wiring proven by extreme-coefficient contrast (cross-sectional, base 1.0):
  invalid names `{"bull_low":1000,"bear_high":1000}` → -1.8435% (no-op);
  valid names all-1000 → **-6.9334%** (applied to returns).

## What remains unresolved
- **No real impact cost is incurred** at coefficient ~1.0 here; "does edge survive
  realistic impact?" is NOT answered by a binding cost — impact never binds for this
  high-ADV / $100k setup. (Not a universal claim; a low-ADV/large-capital setup could bind.)
- **No strategy has a confirmed edge** (all DSR p>0.10; below min-detectable/plausibility).
- Finding 2 below is unfixed.

## Approaches already failed / cautions (do not repeat)
- The prior handoff's regime names `bull_low`/`bear_high` are **INVALID** — the detector
  only emits `bull_low_vol`/`bull_high_vol`/`bear_low_vol`/`bear_high_vol`/
  `sideways_*_vol`/`unknown` (`regime_detection.py:202`). Invalid names = silent no-op.
  ALWAYS use `*_vol` names.
- Do NOT use `--impact-coefficients` sweep for capacity (drops capacity fields).
- `--panel-pricing book` required to match baselines and get `capacity_book`.
- `background_process` runs in a separate FS namespace — run foreground `python3`.
- `pytest` IS available now (9.2.0); use `python3 -m pytest` from the skill dir.

## Two methodology findings (detail + evidence in comparison.md)
1. Invalid regime names silently no-op (proven above).
2. **`capacity_book` is NOT regime-aware**: returns path (`book_market_impact_cost`,
   `walk_forward.py:3736-3750`) gets `regime_impact_coefficients`, but `capacity_book`
   comes from `_window_book_capacity` (`walk_forward.py:1234-1243`) →
   `utils.book_capacity_estimate`, which only takes a FLAT coefficient. So `capacity_book`
   stays $11.2M even at all-regimes-1000. Real inconsistency; left unfixed (changes a
   published/pinned number).

## One precise next task for the next agent
**Make `capacity_book` regime-aware and repin, in a dedicated session.** Concretely:
thread `regime_impact_coefficients` (and `regimes`) through
`_window_book_capacity` → `utils.book_capacity_estimate` so the book capacity uses the
same ADV-weighted effective coefficient as the returns path; add/extend a focused test
(e.g. `test_regime_aware_capacity_real_triple_aapl_msft_googl.py`) asserting that an
all-regimes-high coefficient LOWERS `capacity_book` (currently it does not). Because this
changes the published `capacity_book` for any regime-impact run, first enumerate which
committed `results*/` and pinned tests reference `capacity_book`, repin them
(`scripts/regenerate_pins.py`), and keep all non-regime baselines byte-identical
(regime-impact is opt-in, so default runs must not move). Evidence:
`results_capacity_impact_cost/comparison.md` (Finding 2) and
`results_capacity_impact_cost/README.md`. Constraints: do not change defaults; keep a
clean tree; commit only if the user asks.

## Working tree
Uncommitted (per no-commit-without-request rule): modified
`results_capacity_impact_cost/comparison.md`; new `README.md` and three `*_regimeimpact/`
dirs. No secrets/caches. Next agent: inspect `git status` before checkpointing. [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
 [STALE — TSMOM figures pre-normalization; see REGENERATION_PLAN.md]
