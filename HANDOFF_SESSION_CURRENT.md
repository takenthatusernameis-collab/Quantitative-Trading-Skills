# Handoff — V45 EXECUTED (commodity_real + sma_crossover); NOT SUPPORTED (2/4 criteria)

## What changed
- V45 (commodity_real + sma_crossover): executed per `NEXT_DIRECTION_PREREGISTRATION_V45.md` and the V24–V44 cadence.
  - New file: `V45_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - New test file: `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_commodity_real.py` (additive only; no existing evaluation logic modified; `panel_warmup=False` NOT flipped).
  - `_EXPECTED` pinned from the deterministic first run (oos_sharpe 0.3965824267435611, total_oos_return 0.5688633299188144, benchmark_total_return 0.17340333363212723, DSR p 0.5562665344176141, alpha p 0.3794766847091663, n_periods 6, n_trials 6). Verdict NOT SUPPORTED (2/4 criteria: criteria 1 and 2 PASS, criteria 3 and 4 FAIL).
  - V45 test: 4 passed under direct `python3` (exit 0); held-out exclusion verified non-vacuous.
- Regression guards: 23/23 pass across the 5 suites (panel_warmup_default_locked_regression 3/3, protocol_c_24_12_12_warmup_true_regression 5/5, cpcv_protocol_c_cross_family_comparison 8/8, walk_forward_cold_start_dilution 4/4, panel_warmup_default_locked 3/3).

## What was actually verified (offline, committed fixtures, from repo root)
- V45 test: exit 0, "NOT SUPPORTED" (2/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START 2024-01-01).
- All 23 regression guards green (~94s total).
- Working tree: 2 new untracked files (`V45_COMPLETION_RECORD.md`, new test file); nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 45 evaluations, 45/45 NOT SUPPORTED (including V45). Diminishing marginal value of further same-universe/same-class NOT SUPPORTED falsification — continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V45: implemented on first attempt by adapting the verified commodity_real pipeline (V9/V25/V32 convention: 3 bps round-trip, book pricing) to `sma_crossover`; `_EXPECTED` pinned after the first deterministic run.

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V46.md` then execute per V24–V45 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list.
- Closed pairs now include:
  - futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7 classes on futures_real)
  - index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7 classes)
  - fx_real + {carry+mean_reversion V7, time_series_momentum V19, cross_sectional_momentum V24, cross_sectional_mean_reversion V26, low_volatility V34, dual_momentum V39, sma_crossover V44} (all 7 classes on fx_real)
  - commodity_real + {cross_sectional_momentum V25, time_series_momentum V9, cross_sectional_low_volatility V32, sma_crossover V45} (4/7 classes on commodity_real)
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.
- Before executing: verify committed real-market fixtures with documented provenance exist for the chosen universe; confirm the pair is not in the closed list above.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF
