# Panel Warmup Protocol Sweep — Report

Methodological sensitivity report (read-only). Locked default remains `panel_warmup=False`.
No profitability claim. Numbers reproduce from `/tmp/quant_venv/bin/python` sweep run.

## Summary table (warm − cold OOS Sharpe)

| family | 24/12/12 | 36/12/12 | 18/12/12 | 30/12/12 | 12/12/12 |
|---|---|---|---|---|---|
| sma_crossover | -0.0623 | -0.0868 | -0.2006 | -0.5207 | — |
| time_series_momentum | +0.4185 | +0.9392 | +0.2237 | -0.3472 | — |
| dual_momentum | -0.5905 | +0.1275 | +0.1864 | -0.3077 | -0.2004 |
| multi_pair_zscore | +0.1196 | +0.1549 | -0.1923 | -0.2567 | — |

## Sign flips (cold→warm OOS Sharpe sign change)
- sma_crossover: 24/12/12 (+0.0363→-0.0260), 30/12/12
- time_series_momentum: 24/12/12 (-0.2697→+0.1488), 36/12/12, 18/12/12

## Conclusion
Effect direction is family- and protocol-dependent, including sign flips and a case
where warmup lowers portfolio Sharpe. No consistent sign-safe effect. Locked default
stays `False`. No default change, re-pin, or profitability claim. Full cell data in
`PANEL_WARMUP_SWEEP_RESULTS.json`.
""" filePath">
/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/PANEL_WARMUP_PROTOCOL_SWEEP.md