# Pre-registration — 2026 out-of-sample test of the fixed SMA-crossover rule

- Status: PRE-REGISTRATION (written before any code or data change for this test).
- Date: 2026-12-27.
- Scope: one primary confirmatory test, one pre-registered data window, fixed rule.
- Companion record to be produced only after this file is frozen: a 2026
  out-of-sample (OOS) falsification record plus a regression guard.

## 1. Hypothesis (fixed rule, not fitted on 2026)

An SMA-crossover trend-following strategy produces positive out-of-sample
risk-adjusted returns (Sharpe > 0) net of 2 bps commission + 1 bps slippage on
the 2026 test window, with multiple-benchmark deflated alpha ratio > 0.5 and
tradable capacity above the advertised 100,000 initial capital.

This is the same fixed rule that the repository's pre-registered simple-momentum
hypothesis uses, applied to a data window (calendar 2026) that is not present in
any committed fixture. The rule and all thresholds below are frozen from the
existing pre-registration and are not re-fit, re-tuned, or re-chosen on 2026.

Exact rule (single asset, long-only, price returns):

- Strategy: `sma_crossover`, `fast_period = 10`, `slow_period = 30`.
- Position: +1 (full long) when fast SMA > slow SMA, else 0 (flat). No shorting.
- Signals use only data available up to and including the decision bar; the
  engine runs with `--validate-point-in-time`.
- Costs: commission 0.0002 (2 bps) + slippage 0.0001 (1 bps) per round trip.
- Market impact: linear, coefficient 0.1, ADV window 20 (the advertised setting).
- Initial capital: 100,000.
- No parameter search, no grid, no re-selection on 2026. The headline test is
  the fixed-parameter run, not the walk-forward re-selection layer.

## 2. Data

- Instruments: AAPL (strategy) and MSFT (second benchmark).
- Frequency: daily bars, 2020-01-02 through 2026-12-24 (last 2026 trading day).
- Price basis: split-adjusted `close`, price returns only (dividends excluded).
  This matches the committed 2020-2025 real fixtures, which are price-only
  (no `adj_close`/`dividends` columns). The 2026 snapshot is taken from the same
  Yahoo chart endpoint and reduced to the same OHLCV schema (no `adj_close`).
- 2020-01-02..2025-12-30: committed fixtures
  (`skills/quantitative-backtesting/assets/example_data/real_market_data/AAPL.csv`,
  `MSFT.csv`), unchanged.
- 2026-01-02..2026-12-24: newly fetched on 2026-12-27 and snapshotted under
  `.../real_market_data/2026_oos/` with a provenance JSON (source, fetch time,
  request parameters, row counts, date range, per-file SHA-256, schema, and the
  price-only limitation). The snapshot is committed data for reproducibility; no
  refetch is required to reproduce the test offline.
- Survivorship: AAPL and MSFT are persistent large-caps; no delisting
  survivorship issue arises in this window. This is a single-name, single-pair
  test, not a cross-section, so no index-membership survivorship correction is
  claimed.
- Known limitation (pre-registered, not corrected here): price returns exclude
  dividends. A total-return variant is a separate, explicitly pre-registered
  study and is not part of this test.

## 3. Chronological split (date-defined, not fraction-guessed)

The split is defined by calendar dates and then realized with row fractions
computed from the assembled panel:

| Split | Date range | Rows (expected) |
|---|---|---|
| Train | 2020-01-02 .. 2023-12-29 | 1006 |
| Validation | 2024-01-02 .. 2025-12-30 | 501 |
| Test | 2026-01-02 .. 2026-12-24 | 247 |
| Total | 2020-01-02 .. 2026-12-24 | 1754 |

Fractions are `train = 1006/1754`, `val = 501/1754`, `test = 247/1754`. The
runner must verify from the engine's `train_val_test_split` output that
`test_start == 2026-01-02`, `test_end == 2026-12-24`, `train_end == 2023-12-29`,
and `val_start == 2024-01-02`, with no overlap. If floating-point boundary
rounding shifts a row, the runner adjusts fractions by whole-row increments and
re-verifies; it does not silently accept a shifted test window.

Because the rule has no fitted parameters, the train/validation windows are
methodology/PIT controls and signal warm-up, not fitting steps. The 2026 test
bars are never used for any selection.

