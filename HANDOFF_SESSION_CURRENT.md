# Handoff — V23 EXECUTED (Real Futures Cross-Sectional Momentum); NOT SUPPORTED

## What changed
- **V23 pre-registered** in `NEXT_DIRECTION_PREREGISTRATION_V23.md` (Sections 0–10, grid locked): real US-listed futures universe (17 committed contracts in `futures_real/` with `PROVENANCE_FUTURES_REAL.json`) + cross-sectional (relative) momentum hypothesis class.
- **V23 executed and verified**: `tests/test_walk_forward_csm_benchmark_aware_futures_real.py` implemented mirroring V20/V22 cadence (`_build_panel` with held-out filter `< 2024-12-30`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 3 bps round-trip = 2 bps commission + 1 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `top_quantile=0.4`, `bottom_quantile=0.2` fixed), `_EXPECTED` pinned from the first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (2/4 criteria: OOS Sharpe 0.1779 > 0 PASS; Total OOS Return 0.1824 vs Benchmark 0.1512 PASS; DSR p=0.9905 FAIL; Alpha p=0.2074 FAIL).
- `_EXPECTED` pinned (oos_sharpe 0.17788731613989264, total_oos_return 0.18237733753609175, benchmark_total_return 0.15119185506369104, DSR p 0.9905197765530072, alpha p 0.2074235539212732, n_periods 5, n_trials 10).
- **Program total:** 23 universes/classes evaluated, all honest NOT SUPPORTED (V1–V23).
- `cross_sectional_momentum` and `time_series_momentum` both confirmed registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).

## What was verified
- V23 mirrors V20/V22 structure: held-out filter `< 2024-12-30` enforced in code and verified non-vacuous (raw ES.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=10).
- **Regression guards green:** panel_warmup default locked (3/3), Protocol C warmup-true regression (5/5). V23's own `metrics_pinned` guard passes.

## What remains unresolved
- **V24 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-12-30..2025-12-30 for futures; 2024-01-01..2025-12-31 for index ETFs) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V23 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 23 universes/classes falsified (V1–V23), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V23 universe/class pair. In particular: (real futures, TSMOM) closed V20; **(real futures, CSM) now closed V23**; (real index ETFs, CSM) closed V21; (real index ETFs, TSMOM) closed V22; (real FX spot, TSMOM) closed V19; (real large-cap single-name, any of 6 classes) closed V13–V18; (real commodity ETFs, TSMOM) closed V9.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V24 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V24.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V20/V22/V23 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidates (both use committed real fixtures, both not yet closed, distinct on hypothesis axis from their TSMOM counterparts):
   - **real FX spot + cross-sectional momentum** on committed `fx_real/` fixtures (PROVENANCE_FX_REAL.json) — distinct from V19 (real FX spot + TSMOM).
   - **real commodity ETFs + cross-sectional momentum** on committed `commodity_real/` fixtures (PROVENANCE_COMMODITY_REAL.json) — distinct from V9 (real commodity ETFs + TSMOM).
   Confirm the chosen pair does not re-test any closed V1–V23 pair before finalizing.
3. Implement test mirroring V20/V22/V23 (`_build_panel` with held-out filter, equal-weight benchmark, Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V23 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V20/V22/V23 pattern).

(End of file)
