# Protocol Soundness: 24/6/6 Short-Lookback vs 24/12/12 Standard-Lookback

Session 203. Task: evaluate whether the committed extended-OOS protocol
(`24/6/6` with shortened momentum lookbacks) is methodologically sound for the
research objective, or whether a standard `24/12/12` protocol with the
literature 252-day (~12-month) lookback should be used for the cross-family
comparison. This document records the evidence and the trade-off. It makes **no
profitability, significance, or robustness claim** — every number below is an
exploratory observation on the committed 3-asset fixtures (AAPL/MSFT/GOOGL,
2020-01-02 .. 2025-12-30, ~72 months, 1507 bars each).

## Correction to the prior handoff premise

`HANDOFF_SESSION_202.md` refers to "24/12/12 as in the committed TSMOM
hypothesis test." That premise is factually wrong on two counts:

- The committed TSMOM hypothesis driver `simple_momentum_hypothesis.py` uses
  `WF_TRAIN_MONTHS=8`, `WF_TEST_MONTHS=2`, `WF_STEP_MONTHS=2` (lines 117-119),
  **not** 24/12/12.
- Its parameter grid is `{"fast_period": [8,10,12], "slow_period": [24,30,36]}`
  (line 123) — an **SMA crossover**, not a 252-day time-series-momentum grid.

So there is no committed 24/12/12 TSMOM protocol to "defer to." The 24/12/12
protocol is used by other walk-forward tests in the skill, but not by the TSMOM
hypothesis. The evaluation below therefore compares the protocols directly on
equal footing rather than against a supposed committed standard.

## Evidence

Reproduce with:

```
cd skills/quantitative-backtesting
python3 scripts/_probe_protocol_soundness.py
```

Artifact: `skills/quantitative-backtesting/results/protocol_soundness_probe.json`.

Three protocols, four families, same fixtures / costs (commission 0.0002,
slippage 0.0001), `panel_pricing="book"`, `apply_deflation=True`,
`validate_pit=True`:

- **A** = `24/6/6`, shortened lookbacks (TSMOM 63/84/105, dual 63/105),
  `panel_warmup=False` — the committed extended-OOS protocol.
- **B** = `24/12/12`, standard `lookback=252`, `panel_warmup=False` — cold-start.
- **C** = `24/12/12`, standard `lookback=252`, `panel_warmup=True` — warmup-correct.

### Protocol A — 24/6/6, short lookbacks, warmup=False (committed)

| Family | n | pwp | OOS Sharpe | OOS Return |
|--------|---|-----|-----------|-----------|
| time_series_momentum | 7 | 7 | 1.3244 | 1.5363 |
| sma_crossover | 7 | 7 | 0.7438 | 1.0347 |
| multi_pair_zscore_mean_reversion | 7 | 7 | 0.6671 | 0.4255 |
| dual_momentum | 7 | 7 | 0.1833 | 0.1235 |

All four non-vacuous. This exactly reproduces the committed artifact
`walk_forward_cross_family_comparison_extended_oos.json`.

### Protocol B — 24/12/12, standard 252 lookback, warmup=False

| Family | n | pwp | OOS Sharpe | OOS Return |
|--------|---|-----|-----------|-----------|
| multi_pair_zscore_mean_reversion | 3 | 3 | 0.4534 | 0.2507 |
| sma_crossover | 3 | 3 | 0.1315 | -0.0404 |
| time_series_momentum | 3 | 0 | — | — (VACUOUS) |
| dual_momentum | 3 | 0 | — | — (VACUOUS) |

The two 252-day-lookback families are **vacuous**. This is the structural
mechanism the prior session inferred: with `panel_warmup=False` the OOS signal
is generated on the 12-month test window ALONE, and `pct_change(252)` is
undefined across a ~252-bar window, so the first (and here, every) OOS bar has
no defined momentum signal → zero positions. Shortening the lookback (protocol
A) is what removed the vacuity — but at the cost of changing the horizon (see
below).

