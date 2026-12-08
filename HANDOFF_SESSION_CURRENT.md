# Handoff — V50 EXECUTED (largecap_single_name_real + cross_sectional_mean_reversion); NOT SUPPORTED (1/4 criteria)

## What changed
- V50 (largecap_single_name_real + cross_sectional_mean_reversion): executed per `NEXT_DIRECTION_PREREGISTRATION_V50.md` and the V24–V49 cadence.
  - New file: `NEXT_DIRECTION_PREREGISTRATION_V50.md` (pre-registration).
  - New file: `V50_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - Test file: `skills/quantitative-backtesting/tests/test_walk_forward_cross_sectional_mean_reversion_benchmark_aware_largecap_single_name_real.py` (additive only; no existing evaluation logic modified; `panel_warmup=False` NOT flipped).
  - `_EXPECTED` pinned from the deterministic first run (oos_sharpe −1.254910793116324, total_oos_return −0.3456935393030649, benchmark_total_return 1.8329793847250606, alpha_pvalue 0.028724597354726922, deflated_sharpe_pvalue 0.9999817124706178, n_periods 6, periods_with_position 6, n_trials 12). Verdict NOT SUPPORTED (1/4 criteria: Sharpe FAIL, Total OOS Return vs Benchmark FAIL, DSR p FAIL, Alpha p PASS with negative alpha).
  - V50 test: 4 passed under `pytest` (exit 0); direct `python3` exit 0. Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows max 2025-12-30; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- Regression guards: 23/23 pass across the 5 suites (~117s).

## What was actually verified (offline, committed fixtures, from repo root)
- V50 test: exit 0, "NOT SUPPORTED" (1/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- All 23 regression guards green (~117s).
- Working tree: 3 new untracked files (`NEXT_DIRECTION_PREREGISTRATION_V50.md`, `V50_COMPLETION_RECORD.md`, test file); nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 50 evaluations, 50/50 NOT SUPPORTED (including V50). `largecap_single_name_real + cross_sectional_mean_reversion` is now closed. Continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V50: implemented on first attempt; grid lookback=[63,126,252], long_quantile=[0.2], short_quantile=[0.3] produced non-vacuous positions (periods_with_position=6, n_trials=12).

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V51.md` then execute per V24–V49 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list below.
- Closed pairs now include:
  - futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
  - commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
  - sector_etf + {time_series_momentum V47, sma_crossover V48} (new universe; two classes closed)
  - largecap_single_name_real + {sma_crossover V49, cross_sectional_mean_reversion V50} (new universe; two classes closed; carry NOT viable — no carry column)
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.
- Before executing: verify committed real-market fixtures with documented provenance exist for the chosen universe; confirm the pair is not in the closed list above.
- Concrete open candidates (verify first): `largecap_single_name_real + cross_sectional_momentum`, `largecap_single_name_real + time_series_momentum`, `largecap_single_name_real + dual_momentum`, `largecap_single_name_real + volatility_managed_momentum`, `largecap_single_name_real + cross_sectional_low_volatility` — any open pair differing on universe or class from all 50 closed directions. (`largecap_single_name_real + carry` is NOT viable — no `annualized_carry` column.)

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF