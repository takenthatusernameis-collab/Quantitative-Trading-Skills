# Handoff — V47 EXECUTED (sector_etf + time_series_momentum); NOT SUPPORTED (2/4 criteria)

## What changed
- V47 (sector_etf + time_series_momentum): executed per `NEXT_DIRECTION_PREREGISTRATION_V47.md` and the V24–V46 cadence.
  - New file: `NEXT_DIRECTION_PREREGISTRATION_V47.md` (pre-registration).
  - New file: `V47_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - New test file: `skills/quantitative-backtesting/tests/test_walk_forward_time_series_momentum_benchmark_aware_sector_etf_real.py` (additive only; no existing evaluation logic modified; `panel_warmup=False` NOT flipped).
  - `_EXPECTED` pinned from the deterministic first run (oos_sharpe 0.4538138683738494, total_oos_return 0.8886813191075023, benchmark_total_return 0.6730029073361559, alpha 0.14551505066840026, alpha_pvalue 0.5049073980023038, deflated_sharpe_pvalue 0.5974987578684691, n_periods 6, periods_with_position 6, n_trials 12). Verdict NOT SUPPORTED (2/4 criteria: Sharpe PASS, Total OOS Return vs Benchmark PASS, DSR p FAIL, Alpha p FAIL).
  - V47 test: 4 passed under `pytest` (exit 0); direct `python3` exit 0. Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows max 2025-12-30; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- Regression guards: 23/23 pass across the 5 suites (~118s).

## What was actually verified (offline, committed fixtures, from repo root)
- V47 test: exit 0, "NOT SUPPORTED" (2/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- All 23 regression guards green (~118s).
- Working tree: 3 new untracked files (`NEXT_DIRECTION_PREREGISTRATION_V47.md`, `V47_COMPLETION_RECORD.md`, new test file); nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 47 evaluations, 47/47 NOT SUPPORTED (including V47). sector_etf + time_series_momentum is now closed. `sector_etf + carry` not assessed (no `annualized_carry` column); `largecap_single_name_real + carry` likewise not viable (no carry column). Continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V47: implemented on first attempt; grid lookback=[63,126,252] x allow_short=[False] produced non-vacuous positions (periods_with_position=6, n_trials=12).

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V48.md` then execute per V24–V47 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list below.
- Closed pairs now include:
  - futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
  - commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
  - sector_etf + {time_series_momentum V47} (new universe; only tsmom closed)
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.
- Before executing: verify committed real-market fixtures with documented provenance exist for the chosen universe; confirm the pair is not in the closed list above.
- Concrete open candidates (verify first): `sector_etf + sma_crossover`, `sector_etf + cross_sectional_mean_reversion`, `largecap_single_name_real + sma_crossover` — any open pair differing on universe or class from all 47 closed directions. (`largecap_single_name_real + carry` is NOT viable — no `annualized_carry` column.)

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF
