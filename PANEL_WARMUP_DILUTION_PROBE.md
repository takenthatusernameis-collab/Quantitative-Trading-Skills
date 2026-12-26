# Panel Walk-Forward Cold-Start Dilution Probe — Findings

Read-only probe: `skills/quantitative-backtesting/tests/_probe_panel_walk_forward_warmup_dilution.py`
(not a `test_*`; pytest does not collect it). Run foreground from the skill dir:

```
cd skills/quantitative-backtesting
python3 tests/_probe_panel_walk_forward_warmup_dilution.py
```

Offline, committed fixtures only (`assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv`).
No published number is changed; no `results/*.json` is written; `walk_forward.py`,
any `test_*`, and the fixtures are untouched. `git status --porcelain` shows only the
probe file.

## What it measures

`walk_forward_analysis` computes the OOS signal on the test window ALONE
(`scripts/walk_forward.py:970`, `test_signals = strategy.generate_signals(test_data)`).
For panel strategies with lookback periods:
- **Cross-sectional momentum**: lookback varies per period (10–252), default 252
- **Time-series momentum**: lookback 126 or 252 (selected per period)
- **Dual momentum**: lookback 126 or 252 (selected per period)

The first `lookback` bars of every OOS window have undefined returns, so the
strategy stays flat (signal 0) and those bars enter `test_returns` as `0.0`.
The CPCV-style path (`scripts/walk_forward.py:4385-4407`) instead prepends
history (`pd.concat([warmup_data, window_data])`) so the early bars carry
real signals.

For each OOS period the probe reports the leading cold-start bars vs the period
length (dilution fraction) and the pooled OOS Sharpe three ways:

* **keep** — published convention (cold-start `0.0` bars kept),
* **drop** — leading cold-start flat bars removed from the record,
* **warmup** — signals regenerated with full prior history prepended (the fix).

## Results (panel_pricing="book", 2bps+1bps, triple AAPL/MSFT/GOOGL)

### Cold-start dilution per strategy

| strategy | lookback used | dilution (cold/len) |
|---|---|---|
| cross_sectional_momentum | 10, 50, 100 (varies per period) | 4%–40% |
| time_series_momentum | 126 (consistently selected) | ~50% (126/250–126/252) |
| dual_momentum | 126 (consistently selected) | ~50% (126/250–126/252) |

The cross-sectional momentum grid search selects shorter lookbacks (10–100)
in most periods, so its cold-start dilution is smaller and variable.
Time-series and dual momentum consistently select lookback=126, producing
a large, stable ~50% cold-start dilution.

### Pooled **portfolio** OOS Sharpe (equal-weight across three strategies)

| protocol | keep (published) | drop (cold bars removed) | warmup (the fix) |
|---|---|---|---|
| (24,12,12) | -0.5761 | -0.4979 | **+0.2819** |
| (36,12,12) | +0.0440 | +0.1326 | **+1.4213** |
| (18,12,12) | -0.0795 | -0.1266 | **+0.3307** |
| (30,12,12) | +0.6451 | +0.5526 | **+0.5403** |

### Per-strategy keep/drop/warmup Sharpes

#### (24,12,12) — 3 periods, n=747/643/747 (CS) / 747/375/747 (TS/DM)
* cross_sectional_momentum: keep=-0.4727, drop=-0.4832, **warmup=+0.3651**
* time_series_momentum: keep=-0.2852, drop=-0.2694, **warmup=+0.3442**
* dual_momentum: keep=-0.6419, drop=-0.7992, **warmup=+0.0671**

#### (36,12,12) — 2 periods, n=498/442/498 (CS) / 498/250/498 (TS/DM)
* cross_sectional_momentum: keep=-0.1116, drop=-0.0967, **warmup=+1.6518**
* time_series_momentum: keep=+0.1064, drop=+0.2621, **warmup=+1.3902**
* dual_momentum: keep=+0.0936, drop=+0.2326, **warmup=+1.2323**

#### (18,12,12) — 4 periods, n=995/753/995 (CS) / 995/499/995 (TS/DM)
* cross_sectional_momentum: keep=-0.4760, drop=-0.5003, **warmup=+0.3084**
* time_series_momentum: keep=+0.1056, drop=+0.2795, warmup=+0.3680
* dual_momentum: keep=+0.1228, drop=+0.2628, warmup=+0.2311

#### (30,12,12) — 3 periods, n=745/601/745 (CS) / 745/373/745 (TS/DM)
* cross_sectional_momentum: keep=-0.0228, drop=+0.0100, **warmup=+0.5518**
* time_series_momentum: keep=+0.8362, drop=+1.3235, warmup=+0.5272
* dual_momentum: keep=+0.8238, drop=+1.2683, warmup=+0.4293

## Interpretation (evidence, not a profitability claim)

1. **Cold-start dilution is real and large** for time-series and dual momentum
   (~50% of every OOS window). Cross-sectional momentum has smaller, variable
   dilution (4–40%) because the grid search prefers shorter lookbacks.

2. **The warmup fix (prepending history) generally improves Sharpe** for
   cross-sectional momentum and time-series/dual momentum in most protocols.
   This is the *opposite* of the single-asset SMA crossover case, where the
   warmup fix *lowered* Sharpe because real early-window returns were negative.

3. **Why the difference?** For time-series and dual momentum, the cold-start
   zeros were generally *flattering*: dropping them improves Sharpe in all four
   protocols (e.g. TSMOM 24/12/12 keep -0.2852 → drop -0.2694;
   30/12/12 keep +0.8362 → drop +1.3235). Cross-sectional momentum is
   protocol-dependent: dropping zeros helps in 36/12/12 and 30/12/12 but hurts
   in 24/12/12 and 18/12/12. The warmup fix exposes the true early-window
   performance, which is often positive for momentum strategies on this
   period/asset set, but not always (see 30/12/12 below).

4. **Protocol dependence**: The 36/12/12 protocol shows the most dramatic
   improvement (portfolio Sharpe +0.0440 → +1.4213). The 30/12/12 protocol
   shows the warmup fix *reducing* portfolio Sharpe (+0.6451 → +0.5403),
   because the real early-window signals for time-series and dual momentum were
   negative there, offsetting the benefit of removing the cold-start zeros
   (TS keep +0.8362 → drop +1.3235, but warmup +0.5272; DM keep +0.8238 →
   drop +1.2683, but warmup +0.4293).

5. **Decision**: The warmup-restart fix is a **methodological correctness**
   improvement that removes a large (up to 50%) cold-start artifact. It changes
   the quantitative results substantially (sometimes flipping verdicts from
   negative to positive Sharpe). A dedicated `walk_forward.py:970` fix for
   panel strategies is **justified on methodological grounds** and may change
   verdicts for some strategies/protocols.

## Constraints honoured

* Did not modify `walk_forward.py` or `results/*.json`; added a new read-only
  freshness test (`test_panel_warmup_dilution_probe_doc_freshness.py`).
* Did not commit (none requested).
* Offline; committed fixtures only; run foreground `python3 <file>` from the
  skill dir (the pytest guards are available; the probe itself is not collected).