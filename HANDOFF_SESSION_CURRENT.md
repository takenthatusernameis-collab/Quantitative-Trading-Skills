# Handoff — V43 EXECUTED (futures_real + sma_crossover); NOT SUPPORTED (2/4 criteria)

## What changed
- V43 (futures_real + sma_crossover): executed per `NEXT_DIRECTION_PREREGISTRATION_V43.md` and the V24–V42 cadence.
  - New file: `V43_COMPLETION_RECORD.md` (completion record, evidence, limitations, next task).
  - Test file `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_futures_real.py` already existed in HEAD (commit 3bd0767 pinned `_EXPECTED`); no existing evaluation logic modified; `panel_warmup=False` NOT flipped; additive only.
  - `_EXPECTED` pinned from the deterministic run (oos_sharpe 0.6500, total_oos_return 2.0592, benchmark_total_return -0.0056, DSR p 0.3596, alpha p 0.1232, n_periods 5, n_trials 5). Verdict NOT SUPPORTED (2/4 criteria: OOS Sharpe > 0 PASS, total OOS return vs benchmark PASS, DSR p-value FAIL, alpha p-value FAIL).
  - V43 test: 4 passed under direct `python3` (runs, held-out excluded, falsification criteria, metrics pinned regression guard).
- Regression guards: 23/23 pass across the 5 suites (panel_warmup_default_locked_regression 3/3, protocol_c_24_12_12_warmup_true_regression 5/5, cpcv_protocol_c_cross_family_comparison 8/8, walk_forward_cold_start_dilution 4/4, panel_warmup_default_locked 3/3).

## What was actually verified (offline, committed fixtures, from repo root)
- V43 test: exit 0, "NOT SUPPORTED" (2/4 criteria).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them; OOS max date < HELD_OUT_START).
- All 23 regression guards green (~95s total).
- Working tree: 1 new untracked file (`V43_COMPLETION_RECORD.md`); nothing else modified. Nothing committed.

## What remains unresolved
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 42 evaluations, 42/42 NOT SUPPORTED (including V43). Diminishing marginal value of further same-universe/same-class NOT SUPPORTED falsification — continue only with a genuinely distinct universe/class pair.

## Approaches already tried / failed
- None for V43: implemented on first attempt by adapting the verified futures_real pipeline to `sma_crossover`; `_EXPECTED` pinned after the first deterministic run.

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V44.md` then execute per V24–V43 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list.
- Closed pairs now include futures_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7 classes on futures_real) and index_etf_real + {cslv, csm, tsmom, csmr, dual_momentum, carry, sma_crossover} (all 7 classes).
- Concrete V44 candidate (new universe, proven class): `fx_real + sma_crossover` — FX is a distinct asset class universe from futures_real/index_etf_real/largecap; sma_crossover pipeline is proven. **Next agent must first verify fixtures exist** in `skills/quantitative-backtesting/assets/example_data/real_market_data/fx_real/` before executing. Alternatives: `commodity_real + sma_crossover` or any open pair differing on universe or class from all 42 closed directions (see pre-registrations V1–V43).
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all 23 regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF
