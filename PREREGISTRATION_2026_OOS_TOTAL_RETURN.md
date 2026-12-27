# Pre-registration — 2026 out-of-sample test of the fixed SMA-crossover rule on a total-return basis

- Status: PRE-REGISTRATION (written before the committed record/runner/guard).
- Date: 2026-12-27.
- Scope: one separate confirmatory test on a total-return basis, using the same
  fixed rule, data window, split, costs, and four criteria as the price-only
  2026 study. It does **not** modify, re-threshold, or re-pool the price-only
  record.
- Companion artifacts: `run_2026_oos_total_return.py`,
  `skills/quantitative-backtesting/assets/example_data/real_market_data/2026_oos_total_return/`,
  `results/2026_oos_total_return/2026_oos_total_return_record.json`,
  `results/2026_oos_total_return/2026_oos_total_return_summary.md`, and
  `skills/quantitative-backtesting/tests/test_2026_oos_total_return.py`.

## 1. Hypothesis (fixed rule, not fitted on 2026)

The same fixed SMA-crossover rule that produced the price-only 2026 OOS record
also produces positive out-of-sample risk-adjusted returns (Sharpe > 0) net of
2 bps commission + 1 bps slippage on the 2026 test window, with
multiple-benchmark deflated alpha ratio > 0.5 and tradable capacity above the
advertised 100,000 initial capital, when returns and signals are measured on a
total-return basis (dividends included).

This is a separate pre-registered test, not a re-run of the price-only study and
not a substitute for it. The price-only 2026 record remains
`NOT SUPPORTED`; this study can only add a total-return reading.

Exact rule (single asset, long-only, total-return returns):

- Strategy: `sma_crossover`, `fast_period = 10`, `slow_period = 30`.
- Position: +1 (full long) when fast SMA > slow SMA, else 0 (flat). No shorting.
- Signals use only data available up to and including the decision bar; the
  engine runs with `--validate-point-in-time`.
- Costs: commission 0.0002 (2 bps) + slippage 0.0001 (1 bps) per round trip.
- Market impact: linear, coefficient 0.1, ADV window 20 (the advertised setting).
- Initial capital: 100,000.
- No parameter search, no grid, no re-selection on 2026. The headline test is
  the fixed-parameter run, not the walk-forward re-selection layer.

## 2. Data and price basis

- Instruments: AAPL (strategy) and MSFT (second benchmark).
- Frequency: daily bars, 2020-01-02 through 2026-12-24 (last 2026 trading day).
- Price basis: **total return**. The dataset is built by applying Yahoo's
  dividend/split-adjusted close (`adj_close`, from the chart API with
  `events=div,splits`) to the same split-adjusted price-only OHLCV panel used by
  the price-only study. Per row, `factor = adj_close / raw_close`; open/high/low/
  close are scaled by `factor`; volume is unchanged share count; `raw_close` is
  retained for audit. The 1754-date index is identical to the price-only panel
  (Yahoo's extra 2025-12-31 bar is excluded so both studies share one date
  index and split).
- Source/provenance: `.../real_market_data/2026_oos_total_return/` with
  `AAPL.csv`, `MSFT.csv`, and
  `PROVENANCE_2026_OOS_TOTAL_RETURN.json` (source, fetch time, parameters, row
  counts, date range, per-file SHA-256, raw-close hashes, construction, and
  limitations). The data are snapshotted; reproduction does not require network
  access.
- Consistency checks (enforced by the runner and guard):
  - Fetched raw `close` matches the committed 2020-2025 fixtures and the
    committed 2026 snapshot exactly for every shared date (max absolute
    mismatch 0.0).
  - The adjusted panel has 1754 rows and exactly the price-only date index.
  - `raw_close` equals the raw fixture/snapshot close for every date.
  - Adjusted OHLC is positive and internally ordered; adjusted close equals
    `raw_close * factor` by construction.
- Survivorship: AAPL and MSFT are persistent large-caps; no delisting
  survivorship issue arises in this window. This is a single-name, single-pair
  test, not a cross-section, so no index-membership survivorship correction is
  claimed.
- Known limitation (pre-registered, not corrected here): Yahoo `adj_close` is
  adjusted using the dividend/split history available at fetch time; daily
  returns equal total returns including dividends paid in each interval. Volume
  is unadjusted share volume. Capacity is a raw-dollar ADV quantity and is
  therefore taken from the raw-price-basis run (see §4).

## 3. Chronological split (date-defined, not fraction-guessed)

The split is defined by calendar dates and then realized with row fractions
computed from the assembled panel. Because the total-return panel has the same
1754 dates as the price-only panel, the split is identical:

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

The primary total-return 2026 OOS verdict is the conjunction of these four
fixed criteria, all evaluated on the 2026 test slice with the fixed rule and
costs:

1. `oos_sharpe_gt_zero`: net-of-cost test Sharpe > 0, on the total-return
   series.
2. `oos_total_return_positive`: net-of-cost test total return > 0, on the
   total-return series.
3. `deflated_alpha_ratio_gt_threshold`: multiple-benchmark deflated alpha
   ratio > 0.5 (2 benchmarks: AAPL primary, MSFT second), on total-return
   series.
4. `capacity_gt_initial_capital`: estimated strategy capacity (notional) at the
   advertised impact coefficient (0.1) > 100,000.

