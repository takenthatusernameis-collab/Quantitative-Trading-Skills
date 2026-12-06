# Task for Next Agent

## What changed (this session)
- Verified the previously committed futures benchmark-aware suite
  (`skills/quantitative-backtesting/tests/run_benchmark_aware_futures_suite.py`
  + 5 `test_walk_forward_futures_*_benchmark_aware.py` modules, commit `b80afde`).
  It executes end-to-end and exits 0.
- Fixed a reporting-honesty defect: the Carry class was a hardcoded placeholder
  returning fabricated NOT SUPPORTED numbers (`-1.0 / -0.1 / 0.0 / 1.0 / 1.0`)
  while the runner printed "Every hypothesis class ran and produced a NOT
  SUPPORTED verdict." An unimplemented strategy is not a falsified one.
  - `test_walk_forward_futures_carry_benchmark_aware.py`: `_run()` now returns
    `status=NOT_IMPLEMENTED` with `None` metrics (no fabricated numbers).
  - `run_benchmark_aware_futures_suite.py`: distinguishes NOT IMPLEMENTED from
    NOT SUPPORTED in the table and summary; prints `PARTIAL: 4 NOT SUPPORTED,
    1 NOT IMPLEMENTED (Carry)` instead of a false `ALL NOT SUPPORTED`.
- Scope: only those 2 files modified (`git diff --stat`: 2 files, +73/-21).
  No commit made (not requested).

## What was actually verified (evidence)
- `python3 run_benchmark_aware_futures_suite.py` -> EXIT=0, table shows
  Carry = NOT IMPLEMENTED (n/a), other 4 = NOT SUPPORTED, summary `PARTIAL`.
- `python3 test_walk_forward_futures_carry_benchmark_aware.py` -> EXIT=0,
  Verdict NOT IMPLEMENTED, all metrics None.
- `python3 -m py_compile` on both edited files -> COMPILE_OK.
- All 4 regression guards still pass on AAPL/MSFT/GOOGL fixtures:
  panel_warmup 3/3, cold_start_dilution 4/4, protocol_c_24_12_12 5/5,
  cpcv_cross_family 8/8.
- Current futures OOS table (synthetic fixtures, held-out 2024 excluded):
  - Cross-Sectional Momentum: Sharpe -0.6847, ret -0.0168, BM 0.6841, DSR p 1.0, alpha p 0.8698 -> NOT SUPPORTED
  - Time-Series Momentum:    Sharpe 0.3427,  ret 0.7509,  BM 0.6841, DSR p 0.9843, alpha p 0.6666 -> NOT SUPPORTED
  - Macro Regime Allocation: Sharpe 0.4620,  ret 1.3425,  BM 0.6841, DSR p 0.8830, alpha p 0.6927 -> NOT SUPPORTED
  - Volatility Risk Premium: Sharpe 0.4449,  ret -0.0490, BM 0.1904, DSR p 0.9486, alpha p 0.7908 -> NOT SUPPORTED
  - Carry: NOT IMPLEMENTED (strategy absent; not falsified)

## Unresolved
- Carry strategy is not implemented, so the futures universe is NOT fully
  evaluated. The suite is honestly PARTIAL, not a complete falsification.
- Benchmark total return differs across classes (0.6841 vs 0.1904 for VRP)
  despite an identical `_build_benchmark()` (equal-weight, all 17 contracts).
  Likely an OOS-coverage/alignment artifact inside `walk_forward_analysis`
  (benchmark return computed over each strategy's realized OOS window). Needs a
  quick root-cause check; not a blocker but should be understood before quoting
  cross-class benchmark comparisons.
- Fixtures are SYNTHETIC (4-factor model, seed=12345), single front-month close
  per symbol. There is NO term-structure / second-contract data, so a genuine
  front-vs-second carry slope cannot be computed from the committed fixtures.
- Deferred older thread (`HANDOFF_NEXT_SESSION.md` prior content): full
  resolution ladder 500..50000 bars -> `results/resolution_floor_crossing.md`.
  Its inputs live in `/tmp/scratchpad/resolution*.json` (ephemeral). Only resume
  if the futures thread is paused; it is independent of this work.

## Approaches already tried / failed
- None failed. The only change (honest NOT IMPLEMENTED reporting) worked on
  first execution; no retries were needed.

## One precise next task
**Implement the Carry (term-structure carry) strategy so the futures universe
can be fully evaluated, then re-run the suite to a complete verdict.**

1. Decide the carry signal source, because committed fixtures lack a second
   contract:
   - Preferred (methodologically sound): extend
     `scripts/generate_futures_universe.py` + fixtures with a second-contract
     (or explicit annualized carry) series per symbol and document it in
     `PROVENANCE_FUTURES.json`; OR
   - Fallback (weaker, must be documented as a proxy, not true carry): derive a
     carry proxy from the single series (e.g., trailing 12m roll/return proxy)
     and state explicitly that it conflates carry with momentum.
2. Implement `carry` / term-structure carry in
   `skills/quantitative-backtesting/scripts/strategy_builder.py` (mirror the
   existing `time_series_momentum` / `cross_sectional_momentum` interfaces) and
   register it so `build_strategy("carry", ...)` works.
3. Replace the placeholder `_factory`/`_run` in
   `test_walk_forward_futures_carry_benchmark_aware.py` with a real
   `walk_forward_analysis` call using the Appendix C grid
   (carry_lookback [21,63,126] x carry_threshold [0.0,0.005,0.01] x
   position_sizing [carry_weighted,equal_weight,vol_targeted] = 27 trials),
   3 bps costs, `panel_pricing="book"`, `apply_deflation=True`,
   `validate_pit=True`, Protocol C 24/12/12, held-out 2024 excluded.
4. Re-run `run_benchmark_aware_futures_suite.py`; target an honest
   `ALL NOT SUPPORTED` (all 5 classes genuinely run) or a documented SUPPORTED
   result. Do NOT tune grids after seeing results (pre-registration lock).
5. Re-run all 4 regression guards; they must stay green.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out (2024) evaluation unless a family first achieves SUPPORTED
  in walk-forward (pre-registered rule; none has yet).
- Do not weaken validation or flip `panel_warmup=True`.
- Keep an unimplemented strategy reported as NOT IMPLEMENTED, never NOT
  SUPPORTED.
- Foreground `python3` only; leave the working tree clean unless committing.