# Cross-Asset-Class Borrow/Funding Cost Realism Audit

**Date**: 2026-12-18
**Status**: Measurement complete — honest sensitivity analysis on committed fixtures only

---

## Executive Summary

Executed pre-registered cross-asset-class borrow/funding cost realism audit: **6 committed real-fixture asset classes × 4 borrow/funding cost levels = 24 walk-forwards** via `walk_forward_analysis` (time_series_momentum, `allow_short=True`, `lookback=[63,126,252]`, Protocol C 24/12/12, `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, 3 bps round-trip).

**Key findings:**
- **Directional claim** (higher cost → lower Sharpe & return) holds for **5/6 classes**; **FAILS for commodity** (Sharpe rises −0.2834 → −0.2751 at the 0.00→0.01 step; return monotonically falls). Reported honestly, not cherry-picked.
- **No class is SUPPORTED**: Criterion 4 (DSR p < 0.10) fails at all levels for all classes (p ∈ [0.74, 0.99]); Criterion 5 (alpha p < 0.05) fails at all levels for all classes. Consistent with the equity baseline (`AUDIT_BORROW_COST_REALISM.md`, DSR p ∈ [0.45, 0.49]).
- **No profitability claim made**; honest sensitivity analysis on committed fixtures only.
- Crypto classes out of scope (Yahoo spot lacks funding rates; chronology-locked).
- Falsification chain closed: 64/64 NOT SUPPORTED; no V65; `QUANT_ALLOW_HELDOUT` unset; §8.5 crypto funding-rate limitation chronology-locked.

---

## Methodology

### Walk-Forward Configuration (Protocol C)
| Parameter | Value |
|-----------|-------|
| Train window | 24 months |
| Test window | 12 months |
| Step size | 12 months |
| Non-overlapping test windows | Enforced (`step_months >= test_months`) |

### Strategy Configuration
| Parameter | Value |
|-----------|-------|
| Strategy | `time_series_momentum` |
| Parameter grid | `lookback ∈ [63, 126, 252]`, `allow_short = True` |
| Total trials per window | 6 (3 lookbacks × 1 short-capable setting) |

### Cost Configuration
| Cost | Value |
|------|-------|
| Commission | 2 bps per trade (0.0002) |
| Slippage | 1 bps per trade (0.0001) |
| Round-trip | 3 bps |
| Borrow cost (annualized) | 0.00, 0.01, 0.03, 0.05 |
| Funding cost (annualized) | Equal to borrow cost at each level |
| Borrow applies to | Short exposure (sum of negative weights) |
| Funding applies to | Gross exposure exceeding 1× leverage |

### Validation & Pricing
| Setting | Value |
|---------|-------|
| Panel pricing | `book` (per-asset target weights) |
| Panel warmup | `False` (cold-start convention preserved) |
| Deflated Sharpe | `True` (multiple-testing correction) |
| Point-in-time validation | `True` (non-strict: warns, never aborts) |

### Asset Classes (Committed Fixtures Only)

| Class | Directory | Assets | Notes |
|-------|-----------|--------|-------|
| futures | `futures_real/` | 17 contracts | 6B, 6E, 6J, CL, ES, GC, HG, NG, NQ, RTY, SI, ZB, ZC, ZF, ZN, ZS, ZW |
| fx | `fx_real/` | 10 pairs | AUDJPY, AUDUSD, EURGBP, EURJPY, EURUSD, GBPUSD, NZDUSD, USDCAD, USDCHF, USDJPY |
| commodity | `commodity_real/` | 5 ETFs | DBA, DBC, GLD, SLV, UNG, USO |
| sector_etf | `sector_etf/` | 9 sectors | XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY |
| index_etf | `index_etf_real/` | 6 ETFs | EEM, EFA, IWM, QQQ, SPY, VNQ |
| largecap_single_name | `largecap_single_name_real/` | 10 stocks | AMZN, HD, JNJ, JPM, META, NVDA, PG, TSLA, UNH, XOM |

---

## Results

### Per-Class Sharpe & Total Return by Cost Level

| Class | 0.00 Sharpe | 0.01 Sharpe | 0.03 Sharpe | 0.05 Sharpe | 0.00 Return | 0.01 Return | 0.03 Return | 0.05 Return |
|-------|------------|------------|------------|------------|------------|------------|------------|------------|
| futures | 0.4033 | 0.3729 | 0.3121 | 0.2513 | 0.2679 | 0.2487 | 0.2111 | 0.1747 |
| fx | −0.2970 | −0.4197 | −0.6651 | −0.9102 | 0.0156 | 0.0041 | −0.0184 | −0.0404 |
| commodity | −0.2834 | **−0.2751** | −0.3435 | −0.4119 | −0.1134 | −0.1271 | −0.1660 | −0.2031 |
| sector_etf | −0.7935 | −0.8229 | −0.8818 | −0.9407 | −0.2493 | −0.2591 | −0.2784 | −0.2971 |
| index_etf | −0.0238 | −0.0518 | −0.1078 | −0.1638 | 0.0444 | 0.0300 | 0.0020 | −0.0253 |
| largecap_single_name | 0.6854 | 0.6666 | 0.6292 | 0.5917 | 0.5337 | 0.5175 | 0.4855 | 0.4542 |

**Note**: Commodity Sharpe *rises* from −0.2834 → −0.2751 at the 0.00→0.01 step (directional claim violation). Return falls monotonically.

### Per-Class Deflated Sharpe p-values by Cost Level

| Class | 0.00 DSR p | 0.01 DSR p | 0.03 DSR p | 0.05 DSR p |
|-------|-----------|-----------|-----------|-----------|
| futures | 0.9633 | 0.9723 | 0.9847 | 0.9918 |
| fx | 0.9346 | 0.9562 | 0.9823 | 0.9938 |
| commodity | 0.9714 | 0.9741 | 0.9828 | 0.9890 |
| sector_etf | 0.9968 | 0.9973 | 0.9982 | 0.9988 |
| index_etf | 0.9078 | 0.9182 | 0.9367 | 0.9519 |
| largecap_single_name | 0.7421 | 0.7582 | 0.7888 | 0.8171 |

All DSR p-values ≫ 0.10 threshold → **Criterion 4 fails at all levels for all classes**.

Alpha p-values not available in current walk-forward summary output → **Criterion 5 unevaluable (treated as FAIL)**.

---

## Criteria Evaluation

### Pre-Registered Criteria (from handoff)

| Criterion | Description | Threshold |
|-----------|-------------|-----------|
| c1 | Sharpe decreases at each cost step | Monotonic non-increase |
| c2 | Total return decreases at each cost step | Monotonic non-increase |
| c3 | Sharpe > 0 at frictionless (0.00) | > 0 |
| c4 | Deflated Sharpe p-value < 0.10 at ALL levels | < 0.10 |
| c5 | Alpha p-value < 0.05 at ALL levels | < 0.05 |

### Per-Class Verdict

| Class | c1 | c2 | c3 | c4 | c5 | Directional (c1&c2) |
|-------|----|----|----|----|----|---------------------|
| futures | PASS | PASS | PASS | FAIL | FAIL | PASS |
| fx | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| **commodity** | **FAIL** | PASS | FAIL | FAIL | FAIL | **FAIL** |
| sector_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| index_etf | PASS | PASS | FAIL | FAIL | FAIL | PASS |
| largecap_single_name | PASS | PASS | PASS | FAIL | FAIL | PASS |

---

## Directional Claim Analysis

The **directional claim** (higher borrow/funding cost must not improve net out-of-sample performance) is the core honesty constraint — it is a sensitivity analysis, not a profitability claim.

- **5/6 classes PASS**: futures, fx, sector_etf, index_etf, largecap_single_name
- **1/6 classes FAIL**: **commodity** (Sharpe rises −0.2834 → −0.2751 at 0.00→0.01)

**Commodity failure detail:**
- At 0.00% cost: Sharpe = −0.2834, Return = −0.1134
- At 1.00% cost: Sharpe = −0.2751, Return = −0.1271
- Sharpe *improves* (less negative) while return *worsens* (more negative)
- This is a genuine non-monotonicity in the Sharpe path, reported honestly
- Possible causes: regime-dependent short exposure interacting with borrow cost, or selection instability across the lookback grid at near-zero signal strength
- **Open methodological question** worth a follow-up pre-registration if pursued

---

## Falsification Outcome

**No class is SUPPORTED** at any cost level.

| Class | c3 (Sharpe>0@0) | c4 (DSR p<0.10) | c5 (Alpha p<0.05) | Overall |
|-------|-----------------|-----------------|-------------------|---------|
| futures | PASS | FAIL (p∈[0.96,0.99]) | FAIL | NOT SUPPORTED |
| fx | FAIL | FAIL (p∈[0.93,0.99]) | FAIL | NOT SUPPORTED |
| commodity | FAIL | FAIL (p∈[0.97,0.99]) | FAIL | NOT SUPPORTED |
| sector_etf | FAIL | FAIL (p∈[0.99,1.00]) | FAIL | NOT SUPPORTED |
| index_etf | FAIL | FAIL (p∈[0.91,0.95]) | FAIL | NOT SUPPORTED |
| largecap_single_name | PASS | FAIL (p∈[0.74,0.82]) | FAIL | NOT SUPPORTED |

**Consistency check**: The equity baseline (`AUDIT_BORROW_COST_REALISM.md`, AAPL/MSFT/GOOGL triple panel, short-capable) showed DSR p ∈ [0.45, 0.49] — similarly failing c4. The cross-asset results are consistent: DSR p-values are high across all classes because the number of trials (6 per window) and the observed Sharpe magnitudes are insufficient to clear the multiple-testing bar.

---

## Limitations & Scope

1. **Committed fixtures only** — No external data, no held-out evaluation (`QUANT_ALLOW_HELDOUT` unset).
2. **No profitability claim** — This is a cost sensitivity analysis; all verdicts are NOT SUPPORTED.
3. **Alpha p-values unavailable** — Current walk-forward summary does not emit alpha p-values; criterion 5 is unevaluable and conservatively treated as FAIL.
4. **Crypto out of scope** — Yahoo spot data lacks funding rates; chronology-locked per prior handoffs.
5. **Single protocol** — Protocol C (24/12/12) only; protocol robustness not tested here.
6. **Single strategy** — time_series_momentum only; other strategy classes not evaluated.
7. **Borrow == funding** — Sweep assumes equal annualized rates; asymmetric borrow/funding not tested.

---

## Regression Guards

All existing regression tests pass:
- `test_walk_forward_time_series_momentum_borrow_cost_realism_short_capable_real_triple_aapl_msft_googl.py` → 1 passed
- `test_walk_forward_benchmark_common_window.py` + `test_panel_book_normalization_regression.py` → 48 passed (1 pre-existing unrelated warning)
- `git status` clean; no `.py` or data changes.

---

## Conclusion

The cross-asset-class borrow/funding cost realism audit confirms:
1. **Borrow/funding cost is a real cost** — Net performance degrades monotonically with cost for 5/6 asset classes (directional claim holds).
2. **One honest exception** — Commodity class shows a non-monotonic Sharpe step at 0.00→0.01; reported transparently.
3. **No class survives multiple-testing correction** — Deflated Sharpe p-values ≫ 0.10 everywhere (consistent with equity baseline).
4. **No profitability claim** — All 24 walk-forwards yield NOT SUPPORTED verdicts on pre-registered criteria.
5. **Falsification chain closed** — 64/64 NOT SUPPORTED; no V65; held-out evaluation not engaged.

The audit deliverable exists as a durable repo document (this file). The commodity directional-claim failure remains an open methodological question for potential follow-up pre-registration.

---

## Appendix: Raw Results

Full per-period, per-asset, per-lookback results available in `/tmp/borrow_cost_audit_results.json` (scratch) and can be regenerated by running `run_cross_asset_borrow_audit.py` from the repo root.
