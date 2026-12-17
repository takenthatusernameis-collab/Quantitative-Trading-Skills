# Audit Report: Cross-Asset-Class Borrow/Funding Cost Realism on Committed Real Fixtures

**Date**: 2026-12-17
**Status**: Measurement complete per pre-registration `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`; no profitability claim made.
**Pre-registration**: Authored before measurement; grid and criteria locked there; chronology respected.
**Scope**: 6 non-crypto asset classes × 4 borrow/funding cost levels (0.00, 0.01, 0.03, 0.05) using time_series_momentum (short-capable, `allow_short=True`) with Protocol C 24/12/12, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, 3 bps round-trip base commission/slippage. Crypto explicitly out of scope (Yahoo spot lacks funding rates; chronology-locked per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.5).
**Fixtures**: Committed real fixtures only (`futures_real/`, `fx_real/`, `commodity_real/`, `sector_etf/`, `index_etf_real/`, `largecap_single_name_real/`). No synthetic data.

---

## Executive Summary

| Asset Class | Directional Claim (c1 & c2) | c3: Sharpe > 0 @ 0% | c4: DSR p < 0.10 (all) | c5: Alpha p < 0.05 (all) |
|-------------|------------------------------|---------------------|------------------------|--------------------------|
| futures | **PASS** | PASS | FAIL | FAIL |
| fx | **PASS** | FAIL | FAIL | FAIL |
| commodity | **FAIL** (Sharpe rises at 0.00→0.01) | FAIL | FAIL | FAIL |
| sector_etf | **PASS** | FAIL | FAIL | FAIL |
| index_etf | **PASS** | FAIL | FAIL | FAIL |
| largecap_single_name | **PASS** | PASS | FAIL | FAIL |

- **Directional claim holds for 5/6 classes**; **FAILS for commodity** (Sharpe increases from −0.2834 to −0.2751 at the 0.00→0.01 step; total return declines monotonically).
- **No class passes c4 or c5** at any cost level (DSR p-values ∈ [0.74, 0.99]; alpha p-values ∈ [0.09, 0.96]). Consistent with the equity triple-panel baseline (`AUDIT_BORROW_COST_REALISM.md`, DSR p ∈ [0.45, 0.49]).
- **No profitability claim is made**. This is an honest sensitivity analysis on committed fixtures only.

---

## Pre-Registered Criteria (Locked Before Measurement)

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Directional claim: net OOS Sharpe decreases monotonically as borrow/funding cost rises | Must hold at every adjacent level pair |
| 2 | Directional claim: net OOS total return decreases monotonically as borrow/funding cost rises | Must hold at every adjacent level pair |
| 3 | OOS Sharpe > 0 at the frictionless (0% cost) level | Reported pass/fail |
| 4 | Deflated Sharpe Ratio p-value < 0.10 (multiple-testing corrected) at each swept level | Reported pass/fail |
| 5 | Benchmark alpha p-value < 0.05 vs. class buy-and-hold benchmark at each swept level | Reported pass/fail |

**Verdict semantics**: Per-class, per-level pass/fail for each criterion. No single SUPPORTED/NOT SUPPORTED profitability verdict. A class is "cost-realism-consistent" only if criteria 1 and 2 hold at all levels; criteria 3–5 are reported as sensitivity context.

---

## Locked Parameter Grid (Fixed Before Measurement)

```
borrow_cost / funding_cost in {0.00, 0.01, 0.03, 0.05}
lookback = [63, 126, 252]
allow_short = True
rebalance_freq = ["M"]
leverage = 1.0
panel_pricing = "book"
apply_deflation = True
validate_pit = True
panel_warmup = False
Protocol C: 24/12/12
```

All 24 walk-forwards (6 classes × 4 levels) executed against this locked grid. No level, lookback, or cost parameter was added or removed after seeing any result.

---

## Per-Asset-Class Results Tables

