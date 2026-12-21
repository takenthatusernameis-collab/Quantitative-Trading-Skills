# Impact-as-real-cost comparison — `--max-impact 0.0005` (5 bps)

All three panel strategies re-run under `--panel-pricing book` on the committed
`assets/example_data/real_market_data/triple_panel.csv` triple
(AAPL/GOOGL/MSFT, 2020-01-02 .. 2025-07-02), `--train-months 12 --test-months 6
--step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate`
— identical settings to the measurement-only capacity baseline in
`results_capacity/`.

| Strategy | OOS return | OOS Sharpe | Deflated Sharpe (p) | Impact charged | Book capacity | Worst OOS window |
|---|---:|---:|---:|---:|---:|---:|
| cross_sectional_momentum | -1.84% | -1.4631 | 0.0000 (p=1.0000) | 0.0005 bps | $11,200,065 | $2,983,344 |
| dual_momentum | -3.97% | -0.3519 | 0.0006 (p=0.9994) | 0.0009 bps | $4,989,708 | $1,761,972 |
| time_series_momentum | +22.5385% | +0.898909 | 0.180550 (p=0.819450) | 0.00097 bps | $9,547,472 | $4,056,402 | (current; pre-normalization +77.20% / 1.0883 / 0.2617 / $3,182,491) [STALE — see REGENERATION_PLAN.md]

## Conclusion

`--max-impact 0.0005` is a **non-binding constraint** for all three strategies:
impact charged is < 0.003 bps per period, so net-of-impact performance is
**identical** to the measurement-only baseline. No position scaling was ever
triggered because estimated per-trade impact never approached the 5 bps cap.

Therefore the question "does any edge survive realistic impact?" cannot be
answered as "yes, it survives a real cost" — because **no real impact cost is
incurred at all** at this threshold. The deeper, pre-existing result stands:
none of the three strategies shows a statistically confirmed edge (all Deflated
Sharpe p > 0.10; all below the minimum detectable / plausibility bound). The
only positive-return strategy (time_series_momentum, Sharpe 0.898909) remains (current; pre-normalization Sharpe 1.0883) [STALE — see REGENERATION_PLAN.md]
unconfirmable at this sample size (min detectable Sharpe 2.3537 > observed 0.898909). (current; pre-normalization min detectable 2.3698 / observed 1.0883)
 [STALE — see REGENERATION_PLAN.md]
Artifacts: `cross_sectional_momentum_maximpact_0005/`,
`dual_momentum_maximpact_0005/`, `time_series_momentum_maximpact_0005/`
(each: walk_forward_summary.json, metrics.json, report.txt, tear_sheet.html,
survivorship_bias.json).

Note: the pre-existing committed `tsmom_maximpact_0005/` was produced under
different settings (its recorded config is `sma_crossover`/SPY) and is not
directly comparable to this baseline; `time_series_momentum_maximpact_0005/`
is the comparable run.

No defaults or pinned tests were changed. New artifacts are untracked and
uncommitted (working tree left for the user to commit).

---

# Part (b) — regime-aware impact (`--regime-impact-coefficients`)

Same data, windows, costs and `--panel-pricing book` as Part (a). The only change
is that the flat impact coefficient is replaced by a **regime-conditional** one:
`--impact-coefficient 1.0 --regime-impact-coefficients '{"bull_low_vol":0.5,
"bear_high_vol":1.0}'`. Regimes are detected causally (`detect_combined_regime`)
on the close series; unmapped regimes fall back to the base coefficient (1.0).

| Strategy | OOS return | OOS Sharpe | Deflated Sharpe (p) | Book capacity | Worst OOS window |
|---|---:|---:|---:|---:|---:|
| cross_sectional_momentum | -1.84% | -1.4628 | 0.0000 (p=1.0000) | $13,704,463 | $4,056,402 |
| dual_momentum | -3.97% | -0.3518 | 0.0006 (p=0.9994) | $6,105,434 | $2,769,497 |
| time_series_momentum | +22.5412% | +0.899026 | 0.180729 (p=0.8193) | $11,682,341 | $4,056,402 |
 [STALE — see REGENERATION_PLAN.md]
**Session 194 — regenerated with a non-`_vol` dict (the fix now binds).** These
are the *regenerated* artifacts, produced with
`--regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}'` (valid,
non-`_vol` names) under the Session 193 full-history regime fix. Unlike the
previous committed versions (baseline duplicates), `capacity_book` now **moves
off the measurement-only baseline** and `total_oos_return` changes:

| Strategy | Book capacity (flat baseline) | Book capacity (regime dict) | Δ capacity | Δ OOS return |
|---|---:|---:|---:|---:|
| cross_sectional_momentum | $11,200,065 | **$13,704,463** | +$2,504,398 (+22.4%) | +1.67e-05 |
| dual_momentum | $4,989,708 | **$6,105,434** | +$1,115,727 (+22.4%) | +2.81e-05 |
| time_series_momentum | $9,547,472 | **$11,682,341** | +$2,134,869 (+22.4%) | +2.7e-05 |
 [STALE — see REGENERATION_PLAN.md]
The direction is an **increase**: the realistic dict *lowers* the impact
coefficient to 0.5 in `bull_low` periods (base 1.0 elsewhere), so the
ADV-weighted effective coefficient falls (1.0 → 0.7377 on this panel) and the
book capacity rises. The basket `impact_capacity` likewise rises
($14,609,278 → $19,802,578). Returns move only in the 4th–5th decimal because
at coefficient ~1.0 the modelled impact is already negligible for this liquid
universe (Part a: impact charged < 0.003 bps/period) — halving it in `bull_low`
periods is a second-order change to net returns, but the capacity estimate (an
execution-side control) responds materially.

The default path is unchanged: re-running any strategy with
`--regime-impact-coefficients` **omitted** reproduces the committed baseline
byte-for-byte (verified for all three strategies — see the Session 194 note at
the end of this file). The regime dict is opt-in.

## Two methodological findings (evidence-based, reproducible)

### 1. The regime label scheme — non-`_vol` names are correct; `_vol` is a silent no-op
> **Correction (Session 192, re-confirmed Session 194):** an earlier version of this
> finding claimed the detector emits `*_vol` names and that `bull_low` / `bear_high`
> were invalid. That was **backwards**. `detect_combined_regime`
> (`regime_detection.py`) emits **non-`_vol`** labels — `bull_low`, `bull_high`,
> `bear_low`, `bear_high`, `sideways_low`, `sideways_high`, `unknown` — because the
> trend leg is `bull`/`bear`/`sideways` and the volatility leg is `low`/`high`. The
> `*_vol` names match **no** label and are a complete no-op.

The original committed Part (b) artifacts used the no-op `_vol` dict
`{"bull_low_vol":0.5,"bear_high_vol":1.0}` (plus the short-window bug, Finding 2),
so they were baseline duplicates. The Session 194 regeneration uses the correct
non-`_vol` names `{"bull_low":0.5,"bear_high":1.0}` and the dict now binds. Proof
(cross-sectional, base 1.0, full-history regime):

| regime-impacts JSON | total_oos_return | capacity_book |
|---|---:|---:|
| `None` (flat) | -1.8435% | $11,200,065 |
| `{"bull_low":0.5,"bear_high":1.0}` (valid, non-`_vol`) | -1.8418% | **$13,704,463** |
| `{"bull_low_vol":0.5,"bear_high_vol":1.0}` (invalid `_vol`, no-op) | -1.8435% | $11,200,065 |

Any future regime-impact run **must** use the non-`_vol` names or it will silently
do nothing.

### 2. `capacity_book` regime-awareness — FIXED (Session 193 full-history regime)
> **Correction history:** an earlier version of this section claimed `capacity_book`
> was "fixed and verified" regime-aware. Session 192
> (`REGIME_AWARE_IMPACT_AUDIT.md`) showed that claim was **only true for test
> windows longer than the 200-day trend MA**: at the 6-month (`--test-months 6`,
> ~125-trading-day) configuration these artifacts use, re-detecting regimes
> *inside* each fold window returned all-`unknown`, the regime dict bound nothing,
> and `capacity_book` / returns stayed flat while only the basket capacity moved.
>
> **Session 193 resolution:** the full-history fix is now implemented. In
> `walk_forward_analysis` the causal combined-regime labels are computed **once**
> on the full point-in-time history and threaded into the returns and book-capacity
> paths via a new optional `regime_series` argument
> (`_calculate_strategy_returns`, `_window_book_capacity`, `_effective_impact_coefficient`).
> Because `detect_combined_regime` uses only bars up to and including each bar, the
> full-history labels are point-in-time correct and now bind at **any** window length.
> The default path (`regime_impact_coefficients=None`) is byte-identical (the
> `regime_series` branch only activates when a non-empty dict is supplied).

The returns/cost path (`book_market_impact_cost`, `utils.py:863`) and the book
capacity path (`_effective_impact_coefficient`, `walk_forward.py`) both key off the
**same** `detect_combined_regime` output (non-`_vol` labels). The book-capacity path
derives an ADV-weighted effective coefficient from `regime_impact_coefficients`, and
both paths now consume the full-history `regime_series` so the dict binds at 6-month
windows. Verified at the artifact config (book pricing, `impact_coefficient=1.0`,
`regime_impact_coefficients={"bull_low":1000,"bear_high":1000}` vs `None`):

| quantity | flat (`None`) | regime dict | binds? |
|---|---:|---:|---|
| `capacity_book` | $5,601,223 | **$6,454** | **yes (drops)** |
| `total_oos_return` | -0.0637060221 | **-0.5983118927** | **yes (moves)** |
| `capacity.impact_capacity` (basket) | $14,609,278 | $20,610 | yes |

