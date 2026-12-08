# Handoff — V40/V41/V42 EXECUTED (index_etf_real: dual_momentum, carry, sma_crossover); ALL NOT SUPPORTED

## What changed
- V40 (index_etf_real + dual_momentum): executed previously, NOT SUPPORTED (oos_sharpe 0.2052, total_oos_return 0.2441, benchmark_total_return 0.3679, DSR p 0.9767, alpha p 0.5193, n_periods 6, n_trials 12). DualMomentumStrategy falls back to absolute momentum (single-asset).
- V41 (index_etf_real + carry): ALREADY EXECUTED in HEAD (commit 070f3d7 pinned `_EXPECTED` in `test_walk_forward_carry_benchmark_aware_index_etf_real.py`). NOT SUPPORTED (oos_sharpe 0.2919, total_oos_return 0.2273, benchmark_total_return 0.3679, DSR p 0.9439, alpha p 0.3921, n_periods 6, n_trials 13). Test passes (4/4). HANDOFF_SESSION_CURRENT.md was stale in listing V41 as pending.
- V42 (index_etf_real + sma_crossover): executed this session.
  - New file: `NEXT_DIRECTION_PREREGISTRATION_V42.md` (pre-registration).
  - New file: `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py` — benchmark-aware walk-forward, Protocol C 24/12/12, 1 bps round-trip (0.5+0.5), book pricing, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, held-out 2024-01-01..2025-12-31 enforced in code, locked grid fast_period=20/slow_period=50 (1 config).
  - `_EXPECTED` pinned from first locked-grid run (oos_sharpe 0.3086, total_oos_return 0.1814, benchmark_total_return 0.3679, DSR p 0.6714, alpha p 0.6825, n_periods 6, n_trials 6). Verdict NOT SUPPORTED (1/4 criteria: only OOS Sharpe > 0 passes).
  - `test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py` → 4 passed (direct + pytest).
  - No existing files modified; only the pre-registration and new test added.

## What was actually verified (offline, committed fixtures, from repo root)
- V42 test: 4 passed under pytest (`...tests/test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py`).
- Focused regression slice `test_walk_forward_sma_crossover_benchmark_aware_index_etf_real.py` + `test_walk_forward_dual_momentum_benchmark_aware_index_etf_real.py` + `test_cpcv_records_regime_analysis.py` → **9 passed**, 0 failed (~55s).
- Held-out exclusion verified non-vacuous (raw fixtures contain held-out rows; code filter drops them).
- Working tree has 2 new untracked files only; nothing else modified. Nothing committed.

## What remains unresolved
- V41 lacks a formal `NEXT_DIRECTION_PREREGISTRATION_V41.md` / completion record (execution substance exists; paperwork not created). Low priority — do not re-run V41.
- Held-out 2024-2025 evaluation not run (correct: no class SUPPORTED in walk-forward).
- Program total: 41 evaluations, 41/41 NOT SUPPORTED (including V42). Diminishing marginal value of further same-universe NOT SUPPORTED falsification tests — consider a new universe or a methodological/robustness improvement for V43 rather than a 4th index_etf_real class.

## Approaches already tried / failed
- None for V42: implemented on first attempt by adapting the verified V41 carry-test pipeline to `sma_crossover`; `_EXPECTED` pinned after the first deterministic run.

## One precise next task (for the next agent)
- Author `NEXT_DIRECTION_PREREGISTRATION_V43.md` then execute per V24–V42 cadence for a **genuinely distinct open (universe, hypothesis class) pair** not in the closed list. Closed index_etf_real classes now: cross_sectional_low_volatility (V12), cross_sectional_momentum (V21), time_series_momentum (V22), cross_sectional_mean_reversion (V28), dual_momentum (V40), carry (V41), sma_crossover (V42).
- Concrete V43 candidate (new universe + class just validated): `futures_real + sma_crossover` — futures is a distinct asset class from index_etf_real, sma_crossover pipeline is now proven. Alternatives: any open pair differing on universe or class from all 41 closed directions (see pre-registrations V1–V42 for the closed list).
- Constraints: held-out stays excluded and enforced in code; `panel_warmup=False`; do not weaken validation/cost/multiplicity criteria; do not flip `panel_warmup=True`; all regression guards must stay green; do not commit unless explicitly asked; do not run held-out evaluation.

## Constraints
- Do not commit unless explicitly asked.
- Do not run held-out evaluation.
- Do not weaken validation or flip panel_warmup=True.
EOF