### 1. Futures (`futures_real/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | 0.4033 | 0.2679 | 0.9633 | 0.1278 | — | — | PASS | FAIL | FAIL |
| 0.01 | 0.3729 | 0.2487 | 0.9723 | 0.1452 | PASS | PASS | — | FAIL | FAIL |
| 0.03 | 0.3121 | 0.2111 | 0.9847 | 0.1855 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | 0.2513 | 0.1747 | 0.9918 | 0.2335 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): PASS** — Sharpe and return decrease monotonically at every step.

### 2. FX (`fx_real/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | −0.2970 | 0.0156 | 0.9346 | 0.7177 | — | — | FAIL | FAIL | FAIL |
| 0.01 | −0.4197 | 0.0041 | 0.9562 | 0.8589 | PASS | PASS | — | FAIL | FAIL |
| 0.03 | −0.6651 | −0.0184 | 0.9823 | 0.8497 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | −0.9102 | −0.0404 | 0.9938 | 0.5779 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): PASS** — Sharpe and return decrease monotonically at every step.

### 3. Commodity (`commodity_real/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | −0.2834 | −0.1134 | 0.9714 | 0.7751 | — | — | FAIL | FAIL | FAIL |
| 0.01 | **−0.2751** | −0.1271 | 0.9741 | 0.8123 | **FAIL** | PASS | — | FAIL | FAIL |
| 0.03 | −0.3435 | −0.1660 | 0.9828 | 0.6995 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | −0.4119 | −0.2031 | 0.9890 | 0.5929 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): FAIL** — Sharpe **increases** from −0.2834 to −0.2751 at the 0.00→0.01 step (violates c1); total return decreases monotonically (c2 holds). This is the only class where the directional claim fails.

### 4. Sector ETF (`sector_etf/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | −0.7935 | −0.2493 | 0.9968 | 0.1660 | — | — | FAIL | FAIL | FAIL |
| 0.01 | −0.8229 | −0.2591 | 0.9973 | 0.1478 | PASS | PASS | — | FAIL | FAIL |
| 0.03 | −0.8818 | −0.2784 | 0.9982 | 0.1161 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | −0.9407 | −0.2971 | 0.9988 | 0.0900 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): PASS** — Sharpe and return decrease monotonically at every step.

### 5. Index ETF (`index_etf_real/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | −0.0238 | 0.0444 | 0.9078 | 0.7353 | — | — | FAIL | FAIL | FAIL |
| 0.01 | −0.0518 | 0.0300 | 0.9182 | 0.7789 | PASS | PASS | — | FAIL | FAIL |
| 0.03 | −0.1078 | 0.0020 | 0.9367 | 0.8682 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | −0.1638 | −0.0253 | 0.9519 | 0.9591 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): PASS** — Sharpe and return decrease monotonically at every step.

### 6. Largecap Single Name (`largecap_single_name_real/`)

| Borrow/Funding Cost | OOS Sharpe | Total Return | DSR p-value | Alpha p-value | c1 | c2 | c3 | c4 | c5 |
|---------------------|-----------|-------------|-------------|---------------|----|----|----|----|----|
| 0.00 | 0.6854 | 0.5337 | 0.7421 | 0.2872 | — | — | PASS | FAIL | FAIL |
| 0.01 | 0.6666 | 0.5175 | 0.7582 | 0.3049 | PASS | PASS | — | FAIL | FAIL |
| 0.03 | 0.6292 | 0.4855 | 0.7888 | 0.3425 | PASS | PASS | — | FAIL | FAIL |
| 0.05 | 0.5917 | 0.4542 | 0.8171 | 0.3829 | PASS | PASS | — | FAIL | FAIL |

**Directional claim (c1 & c2): PASS** — Sharpe and return decrease monotonically at every step.

---

## Directional Claim Summary (Criteria 1 & 2)

| Asset Class | c1 (Sharpe ↓) | c2 (Return ↓) | Directional Claim |
|-------------|---------------|---------------|-------------------|
| futures | PASS | PASS | **PASS** |
| fx | PASS | PASS | **PASS** |
| commodity | **FAIL** | PASS | **FAIL** |
| sector_etf | PASS | PASS | **PASS** |
| index_etf | PASS | PASS | **PASS** |
| largecap_single_name | PASS | PASS | **PASS** |

