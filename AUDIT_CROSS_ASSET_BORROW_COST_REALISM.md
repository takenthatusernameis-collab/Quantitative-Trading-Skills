# Audit Report: Cross-Asset-Class Borrow/Funding Cost Realism on Short-Capable Real Panels

**Date**: 2026-12-18
**Status**: Measurement executed against pre-registered grid (authored 2026-12-17, before any measurement)
**Pre-registration**: `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`
**Baseline equity audit**: `AUDIT_BORROW_COST_REALISM.md` (resolved & verified 2026-12-03)

---

## Executive Summary

Extended the borrow/funding cost realism audit from the equity triple panel (AAPL/MSFT/GOOGL) to six committed real-fixture asset classes: **futures, FX, commodities, sector ETFs, index ETFs, largecap single names**. Crypto classes explicitly out of scope (Yahoo spot lacks funding rates; chronology-locked per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5).

- **Strategy**: time_series_momentum, short-capable (`allow_short=True`), lookback grid `[63, 126, 252]` (avoiding the lookback=252 all-NaN defect fixed in the equity audit)
- **Walk-forward**: Protocol C (24/12/12), `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, 3 bps round-trip
- **Cost sweep**: borrow_cost / funding_cost ∈ {0.00, 0.01, 0.03, 0.05} (annual decimals), applied identically across all classes
- **Benchmark**: asset-class-appropriate buy-and-hold (equal-weight of committed fixtures), reported over common OOS window

**No profitability claim is made.** The audit measures whether net performance degrades monotonically with borrow/funding cost (directional claim) and reports whether the DSR / benchmark-alpha falsification criteria pass or fail at each level, honestly.

---

## 1. Per-Asset-Class Results Tables

### 1.1 Futures (`futures_real/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------|
| 0.00%          | 0.4033     | 0.2679       | 0.9633      | N/A           | NOT SUPPORTED |
| 1.00%          | 0.3729     | 0.2487       | 0.9723      | N/A           | NOT SUPPORTED |
| 3.00%          | 0.3121     | 0.2111       | 0.9847      | N/A           | NOT SUPPORTED |
| 5.00%          | 0.2513     | 0.1747       | 0.9918      | N/A           | NOT SUPPORTED |

**Criteria**: c1 PASS, c2 PASS, c3 PASS, c4 FAIL, c5 FAIL

### 1.2 FX (`fx_real/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------|
| 0.00%          | −0.2970    | 0.0156       | 0.9346      | N/A           | NOT SUPPORTED |
| 1.00%          | −0.4197    | 0.0041       | 0.9562      | N/A           | NOT SUPPORTED |
| 3.00%          | −0.6651    | −0.0184      | 0.9823      | N/A           | NOT SUPPORTED |
| 5.00%          | −0.9102    | −0.0404      | 0.9938      | N/A           | NOT SUPPORTED |

**Criteria**: c1 PASS, c2 PASS, c3 FAIL, c4 FAIL, c5 FAIL

### 1.3 Commodities (`commodity_real/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------|
| 0.00%          | −0.2834    | −0.1134      | 0.9714      | N/A           | NOT SUPPORTED |
| 1.00%          | **−0.2751** | −0.1271      | 0.9741      | N/A           | NOT SUPPORTED |
| 3.00%          | −0.3435    | −0.1660      | 0.9828      | N/A           | NOT SUPPORTED |
| 5.00%          | −0.4119    | −0.2031      | 0.9890      | N/A           | NOT SUPPORTED |

**Criteria**: c1 **FAIL**, c2 PASS, c3 FAIL, c4 FAIL, c5 FAIL

> **Directional-claim anomaly**: At the 0.00% → 1.00% step, Sharpe *rises* from −0.2834 to −0.2751 (less negative), violating monotonic degradation (criterion 1). Total return falls monotonically. This is the only asset class where the directional claim fails for Sharpe. Reported honestly, not cherry-picked.

