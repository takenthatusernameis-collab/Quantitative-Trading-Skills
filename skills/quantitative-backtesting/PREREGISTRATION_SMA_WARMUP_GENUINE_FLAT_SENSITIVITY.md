# Pre-Registration: SMA Warmup Genuine-Flat Prefix Sensitivity

**Date:** 2027-01-01
**Status:** PRE-REGISTRATION. Written before the sensitivity is run. This is a
measurement, not a verdict. It does not flip the `panel_warmup` default, does
not repin any published number, and does not change any threshold, pin,
fixture, grid, CLI default, or committed verdict.

**Companion measurement:** `skills/quantitative-backtesting/scripts/measure_sma_warmup_flat_prefix_sensitivity.py`
**Output:** `skills/quantitative-backtesting/WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json`
**Guard:** `skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py`

## 1. Question

The SMA warmup measurement attributes the cold/warm gap to the early window and
records that the warm path has 9 genuine-flat signal bars at the start of the
2022-07-02 test window (8 zero-return bars, one bar behind the signal path) in
three protocols:

| Protocol | Warm period | Test window | Genuine-flat signal bars | Leading zero returns |
|---|---|---:|---:|---:|
| train18_test12_step12 | idx 1 | 2022-07-02..2023-07-02 | 9 | 8 |
| train30_test12_step12 | idx 0 | 2022-07-02..2023-07-02 | 9 | 8 |
| train12_test6_step6 | idx 3 | 2022-07-02..2023-01-02 | 9 | 8 |

The early-window Sharpe is negative in four protocols: train24 (-0.4455),
train18 (-0.8584), train30 (-1.8289), and train12_test6 (-0.6001). The first,
second, and third of those contain the 2022-07-02 warm window above; the fourth
does not (its warm windows have 0 genuine-flat bars). The question is whether
the early-window negative Sharpe in the three affected protocols is materially
driven by those genuine-flat bars, or whether it survives their exclusion.

This is a falsification test of a plausible artifact explanation: that the
negative early-window Sharpe is partly a mechanical consequence of zero-return
bars produced by genuine flatness at the start of the window, rather than by
the trading that occurs in the window.

## 2. Fixed definition of the prefix

- Source of truth: the committed `WARMUP_SMA_CROSSOVER_PERIODS.json` and a
  fresh in-memory build from
  `skills/quantitative-backtesting/scripts/measure_sma_crossover_warmup_periods.py`.
- A warm period is **affected** iff its `zero_composition` has
  `genuine_flat_bars > 0` and `signal_leading_zeros > 0`.
- The prefix length `k` for an affected period is the number of leading zero
  returns in that period's warm `test_returns` (`_leading_zeros`).
- The sensitivity drops exactly those `k` leading warm return bars. It does not
  drop any other bars, and it does not alter the cold path.
- The early/tail boundary is date-preserving: for a period with cold leading
  zeros `W` and prefix `k`, the modified warm series is `warm[k:]` and is split
  at `W - k`. The modified tail therefore equals the original tail exactly, and
  the modified early equals the original early minus its first `k` bars. The
  modified full equals the original full minus those `k` bars per affected
  period.
- If an affected period has `W < k`, the run records `INSUFFICIENT_DATA` for
  that protocol instead of forcing an invalid split. In the committed data
  `W` is 48 or 60 and `k` is 8, so this does not trigger.

## 3. Pre-registered decision rule

Applied per protocol that has at least one affected period, using only the
modified warm decomposition and the original warm decomposition from the same
build:

- **Primary metric:** protocol-level pooled early-window Sharpe (warm), original
  vs modified.
- **Secondary metrics:** protocol-level pooled full-sample warm Sharpe, the
  affected period's own warm Sharpe, and `full minus cold tail` (the early-window
  pooled contribution), original vs modified.

Classification (pre-registered, no post-hoc thresholds):

- `FLAT_PREFIX_MATERIAL` if the early-window Sharpe improves by **>= 0.25** after
  excluding the flat prefix, OR it moves from negative to non-negative with an
  improvement of **>= 0.10**.
- `FLAT_PREFIX_NOT_MATERIAL` otherwise.
- `INSUFFICIENT_DATA` if the split is invalid or no affected period exists.

A full-sample improvement of `>= 0.25` is reported as secondary evidence but
does not by itself set the primary classification, because the early window is
the pre-registered question.

## 4. What would count as evidence

- `FLAT_PREFIX_MATERIAL` in one or more affected protocols would support the
  artifact explanation for the early-window negative Sharpe in those protocols.
  It would still not justify a default flip or a new verdict; it would only
  narrow the claim to the affected window/protocol.
- `FLAT_PREFIX_NOT_MATERIAL` would falsify the artifact explanation: the
  early-window negative Sharpe survives removing the genuine-flat prefix, so it
  is not primarily a zero-return-bar artifact.
- `INSUFFICIENT_DATA` would leave the question open and require a different
  measurement, not a silent default change.

The result is reported with the exact original and modified metrics, the
per-period prefix lengths, and the classification. No result is described as
profitable, robust, or production-ready.

## 5. Non-goals and constraints

- Do not change `panel_warmup`, the default, thresholds, pins, fixtures, the
  parameter grid, CLI defaults, or any committed verdict.
- Do not edit the committed `WARMUP_SMA_CROSSOVER_PERIODS.json` values. This
  sensitivity is a separate additive artifact.
- Do not use the result to re-open closed falsifications or to claim
  out-of-sample profitability.
- Do not add tolerances to existing determinism guards. The sensitivity guard
  must fail if the committed sensitivity JSON no longer equals a fresh build,
  if the affected-period set changes, or if the classification no longer
  matches the pre-registered rule.
- No commit unless explicitly authorized.

## 6. Reproduction

```bash
cd /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills
python3 skills/quantitative-backtesting/scripts/measure_sma_warmup_flat_prefix_sensitivity.py
python3 -m pytest skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py -q
```

The measurement re-runs the 12 cold/warm walk-forward analyses and post-processes
the returns; expected runtime is on the order of the existing warmup measurement
(about 12-15 s).