## 4. Primary 2026 OOS criteria (conjunction)

The primary 2026 OOS verdict is the conjunction of these four fixed criteria,
all evaluated on the 2026 test slice with the fixed rule and costs:

1. `oos_sharpe_gt_zero`: net-of-cost test Sharpe > 0.
2. `oos_total_return_positive`: net-of-cost test total return > 0.
3. `deflated_alpha_ratio_gt_threshold`: multiple-benchmark deflated alpha
   ratio > 0.5 (2 benchmarks: AAPL primary, MSFT second).
4. `capacity_gt_initial_capital`: estimated strategy capacity (notional) at the
   advertised impact coefficient (0.1) > 100,000.

- Primary 2026 verdict = `SUPPORTED` only if all four pass; otherwise
  `NOT SUPPORTED` (the 2026 hypothesis is not confirmed).
- No criterion may be dropped, re-thresholded, or re-weighted after seeing results.
- If the run cannot be completed or the data/split check fails, the result is a
  reported failure/inconclusive, not a substitute run with different settings.

## 5. Secondary robustness reading (not part of the primary verdict)

The repository's walk-forward layer (`run_walk_forward_robustness`, month-based
rolling windows) re-selects parameters per window. On the full 2020-2026 panel
its windows include pre-2026 and 2026 data and therefore use in-window
selection; it is not a pure 2026 OOS estimate. It is reported as a
whole-sample secondary robustness reading only, and it does NOT determine the
primary 2026 verdict. Its in-window selection is stated wherever it is quoted.

## 6. Multiple testing and data-mining controls

- One primary pre-registered test (AAPL vs MSFT, 2026). No other configuration
  is tested on 2026 as part of this pre-registration.
- Deflated alpha uses 2 benchmarks; no additional benchmark or parameter
  configurations are searched on 2026.
- 2026 data is not used for rule selection, threshold choice, cost choice, or
  split design (the split is date-defined before the run).
- Any additional variant (e.g., the reverse MSFT-vs-AAPL pair, other symbols,
  total-return basis, or different costs) would be a separate pre-registration
  or explicitly labeled exploratory, and would not be folded into the primary
  verdict.

## 7. Pre-registered interpretation and limits

- `SUPPORTED` means only: the four fixed criteria passed on the 2026 test slice
  under the stated price-only, single-name, 2-benchmark, fixed-cost assumptions.
  It is not a profitability, robustness, or production-ready claim, and it does
  not generalize to other symbols, periods, or total-return basis.
- `NOT SUPPORTED` means at least one primary criterion failed on 2026; this is a
  falsification result, not evidence that the rule is unprofitable in general.
- The result is a single-window, ~1-year, single-pair test. It has low power for
  small effects; the test-resolution block (minimum detectable alpha) will be
  reported beside the deflated-alpha criterion.
- Price-only returns, a single split, and no execution-latency/fill modeling
  beyond the cost/impact assumptions are stated limitations.

## 8. Reproduction and artifacts

- New 2026 snapshot: `.../real_market_data/2026_oos/` (AAPL_2026.csv,
  MSFT_2026.csv, PROVENANCE_2026_OOS.json). Existing fixtures unchanged.
- Combined 2020-2026 panels are built at runtime from committed 2020-2025
  fixtures + the committed 2026 snapshot, with continuity/schema/duplicate/
  boundary checks (no committed derived panels required).
- Runner: `run_2026_oos.py` (builds/validates panels, realizes the date split,
  runs the fixed-rule primary test, reports the secondary walk-forward reading,
  writes a JSON + markdown record).
- Guard: `test_2026_oos_sma_crossover.py` re-runs the evaluation and asserts the
  split boundaries, pinned metrics (relative tolerance), the primary verdict, and
  fails if the 2026 snapshot is missing/altered (mutation checks). It also
  guards default parity of `run_hypothesis_test` (defaults remain
  0.6/0.2/0.2 with walk-forward, so existing pinned results are unchanged).
- No existing metric, threshold, grid, fixture, CLI default, or committed JSON
  artifact is modified. The only code change is backward-compatible optional
  date-split/walk-forward inclusion arguments with identical defaults.

## 9. Reproduction commands (after implementation)

```
python3 run_2026_oos.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short
```