Capacity is a raw-dollar ADV quantity. The runner therefore runs the same
fixed-rule test on the raw-price panel as well and uses that run's capacity for
criterion 4. The adjusted run's capacity is reported alongside as a cross-check;
the runner asserts the two capacities are identical (the point-in-time capacity
reads the final 20-day ADV window, which is post-dividend with an adjustment
factor of 1.0). If they ever differ, the raw-basis capacity is used and the
record says so. No criterion may be dropped, re-thresholded, or re-weighted
after seeing results.

- Primary total-return verdict = `SUPPORTED` only if all four pass; otherwise
  `NOT SUPPORTED` (the total-return hypothesis is not confirmed).
- No criterion may be dropped, re-thresholded, or re-weighted after seeing results.
- If the run cannot be completed or the data/split check fails, the result is a
  reported failure/inconclusive, not a substitute run with different settings.

## 5. Secondary robustness reading (not part of the primary verdict)

The repository's walk-forward layer (`run_walk_forward_robustness`, month-based
rolling windows) re-selects parameters per window. On the full 2020-2026 panel
its windows include pre-2026 and 2026 data and therefore use in-window
selection; it is not a pure 2026 OOS estimate. It is reported as a whole-sample
secondary robustness reading on the total-return series only, and it does NOT
determine the primary total-return verdict. Its in-window selection is stated
wherever it is quoted.

## 6. Multiple testing and data-mining controls

- This is one primary pre-registered total-return test (AAPL vs MSFT, 2026), in
  addition to the separately pre-registered price-only test. No other
  configuration is tested on 2026 as part of this pre-registration.
- Deflated alpha uses 2 benchmarks; no additional benchmark or parameter
  configurations are searched on 2026.
- 2026 data is not used for rule selection, threshold choice, cost choice, or
  split design (the split is date-defined before the run).
- The price-only and total-return tests are two pre-registered specifications
  of the same hypothesis on the same window. They are not pooled, and neither
  is selected because it looks better. The price-only verdict stands unchanged.
  A family-wise claim across both would require a deflation adjustment across
  the two tests; none is claimed here.
- Any additional variant (other symbols, other costs, other windows) would be a
  separate pre-registration or explicitly labeled exploratory, and would not be
  folded into either primary verdict.

## 7. Pre-registered interpretation and limits

- `SUPPORTED` means only: the four fixed criteria passed on the 2026 test slice
  under the stated total-return, single-name, 2-benchmark, fixed-cost
  assumptions. It is not a profitability, robustness, or production-ready
  claim, and it does not generalize to other symbols, periods, or price bases.
- `NOT SUPPORTED` means at least one primary criterion failed on the 2026 test
  slice; this is a falsification result, not evidence that the rule is
  unprofitable in general.
- The result is a single-window, ~1-year, single-pair test. It has low power
  for small effects; the test-resolution block (minimum detectable alpha) will
  be reported beside the deflated-alpha criterion.
- Total returns include dividends; the price-only record excludes them. The two
  are separate specifications, not a decomposition that attributes the
  difference to dividends alone (signals, benchmark alignment, and the
  adjusted-price path all change).
- Price-only returns, a single split, and no execution-latency/fill modeling
  beyond the cost/impact assumptions are stated limitations of the price-only
  study; this study inherits them and adds the total-return data caveats.

## 8. Reproduction and artifacts

- Total-return dataset: `.../real_market_data/2026_oos_total_return/` (AAPL.csv,
  MSFT.csv, PROVENANCE_2026_OOS_TOTAL_RETURN.json). Existing price-only
  fixtures and the 2026 price-only snapshot are unchanged. The committed,
  hash-pinned snapshot is authoritative; the runner and guard reproduce
  offline from it.
- Build/audit script: `build_2026_oos_total_return.py` is non-destructive by
  default. It refetches from Yahoo, builds the frames in memory, compares them
  to the committed CSVs, and writes nothing. If every CSV hash matches it prints
  OK and exits 0. If Yahoo has revised `adj_close` (observed max relative close
  difference ~6e-7 on ~1160 rows), it reports the difference and exits 2
  without modifying the snapshot. `--write` is an explicit, deliberate
  regeneration that requires re-pinning hashes/record and review; it is not
  part of the normal reproduction path.
- Runner: `run_2026_oos_total_return.py` (builds/validates both panels, verifies
  the date split, runs the fixed-rule primary test on the total-return panel,
  cross-checks capacity on the raw panel, runs the secondary walk-forward
  reading, and writes a JSON + markdown record).
- Guard: `test_2026_oos_total_return.py` re-runs the evaluation and asserts the
  split boundaries, pinned total-return metrics/verdict, raw-capacity
  cross-check, dataset provenance/tamper checks, and that the price-only
  2026 record and its pinned metrics are unchanged.
- No existing metric, threshold, grid, fixture, CLI default, or committed JSON
  artifact is modified. The only new code is the runner, its guard, the build
 /audit script, and the new data/provenance files.

## 9. Reproduction commands (after implementation)

Offline, from the committed snapshot (the authoritative path):

```
python3 run_2026_oos_total_return.py
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  -q -p no:cacheprovider --tb=short
```

Optional network audit of the committed snapshot against Yahoo (writes nothing
unless `--write` is passed explicitly; exit 2 means Yahoo revised `adj_close`
and the committed snapshot remains authoritative):

```
python3 build_2026_oos_total_return.py
```