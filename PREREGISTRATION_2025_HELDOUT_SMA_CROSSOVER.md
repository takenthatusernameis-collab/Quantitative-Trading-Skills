# Pre-registration — 2025 held-out evaluation of the fixed SMA-crossover rule

- Status: PRE-REGISTRATION (frozen before any code or data change for this test).
- Date: 2026-12-29.
- Scope: one primary confirmatory test, one pre-registered data window, fixed rule.
- Companion record to be produced only after this file is frozen: a 2025
  out-of-sample (OOS) falsification record plus a regression guard.

## 1. Hypothesis (fixed rule, not fitted on 2025)

The same fixed SMA-crossover rule used by the repository's pre-registered
simple-momentum hypothesis produces positive out-of-sample risk-adjusted returns
(Sharpe > 0) net of 2 bps commission + 1 bps slippage on calendar 2025, with a
multiple-benchmark deflated alpha ratio > 0.5 and tradable capacity above the
advertised 100,000 initial capital.

This is a new evaluation window, not a re-fit. The rule and all thresholds are
frozen from `PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md` and the existing
simple-momentum pre-registration. No parameter search, grid, or re-selection is
performed on 2020-2025. The headline test is the fixed-parameter run.

Exact rule (single asset, long-only, price returns):

- Strategy: `sma_crossover`, `fast_period = 10`, `slow_period = 30`.
- Position: +1 (full long) when fast SMA > slow SMA, else 0 (flat). No shorting.
- Signals use only data available up to and including the decision bar; the
  engine runs with `--validate-point-in-time`.
- Costs: commission 0.0002 (2 bps) + slippage 0.0001 (1 bps) per round trip.
- Market impact: linear, coefficient 0.1, ADV window 20 (the advertised setting).
- Initial capital: 100,000.
- No parameter search, no grid, no re-selection on 2025. The headline test is
  the fixed-parameter run, not the walk-forward re-selection layer.
- `--run-split test` evaluates only the 2025 test slice; the engine's
  train/validation windows are methodology/PIT controls and signal warm-up, not
  fitting steps.

## 2. Data

- Instruments: AAPL (strategy) and MSFT (second benchmark).
- Frequency: daily bars, 2020-01-02 through 2025-12-30 (last available 2025
  trading day in the committed fixtures).
- Price basis: split-adjusted `close`, price returns only (dividends excluded).
  This matches the committed 2020-2025 real fixtures, which are price-only
  (no `adj_close`/`dividends` columns).
- Source: only the committed 2020-2025 fixtures
  (`skills/quantitative-backtesting/assets/example_data/real_market_data/AAPL.csv`,
  `MSFT.csv`). No 2026 data, no network fetch, no live data.
- Committed fixture SHA-256 (must be unchanged):
  - AAPL: `c11738a7db02b564ba3df3be32780c9e1c128889c34f86fb7f8ee65c43bbcc9a`
  - MSFT: `ef74c20de6cb8bebe1d97ca91857b82f96e523ee0ac349a2d671f0a17d24b253`
- Survivorship: AAPL and MSFT are persistent large-caps; no delisting
  survivorship issue arises in this window. This is a single-name, single-pair
  test, not a cross-section, so no index-membership survivorship correction is
  claimed.
- Known limitation (pre-registered, not corrected here): price returns exclude
  dividends. A total-return variant is a separate, explicitly pre-registered
  study and is not part of this pre-registration.

## 3. Chronological split (date-defined, not fraction-guessed)

The split is defined by calendar dates and then realized with row fractions
computed from the assembled 2020-2025 panel:

| Split | Date range | Rows (expected) |
|---|---|---|
| Train | 2020-01-02 .. 2023-12-29 | 1006 |
| Validation | 2024-01-02 .. 2024-12-31 | 252 |
| Test (2025 OOS) | 2025-01-02 .. 2025-12-30 | 249 |
| Total | 2020-01-02 .. 2025-12-30 | 1507 |

Fractions are `train = 1006/1507`, `val = 252/1507`, `test = 249/1507`, but
the runner must search for floating-point-safe fractions that realize the exact
integer boundaries (the engine computes `int(n*frac)` and
`int(n*frac) + int(n*val_frac)`). The runner must verify from the engine's
`train_val_test_split` output that `test_start == 2025-01-02`,
`test_end == 2025-12-30`, `train_end == 2023-12-29`, `val_start == 2024-01-02`,
and that the sizes are exactly 1006 / 252 / 249 with zero pairwise overlap.
If floating-point boundary rounding shifts a row, the runner adjusts fractions
by whole-row increments and re-verifies; it does not silently accept a shifted
test window.

Because the rule has no fitted parameters, the train/validation windows are
methodology/PIT controls and signal warm-up, not fitting steps. The 2025 test
bars are never used for any selection, threshold choice, cost choice, or split
design (the split is date-defined before the run).

## 4. Primary 2025 held-out criteria (conjunction)

The primary 2025 held-out verdict is the conjunction of these four fixed
criteria, all evaluated on the 2025 test slice with the fixed rule and costs:

