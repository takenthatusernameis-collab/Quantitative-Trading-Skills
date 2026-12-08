# Handoff — V46 EXECUTED (commodity_real + dual_momentum); NOT SUPPORTED (0/4 criteria)

## What changed
- V46 (commodity_real + dual_momentum): executed per `NEXT_DIRECTION_PREREGISTRATION_V46.md` and the V24–V45 cadence.
  - New file: `NEXT_DIRECTION_PREREGISTRATION_V46.md` (pre-registration).
  - New file: `V46_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - New test file: `skills/quantitative-backtesting/tests/test_walk_forward_dual_momentum_benchmark_aware_commodity_real.py` (additive only; no existing evaluation logic modified; `panel_warmup=False` NOT flipped).
  - `_EXPECTED` pinned from the deterministic first run (oos_sharpe -0.03186282995170277, total_oos_return -0.2823618800037694, benchmark_total_return 0.17340333363212723, DSR p 0.9512285424862078, alpha p 0.8037468300491728, n_periods 6, n_trials 12). Verdict NOT SUPPORTED (0/4 criteria: all FAIL).
  - V46 test: 4 passed under direct `python3` (exit 0); held-out exclusion verified non-vacuous.
  - A grid-correctness fix was required pre-run: `panel_warmup=False` generates OOS signals on the ~252-bar test window alone, so a lookback=252-only grid was vacuous (0 position bars). The locked grid was set to lookback=[63,126,252] (short lookbacks carry positions; DSR corrects for 12 trials). Documented in V46 pre-registration Section 8.
- Regression guards: 23/23 pass across the 5 suites (~118s).

## What was actually verified (offline, committed fixtures, from repo root)
- V46 test: exit 0, "NOT SUPPORTED" (0/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- All 23 regression guards green (~118s).
- Working tree: 3 new untracked files (`NEXT_DIRECTION_PREREGISTRATION_V46.md`, `V46_COMPLETION_RECORD.md`, new test file); nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 46 evaluations, 46/46 NOT SUPPORTED (including V46). commodity_real is now fully closed for all viable classes (carry not viable — no `annualized_carry` column in commodity_real fixtures). Continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V46: implemented on first attempt after correcting the vacuous-grid issue (lookback=252-only grid produced 0 position bars under panel_warmup=False; switched to locked lookback=[63,126,252]).

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V47.md` then execute per V24–V46 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list below.
- Closed pairs now include:
  - futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
  - commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.
- Before executing: verify committed real-market fixtures with documented provenance exist for the chosen universe; confirm the pair is not in the closed list above.
- Concrete open candidates (verify first): `sector_etf_real + time_series_momentum`, `sector_etf_real + sma_crossover`, `sector_etf_real + cross_sectional_mean_reversion`, `largecap_single_name_real + carry`, `largecap_single_name_real + sma_crossover` — any open pair differing on universe or class from all 46 closed directions.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF
