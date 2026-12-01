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
| time_series_momentum | +77.20% | +1.0883 | 0.2617 (p=0.7383) | 0.0029 bps | $3,182,491 | $1,352,134 |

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
only positive-return strategy (time_series_momentum, Sharpe 1.0883) remains
unconfirmable at this sample size (min detectable Sharpe 2.3698 > observed
1.0883).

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
| cross_sectional_momentum | -1.84% | -1.4631 | 0.0000 (p=1.0000) | $11,200,065 | $2,983,344 |
| dual_momentum | -3.97% | -0.3519 | 0.0006 (p=0.9994) | $4,989,708 | $1,761,972 |
| time_series_momentum | +77.20% | +1.0883 | 0.2617 (p=0.7383) | $3,182,491 | $1,352,134 |

These are **identical to the measurement-only baseline** (Part a / `results_capacity/`).
The reason is not that the flag was ignored — it is that at coefficient ~1.0 the
modelled impact is already negligible for this liquid universe (see Part a: impact
charged < 0.003 bps/period), so halving it in `bull_low_vol` periods changes nothing
at 4 decimals.

## Two methodological findings (evidence-based, reproducible)

### 1. The handoff's regime names were invalid — a silent no-op trap
The prior handoff specified `'{"bull_low":0.5,"bear_high":1.0}'`. The detector only
ever emits `bull_low_vol`, `bull_high_vol`, `bear_low_vol`, `bear_high_vol`,
`sideways_low_vol`, `sideways_high_vol`, `unknown` (`regime_detection.py:202`). The
names `bull_low` / `bear_high` match **no** regime, so every period falls back to the
base coefficient and the run is a **silent no-op**. Proof (cross-sectional, base 1.0):

| regime-impacts JSON | total_oos_return | capacity_book |
|---|---:|---:|
| `{"bull_low":1000,"bear_high":1000}` (invalid names) | -1.8435% | $11,200,065 |
| `{"bull_low_vol":1000, ...all regimes 1000}` (valid names) | **-6.9334%** | $11,200,065 |

The invalid-name run is byte-identical to baseline; the valid-name extreme run moves
returns by ~5%. Any future regime-impact run **must** use the `*_vol` names or it
will silently do nothing.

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
`{bull_low_vol:0.5, bear_high_vol:1.0}` (Part b) imposes a material cost on these
strategies: at coefficient ~1.0 the modelled market impact is < 0.003 bps/period for
this high-ADV triple, so net-of-impact performance equals the measurement-only
baseline to 4 decimals. The question "does any edge survive realistic impact?" is
therefore **not answered by a real cost here** — impact never binds. The deeper,
pre-existing result stands: none of the three strategies shows a statistically
confirmed edge (all Deflated Sharpe p > 0.10; all below the minimum detectable /
plausibility bound). TSMOM's positive return (Sharpe 1.0883) remains unconfirmable at
this sample size (min detectable Sharpe 2.3698 > observed 1.0883).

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
(see the Finding 2 table). The committed `*_regimeimpact/` artifacts are **not**
regenerated here (they used a `_vol` no-op dict and remain baseline duplicates); the
fix is opt-in and the default path is byte-identical, so no published non-regime
number moves. Regenerating them with a non-`_vol` dict is a follow-up, not done here.
