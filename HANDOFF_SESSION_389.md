# Handoff — session 389 (2026-12-25)

## What changed
- No repo source/test/threshold/pin/fixture/CLI-default changes. Working tree was clean before this session and remains clean except this new (uncommitted) handoff file.
- Recreated `/tmp/quant_venv` with the documented gate versions and completed the one missing documented dependency:
  `python3 -m venv /tmp/quant_venv && /tmp/quant_venv/bin/pip install numpy pandas scipy pytest matplotlib`
  -> Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, matplotlib 3.11.2.
- Executed the session-388 assignment (recreate venv, run the focused slice, do not implement Carry) and the 95-test focused baseline.

## What was actually verified (evidence)
Session 388 assignment, both files run with `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`:
- `test_etf_carry_not_implemented.py`: **4 passed in 0.07s**. Stub retains `not_implemented=True`, all metrics `None`, `n_trials == 0`, and the data-blocked message names `annualized_carry`; runner classifies `NOT IMPLEMENTED`; mutation check passes.
- `test_etf_consolidated_verdicts_regression.py`: **4 passed in 441.21s (7m21s)**. It re-runs the full ETF suite. The exact combined two-file command was then run to completion: **8 passed in 445.77s (7m25s)**. Use a 900s budget for the combined invocation; a 300s timeout kills it (the consolidated file alone is 441.21s).
- `test_carry_strategy_requires_explicit_carry.py`: **10 passed in 0.78s**. Carry raises on missing `annualized_carry` by default, names `allow_momentum_proxy`, and the explicit opt-in proxy matches the explicit column on single-asset and MultiIndex panels. The only warnings are on the explicit opt-in proxy path (intentional).
- `results/carry_data_gap_356/probe.py` re-run: exit 0, `gap_confirmed: true` — 125 CSVs (74 real / 51 synthetic), **0 real-market files with `annualized_carry`/`carry`/`dividend*`/`roll_yield`**, 27 synthetic FX/futures files with carry. Confirms the Carry data-blocked status; synthetic carry is inadmissible for a real ETF verdict.

Environment baseline (recreated venv):
- Focused slice from `HANDOFF_SESSION_NEXT_AGENT.md` (3 capacity guards, CPCV records/SMA, reporting, simple-momentum-real, PIT-bias, resolution-floor-head): **95 passed, 11 skipped in 24.03s**, matching the prior baseline.
- The venv now includes matplotlib 3.11.2, so the documented full-gate environment is complete (previously the venv lacked it).

Data/provenance status:
- ETF fixtures are synthetic (`scripts/generate_etf_universe.py`, seed=12345) per `PROVENANCE_ETF.json`; `test_etf_provenance_regression.py` pins the synthetic note, schema, hashes, and held-out period. `ETF_FALSIFICATION.md` records that the NOT SUPPORTED verdicts are specific to these synthetic fixtures and are not real-market evidence. Do not relabel them as real.
- Participation-scaling work is complete through session 279: `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` addenda §5–§29; session 279 verification reports caps 92 passed, combined run_backtest/liquidity/guards 164, walk-forward subsets 42/16/15, book subset 21, no production change, 64/64 unchanged.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md` is stale on §8.3: lines 363/398/440/488/535/600 still say liquidity/participation work "remain future work" or "backtest-loop participation scaling remains flat-only", but sessions 253–279 completed it. This is the main open record issue.

## What remains unresolved
- Carry implementation remains **data-blocked**; there is no offline real carry source. Do not fabricate carry from OHLCV and do not use synthetic FX/futures carry for a real ETF verdict. Implement only when a point-in-time, provenance-documented `annualized_carry` series is available.
- All real evaluative space is exhausted: 64/64 NOT SUPPORTED, `crypto_real_expanded` 7/7; the synthetic ETF line is concluded (4/5 implemented classes NOT SUPPORTED, Carry NOT IMPLEMENTED). No V65.
- No single continuous 568-file gate run; the 384 consolidated manifest is per-file green, not one uninterrupted run (and no governing document requires a single run).
- Final report / current-handoff reconciliation with sessions 234–388 is pending (next task below).

## Next precise task (next agent)
Append a **dated correction** to `FALSIFICATION_CHAIN_FINAL_REPORT.md` (preserve all locked text; do not rewrite history) that reconciles §8.3 and §10/§12 with sessions 234–388, and update `HANDOFF_SESSION_CURRENT.md` with the session-389 verification:
1. §8.3: record participation scaling as complete — function-level (253), walk-forward/CPCV/out-of-sample/optimize/monte-carlo/run_backtest threading (254–259, 263–279), book-mode participation and `max_impact` scaling, cross-entry-point parity, and session-279 verification completion (caps 92; combined 164; WF subsets 42/16/15; book 21). Record liquidity-event validation as complete on AAPL/MSFT/GOOGL (261–262), with the pre-registered two-sided hypothesis **falsified** (ADV-based capacity does not contract in 2020-02-19..2020-03-23; capacity is procyclical in the fixture). Replace the stale "remain future work"/"flat-only" statements at lines 363/398/440/488/535/600 with pointers to the caps-file addenda and the session-279 verification.
2. §10/§12: record the terminal evaluative state — 64/64 NOT SUPPORTED, `crypto_real_expanded` 7/7, ETF synthetic line concluded (4/5 NOT SUPPORTED; Carry NOT IMPLEMENTED/data-blocked), no V65, no fresh real-market data. State the next admissible action: acquire real carry/ETF data with provenance (offline-blocked) or author a new pre-registered methodological task; no evaluation on exhausted fixtures.
3. Update `HANDOFF_SESSION_CURRENT.md` with the 389 verification and the reconciliation status.

Constraints: preserve locked text; do not re-run closed evaluations; no threshold/pin/fixture/CLI-default changes; no `panel_warmup` flip; `QUANT_ALLOW_HELDOUT` unset; do not re-open resolution_floor / held-out / §8.5 / V65; no commits unless explicitly authorized. Verify with `git diff --check` and targeted grep/diff review; no test runs are required for a documentation-only correction.

## Approaches already failed / avoided (do not repeat)
- Re-running the 41 slow gate files (already green and fresh in the 354 manifest).
- Re-opening the resolution_floor root cause (October commits absent from the shallow clone; HEAD recaptures were executed and do not reproduce).
- Re-opening carry sourcing offline (probe confirms 0 real carry fields; synthetic carry is inadmissible).
- Adding another falsification test or V65 (64/64 complete; current-fixture evaluative space exhausted).
- Running a single continuous 568-file gate (no governing requirement; ~2h; 384 consolidated manifest accepted).
- Treating synthetic ETF fixtures as real-market evidence (explicitly inadmissible).

## Verification commands
```
python3 -m venv /tmp/quant_venv
/tmp/quant_venv/bin/pip install numpy pandas scipy pytest matplotlib
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_etf_consolidated_verdicts_regression.py \
  skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py \
  -q -p no:cacheprovider --tb=short
# note: this combined command takes ~441s; use a 900s budget or run the two files separately
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py   # exit 0, gap_confirmed true
```

(End of file - total ~70 lines)