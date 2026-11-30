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
