# Handoff — V18 COMPLETE (Real FX spot dual momentum → NOT SUPPORTED); Falsification chain at 18/18; V19 pre-registered

## What changed
- **V18 executed & committed** (git HEAD `e4d61cb`): `dual_momentum` (Antonacci) on committed real US large-cap single-name equity universe (AMZN, META, NVDA, TSLA, JPM, JNJ, XOM, PG, UNH, HD). Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`. Locked grid lookback {63,126,252} × top_quantile {0.2, 0.4} (24 trials).
- **Verdict: NOT SUPPORTED** (3/4 criteria passed; DSR p = 0.1480 ≥ 0.10 failed). OOS Sharpe +1.2090, total OOS return +4.5150 vs benchmark +1.8330, alpha p = 0.0128.
- **Program total: 18 universes, 57 evaluations, 57/57 NOT SUPPORTED** (all honest, no tuning to force SUPPORT).
- **Authored `NEXT_DIRECTION_PREREGISTRATION_V19.md`** (pre-registered, awaiting execution): real US FX spot universe (10 pairs, committed `fx_real/` + `PROVENANCE_FX_REAL.json`, V7 fixtures) + time-series (absolute) momentum hypothesis class. Genuinely distinct from all 18 prior directions (V7 tested Carry+Mean-Reversion on real FX, not TSMOM; synthetic FX ≠ real spot).
- **Regression guards: 23/23 pass** across the 5 suites (cold-start dilution, panel_warmup default ×2, Protocol C warmup true, CPCV cross-family) in ~3m26s.

## What was verified
- V18 test file `test_walk_forward_largecap_single_name_dual_momentum_benchmark_aware.py` → exit 0, 4/4 tests, NOT SUPPORTED.
- `_EXPECTED` metrics pinned in V18 test as regression guard.
- Held-out 2024-01-01..2025-12-31 excluded in code, verified by `test_held_out_excluded`.
- All 23 regression guard tests pass (baseline green for V19 execution).

## What remains unresolved
- **V19 not yet executed** — pre-registration written; no evaluation may run until it is reviewed. Next agent implements `test_walk_forward_tsmom_benchmark_aware_fx_real.py`, runs locked-grid walk-forward, produces verdict, pins `_EXPECTED`, confirms guards still pass. Held-out evaluation only if SUPPORTED (not expected).
- Held-out (2024-2025) not run for any class (none achieved SUPPORTED); remains clean.

## Approaches already failed (do not repeat)
- 18 universes/classes falsified (V1–V18), 57 evaluations, all honest NOT SUPPORTED.
- **Do NOT re-test:** any V1–V18 universe/class pair; in particular (real FX spot, Carry+Mean-Reversion) closed in V7, and (real large-cap single-name, any of low-vol/mean-reversion/momentum/TSMOM/vol-managed-TSMOM/dual-momentum) closed in V13–V18.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.

## One precise next task (for next agent)
**Execute V19:** implement the benchmark-aware walk-forward test for time-series momentum on committed real FX spot (`fx_real/`), per `NEXT_DIRECTION_PREREGISTRATION_V19.md` Sections 0–10. Mirror the V18 test structure: `_build_panel` filters `< 2024-01-01`, equal-weight buy-and-hold benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 1 bps round-trip (0.5+0.5), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`, locked grid lookback {63,126,252}, `allow_short=False`, monthly rebalance. Run walk-forward, produce verdict table (all 4 criteria), pin `_EXPECTED`, confirm all 23 regression guards still pass. Held-out evaluation only if SUPPORTED.