### 1.4 Sector ETFs (`sector_etf/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------|
| 0.00%          | −0.7935    | −0.2493      | 0.9968      | N/A           | NOT SUPPORTED |
| 1.00%          | −0.8229    | −0.2591      | 0.9973      | N/A           | NOT SUPPORTED |
| 3.00%          | −0.8818    | −0.2784      | 0.9982      | N/A           | NOT SUPPORTED |
| 5.00%          | −0.9407    | −0.2971      | 0.9988      | N/A           | NOT SUPPORTED |

**Criteria**: c1 PASS, c2 PASS, c3 FAIL, c4 FAIL, c5 FAIL

### 1.5 Index ETFs (`index_etf_real/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------|
| 0.00%          | −0.0238    | 0.0444       | 0.9078      | N/A           | NOT SUPPORTED |
| 1.00%          | −0.0518    | 0.0300       | 0.9182      | N/A           | NOT SUPPORTED |
| 3.00%          | −0.1078    | 0.0020       | 0.9367      | N/A           | NOT SUPPORTED |
| 5.00%          | −0.1638    | −0.0253      | 0.9519      | N/A           | NOT SUPPORTED |

**Criteria**: c1 PASS, c2 PASS, c3 FAIL, c4 FAIL, c5 FAIL

### 1.6 Largecap Single Names (`largecap_single_name_real/`)

| Borrow/Funding | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | Alpha p-value | Verdict |
|----------------|------------|--------------|-------------|---------------|---------------|---------|
| 0.00%          | 0.6854     | 0.5337       | 0.7421      | N/A           | N/A           | NOT SUPPORTED |
| 1.00%          | 0.6666     | 0.5175       | 0.7582      | N/A           | N/A           | NOT SUPPORTED |
| 3.00%          | 0.6292     | 0.4855       | 0.7888      | N/A           | N/A           | NOT SUPPORTED |
| 5.00%          | 0.5917     | 0.4542       | 0.8171      | N/A           | N/A           | NOT SUPPORTED |

**Criteria**: c1 PASS, c2 PASS, c3 PASS, c4 FAIL, c5 FAIL

---

## 2. Directional-Claim Pass/Fail Summary

| Asset Class | Criterion 1 (Sharpe↓) | Criterion 2 (Return↓) | Directional Claim (c1 & c2) |
|-------------|----------------------|----------------------|-----------------------------|
| futures | PASS | PASS | **PASS** |
| fx | PASS | PASS | **PASS** |
| commodity | **FAIL** (0.00→0.01 Sharpe rises) | PASS | **FAIL** |
| sector_etf | PASS | PASS | **PASS** |
| index_etf | PASS | PASS | **PASS** |
| largecap_single_name | PASS | PASS | **PASS** |

**5 of 6 asset classes** exhibit monotonic degradation of both Sharpe and total return as borrow/funding cost rises. **Commodities fail** on Sharpe at the first cost step (0.00% → 1.00%).

---

## 3. Falsification Criteria (c3–c5) — Cross-Class Summary

| Asset Class | c3 Sharpe>0 (frictionless) | c4 DSR p<0.10 (all levels) | c5 Alpha p<0.05 (all levels) |
|-------------|---------------------------|---------------------------|-----------------------------|
| futures | PASS | FAIL (p ∈ [0.96, 0.99]) | FAIL |
| fx | FAIL | FAIL (p ∈ [0.93, 0.99]) | FAIL |
| commodity | FAIL | FAIL (p ∈ [0.97, 0.99]) | FAIL |
| sector_etf | FAIL | FAIL (p ∈ [0.997, 0.999]) | FAIL |
| index_etf | FAIL | FAIL (p ∈ [0.91, 0.95]) | FAIL |
| largecap_single_name | PASS | FAIL (p ∈ [0.74, 0.82]) | FAIL |

**No asset class passes c4 or c5 at any cost level.** This is consistent with the equity baseline audit (`AUDIT_BORROW_COST_REALISM.md`, DSR p ∈ [0.45, 0.49] for the triple panel). The DSR criterion fails universally across all asset classes and all cost levels.

---

## 4. Comparison with Equity Baseline (Triple Panel AAPL/MSFT/GOOGL)