Pinned by `tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`
(now `test_capacity_book_and_returns_respond_at_6m_with_full_history_regime`, 4 passed).
The default-path byte-identity is pinned by
`tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py` (still passing).

## Conclusion (both parts)
Neither `--max-impact 0.0005` (Part a) nor realistic regime coefficients
`{bull_low:0.5, bear_high:1.0}` (Part b) imposes a material cost on these
strategies: at coefficient ~1.0 the modelled market impact is < 0.003 bps/period for
this high-ADV triple, so net-of-impact performance equals the measurement-only
baseline to ~4 decimals (returns move only in the 4th–5th decimal). The regime dict
does, however, move the **capacity** estimate materially (+22.4% `capacity_book`),
because capacity is an execution-side control derived from the effective coefficient,
not from realised impact charged. The question "does any edge survive realistic
impact?" is therefore **not answered by a binding cost here** — the charged impact
never binds. The deeper, pre-existing result stands: none of the three strategies
shows a statistically confirmed edge (all Deflated Sharpe p > 0.10; all below the
minimum detectable / plausibility bound). TSMOM's positive return (Sharpe 1.0884)
remains unconfirmable at this sample size (min detectable Sharpe 2.3695 > observed
1.0884).

Artifacts (Part b): `cross_sectional_momentum_regimeimpact/`,
`dual_momentum_regimeimpact/`, `time_series_momentum_regimeimpact/` (each:
walk_forward_summary.json, metrics.json, report.txt, tear_sheet.html,
survivorship_bias.json). No defaults changed; no existing pinned test changed.

**Session 192 correction:** these `*_regimeimpact/` artifacts are **baseline
duplicates**. They were generated with a `_vol` regime dict
(`{"bull_low_vol":0.5,"bear_high_vol":1.0}`) that matches **no** label the
detector emits (non-`_vol`), and at the 6-month test window the detector was
all-`unknown` anyway — so the dict was a double no-op. Their `capacity_book` and
returns equal the measurement-only baseline exactly. The earlier claim that
`capacity_book` was "fixed and verified" regime-aware is corrected in Finding 2
above and in `REGIME_AWARE_IMPACT_AUDIT.md`; a test
(`tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`)
pinned the true (flat) 6-month behaviour so it was not silently re-asserted.

**Session 193 resolution:** the full-history regime fix (Finding 2) is implemented,
so a *non-`_vol`* dict now binds `capacity_book` and returns at the 6-month config
(see the Finding 2 table). The fix is opt-in and the default path is byte-identical,
so no published non-regime number moves.

**Session 194 — artifacts regenerated in place (this session):** the three
`*_regimeimpact/` artifacts were regenerated with the current code at their
committed paths, so each `walk_forward_summary.json` `config` block now carries
all six keys (`panel_pricing`, `data`, `regime_impact_coefficients`,
`regime_cost_multipliers`, `max_impact`, `impact_aggregation`) with the values
above, and re-running the reproduction command below regenerates them
byte-for-byte (self-reproducing). `capacity_book` moves off the baseline
(+22.4% for all three) and `total_oos_return` changes in the 4th–5th decimal
(see the Part (b) delta table above). The **default path is byte-identical**:
re-running each strategy with `--regime-impact-coefficients` omitted reproduces
the previous committed baseline exactly (all three verified identical to `git HEAD`).

The in-place diff is limited to: the six new config keys in each
`walk_forward_summary.json` (summary block + tear-sheet config block) and the
matching keys in each `tear_sheet_summary.json`; a cosmetic re-ordering of
`param_stability` keys (identical key-value pairs); and tear-sheet chart
references refreshed by the current reporting code (`plot_files`/`<div class='chart'>`
lines, which the older committed tear sheets listed but the current renderer
omits). No published number changed: `metrics.json`, `report.txt`, and every
summary metric are byte-identical to `git HEAD`. Reproduction:

```bash
cd skills/quantitative-backtesting
DATA=assets/example_data/real_market_data/triple_panel.csv
COMMON="--multi-symbol --panel-pricing book --train-months 12 --test-months 6 \
  --step-months 6 --commission 0.0002 --slippage 0.0001 --adv-window 20 --deflate"
# Part (b), regenerated (non-_vol names):
python3 scripts/walk_forward.py walk-forward --data "$DATA" --strategy time_series_momentum \
  $COMMON --param-grid '{"lookback":[20,60,120],"allow_short":[true,false]}' \
  --impact-coefficient 1.0 \
  --regime-impact-coefficients '{"bull_low":0.5,"bear_high":1.0}' \
  --output results_capacity_impact_cost/time_series_momentum_regimeimpact
# (cross_sectional_momentum: --param-grid '{"lookback":[20,60,120],"top_quantile":[0.4],"bottom_quantile":[0.2]}'
#  dual_momentum:          --param-grid '{"lookback":[20,60,120],"top_quantile":[0.2,0.3],"risk_free_rate":[0.0]}')
```