### Protocol C — 24/12/12, standard 252 lookback, warmup=True

| Family | n | pwp | OOS Sharpe | OOS Return |
|--------|---|-----|-----------|-----------|
| multi_pair_zscore_mean_reversion | 3 | 3 | 0.5673 | 0.3189 |
| time_series_momentum | 3 | 3 | 0.2409 | -0.0126 |
| sma_crossover | 3 | 3 | 0.0602 | -0.1653 |
| dual_momentum | 3 | 3 | -0.1589 | -0.1193 |

All four non-vacuous at the **standard 12-month horizon**. `panel_warmup=True`
prepends the (chronologically earlier) training window before signal/book
generation and slices back to the test index, so early OOS bars carry real
signals. This is the methodologically correct mode for testing 12-month momentum
and is point-in-time correct (only past bars are prepended).

## The trade-off

1. **Horizon mismatch (A vs C).** Protocol A's "time_series_momentum" is a
   3/4/5-month lookback, not the literature-standard 12-month (252-day)
   momentum of Jegadeesh–Titman / Moskowitz–Ooi–Pedersen. The rank-1 TSMOM
   result in A (Sharpe 1.32) therefore does **not** speak to classic 12-month
   TSMOM. At the standard horizon (C) the same family's OOS Sharpe is 0.24 with
   a slightly negative OOS return. The headline number is horizon-dependent.

2. **Ranking is not stable across protocols.** A ranks
   TSMOM > sma > zscore > dual; C ranks zscore > TSMOM > sma > dual. The top
   rank flips between TSMOM (short horizon) and zscore (present in both). A
   cross-family ranking that changes with the lookback protocol is, by
   construction, not a robust finding — it is an artifact of the protocol
   choice. This is direct evidence that the protocol must be fixed and
   justified *before* any ranking is read.

3. **Power.** A has n≈7 OOS periods; B and C have n≈3. Both are far below any
   usable inference threshold. C is the methodologically correct *horizon* but
   the *most* underpowered (n=3). Neither supports a significance claim; the
   deflated-Sharpe gate is not engaged and must not be.

4. **Cost of the cheap fix.** Making A non-vacuous by shrinking the lookback is
   a *convenience* fix that silently changes the hypothesis. It fits the test
   window but answers a different question than the one the literature poses.

## Assessment

- Protocol A (24/6/6 + short lookbacks) is **not** methodologically sound as a
  test of 12-month momentum. It is a valid test of *short-horizon* momentum, but
  it must be labelled as such and must not be compared, without caveat, against
  12-month momentum results.
- Protocol B (24/12/12, warmup=False) is **structurally vacuous** for the
  252-day families and cannot rank them; it is only usable for families whose
  lookback is shorter than the test window (sma, zscore here).
- Protocol C (24/12/12, warmup=True) is the **methodologically correct** way to
  test the standard 12-month horizon on this panel, and it is non-vacuous for
  all four families — but n=3 leaves it badly underpowered.

**Recommendation.** For any cross-family comparison intended to speak to the
literature, fix the horizon at the standard 252-day lookback and use
`panel_warmup=True` (protocol C), and report n=3 as explicitly underpowered.
Do not use the short-lookback protocol A for 12-month momentum claims. If a
short-horizon comparison is wanted, label it as short-horizon momentum and keep
it separate from the 12-month result. The `panel_warmup` default stays `False`
(unchanged); C is opt-in.

## One precise next task

Add a committed regression test that pins protocol C (24/12/12, `lookback=252`,
`panel_warmup=True`) for all four families and asserts non-vacuity
(`periods_with_position == n_periods`) plus finite OOS Sharpe, writing an
artifact that records n=3 as UNDERPOWERED. This encodes the methodologically
correct 12-month-horizon comparison as an executable invariant, so a future
change that silently reverts to a vacuous or short-horizon protocol fails the
test. Do NOT flip the `panel_warmup` default; do NOT claim profitability.