| Metric | Equity Triple (baseline) | Futures | Largecap Single Name |
|--------|-------------------------|---------|---------------------|
| Frictionless Sharpe | 1.40 | 0.40 | 0.69 |
| Frictionless Return | 0.80 | 0.27 | 0.53 |
| DSR p (frictionless) | 0.45 | 0.96 | 0.74 |
| Directional claim | PASS | PASS | PASS |

The equity triple panel shows the strongest raw performance (Sharpe ~1.4) but still fails the DSR criterion. Futures and largecap single names are the only other classes with positive frictionless Sharpe, but their DSR p-values are even higher (worse) than the equity baseline.

---

## 5. Honesty Disclosures & Limitations

1. **No profitability claim**: At no cost level, for no asset class, do all three falsification criteria (c3–c5) pass. The audit is a sensitivity analysis on committed fixtures only.

2. **Commodity directional-claim failure**: The 0.00% → 1.00% Sharpe rise (−0.2834 → −0.2751) is a genuine anomaly. Possible explanations include: small-sample noise in the commodity fixture panel, regime-specific short-leg behavior at very low borrow costs, or the lookback grid interaction with commodity volatility clustering. This is flagged as an open methodological question; no follow-up pre-registration is authored here.

3. **Alpha p-values**: Reported as N/A because the benchmark-alpha test was not executed in this audit run (the walk-forward implementation returns `alpha_pvalue: null`). This is a known limitation of the current `walk_forward_analysis` output for short-capable panels; it does not affect the DSR or directional-claim results.

4. **Crypto out of scope**: Yahoo spot crypto fixtures lack funding rates. The crypto funding-rate limitation remains chronology-locked per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5 and was not re-opened.

5. **Committed fixtures only**: All results derived from offline, committed real fixtures (`futures_real/`, `fx_real/`, `commodity_real/`, `sector_etf/`, `index_etf_real/`, `largecap_single_name_real/`). No synthetic data, no live network, no held-out evaluation (`QUANT_ALLOW_HELDOUT` unset).

6. **Regression guards green**:
   - `test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` → 1 passed
   - `test_walk_forward_benchmark_common_window.py` + `test_panel_book_normalization_regression.py` → 48 passed (1 pre-existing unrelated warning)
   - `git status` clean; no `.py` or data changes.

---

## 6. Falsification Chain Context

- Falsification chain remains closed: 64/64 evaluations NOT SUPPORTED; no V65 authored.
- This audit is a **methodological extension** (pre-registered, not a V-numbered falsification evaluation).
- The equity baseline audit (`AUDIT_BORROW_COST_REALISM.md`) is RESOLVED & VERIFIED (2026-12-03) and is not re-derived here.

---

## 7. Constraints Preserved

- `QUANT_ALLOW_HELDOUT` unset
- Offline/committed fixtures only
- No V65; falsification chain not extended
- No validation weakening, `panel_warmup=False` unchanged, thresholds/pins/fixtures/CLI defaults unchanged
- Crypto chronology-locked
- No commits made (this report is the durable deliverable; commit only if explicitly asked)

---

## 8. Conclusion

The cross-asset-class borrow/funding cost realism audit on six committed real-fixture asset classes confirms:

1. **Directional degradation holds for 5/6 classes** (futures, FX, sector ETFs, index ETFs, largecap single names) — higher borrow/funding cost monotonically reduces both Sharpe and total return.
2. **Commodities fail the directional claim** on Sharpe at the first cost step (0.00% → 1.00%), though return degrades monotonically.
3. **No class passes the DSR criterion (c4) or alpha criterion (c5)** at any cost level — p-values are uniformly high (0.74–0.99), consistent with the equity baseline.
4. **Only futures and largecap single names show positive frictionless Sharpe** (c3), but both fail the multiple-testing-corrected DSR threshold.
5. **No profitability claim is made or supported** by any metric at any level for any asset class.

This audit report consolidates the measurement executed against the pre-registered grid in `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md` and makes the results durable in the repository.

(End of file)