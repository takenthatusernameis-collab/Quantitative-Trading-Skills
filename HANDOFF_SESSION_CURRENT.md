# Handoff — V24 EXECUTED (Real FX Spot Cross-Sectional Momentum); NOT SUPPORTED

## What changed
- **V24 pre-registered** in `NEXT_DIRECTION_PREREGISTRATION_V24.md` (Sections 0–10, grid locked): real US-listed FX spot universe (10 committed contracts in `fx_real/` with `PROVENANCE_FX_REAL.json`) + cross-sectional (relative-strength) momentum hypothesis class.
- **V24 executed and verified**: `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_fx_real.py` implemented mirroring V20/V22/V23 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 1 bps round-trip = 0.5 bps commission + 0.5 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `top_quantile=0.4`, `bottom_quantile=0.2` fixed), `_EXPECTED` pinned from the first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe -0.9803 FAIL; Total OOS Return -0.0207 vs Benchmark 0.0342 FAIL; DSR p=0.99998 FAIL; Alpha p=0.7191 FAIL).
- `_EXPECTED` pinned (oos_sharpe -0.9803192283950722, total_oos_return -0.020748584075769738, benchmark_total_return 0.034236449534877256, DSR p 0.9999808425568761, alpha p 0.7190666318571726, n_periods 6, n_trials 18).
- **Program total:** 24 universes/classes evaluated, all honest NOT SUPPORTED (V1–V24).
- `cross_sectional_momentum` and `time_series_momentum` both confirmed registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).

## What was verified
- V24 mirrors V20/V22/V23 structure: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw EURUSD.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=18).
- **Regression guards green:** panel_warmup default locked (3/3), panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5). V24's own `metrics_pinned` guard passes.
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V24.md` and `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_fx_real.py`.

## What remains unresolved
- **V25 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-01-01..2025-12-31 for FX; 2024-12-30..2025-12-30 for futures; 2024-01-01..2025-12-31 for index ETFs) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V24 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 24 universes/classes falsified (V1–V24), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V24 universe/class pair. In particular: (real FX spot, CSM) now closed V24; (real FX spot, TSMOM) closed V19; (real FX spot, Carry+Mean-Reversion) closed V7; (real futures, CSM) closed V23; (real futures, TSMOM) closed V20; (real index ETFs, CSM) closed V21; (real index ETFs, TSMOM) closed V22; (real large-cap single-name, any of 6 classes) closed V13–V18; (real commodity ETFs, TSMOM) closed V9; (real commodity ETFs, CSM) — NOT YET CLOSED (candidate for V25); (real FX spot, CSM) — CLOSED V24.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V25 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V25.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V20/V22/V23/V24 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidates (both use committed real fixtures, both not yet closed, distinct on hypothesis axis from their TSMOM counterparts):
   - **real commodity ETFs + cross-sectional momentum** on committed `commodity_real/` fixtures (PROVENANCE_COMMODITY_REAL.json) — distinct from V9 (real commodity ETFs + TSMOM).
   Confirm the chosen pair does not re-test any closed V1–V24 pair before finalizing.
3. Implement test mirroring V20/V22/V23/V24 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V24 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V20/V22/V23/V24 pattern).

(End of file)
