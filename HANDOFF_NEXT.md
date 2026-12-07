# Handoff — Next Session: Execute V20 (Real Futures + Time-Series Momentum)

## One precise next task

**Execute V20 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V20.md`): time-series (absolute) momentum on committed real US-listed futures.**

1. Implement `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_futures_real.py` mirroring the V19 FX real TSMOM test structure:
   - `_build_panel`: load the 17 `futures_real/` CSVs, enforce held-out `< 2024-12-30` in code (non-vacuous: raw fixtures contain held-out rows).
   - Equal-weight buy-and-hold benchmark of all 17 futures contracts from the same held-out-excluded panel.
   - `build_strategy("time_series_momentum", json.dumps(params))` factory (builder already registered; defaults `lookback=252`, `allow_short=False`).
   - `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip (commission 0.0002 + slippage 0.0001), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
   - Locked grid (Section 8 of pre-registration): `lookback ∈ {63, 126, 252}`, `allow_short=False`, monthly rebalance (3 trials for DSR).
   - Four tests: basic run, held-out exclusion, falsification criteria, metrics-pinned regression guard (`_EXPECTED` from first run).

2. Run the walk-forward, produce the verdict table (all 4 criteria; SUPPORTED only if all pass), pin `_EXPECTED`.

3. Confirm all 23 regression guards still pass (cold-start dilution, panel_warmup default ×2, Protocol C warmup true, CPCV cross-family).

4. Held-out evaluation ONLY if SUPPORTED (not expected; do not run otherwise).

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024-12-30..2025-12-30 (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V19 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).

## Context from current session
- V20 pre-registration authored (`NEXT_DIRECTION_PREREGISTRATION_V20.md`); awaiting execution.
- V19 complete (git HEAD): real FX spot TSMOM → NOT SUPPORTED (DSR p=0.8081 failed; 2/4 passed).
- Program total: 19 universes, 61 evaluations, 61/61 NOT SUPPORTED.
- `futures_real` fixtures committed (17 contracts, sha256-pinned, held-out 2024-12-30..2025-12-30 clean); real futures never evaluated before → V20 is genuinely distinct.
- Regression guards: 23/23 pass (baseline green).
