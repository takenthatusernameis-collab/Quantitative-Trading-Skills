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

### 2. `capacity_book` regime-awareness — CORRECTED (Session 192 audit)
> **Correction:** an earlier version of this section claimed `capacity_book` was
> "fixed and verified" regime-aware. Session 192
> (`REGIME_AWARE_IMPACT_AUDIT.md`) showed that claim is **only true for test
> windows longer than the 200-day trend MA**. At the 6-month
> (`--test-months 6`, ~125-trading-day) configuration these very artifacts use,
> `detect_combined_regime` returns all-`unknown`, the regime dict binds nothing,
> and `capacity_book` / returns stay flat while only the basket capacity moves.
> See the audit for the full evidence and the precise fix.

The returns/cost path (`book_market_impact_cost`, `utils.py:863`) and the book
capacity path (`_effective_impact_coefficient`, `walk_forward.py:4388`) both key
off the **same** `detect_combined_regime` output (non-`_vol` labels). The
book-capacity path was extended to derive an ADV-weighted effective coefficient
from `regime_impact_coefficients`, so the default (`None` / `{}`) path is
byte-identical. That extension is **inert at 6-month windows** (all-`unknown`
labels), so it does not change the numbers in this directory's artifacts.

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
detector emits (non-`_vol`), and at the 6-month test window the detector is
all-`unknown` anyway — so the dict is a double no-op. Their `capacity_book` and
returns equal the measurement-only baseline exactly. The earlier claim that
`capacity_book` was "fixed and verified" regime-aware is corrected in Finding 2
above and in `REGIME_AWARE_IMPACT_AUDIT.md`; a new test
(`tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`)
pins the true (flat) 6-month behaviour so it is not silently re-asserted.
