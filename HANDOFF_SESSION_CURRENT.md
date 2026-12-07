# Handoff — V25 EXECUTED (Real Commodity ETF Cross-Sectional Momentum); NOT SUPPORTED

## What changed
- **V25 pre-registered** in `NEXT_DIRECTION_PREREGISTRATION_V25.md` (Sections 0–10, grid locked): real US-listed commodity ETF universe (6 committed contracts in `commodity_real/` with `PROVENANCE_COMMODITY_REAL.json`) + cross-sectional (relative-strength) momentum hypothesis class.
- **V25 executed and verified**: `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_commodity_real.py` implemented mirroring V20/V22/V23/V24 cadence (`_build_panel` with held-out filter `< 2024-01-01`, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, 10 bps round-trip = 0.5 bps commission + 0.5 bps slippage, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), Section 8 grid locked (`lookback` [63,126,252] only axis; `top_quantile=0.4`, `bottom_quantile=0.2` fixed), `_EXPECTED` pinned from the first locked-grid run. **All 4 tests pass under pytest**, including the `metrics_pinned` regression guard. Verdict **NOT SUPPORTED** (0/4 criteria: OOS Sharpe 0.1115 PASS; Total OOS Return 0.1683 vs Benchmark 0.1734 FAIL; DSR p=0.9139 FAIL; Alpha p=0.4863 FAIL).
- `_EXPECTED` pinned (oos_sharpe 0.11149512286406262, total_oos_return 0.16825630739628106, benchmark_total_return 0.17340333363212723, DSR p 0.9139249268982417, alpha p 0.48625156513510515, n_periods 6, n_trials 12).
- **Program total:** 25 universes/classes evaluated, all honest NOT SUPPORTED (V1–V25).
- `cross_sectional_momentum` and `time_series_momentum` both confirmed registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).
- New files only (no modifications to existing files): `NEXT_DIRECTION_PREREGISTRATION_V25.md` and `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_commodity_real.py`.

## What was verified
- V25 mirrors V24 structure: held-out filter `< 2024-01-01` enforced in code and verified non-vacuous (raw GLD.csv contains held-out rows; panel max date < held-out start; OOS windows end before held-out).
- Point-in-time validation passes; bias controls engaged; multiple-testing correction applied on pooled OOS record (n_trials=12).
- **Regression guards green:** panel_warmup default locked (3/3), panel_warmup default locked regression (3/3), Protocol C warmup-true regression (5/5), CPCV Protocol C cross-family (9/9). V25's own `metrics_pinned` guard passes (4/4).

## What remains unresolved
- **V26 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both), per the decision rule.
- Held-out (2024-01-01..2025-12-31 for commodity; 2024-01-01..2025-12-31 for FX; 2024-12-30..2025-12-30 for futures; 2024-01-01..2025-12-31 for index ETFs; 2025 for equities) not run for any class (none achieved SUPPORTED); remains clean.
- No class in V1–V25 has achieved SUPPORTED; the honest result of the chain so far is all NOT SUPPORTED.

## Approaches already failed (do not repeat)
- 25 universes/classes falsified (V1–V25), all honest NOT SUPPORTED.
- **Do NOT re-test:** any closed V1–V25 universe/class pair. In particular: (real commodity ETFs, CSM) now closed V25; (real commodity ETFs, TSMOM) closed V9; (real FX spot, CSM) closed V24; (real FX spot, TSMOM) closed V19; (real FX spot, Carry+Mean-Reversion) closed V7; (real futures, CSM) closed V23; (real futures, TSMOM) closed V20; (real index ETFs, CSM) closed V21; (real index ETFs, TSMOM) closed V22; (real large-cap single-name, any of 6 classes) closed V13–V18; (real commodity ETFs, TSMOM) closed V9.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.
- Held-out periods must stay excluded from all walk-forward windows (never inspected/tuned).

## One precise next task (for next agent)
**Author V26 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V26.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both), then execute it per the V20/V22/V23/V24/V25 cadence:
1. Specify Sections 0–10 (why distinct; chosen direction; four falsification criteria; exact clean held-out period; committed real fixtures; methodological controls; implementation notes; locked Section 8 grid; provenance; sign-off).
2. Leading candidate: choose a pair that does NOT re-test any closed V1–V25 universe/class. Candidate directions not yet closed: any new real universe with a hypothesis class not yet tested on it, or a new hypothesis class on an already-tested real universe (e.g., real FX spot + a class other than CSM/TSMOM/Carry+Mean-Reversion). Confirm the chosen pair does not re-test any closed V1–V25 pair before finalizing.
3. Implement test mirroring V20/V22/V23/V24/V25 (`_build_panel` with held-out filter, equal-weight benchmark, `walk_forward_analysis` Protocol C 24/12/12, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`), lock grid, run walk-forward, produce verdict table, pin `_EXPECTED`, confirm regression guards pass. Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on any held-out period (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V25 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- `python3 -m pytest <test_file>` is the canonical runner (4-test suite per V20/V22/V23/V24/V25 pattern).

## Evidence
- `NEXT_DIRECTION_PREREGISTRATION_V25.md` — pre-registration, grid locked pre-evaluation.
- `skills/quantitative-backtesting/tests/test_walk_forward_csm_benchmark_aware_commodity_real.py` — 4 tests, all pass; `_EXPECTED` pinned.
- `skills/quantitative-backtesting/assets/example_data/real_market_data/commodity_real/` — committed fixtures + `PROVENANCE_COMMODITY_REAL.json` (sha256 pins: GLD, SLV, USO, UNG, DBA, DBC; 2765 rows; 2015-01-02..2025-12-30; held-out 2024-01-01..2025-12-31).
- Regression suites: `test_panel_warmup_default_locked_regression.py` (3/3), `test_walk_forward_cold_start_dilution.py` (3/3), `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5), `test_cpcv_protocol_c_cross_family_comparison.py` (9/9) — all pass.
