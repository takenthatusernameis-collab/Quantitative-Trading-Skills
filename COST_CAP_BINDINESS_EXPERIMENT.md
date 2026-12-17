# Cost-Cap Bindiness Experiment — TSMOM triple panel

**Status:** pre-registered before measurement; results appended only after the run.
**Date:** 2026-12-17
**Data:** committed `skills/quantitative-backtesting/assets/example_data/real_market_data/triple_panel.csv` (AAPL/GOOGL/MSFT, 2020-01-02..2025-12-30, daily).
**Protocol:** walk-forward train 12 / test 6 / step 6 months, book pricing, deflation, PIT validation, `panel_warmup` default (no override).
**Locked grid:** `lookback=[20,60,120]`, `allow_short=[true,false]` (same grid as the committed `time_series_momentum_max_impact` baseline).
**Costs/settings:** commission 0.0002, slippage 0.0001, impact coefficient 1.0, ADV window 20, end 2025-07-02 (matches the committed baseline artifacts).

## Hypothesis

The `--max-impact` cap is inert at 5 bps on this large-cap triple panel (committed baseline
`time_series_momentum_max_impact` and `time_series_momentum_maximpact_0005` are byte-for-byte
identical at +22.5385% OOS / Sharpe 0.8989 / capacity book $9,547,472). The cap should begin to
bind only below some threshold, and the question is whether that threshold is inside a realistic
liquidity/cost range or so low that the documented "impact is negligible at realistic AUM"
conclusion survives.

## Falsification / decision criteria

Run a cap sweep (one variable: `max_impact`, all else locked). Compare each run to the committed
5 bps baseline.

- If a run at **0.5 bps** (`0.00005`) changes OOS total return by **> 1.0 percentage point** or
  changes the OOS Sharpe sign, the cap binds inside a realistic range and the "negligible impact"
  conclusion is falsified; report the first binding level.
- If 0.5 bps is inert (difference < 0.1 pp), run **0.05 bps** (`0.000005`) and repeat the test.
- If 0.05 bps is still inert, run **0.005 bps** (`0.0000005`) once; if still inert, conclude the
  cap is inert on this panel even at extreme caps and investigate the scaling path rather than
  treating it as evidence of realistic liquidity.
- Report per-period `book_diagnostic.gross_book`, `capacity_book`, and any position/participation
  change; a binding cap must show scaled weight changes and a lower capacity book, not just a
  different total return.

## Design correction (after first sweep; before controlled runs)

The first sweep used the locked multi-parameter grid, but `max_impact` is passed into **both**
the training and test return calculations used for per-period parameter selection
(`walk_forward.py` loop: `_calculate_strategy_returns(..., max_impact=max_impact, ...)` for
train and test). A tighter cap therefore changes `best_params_per_period`, so the sweep is
confounded: the 0.1 bps run's +25.14 pp vs the 5 bps baseline is mostly selection drift
(periods 5-6 switch from lookback 120 to 60; periods 7-8 were already 60/false), not a cap benefit.

Controlled design: a **single parameter combo** so the cap is the only variable, with caps
5 bps, 0.1 bps, and 0.05 bps. The first fixed combo tried (`lookback=120`, `allow_short=false`)
is not representative: its book is only ~3-5% of equity (gross book 0.048), so the cap is inert
by construction even at 0.05 bps. The controlled sweep therefore uses `lookback=120`,
`allow_short=true`, which the baseline selected for periods 0-3 and produces a full book
(gross book ~1.0). The baseline multi-grid 5 bps result remains the published reference, not
the controlled reference.

Decision criteria for the controlled runs:

- If 0.1 bps is inert vs 5 bps (< 0.1 pp total-return difference and identical capacity book),
  the cap binds below 0.1 bps; test 0.05 bps (already run in the confounded sweep, expected to bind).
- If 0.05 bps reduces total OOS return by > 1.0 pp and lowers the capacity book, the cap binds
  in the 0.05-0.1 bps bracket under fixed params.
- Report per-period gross book, capacity book, and turnover; a binding cap must show scaled
  weight changes, not only a different total.
- Do not attribute the confounded sweep's non-monotonicity to the cost model; attribute it to
  selection drift until the controlled runs separate the two.

## Pre-registered baseline (committed, not re-run for this experiment)

