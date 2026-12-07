# Handoff — Next Session: Execute V19 (Real FX Spot + Time-Series Momentum)

## One precise next task

**Execute V19 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V19.md`): time-series (absolute) momentum on committed real US FX spot.**

1. Implement `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_fx_real.py` mirroring the V18 large-cap dual-momentum test structure:
   - `_build_panel`: load the 10 `fx_real/` CSVs, enforce held-out `< 2024-01-01` in code (non-vacuous: raw fixtures contain held-out rows).
   - Equal-weight buy-and-hold benchmark of all 10 FX pairs from the same held-out-excluded panel.
   - `build_strategy("time_series_momentum", json.dumps(params))` factory (builder already registered; defaults `lookback=252`, `allow_short=False`).
   - `walk_forward_analysis` with Protocol C 24/12/12, 1 bps round-trip (commission 0.00005 + slippage 0.00005), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
   - Locked grid (Section 8 of pre-registration): `lookback ∈ {63, 126, 252}`, `allow_short=False`, monthly rebalance (3 trials for DSR).
   - Four tests: basic run, held-out exclusion, falsification criteria, metrics-pinned regression guard (`_EXPECTED` from first run).

2. Run the walk-forward, produce the verdict table (all 4 criteria; SUPPORTED only if all pass), pin `_EXPECTED`.

3. Confirm all 23 regression guards still pass (cold-start dilution, panel_warmup default ×2, Protocol C warmup true, CPCV cross-family).

4. Held-out evaluation ONLY if SUPPORTED (not expected; do not run otherwise).

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024/2025 (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V18 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).

## Context from current session
- V18 complete (git HEAD `e4d61cb`): dual momentum on real large-cap single-name → NOT SUPPORTED (DSR p=0.1480 failed; 3/4 passed).
- Program total: 18 universes, 57 evaluations, 57/57 NOT SUPPORTED.
- V19 pre-registration authored (`NEXT_DIRECTION_PREREGISTRATION_V19.md`); awaiting execution.
- Regression guards: 23/23 pass (baseline green).
- `fx_real` fixtures committed (10 pairs, sha256-pinned, held-out 2024-01-01..2025-12-31 clean); V7 tested Carry+Mean-Reversion on this universe, NOT TSMOM → V19 is genuinely distinct.
