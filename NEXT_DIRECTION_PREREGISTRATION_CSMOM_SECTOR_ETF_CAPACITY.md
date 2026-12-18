# Next Methodological Direction — Pre-Registration: Cross-Sectional Momentum Capacity on `sector_etf`

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Pre-registration for a capacity/liquidity hypothesis test (NOT a profitability claim; not a V-number)
**Parent:** `HANDOFF_SESSION_300.md` (next-task suggestion: "Cross-sectional momentum on `sector_etf` / `index_etf_real` / `largecap_single_name_real` (same CSMOM class, different panel)"); extends the capacity/liquidity strand (sessions 297–300: commodity TSMOM, futures TSMOM, futures CSMOM — all NOT SUPPORTED on capacity).
**Chronology:** Grid, criteria, cost model, walk-forward window, and capacity parameters are locked HERE before any measurement; nothing is tuned to a result.

---

## 0. Why this direction is genuinely distinct

The capacity/liquidity strand has tested these (strategy × panel) combinations on committed real fixtures:

| Strategy | Panel | Result | Artifact |
|---|---|---|---|
| TSMOM | commodity_real | NOT SUPPORTED (5/5 fail) | `results/commodity_tsmom_capacity_hypothesis.json` |
| TSMOM | futures_real | NOT SUPPORTED (5/5 fail) | `results/futures_tsmom_capacity_hypothesis.json` |
| CSMOM | futures_real | NOT SUPPORTED (5/5 fail) | `results/futures_csmom_capacity_hypothesis.json` |

Two open questions remain untested on committed real data:

1. **Does CSMOM capacity hold on an ETF asset class?** The futures CSMOM test used commodity/futures liquidity (lower ADV). Sector ETFs (XLB…XLY) are diversified liquid large-caps; their ADV notional is structurally much higher than single commodity/futures contracts. A CSMOM test on `sector_etf` adds the first CSMOM-on-ETF capacity data point and extends the (strategy × asset-class) grid.
2. **Carry is data-blocked.** The suggested "carry-strategy capacity on `futures_real`" is NOT cleanly executable: `load_data` does not add `annualized_carry`, and no committed panel carries it (grep of the skill: only `strategy_builder.py` *expects* it). `CarryStrategy` would fall back to a 12-month price-momentum proxy (`strategy_builder.py:3043`), which "conflates carry with momentum." A test labeled "carry" using that fallback would be methodologically invalid, so this pre-registration does **not** use carry. This is recorded as evidence, not a task to re-run.

This pre-registration addresses open question 1 with a clean, bounded test. It makes **no profitability claim** and does not extend the 65/65 falsification chain (this is a capacity/liquidity measurement, not a V-number).

---

## 1. Chosen Direction

**Cross-sectional momentum capacity on the committed `sector_etf` real panel** (9 sector ETFs: XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY).

- **In-scope assets:** `sector_etf/` committed real fixtures only (9 ETFs). No synthetic, no live network, no carry proxy.
- **Strategy class:** `cross_sectional_momentum`, `lookback ∈ {63, 126, 252}`, `top_quantile = 0.4`, `bottom_quantile = 0.2` (asymmetric quantiles; same as the futures CSMOM test).
- **Pricing/cost convention:** `panel_pricing="book"` with book-based transaction costs charged on gross turnover, borrow on short legs, funding on gross exposure > 1x. 3 bps round-trip base (2 bps commission + 1 bps slippage). ETF `multiplier = 1` (volume is shares, `close` is $/share, so `volume * close` is the correct ADV notional — no contract multiplier).
- **Benchmark:** equal-weight buy-and-hold of the 9 sector ETFs over the common OOS window.
- **Walk-forward protocol:** train 12 / test 12 / step 12 months; `panel_warmup=False`; `apply_deflation=True`; `validate_pit=True`; `QUANT_ALLOW_HELDOUT` unset (full committed history; no held-out carve-out).
- **Capacity parameters:** identical to the futures CSMOM test (10% max participation, 0.1 impact coefficient, 5 bps max impact, 20-bar ADV window, linear impact model, 3%/yr borrow, 3%/yr funding, 5%/yr borrow cap, 3%/yr funding cap, leverage 1.0, short exposure 0.5).
- **Thresholds:** identical to the existing capacity tests for cross-class comparability — final capacity > $50M, oos_min_capacity > $25M, min/median trend > 0.5, book final > $50M, book oos_min > $25M. (Sector ETF ADV is structurally higher; a SUPPORTED outcome here would be a legitimate cross-class contrast, not a claim of profitability or edge.)

---

## 2. Pre-Registered Evaluation Criteria

Falsification: hypothesis is **NOT SUPPORTED** if ANY criterion fails; SUPPORTED only if ALL pass. Honest reporting for every criterion regardless of outcome. No profitability claim.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Final capacity (basket, impact + participation constrained) > $50M | $50,000,000 |
| 2 | Walk-forward `oos_min_capacity` (basket) > $25M | $25,000,000 |
| 3 | Capacity trend min/median ratio > 0.5 | 0.5 |
| 4 | Book-based capacity on final window > $50M | $50,000,000 |
| 5 | Book-based `oos_min_capacity_book` > $25M | $25,000,000 |

Plus a regression guard: the participation-rate sensitivity sweep (5%/10%/15%/20%) must be monotonic in the sense that capacity does not increase as participation is relaxed beyond what the binding constraint allows; the binding asset and whether impact vs participation binds must be reported (same diagnostic structure as the prior capacity tests).

---

## 3. Arms / Design (locked before measurement)

One arm: the CSMOM grid above on the 9-sector-ETF panel, with the full cost model and capacity estimation per walk-forward period. No additional arms, levels, or lookbacks are added after seeing any measurement. The only reported sensitivity is the locked participation-rate sweep (5/10/15/20%) as a regression guard.

---

## 4. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any CSMOM-on-`sector_etf` measurement. The design (strategy, grid, cost model, capacity params, thresholds, walk-forward) is adopted from the already-executed futures CSMOM capacity test so the result is directly comparable across strategy × asset class. No number is tuned to this measurement. The locked futures CSMOM results and all prior artifacts are not modified.

---

## 5. Constraints (unchanged from the chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.
- Offline, committed real fixtures only; no live network; no synthetic data; **no carry proxy / no fabricated data**.
- No V65; do not extend the falsification evaluation chain (65/65 unchanged).
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults.
- Real data only for evaluations; no profitability/production-readiness claim.
- All regression guards remain green; do not commit unless explicitly asked.
- The locked audit, prior capacity results, and the commodity fixed-selection diagnostic are not modified; this is a separate artifact.

---

## 6. Deliverable

1. This pre-registration (locked before measurement).
2. A CSMOM-on-`sector_etf` results table: OOS Sharpe/total return, the five capacity criteria vs thresholds, binding asset, full-panel capacity detail (impact / participation / cost-adjusted), and the participation-rate sweep.
3. An honest verdict (SUPPORTED or NOT SUPPORTED) with a statement of what is and is not concluded — explicitly separating capacity from profitability and noting that a SUPPORTED capacity outcome does not imply a profitable or production-ready strategy.
4. A new results artifact (e.g., `results/sector_etf_csmom_capacity_hypothesis.json`) and a short outcome note; prior capacity artifacts remain untouched.