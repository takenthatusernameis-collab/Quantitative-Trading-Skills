# Handoff — V22 EXECUTED (Real Index ETF Time-Series Momentum); NOT SUPPORTED

## What changed
- **V21 executed and verified** (index ETFs + cross-sectional momentum): `test_walk_forward_csm_benchmark_aware_index_etf_real.py` runs, `_EXPECTED` pinned from the first locked-grid run, verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.9557, DSR p=0.9997, alpha p=0.5506).
- **V22 executed and verified** (index ETFs + time-series momentum): `NEXT_DIRECTION_PREREGISTRATION_V22.md` authored (pre-registration, Sections 0–10, grid locked) and `tests/test_walk_forward_tsmom_benchmark_aware_index_etf_real.py` implemented mirroring V21. All **4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (1/4 criteria: OOS Sharpe 0.0623 > 0 PASS; Total OOS Return -0.4723 vs Benchmark 0.3261 FAIL; DSR p=0.8661 FAIL; Alpha p=0.6899 FAIL).
- `_EXPECTED` pinned from the first locked-grid run (oos_sharpe 0.0623, total_oos_return -0.4723, benchmark_total_return 0.3261, DSR p 0.8661, alpha p 0.6899, n_periods 6, n_trials 12).
- **Program total:** 22 universes/classes evaluated, all honest NOT SUPPORTED (V1–V22).
- `cross_sectional_momentum` and `time_series_momentum` both confirmed registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).

## What was verified
- V22 mirrors V21 structure: `_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip (0.0002 commission + 0.0001 slippage), book pricing, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
- Held-out exclusion enforced in code and verified non-vacuous (raw fixtures contain held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record.
- **Regression guards green:** panel_warmup default locked (3/3), Protocol C warmup-true regression (5/5). V22's own `metrics_pinned` guard passes.

## What remains unresolved
- **V23 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-01-01..2025-12-31 for index ETFs; 2024-12-30..2025-12-30 for futures) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V22 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 22 universes/classes falsified (V1–V22), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V22 universe/class pair. In particular: (real futures, TSMOM) closed V20; (real futures, CSM) NOT yet closed — distinct from V20, eligible for V23. (real index ETFs, CSM) closed V21. (real index ETFs, TSMOM) closed V22. (real FX spot, TSMOM) closed V19. (real large-cap single-name, any of 6 classes) closed V13–V18. (real commodity ETFs, TSMOM) closed V9.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V23 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V23.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V21/V22 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate: **real futures + cross-sectional momentum** on the committed `futures_real` fixtures (17 contracts) — same universe as V20 but different hypothesis class (CSM vs TSMOM), hence distinct on the hypothesis axis. Confirm it does not re-test any closed pair before finalizing.
3. Implement `test_walk_forward_tsmom_benchmark_aware_index_etf_real.py`-style test mirroring V21/V22 (`_build_panel` with held-out filter, equal-weight benchmark, Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock the grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V22 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V21/V22 pattern).

(End of file)
