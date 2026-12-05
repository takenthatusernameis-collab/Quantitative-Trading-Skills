# Handoff — Session 203: Protocol soundness 24/6/6 short vs 24/12/12 standard

## Prior assignment executed
Evaluated whether the committed extended-OOS protocol (24/6/6 with shortened
momentum lookbacks 63/84/105 TSMOM, 63/105 dual) is methodologically sound for
the research objective, or whether a standard 24/12/12 protocol with the
literature 252-day lookback should be used. Delivered an evidence-backed
trade-off analysis.

## What changed (new files only; nothing existing modified)
- `PROTOCOL_SOUNDNESS_24_6_6_SHORT_VS_24_12_12_STD.md` — the evaluation + evidence tables + recommendation.
- `skills/quantitative-backtesting/scripts/_probe_protocol_soundness.py` — reproducible probe (3 protocols x 4 families).
- `skills/quantitative-backtesting/results/protocol_soundness_probe.json` — probe artifact.

No commits made (per constraints). `panel_warmup` default unchanged (False).

## What was actually verified (evidence)
`python3 skills/quantitative-backtesting/scripts/_probe_protocol_soundness.py`
(runs offline on committed AAPL/MSFT/GOOGL fixtures). Key results:

- Protocol A (24/6/6, short lookbacks, warmup=False): all 4 non-vacuous, n=7.
  EXACTLY reproduces committed artifact (TSMOM 1.3244/1.5363, sma 0.7438/1.0347,
  zscore 0.6671/0.4255, dual 0.1833/0.1235).
- Protocol B (24/12/12, lookback=252, warmup=False): TSMOM & dual VACUOUS (pwp=0),
  n=3. Confirms the structural cause: cold-start signal on a 12-month test window
  with a 252-day lookback is undefined -> zero positions.
- Protocol C (24/12/12, lookback=252, warmup=True): all 4 non-vacuous, n=3
  (zscore 0.5673, TSMOM 0.2409, sma 0.0602, dual -0.1589).
- Existing baseline test still passes (1 passed, 24.30s).

## Key findings / correction
- The prior handoff's premise ("24/12/12 as in the committed TSMOM hypothesis
  test") is WRONG: `simple_momentum_hypothesis.py` uses 8/2/2 with an SMA
  fast/slow grid, not 24/12/12 and not a 252-day TSMOM grid.
- Protocol A's TSMOM is a 3-5 month horizon, NOT the literature 12-month
  momentum; its rank-1 Sharpe 1.32 does not speak to classic 12-month TSMOM
  (which is 0.24 at horizon C).
- Ranking is NOT stable across protocols (A: TSMOM first; C: zscore first) ->
  the ranking is a protocol artifact, not a robust finding.
- Both n=7 (A) and n=3 (C) are UNDERPOWERED. No significance/deflated-Sharpe/
  profitability claim is made or implied.

## Approaches that failed / were corrected this session
- First probe run was BUGGY: passed the whole grid dict to every family and used
  the wrong summary key (`oos_total_return` vs `total_oos_return`), producing
  spurious vacuity. Fixed by passing `pspec["grid"][family]` and the correct key;
  the corrected probe reproduces the committed artifact exactly. Do not trust any
  protocol-soundness number that does not reproduce protocol A against the
  committed artifact.

## What remains unresolved
- No committed regression test yet pins the methodologically correct 12-month
  protocol (C). Cross-family comparison at the standard horizon is currently only
  a probe, not an enforced invariant.
- Power is inadequate at every protocol on the 3-asset / ~72-month panel; a
  larger or longer panel is needed before any real comparison.

## One precise next task
Add a committed regression test that pins protocol C (24/12/12, `lookback=252`,
`panel_warmup=True`) for all four families, asserting non-vacuity
(`periods_with_position == n_periods`) and finite OOS Sharpe, and writing an
artifact that labels n=3 as UNDERPOWERED. This encodes the correct 12-month-horizon
comparison as an executable invariant so a regression to a vacuous/short-horizon
protocol fails the test. Constraints: do NOT flip the `panel_warmup` default;
do NOT claim profitability; offline fixtures only; do not commit unless asked.

## Constraints respected
- Offline only; no data downloaded.
- No profitability/robustness/significance claim.
- `panel_warmup` default not flipped.
- No commits made.