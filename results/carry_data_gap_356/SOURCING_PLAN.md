# Carry data gap and sourcing plan (session 356, 2026-12-23)

## Status

`skills/quantitative-backtesting/tests/test_walk_forward_etf_carry_benchmark_aware.py`
remains **DATA-BLOCKED / NOT IMPLEMENTED**. `CarryStrategy` is implemented in
`scripts/strategy_builder.py` but requires an `annualized_carry` column (or a
MultiIndex `carry` field). The committed ETF fixtures are OHLCV-only, so the
test returns an explicit `not_implemented` marker with no fabricated metrics.

Re-verified on 2026-12-23 across every committed real-market CSV:

- 125 CSV fixtures: 74 real-market, 51 synthetic.
- **0** real-market files contain `annualized_carry`, `carry`,
  `dividend_yield`, `dividend`, or `roll_yield`.
- 27 synthetic FX/futures files contain `annualized_carry`; they are explicitly
  marked SYNTHETIC in their provenance and are inadmissible for a real-market
  carry verdict.
- The 8 core ETF fixtures (SPY/QQQ/IWM/EFA/EEM/TLT/GLD/DBC) each have 2,608
  rows, 2015-01-02..2024-12-31, 6 columns, no carry.
- `index_etf_real` (7 files), `sector_etf` (9 files), and `commodity_real`
  (6 files) are real-market but OHLCV-only (6 or 7 columns, no carry).

Evidence: `results/carry_data_gap_356/manifest.tsv` (per-file schema, row
counts, date ranges, carry columns, synthetic flag, provenance JSON) and
`results/carry_data_gap_356/probe.py` (exit 0 = gap confirmed).

## What a real verdict requires

A true carry test needs a point-in-time annualized carry series per asset,
aligned to the committed OHLCV date index, with provenance that distinguishes
real from synthetic data.

- **Equity ETFs (SPY/QQQ/IWM/EFA/EEM):** dividend yield (annualized dividends /
  price) or a documented vendor carry proxy. The committed root fixtures are
  price-only; `index_etf_real` adds `adj_close` but no dividend series.
- **Bond/commodity ETFs (TLT/GLD/DBC and the sector/commodity universes):**
  roll yield / term-structure slope or the instrument's carry, from a real
  source.
- **Units/sign:** annualized decimal (e.g. 0.02 = 2%), explicit sign convention
  (positive carry = long), and a documented missing-data rule.
- **Point-in-time:** carry must be known at each signal date; no revised or
  backward-looking dividends/roll yields.
- **Provenance:** source, retrieval date, units, real/synthetic flag, and any
  adjustment/mapping. Synthetic carry is inadmissible for a real-market verdict.
- **No conflation with momentum:** the existing
  `test_walk_forward_carry_benchmark_aware_index_etf_real.py` deliberately uses
  a 12-month price-return proxy and is reported as a proxy result, not a true
  carry verdict. It must not be relabeled or presented as carry evidence.

## Conversion checklist for the ETF carry test

1. Source real carry data per asset; align to the date index; validate finite
   values, no look-ahead, and a documented missing-data rule before running.
2. Add an `annualized_carry` column to each ETF CSV (schema version bump) and
   record provenance in `PROVENANCE_ETF.json` (or the relevant provenance JSON).
   Do not alter OHLCV values.
3. Replace the `_factory` `NotImplementedError` with a `build_strategy("carry",
   json.dumps(params))` lookup from `strategy_builder.registry`, keeping the
   pre-registered `PARAM_GRID`, Protocol C (24m/12m/12m), 3 bps costs, book
   pricing, deflation, and PIT validation.
4. Run under the existing falsification thresholds (DSR p < 0.10, alpha p <
   0.05, positive OOS Sharpe and total return vs benchmark). Do not tune after
   seeing results; a null or NOT SUPPORTED verdict is valid.
5. Update `test_etf_carry_not_implemented.py` only when the stub is intentionally
   converted; retain the mutation check and the NOT IMPLEMENTED classification
   for the data-blocked state.
6. Re-run `results/carry_data_gap_356/probe.py`; if real carry data is added, the
   expected exit becomes 1 and the manifest must be regenerated with the source
   and synthetic flag.

## Acceptance criteria before calling it a carry verdict

- Every tested asset has non-null carry for every signal date used, or the
  missing-data rule is explicit and pre-registered.
- Carry is not a deterministic function of close or return (no proxy).
- Provenance marks the data real and names the source and retrieval date.
- Walk-forward PIT validation passes; held-out data is excluded in code.
- Results are net of realistic commissions/spreads/slippage and reported with
  the pre-registered DSR/alpha thresholds and uncertainty.
- The result reproduces from committed data and is distinguishable from the
  momentum-proxy test.

## Explicit non-goals

- Do not fabricate carry from OHLCV prices.
- Do not use synthetic FX/futures carry for a real ETF verdict.
- Do not present the price-return proxy test as a true carry verdict.
- Do not move thresholds, pins, fixtures, or CLI defaults to force a verdict.