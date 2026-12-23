# Session 356 evidence — carry data gap and stale NOT IMPLEMENTED guard

Date: 2026-12-23
Scope: verify whether any committed fixture supplies a true carry signal for
`scripts/strategy_builder.py`'s carry strategy; document the gap and a sourcing
plan; fix the one stale guard discovered during verification.

## What changed

- `skills/quantitative-backtesting/scripts/strategy_builder.py` (staged, uncommitted):
  `CarryStrategy` no longer substitutes the 12-month price-return proxy by default.
  Missing `annualized_carry` now raises `ValueError` naming the field and the
  explicit `allow_momentum_proxy=true` opt-in for both single-asset and dict-panel
  inputs (`_carry_series`, used by `generate_signals` and the panel/single-asset
  weight paths). The proxy remains available only as an explicit opt-in and emits
  a `UserWarning`.
- New `skills/quantitative-backtesting/tests/test_carry_strategy_requires_explicit_carry.py`
  (staged, uncommitted): 5 tests covering single-asset/panel default-raises, the
  error naming the opt-in, and opt-in parity with an explicit column.
- `skills/quantitative-backtesting/tests/test_run_backtest.py` (staged, uncommitted):
  the carry audit case now passes `allow_momentum_proxy=true` explicitly so the
  ledger test exercises the strategy without silently re-introducing a default.
- `skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py`
  (tracked, uncommitted): the stub message was intentionally renamed in commit
  `3a11ba4` to "Carry strategy data-blocked: ... lack annualized_carry", but
  the guard still asserted the old string. Updated the assertion to the current
  message and added a check that the message names the missing field. All
  substantive assertions (`not_implemented is True`, all metrics `None`,
  DSR `n_trials == 0`, runner classification, mutation check) are unchanged.
  This is test maintenance for an intentional message rename, not silencing:
  the failure was reproduced before the fix (1 failed, 3 passed).
- New evidence directory `results/carry_data_gap_356/`:
  - `probe.py` — reproducible scan of every committed CSV fixture.
  - `manifest.tsv` — per-file path, asset class, rows, first/last date,
    column count, carry columns, synthetic flag, provenance JSON.
  - `SOURCING_PLAN.md` — data requirements, conversion checklist, acceptance
    criteria, explicit non-goals.
  - This file.

## What was actually verified

- `results/carry_data_gap_356/probe.py` exit 0 (gap confirmed), run twice with
  identical output:
  - 125 CSV fixtures: 74 real-market, 51 synthetic.
  - 0 real-market files with a carry/dividend/roll-yield column.
  - 27 synthetic FX/futures files with `annualized_carry` (inadmissible).
  - Core ETF fixtures: 2,608 rows, 2015-01-02..2024-12-31, 6 columns, no carry.
  - `index_etf_real`, `sector_etf`, `commodity_real`: real-market, OHLCV-only,
    no carry.
- New carry enforcement test: 5/5 pass (0.87s). `test_etf_carry_not_implemented.py`:
  4/4 pass after the guard update (0.18s). `test_run_backtest.py`: 132/132 pass
  (24.75s). All `carry`-selected skills tests: 29 passed / 2695 deselected (35.9s).
- Fast focused slice (5 guards): 80 passed, 11 skipped in 0.64s.
- `results/gate_serial_354/manifest.tsv` refreshed for the 3 touched/new files
  and extended with the new test file: 537 unique rows, all rc=0, 0 nonzero.
  `test_run_backtest.py` row is 132 tests; new row is 5 tests. The other 534
  rows are from the pre-change 536-file fresh run.
- `git status`: the carry enforcement change and its tests are staged but
  uncommitted; no commit (no explicit authorization). `QUANT_ALLOW_HELDOUT`
  unset; no threshold/pin/fixture/CLI-default moves; no validation weakened.

## What remains unresolved

- No real-market carry data exists in the repository; the ETF carry test stays
  DATA-BLOCKED. Converting it requires sourced real dividend/roll-yield data
  and provenance (see `SOURCING_PLAN.md`).
- The full 537-file fresh gate was not re-executed after the strategy change;
  only the 3 affected/new files were refreshed. The remaining 534 rows are from
  the pre-change 536 run. A full refresh is the next evidence step if a strict
  537/537 claim is needed.
- `CarryStrategy.generate_signals`/`generate_target_weights` still accept a bare
  MultiIndex first-level column `"carry"` and bypass the new
  `annualized_carry`/opt-in requirement (strategy_builder.py:3073-3084 and
  3106-3115). No test or documentation defines this alias and no test passes a
  bare `"carry"` column, so it is either dead legacy code or an undocumented
  true-carry input. It should be resolved explicitly (reject, or document and
  lock as a true-carry alias) rather than left as an implicit bypass.

## Next task

1. Resolve the bare MultiIndex `"carry"` alias (see above): search schemas/docs
   and all call sites, then either reject it in both `generate_signals` and
   `generate_target_weights` (with a regression test) or document it as an
   explicit true-carry input and lock it. Do not remove an alias that a real
   consumer depends on without that evidence.
2. If commit authorization is granted, commit the staged carry enforcement fix,
   the new guard, the `test_run_backtest.py` opt-in, the stale-guard fix, and
   `results/carry_data_gap_356/` (revert timestamp-only byproducts first), then
   re-run `test_etf_carry_not_implemented.py` and record the post-commit result.
3. If no commit authorization, refresh the full 537-file gate or run the
   carry-selected subset plus `test_run_backtest.py` after any further change,
   and keep the ETF carry test DATA-BLOCKED. Do not fabricate carry or report
   the momentum-proxy test as a true carry verdict.