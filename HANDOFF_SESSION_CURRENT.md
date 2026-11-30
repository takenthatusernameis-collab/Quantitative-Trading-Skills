# Handoff — Session Current — Dual Momentum & TSMOM walk-forward on panel complete

## Prior assignment executed
Ran walk-forward analyses for `dual_momentum` and `time_series_momentum` on the AAPL/MSFT/GOOGL panel (4521 rows, 3 symbols) to compare cross-strategy performance and regime dependence.

Steps completed:
1. Ran walk-forward for `dual_momentum` with param grid `{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}` — 12/6/6 month windows, costs 2bps/1bps, book pricing, --deflate.
2. Ran walk-forward for `time_series_momentum` with param grid `{"lookback":[20,60,120],"allow_short":[true,false]}` — same windows/costs/pricing.
3. Compared OOS Sharpe, Deflated Sharpe, test resolution, and regime robustness across all three strategies (including prior `cross_sectional_momentum` results).

## What changed
- Generated `skills/quantitative-backtesting/results_dual_momentum/` (walk_forward_summary.json, metrics.json, report.txt, tear_sheet.html, survivorship_bias.json).
- Generated `skills/quantitative-backtesting/results_tsmom/` (same artifacts).
- Working tree has modified/new files in these two result directories only.

## Verified (exact numbers)

### Cross-Sectional Momentum (from prior session)
- Overall OOS Sharpe: **-1.4624** (negative)
- Deflated Sharpe Ratio: **~0.000** (p-value 0.999999) — not significant
- Test resolution: minimum detectable Sharpe **1.7903** (observed -1.4624) — sample cannot resolve
- Overfitting Risk: **low** (parameter stability: lookback=120 selected in 8/9 periods)
- Regime robustness: **insufficient_data** (fewer than two regimes with enough observations)

### Dual Momentum
- Overall OOS Sharpe: **-0.3516** (negative)
- Total OOS Return: **-3.97%**
- Deflated Sharpe Ratio: **0.0006** (p-value 0.9994, expected max Sharpe 1.1733, 50 trials) — not significant
- Test resolution: minimum detectable Sharpe **1.8527** (observed -0.3516) — sample cannot resolve
- Overfitting Risk: **low** (lookback=120 selected in 7/9 periods; top_quantile inert — grid did not change behaviour)
- Regime robustness: **insufficient_data** (fewer than two regimes with enough observations)
- Book diagnostic: gross book 0.104, net exposure 0.104, periods with book 115/1110

### Time-Series Momentum (TSMOM)
- Overall OOS Sharpe: **+1.0886** (positive)
- Total OOS Return: **+77.23%**
- Deflated Sharpe Ratio: **0.2623** (p-value 0.7377, expected max Sharpe 1.4984, 52 trials) — not significant
- Test resolution: minimum detectable Sharpe **2.3688** (observed 1.0886) — **BEYOND PLAUSIBILITY BOUND** (plausible max Sharpe 2.0); sample measures sample, not strategy
- Overfitting Risk: **low** (lookback=120 selected in 7/9 periods; allow_short=true selected in 4/9 early periods, then false)
- Regime robustness: **insufficient_data** (fewer than two regimes with enough observations)
- Book diagnostic: gross book 0.472, net exposure 0.386, periods with book 131/634
- Note: early periods (0-3) show extreme gross book (3.0) and net exposure (±3.0) — likely leverage explosion before risk controls engage

## Cross-strategy comparison

| Metric | Cross-Sectional Momentum | Dual Momentum | Time-Series Momentum |
|--------|-------------------------|---------------|---------------------|
| OOS Sharpe | -1.4624 | -0.3516 | **+1.0886** |
| OOS Return | — | -3.97% | **+77.23%** |
| Deflated Sharpe | ~0.000 | 0.0006 | 0.2623 |
| Deflated p-value | 0.999999 | 0.9994 | 0.7377 |
| Min Detectable Sharpe | 1.7903 | 1.8527 | 2.3688 |
| Observed vs Min | -1.4624 < 1.7903 | -0.3516 < 1.8527 | 1.0886 < 2.3688 |
| Beyond Plausibility? | No | No | **Yes** (2.3688 > 2.0) |
| Overfitting Risk | low | low | low |
| Regime Robustness | insufficient_data | insufficient_data | insufficient_data |
| Param Stability (lookback) | 120 (8/9) | 120 (7/9) | 120 (7/9) |

## Constraints honored
- No commit. Offline; committed fixtures only.
- `pytest` unavailable; used direct foreground `python3 <file>` from skill dir.
- Did NOT modify `walk_forward.py`, any `test_*`, committed `results/*.json`, or pinned expectations.
- Working tree clean except for generated results in `skills/quantitative-backtesting/results_dual_momentum/` and `results_tsmom/`.

## What remains unresolved
- `walk_forward.py` regime analysis integration bug: CLI converts panel dict to MultiIndex DataFrame before calling `add_regime_analysis_to_results`, which then fails to find `'close'` column (columns are `('close', 'SYM')`). Regime analysis silently dropped for all three strategies.
- `measure_resolution_vs_sample_size.py` does not support panel data (expects single-symbol benchmark files in same directory).
- **No strategy shows a statistically significant Deflated Sharpe** after multiple-testing correction.
- **No strategy has adequate test resolution** (observed Sharpe < minimum detectable Sharpe for all three).
- TSMOM's positive OOS Sharpe (+1.0886) is **not confirmable** at this sample size — the minimum detectable Sharpe (2.3688) exceeds the plausibility bound (2.0).
- TSMOM early periods show extreme leverage (gross book 3.0) suggesting potential risk control issues.
- Family PBO from prior session showed **strong overfitting signal** (PBO=1.0, mean_oos_rank=0.35) — the strategy family does not generalize.

## Approaches already failed / cautions (do not repeat)
- Do NOT run `measure_resolution_vs_sample_size.py --data` on panel data without single-symbol benchmarks.
- Do NOT expect `walk_forward.py` CLI `--regime-*` flags to enable regime analysis; they are for regime-aware cost modeling only. Regime analysis is automatic but broken for panels.
- `background_process` runs in separate FS namespace — run tests foreground with `python3 <file>`.
- `--data` takes ONE path; `--multi-symbol` needs a `symbol`/`ticker` column.
- Family PBO requires a pre-computed family returns CSV (date index + one column per strategy/configuration).
- TSMOM `allow_short=true` in early periods produces extreme gross book exposure (3.0) — investigate position sizing / risk controls.

## One precise next task for the next agent
**Investigate the regime analysis bug in `walk_forward.py` to enable regime diagnostics for panel data.** The bug prevents regime robustness assessment for all three strategies, which is critical given the "insufficient_data" verdict that may be an artifact of the bug rather than true data limitation.

Steps:
1. Locate where `add_regime_analysis_to_results` is called in `walk_forward.py` (around line where panel dict is converted to MultiIndex).
2. The issue: panel data is loaded as a dict of DataFrames, converted to MultiIndex for processing, but `add_regime_analysis_to_results` expects a single-symbol DataFrame with a 'close' column.
3. Fix: either (a) run regime detection per-symbol and aggregate, or (b) compute a panel-level regime indicator (e.g., equal-weighted index) and pass that to regime analysis.
4. Verify the fix by re-running one walk-forward with `--regime-*` flags and confirming `regime_robustness` in summary is populated with actual regime Sharpe spreads.

Alternative: Run the walk-forward analyses with `--impact-coefficient > 0` to get capacity estimates and market-impact participation measurements for all three strategies.

Do NOT change defaults or pinned tests. Preserve clean working tree.

(End of file)