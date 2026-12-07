# Handoff — Next Session: Author V23 Pre-Registration

## State (verified this session)
- V21 (real index ETFs + cross-sectional momentum): **NOT SUPPORTED** (0/4), `_EXPECTED` pinned; `test_walk_forward_csm_benchmark_aware_index_etf_real.py` — 4 tests pass.
- V22 (real index ETFs + time-series momentum): **NOT SUPPORTED** (1/4: OOS Sharpe 0.0623 > 0 passes; return/DSR/alpha fail), `_EXPECTED` pinned; `tests/test_walk_forward_tsmom_benchmark_aware_index_etf_real.py` — **4 tests pass under pytest**.
- Program total: **22 universes/classes, all NOT SUPPORTED** (V1–V22). No class has achieved SUPPORTED.
- `time_series_momentum` confirmed registered in `STRATEGY_REGISTRY`.
- Regression-guard baseline green: panel_warmup default locked (3/3), Protocol C warmup-true regression (5/5).

## One precise next task
**Author V23 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V23.md`)** for a genuinely distinct direction (fresh universe, fresh hypothesis class, or both), per the decision rule and Sections 0–10 template, then execute it per the V21/V22 cadence.

Leading candidate (confirm distinctness before finalizing): **real futures + cross-sectional momentum** on the committed `futures_real` fixtures — same universe as V20 but different hypothesis class (CSM vs TSMOM), distinct on the hypothesis axis. Must not re-test any closed V1–V22 pair.

Execution steps once pre-registered:
- Verify the strategy is registered in `STRATEGY_REGISTRY` (`strategy_builder.py`).
- Implement the benchmark-aware walk-forward test mirroring V21/V22 (`_build_panel` with held-out filter `< HELD_OUT_START`, equal-weight benchmark, Protocol C 24/12/12, 3 bps round-trip, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`).
- Lock Section 8 grid before any run; run walk-forward; produce verdict table; pin `_EXPECTED` from first locked-grid run; confirm all regression guards pass.
- Held-out evaluation only if SUPPORTED.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V22 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).
- Canonical runner: `python3 -m pytest <test_file>` (4-test suite per V21/V22 pattern).

(End of file)