| Metric | Value |
|---|---|
| Strategy | `time_series_momentum`, multi-symbol, book pricing |
| `max_impact` | 0.0005 (5 bps) |
| Total OOS return | 0.22538494612811322 |
| OOS Sharpe | 0.8989088625231337 |
| Capacity book | 9,547,472.25947056 |
| n_periods | 9 |

## Command (run from `skills/quantitative-backtesting/scripts`)

```bash
env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum --multi-symbol --panel-pricing book \
  --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 \
  --impact-coefficient 1.0 --max-impact 0.00005 \
  --adv-window 20 --deflate \
  --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --end 2025-07-02 --output /tmp/costcap_0p5bps
```

Cap levels to try in order: `0.00005` (0.5 bps), then `0.000005` (0.05 bps), then
`0.0000005` (0.005 bps). Scratch outputs live in `/tmp`; no committed artifact is overwritten.

## Constraints

- `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only.
- Locked grid and all non-cap settings unchanged; no parameter tuning after seeing results.
- Do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults.
- Do not author V65; chain tally stays 64/64 NOT SUPPORTED.
- No profitability/robustness/production claim from an in-sample-style walk-forward result.

## Results (controlled fixed-parameter sweep)

Controlled run command (from `skills/quantitative-backtesting/scripts`; repeat with
`--max-impact 0.0005`, `0.00001`, `0.000005` and outputs `/tmp/fixedtrue_5bps`,
`/tmp/fixedtrue_0p1bps`, `/tmp/fixedtrue_0p05bps`):

```bash
env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum --multi-symbol --panel-pricing book \
  --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 \
  --impact-coefficient 1.0 --max-impact 0.000005 \
  --adv-window 20 --deflate \
  --param-grid '{"lookback":[120],"allow_short":[true]}' \
  --end 2025-07-02 --output /tmp/fixedtrue_0p05bps
