# Warmup-Restart (Cold-Start) Dilution Probe — Findings

Read-only probe: `skills/quantitative-backtesting/tests/_probe_walk_forward_warmup_dilution.py`
(not a `test_*`; pytest does not collect it). Run foreground from the skill dir:

```
cd skills/quantitative-backtesting
python3 tests/_probe_walk_forward_warmup_dilution.py
```

Offline, committed fixtures only (`assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv`).
No published number is changed; no `results/*.json` is written; `walk_forward.py`,
any `test_*`, and the fixtures are untouched. `git status --porcelain` shows only the
new probe file.

## What it measures

`walk_forward_analysis` computes the OOS signal on the test window ALONE
(`scripts/walk_forward.py:970`, `test_signals = strategy.generate_signals(test_data)`).
For `sma_crossover` (slow SMA = 50) the first 49 bars of every OOS window have an
undefined slow SMA, so the strategy is flat and those bars enter `test_returns` as
`0.0` (only the first `EXECUTION_WARMUP_BARS = 2` bars are NaN-dropped). The
CPCV-style path (`scripts/walk_forward.py:4385-4407`) instead prepends history
(`pd.concat([warmup_data, window_data])`) so the early bars carry real signals.

For each OOS period the probe reports the leading cold-start bars vs the period
length (dilution fraction) and the pooled OOS Sharpe three ways:

* **keep** — published convention (cold-start `0.0` bars kept),
* **drop** — leading cold-start flat bars removed from the record,
* **warmup** — signals regenerated with full prior history prepended (the fix).

## Results (sma_crossover, grid fast=20/slow=50, 2bps+1bps, triple AAPL/MSFT/GOOGL)

Cold-start dilution is **~19.5% of every OOS window in every cell** (49 cold bars
out of ~250-bar 12-month windows), identical across assets and protocols:

| protocol (train/test/step) | cold/len (per period) | dilution |
|---|---|---|
| (24,12,12) | 49/251, 49/250, 49/252 | 0.194–0.196 |
| (36,12,12) | 49/250, 49/252 | 0.194–0.196 |
| (18,12,12) | 49/252, 49/250, 49/251, 49/250 | 0.194–0.196 |
| (30,12,12) | 49/250, 49/251, 49/250 | 0.194–0.196 |

Pooled **portfolio** OOS Sharpe (equal-weight triple):

| protocol | keep (published) | drop (cold bars removed) | warmup (the fix) |
|---|---|---|---|
| (24,12,12) | +0.0363 | +0.0703 | **-0.0260** |
| (36,12,12) | +1.0848 | +1.2353 | +0.9980 |
| (18,12,12) | +0.2336 | +0.2916 | **+0.0330** |
| (30,12,12) | +0.7025 | +0.8133 | **+0.1819** |

Per-asset keep/drop/warmup Sharpes (n keep/drop/warm identical within a cell;
drop has ~143 fewer bars = 3×~48 cold bars for the 3-period cells):

* (24,12,12): AAPL +0.3006/+0.3598/+0.1995, MSFT -0.4144/-0.4342/-0.2535,
  GOOGL +0.1642/+0.2027/-0.0093 (n = 747/606/747).
* (36,12,12): AAPL +1.2798/+1.4490/+1.1496, MSFT +0.4344/+0.5076/+0.6888,
  GOOGL +0.8012/+0.9084/+0.5753 (n = 498/404/498).
* (18,12,12): AAPL +0.0565/+0.0902/+0.0266, MSFT +0.4087/+0.4815/+0.0180,
  GOOGL +0.1017/+0.1337/+0.0316 (n = 995/807/995).
* (30,12,12): AAPL +0.0802/+0.1185/-0.0729, MSFT +1.0088/+1.1488/+0.2866,
  GOOGL +0.4821/+0.5548/+0.1866 (n = 745/604/745).

## Interpretation (evidence, not a profitability claim)

1. The cold-start dilution is **real and large** (~19.5% of every OOS window), but
   it does **not flatter** the published result. Removing the cold-start zeros
   (`drop`) raises Sharpe only marginally; replacing them with **real** early-bar
   returns (`warmup`, the actual fix) **lowers** the portfolio OOS Sharpe in 3 of
   4 protocols (24/12/12: +0.0363 → -0.0260; 18/12/12: +0.2336 → +0.0330;
   30/12/12: +0.7025 → +0.1819) and leaves the best cell roughly flat
   (36/12/12: +1.0848 → +0.9980).
2. The reason is that the cold-start `0.0` bars were *diluting* the published
   Sharpe downward relative to dropping them, but the **real** early-window returns
   are on average negative, so the warmup fix removes a small positive bias and
   exposes a weaker (often negative) OOS record.
3. **Decision:** the warmup-restart fix does **not** rescue the SMA crossover
   verdict — every cell remains NOT SUPPORTED (raw Sharpe stays positive in most
   cells but the Deflated Sharpe p-value already exceeds 0.10; see
   `test_walk_forward_sma_crossover_protocol_sensitivity_real_triple_aapl_msft_googl.py`).
   A dedicated `walk_forward.py:970` repin session is therefore **not justified on
   verdict-changing grounds**; the pinned NOT SUPPORTED verdicts are robust to the
   warmup correction. The fix remains a *methodological correctness* improvement
   (it removes a ~19.5% cold-start artifact), not a verdict changer.

## Constraints honoured

* Did not modify `walk_forward.py`, any `test_*`, or `results/*.json`.
* Did not commit (none requested).
* Offline; committed fixtures only; `pytest`/matplotlib unavailable — run foreground
  `python3 <file>` from the skill dir.