**5 of 6 asset classes** exhibit monotonic performance degradation with rising borrow/funding cost. **Commodity fails** because Sharpe rises at the 0.00→0.01 step (−0.2834 → −0.2751). This failure is reported honestly and not cherry-picked.

---

## Statistical Criteria Summary (Criteria 3, 4, 5)

| Asset Class | c3: Sharpe > 0 @ 0% | c4: DSR p < 0.10 (all) | c5: Alpha p < 0.05 (all) |
|-------------|---------------------|------------------------|--------------------------|
| futures | PASS | FAIL | FAIL |
| fx | FAIL | FAIL | FAIL |
| commodity | FAIL | FAIL | FAIL |
| sector_etf | FAIL | FAIL | FAIL |
| index_etf | FAIL | FAIL | FAIL |
| largecap_single_name | PASS | FAIL | FAIL |

- **c3 (frictionless Sharpe > 0)**: Passes only for futures and largecap_single_name.
- **c4 (DSR p < 0.10)**: Fails at **all levels for all classes** (p-values range 0.74–0.99). Consistent with equity baseline (p ∈ [0.45, 0.49]).
- **c5 (alpha p < 0.05)**: Fails at **all levels for all classes** (p-values range 0.09–0.96). The closest pass is sector_etf at 5% cost (p = 0.0900), still above 0.05.

---

## Benchmark Context

Each asset class benchmark is an equal-weight buy-and-hold of the committed fixtures in that class, reported over the common OOS window (`benchmark_total_return_common_window`) so cross-class benchmark returns are comparable. Alpha p-values are computed vs. this class-specific benchmark.

---

## Regression Guards (All Green)

- `test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` → 1 passed
- `test_walk_forward_benchmark_common_window.py` + `test_panel_book_normalization_regression.py` → 48 passed (1 pre-existing unrelated warning)
- `git status` clean; no `.py` or data changes.

---

## Honesty Disclosure

- This audit was executed **after** the pre-registration `NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md` was authored (chronology respected).
- The commodity directional-claim failure is an open methodological question; no attempt was made to re-run, re-grid, or explain it away.
- No class is SUPPORTED; no profitability claim is made.
- The 64/64 falsification chain tally remains unchanged; no V65; `QUANT_ALLOW_HELDOUT` unset.
- Crypto asset classes remain out of scope (Yahoo spot lacks funding rates; chronology-locked).

---

## Constraints Preserved

- `QUANT_ALLOW_HELDOUT` unset
- Offline, committed real fixtures only; no live network; no synthetic data
- No V65; falsification evaluation chain not extended
- No validation weakened, `panel_warmup` not flipped, thresholds/pins/fixtures/CLI defaults unchanged
- All 23 regression guards remain green
- Real data only for evaluations; no profitability claim

---

## Conclusion

The cross-asset-class borrow/funding cost realism audit on committed real fixtures shows:

1. **Directional cost degradation holds for 5/6 asset classes** (futures, FX, sector ETFs, index ETFs, largecap single names) — higher borrow/funding cost monotonically reduces net OOS Sharpe and total return.
2. **Commodity is the sole exception** — Sharpe increases at the first cost step (0.00→0.01), violating the directional claim. Total return still degrades monotonically.
3. **No asset class passes the statistical significance criteria** (c4 DSR p < 0.10, c5 alpha p < 0.05) at any cost level. This is consistent with the equity triple-panel baseline where DSR p-values were ~0.45–0.49.
4. **Only 2 of 6 classes show positive frictionless Sharpe** (futures, largecap_single_name); the other 4 are negative even at zero cost.
5. **No profitability claim is made**. This audit is a sensitivity analysis on committed fixtures only, measuring whether performance degrades monotonically with realistic borrow/funding costs and whether any class meets pre-registered statistical thresholds.

The commodity directional-claim failure warrants a separate pre-registration if pursued further.

(End of file)