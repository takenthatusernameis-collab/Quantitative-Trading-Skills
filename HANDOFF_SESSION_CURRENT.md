# Handoff — V19 COMPLETE (Real FX spot time-series momentum → NOT SUPPORTED); Falsification chain at 19/19; V20 pre-registration needed

## What changed
- **V19 executed & committed**: `time_series_momentum` (TSMOM, absolute momentum) on committed real US FX spot universe (AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY). Protocol C 24/12/12, 1 bps round-trip (0.5+0.5 bps), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`. Locked grid lookback {63,126,252} (3 trials; `allow_short=False` fixed, monthly rebalance fixed).
- **Verdict: NOT SUPPORTED** (2/4 criteria passed; DSR p = 0.8081 ≥ 0.10 failed; alpha p = 0.3147 ≥ 0.05 failed). OOS Sharpe +0.3030, total OOS return +0.3946 vs benchmark +0.0342, alpha p = 0.3147.
- **Program total: 19 universes, 61 evaluations, 61/61 NOT SUPPORTED** (all honest, no tuning to force SUPPORT).
- **Authored `V19_COMPLETION_RECORD.md`** (completion record with full metrics, pinned regression guards).
- **Regression guards: 23/23 pass** across the 5 suites (cold-start dilution, panel_warmup default ×2, Protocol C warmup true, CPCV cross-family) in ~2m30s.

## What was verified
- V19 test file `test_walk_forward_tsmom_benchmark_aware_fx_real.py` → exit 0, 4/4 tests, NOT SUPPORTED.
- `_EXPECTED` metrics pinned in V19 test as regression guard.
- Held-out 2024-01-01..2025-12-31 excluded in code, verified by `test_held_out_excluded`.
- All 23 regression guard tests pass (baseline green for V20 execution).

## What remains unresolved
- **V20 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both) per the decision rule.
- Held-out (2024-2025) not run for any class (none achieved SUPPORTED); remains clean.

## Approaches already failed (do not repeat)
- 19 universes/classes falsified (V1–V19), 61 evaluations, all honest NOT SUPPORTED.
- **Do NOT re-test:** any V1–V19 universe/class pair; in particular (real FX spot, Carry+Mean-Reversion) closed in V7, (real FX spot, time-series momentum) closed in V19, and (real large-cap single-name, any of low-vol/mean-reversion/momentum/TSMOM/vol-managed-TSMOM/dual-momentum) closed in V13–V18.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.

## One precise next task (for next agent)
**Pre-register V20:** Author `NEXT_DIRECTION_PREREGISTRATION_V20.md` for a genuinely distinct direction (new universe/class pair differing on at least one axis from all 19 prior directions), with real-market fixtures (fresh fetch or already-committed real fixtures, sha256-pinned), exact criteria, clean held-out period, costs/book pricing/`panel_warmup=False`, honest NOT SUPPORTED over tuned SUPPORT, and all regression guards passing. The pre-registration must follow the template established by V19 (Sections 0–10) and be reviewed before any evaluation runs.

(End of file - total 26 lines)