1. `oos_sharpe_gt_zero`: net-of-cost test Sharpe > 0.
2. `oos_total_return_positive`: net-of-cost test total return > 0.
3. `deflated_alpha_ratio_gt_threshold`: multiple-benchmark deflated alpha
   ratio > 0.5 (2 benchmarks: AAPL primary, MSFT second).
4. `capacity_gt_initial_capital`: estimated strategy capacity (notional) at the
   advertised impact coefficient (0.1) > 100,000.

- Primary 2025 verdict = `SUPPORTED` only if all four pass; otherwise
  `NOT SUPPORTED` (the 2025 hypothesis is not confirmed).
- No criterion may be dropped, re-thresholded, or re-weighted after seeing
  results.
- If the run cannot be completed or the data/split check fails, the result is a
  reported failure/inconclusive, not a substitute run with different settings.
- The test is a single pre-registered rule. It is not a family-wise claim across
  the other 2025 family evaluations (dual momentum and z-score mean reversion,
  which were evaluated under their own pre-registrations). The 2025 window now
  contains three separate rule-level evaluations; this pre-registration covers
  only the fixed SMA rule, and its verdict is not pooled with the others.

## 5. Multiple testing and data-mining controls

- One primary pre-registered test (fixed SMA rule, AAPL vs MSFT, 2025). No other
  configuration is tested on 2025 as part of this pre-registration.
- Deflated alpha uses 2 benchmarks; no additional benchmark or parameter
  configurations are searched on 2025.
- 2025 data is not used for rule selection, threshold choice, cost choice, or
  split design (the split is date-defined before the run).
- The fixed rule was frozen before this 2025 evaluation; 2025 is untouched by
  any fitting or selection. The 2026 protocol's validation window included
  2024-01-02..2025-12-30, but no parameters or thresholds were selected there;
  the 2025 evaluation therefore remains out-of-sample for the fixed rule.
  It is not an independent replication of the 2026 protocol's holdout, and the
  two windows share study history.
- Any additional variant (reverse pair, other symbols, total-return basis, or
  different costs) would be a separate pre-registration or explicitly labeled
  exploratory, and would not be folded into the primary 2025 verdict.

## 6. Pre-registered interpretation and limits

- `SUPPORTED` means only: the four fixed criteria passed on the 2025 test slice
  under the stated price-only, single-pair, 2-benchmark, fixed-cost assumptions.
  It is not a profitability, robustness, or production-ready claim, and it does
  not generalize to other symbols, periods, or total-return basis.
- `NOT SUPPORTED` means at least one primary criterion failed on 2025; this is a
  falsification result, not evidence that the rule is unprofitable in general.
- The result is a single-window, ~1-year, single-pair test. It has low power for
  small effects; the test-resolution block (minimum detectable alpha) will be
  reported beside the deflated-alpha criterion.
- Price-only returns, a single split, and no execution-latency/fill modeling
  beyond the cost/impact assumptions are stated limitations.

## 7. Reproduction and artifacts

- Runner: `run_2025_heldout_sma.py` (builds/validates the 2020-2025 panels,
  realizes the date split, runs the fixed-rule primary test, writes a JSON +
  markdown record, and refuses to run unless `QUANT_ALLOW_HELDOUT=1`).
- Record: `results/2025_heldout_sma/2025_heldout_sma_record.json`
  (deterministic: no wall-clock or elapsed fields).
- Summary: `results/2025_heldout_sma/2025_heldout_sma_summary.md`.
- Guard: `skills/quantitative-backtesting/tests/test_2025_heldout_sma_guard.py`
  (ungated; pins the committed record, split, fixture hashes, and the unchanged
  2026 primary / top-2 held-out artifacts, with mutation proofs).
- Reproduction test: `skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py`
  (gated by `QUANT_ALLOW_HELDOUT=1`; re-runs the analysis into temporary
  directories and asserts byte-identical record/summary and equality to the
  committed artifacts).
- Integrity pins: the 2026 primary record SHA-256 must remain
  `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`; the top-2
  held-out artifacts must remain
  `f351f019dfd31b6efbf421bed04dbf713b415a1d0aabaeb429383f40d22958c0` and
  `4eb07703dc6ae01fece6441444eabea3b8ee9804f1d8cfed61a5f46c17419acf`.
  The runner and guard fail closed if any of these change.
- No existing metric, threshold, grid, fixture, CLI default, or committed JSON
  artifact is modified. The only code changes are additive: a new runner, a new
  pre-registration, and new tests.

## 8. Reproduction commands (after implementation)

```
/tmp/quant_venv/bin/python run_2025_heldout_sma.py            # gated; exit 0 with GATED message
QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python run_2025_heldout_sma.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2025_heldout_sma_guard.py \
  skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py \
  -q -p no:cacheprovider --tb=short   # reproduction test skips without the override
```

## 9. Non-goals

- No carry data sourcing (offline carry fixtures are unavailable; the momentum
  fallback is invalid and is not a substitute).
- No reopening of closed falsifications (64/64 NOT SUPPORTED).
- No tuning of thresholds, pins, fixtures, grids, or CLI defaults to force
  SUPPORT.