```

All runs used `--param-grid '{"lookback":[120],"allow_short":[true]}'` (single combo), the
same data/protocol/costs as the baseline, `--end 2025-07-02`, and outputs under `/tmp`.
Each run exited 0.

| Run | max_impact | Total OOS return | OOS Sharpe | OOS vol | Capacity book | Max per-period gross book |
|---|---|---|---|---|---|---|
| Multi-grid 5 bps (published reference) | 0.0005 | 0.2253849461 | 0.8989088625 | 0.0703932041 | 9,547,472.26 | 1.0 |
| Fixed 120/true 5 bps | 0.0005 | 0.0803614498 | 2.9046736061 | 0.1700677823 | 11,200,064.75 | 1.0 |
| Fixed 120/true 0.1 bps | 0.00001 | 0.0798853403 | 2.9187142966 | 0.1681636129 | 11,200,064.75 | 1.0 |
| Fixed 120/true 0.05 bps | 0.000005 | 0.0773770619 | 3.1353034890 | 0.1508878914 | 11,200,064.75 | 1.0 |

Controlled differences vs fixed 5 bps:

- 0.1 bps: return −0.0476 pp (below the 0.1 pp inert threshold), Sharpe +0.0140, vol −0.0019.
- 0.05 bps: return −0.2984 pp (below the 1 pp falsification threshold), Sharpe
  +0.2306, vol −0.0192.
- Return effect is monotonic and small (≤ 0.30 pp at 0.05 bps); Sharpe is non-monotonic because
  volatility falls faster than return at the tightest cap.

### Demonstrated defect: book diagnostics ignore the active cap

The fixed runs show a second, independent problem. Per-period `book_diagnostic.gross_book`,
`net_exposure`, `gross_turnover`, and `capacity_book` are **identical across all three caps**
(see `/tmp/fixedtrue_5bps`, `/tmp/fixedtrue_0p1bps`, `/tmp/fixedtrue_0p05bps`), while
`reported_total_return` differs in several periods. The cause is in
`skills/quantitative-backtesting/scripts/walk_forward.py:5023` (`_window_book_diagnostic`):
it regenerates the **uncapped target book** with `strategy_target_weights(strategy, window_data)`
and passes that to `compute_book_diagnostic`; it does not receive or apply `max_impact`.
The execution path (`_calculate_strategy_returns`, around `walk_forward.py:4058-4120`) does scale
`held_book` by the cap and uses the scaled book for returns/costs. Therefore:

- The cap changes execution and returns, but the reported per-period and summary book
  diagnostics/capacity book are computed from the uncapped target book.
- The committed `capacity_book` under a binding cap is optimistic and is not comparable across
  caps. The 0.05 bps capacity book of $11,200,064.75 is the uncapped-target value, not the
  capped-execution capacity.
- This is a measurement/diagnostic inconsistency, not a change to returns or costs.

### What the controlled results do and do not show

- They show the cap has a small, monotonic return cost (≤ ~0.30 pp at 0.05 bps) and a
  volatility-reducing effect on this full-position fixed combo, with no material capacity
  reduction measurable in the summary.
- They do **not** establish the true binding threshold, because the reported capacity book and
  per-period book diagnostics are uncapped. The actual capped trade sizes/capacity are not
  exposed by the current summary.
- The earlier multi-grid sweep is not evidence of a cap benefit: the 0.1 bps multi-grid run's
  +25.14 pp vs 5 bps was parameter-selection drift (periods 5-6 switched to lookback 60;
  allow_short false), not a cap effect. The fixed-parameter runs separate the cap from selection.

## Next step for the next agent

The smallest verifiable fix is to make `_window_book_diagnostic` apply the same
`max_impact`/`impact_coefficient`/`adv_window`/`initial_capital` scaling to the book before
calling `compute_book_diagnostic`, or to pass the already-capped `held_book` from the execution
path into the per-period diagnostic. Then add a regression test with a synthetic capped book
asserting (a) diagnostics change when the cap binds and (b) uncapped/default runs are unchanged.
Verify the default/uncapped path stays byte-identical, rerun the focused walk-forward/cost
tests, and regenerate any capped committed artifacts (the committed `max_impact=0.0005` artifacts
are cap-inert and should be unaffected, but confirm).

## Post-fix re-verification (2026-12-17)

The book-diagnostic/max_impact fix described above is now implemented and committed in
`skills/quantitative-backtesting/scripts/walk_forward.py`:
- `_window_book_capacity` (walk_forward.py:4939): capacity_book reflects the run's max_impact cap;
  unset (None) resolves to the structural 5 bps reference, so the default/unset path is byte-identical.
- `_window_book_diagnostic` (walk_forward.py:5042): scales the held book by the same cap before
  `compute_book_diagnostic`, so gross_book/net_exposure/gross_turnover reflect the capped book.
- `out_of_sample_validation` threads max_impact/impact_model at both call sites (walk_forward.py:8552,
  8671).

Re-verified end-to-end on `assets/example_data/real_market_data/triple_panel.csv`
(time_series_momentum, book pricing, impact_coefficient=1.0, lookback=120, allow_short=true,
train12/test6/step6, end 2025-07-02, QUANT_ALLOW_HELDOUT unset), outputs under
`/tmp/fixedtrue_0.0005` and `/tmp/fixedtrue_0.000005`:

| max_impact | gross_book | net_exposure | gross_turnover | capacity_book | OOS return |
|---|---|---|---|---|---|
| 0.0005 (5 bps) | 1.0000 | 0.3675 | 0.2308 | 11,200,064.75 | 8.04% |
| 0.000005 (0.05 bps) | 0.8685 | 0.2940 | 0.2007 | 112,000.65 | 7.74% |

All four book_diagnostic fields and capacity_book now DIFFER across caps (previously identical — the
defect is fixed). Capped capacity (112,000.65) <= uncapped (11,200,064.75). OOS return difference =
0.30 pp, monotonic (lower cap -> lower return). Binding threshold <= 0.05 bps (0.1 bps was inert per
the session-291 table).

Regression: test_walk_forward_book_diagnostic_max_impact.py + test_walk_forward_benchmark_common_window.py
+ test_panel_reference_pinned.py: 35 passed; test_walk_forward.py -k "book or capacity or max_impact or
impact or walk_forward_book": 92 passed, 0 failed (pre-existing CrossSectionalMomentum quantile
warnings only). git diff --check clean.

Because the fix is applied, this doc's "Demonstrated defect" section (which reported capacity_book and
per-period diagnostics as identical across caps) describes the pre-fix state; the table above is the
post-fix ground truth. The committed max_impact=0.0005 artifacts remain cap-inert and unaffected, so no
capped committed artifact needs regeneration.