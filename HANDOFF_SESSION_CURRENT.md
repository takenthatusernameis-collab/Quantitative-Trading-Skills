# Handoff — V48 EXECUTED (sector_etf + sma_crossover); NOT SUPPORTED (1/4 criteria)

## What changed
- V48 (sector_etf + sma_crossover): executed per `NEXT_DIRECTION_PREREGISTRATION_V48.md` and the V24–V47 cadence.
  - New file: `NEXT_DIRECTION_PREREGISTRATION_V48.md` (pre-registration).
  - New file: `V48_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - Test file: `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_sector_etf_real.py` (additive only; existed from prior session; no existing evaluation logic modified; `panel_warmup=False` NOT flipped).
  - `_EXPECTED` pinned from the deterministic first run (oos_sharpe 0.23718235929553222, total_oos_return -0.5888816997949968, benchmark_total_return 0.6730029073361559, alpha_pvalue 0.887477134168857, deflated_sharpe_pvalue 0.6289808396263374, n_periods 6, periods_with_position 6, n_trials 6). Verdict NOT SUPPORTED (1/4 criteria: Sharpe PASS, Total OOS Return vs Benchmark FAIL, DSR p FAIL, Alpha p FAIL).
  - V48 test: 4 passed under `pytest` (exit 0); direct `python3` exit 0. Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows max 2025-12-30; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- Regression guards: 23/23 pass across the 5 suites (~118s).

## What was actually verified (offline, committed fixtures, from repo root)
- V48 test: exit 0, "NOT SUPPORTED" (1/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- All 23 regression guards green (~118s).
- Working tree: 2 new untracked files (`NEXT_DIRECTION_PREREGISTRATION_V48.md`, `V48_COMPLETION_RECORD.md`); test file already tracked; nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 48 evaluations, 48/48 NOT SUPPORTED (including V48). sector_etf + sma_crossover is now closed. `sector_etf + carry` not assessed (no `annualized_carry` column); `largecap_single_name_real + carry` likewise not viable (no carry column). Continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V48: implemented on first attempt; grid fast_period=[20], slow_period=[50] produced non-vacuous positions (periods_with_position=6, n_trials=6).

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V49.md` then execute per V24–V48 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list below.
- Closed pairs now include:
  - futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7)
  - fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7)
  - commodity_real + {csm V25, tsmom V9, cslv V32, csmr, sma_crossover V45, dual_momentum V46} (all 6 viable; carry NOT viable — commodity_real fixtures have no `annualized_carry` column)
  - sector_etf + {time_series_momentum V47, sma_crossover V48} (new universe; two classes closed)
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.
- Before executing: verify committed real-market fixtures with documented provenance exist for the chosen universe; confirm the pair is not in the closed list above.
- Concrete open candidates (verify first): `largecap_single_name_real + sma_crossover`, `largecap_single_name_real + cross_sectional_mean_reversion`, `largecap_single_name_real + cross_sectional_momentum` — any open pair differing on universe or class from all 48 closed directions. (`largecap_single_name_real + carry` is NOT viable — no `annualized_carry` column.)

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF