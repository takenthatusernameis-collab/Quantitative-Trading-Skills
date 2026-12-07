# Handoff — V20 PRE-REGISTERED (Real Futures Time-Series Momentum); Awaiting Execution

## What changed
- **V20 pre-registration authored**: `NEXT_DIRECTION_PREREGISTRATION_V20.md` for time-series (absolute) momentum on committed real US-listed futures universe (14 contracts: ES, NQ, RTY, ZB, ZN, ZF, CL, NG, GC, SI, HG, ZC, ZW, ZS, 6E, 6J, 6B). Protocol C 24/12/12, 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`. Locked grid lookback {63,126,252} (3 trials; `allow_short=False` fixed, monthly rebalance fixed). Held-out 2024-12-30 to 2025-12-30 excluded in code.
- **V19 complete**: Real FX spot TSMOM → NOT SUPPORTED (2/4 criteria passed; DSR p=0.8081, alpha p=0.3147). Program total: 19 universes, 61 evaluations, all NOT SUPPORTED.
- **All 23 regression guards pass** across the 5 suites (cold-start dilution, panel_warmup default ×2, Protocol C warmup true, CPCV cross-family) — baseline green for V20 execution.

## What was verified
- V20 pre-registration follows the V19 template (Sections 0–10) with genuinely distinct universe (real futures vs FX spot/large-cap/commodity ETFs).
- `futures_real` fixtures committed, sha256-pinned in `PROVENANCE_FUTURES_REAL.json` (V10 fixtures, never evaluated); held-out 2024-12-30..2025-12-30 clean.
- All 23 regression guard tests pass (4+3+3+5+8).

## What remains unresolved
- **V20 not yet executed** — next agent must implement `test_walk_forward_tsmom_benchmark_aware_futures_real.py` and run the walk-forward evaluation.
- Held-out (2024-12-30..2025-12-30) not run for any class (none achieved SUPPORTED); remains clean.

## Approaches already failed (do not repeat)
- 19 universes/classes falsified (V1–V19), 61 evaluations, all honest NOT SUPPORTED.
- **Do NOT re-test:** any V1–V19 universe/class pair; in particular (real futures, any class) is open but (real FX spot, TSMOM) closed in V19, (real large-cap, any of 6 classes) closed in V13–V18, (real commodity ETFs, TSMOM) closed in V9.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.

## One precise next task (for next agent)
**Execute V20 pre-registration:** Implement `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_futures_real.py` mirroring the V19 FX real TSMOM test structure:
1. `_build_panel`: load the 17 `futures_real/` CSVs, enforce held-out `< 2024-12-30` in code (non-vacuous: raw fixtures contain held-out rows).
2. Equal-weight buy-and-hold benchmark of all 17 futures contracts from the same held-out-excluded panel.
3. `build_strategy("time_series_momentum", json.dumps(params))` factory (builder already registered; defaults `lookback=252`, `allow_short=False`).
4. `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip (commission 0.0002 + slippage 0.0001), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
5. Locked grid (Section 8): `lookback ∈ {63, 126, 252}`, `allow_short=False`, monthly rebalance (3 trials for DSR).
6. Four tests: basic run, held-out exclusion, falsification criteria, metrics-pinned regression guard (`_EXPECTED` from first run).
7. Run the walk-forward, produce the verdict table (all 4 criteria; SUPPORTED only if all pass), pin `_EXPECTED`.
8. Confirm all 23 regression guards still pass.
9. Held-out evaluation ONLY if SUPPORTED (not expected; do not run otherwise).

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024-12-30..2025-12-30 (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V19 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).

(End of file - total 51 lines)