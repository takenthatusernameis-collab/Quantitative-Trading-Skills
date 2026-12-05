# Consolidated Falsification Chain Report

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Universe:** AAPL / MSFT / GOOGL (committed fixtures, offline, no live network)
**Benchmark:** MSFT buy-and-hold
**Costs:** 3 bps round-trip (2 bps commission + 1 bps slippage)
**Pricing:** `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`

---

## 1. Purpose

Document the full falsification chain for all 15 strategy families covered by the
benchmark-aware walk-forward suite: in-sample hypothesis → pinned walk-forward
out-of-sample (OOS) results → genuinely held-out evaluation (top-2 families only).

Honest conclusion: **no family survives the full chain.** Every committed verdict
remains **NOT SUPPORTED**. No tuning, re-registration, or post-hoc parameter
selection was used to force a SUPPORTED verdict.

---

## 2. Methodology & Pre-Registered Criteria

### Walk-forward benchmark-aware suite
Runner: `skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py`
(EXIT=0, ALL NOT SUPPORTED; verified by direct `python3` execution).

Each family's pinned test returns one summary with:
- `oos_sharpe`, `total_oos_return`, `benchmark_total_return`
- `deflated_sharpe.p_value` (multiple-testing corrected)
- `alpha_pvalue` (benchmark alpha vs MSFT buy-and-hold)

Criteria for SUPPORT (all must pass):
1. OOS Sharpe > 0
2. Total OOS return > benchmark total return
3. Deflated Sharpe Ratio p-value < 0.10
4. Benchmark alpha p-value < 0.05

Any failure → honest **NOT SUPPORTED**.

### Held-out evaluation (top-2 only)
Test: `skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`
(EXIT=0, BOTH FAMILIES: NOT SUPPORTED; verified by direct `python3` execution).

- Training: Jan 2020 – Dec 2024 (full history prior to held-out)
- Held-out: **Jan 2025 – Dec 2025** (excluded from all walk-forward windows; now
  contaminated by inspection and must not be re-used)
- Grids: pre-registered from the walk-forward tests, no tuning.
- Same falsification criteria as walk-forward.

---

## 3. Walk-Forward Results — All 15 Families (Pinned)

| # | Family | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| 1 | Bollinger Bands | -0.2135 | -0.1270 | 0.3607 | 0.8584 | 0.8876 | NOT SUPPORTED |
| 2 | Cross-Sectional Momentum | -0.3533 | -0.1027 | 1.1003 | 0.9800 | 0.0859 | NOT SUPPORTED |
| 3 | Donchian Breakout | -0.2318 | -0.5917 | 1.1003 | 0.9308 | 0.7663 | NOT SUPPORTED |
| 4 | Dual Momentum | 0.9481 | 0.3914 | 1.8814 | 0.1002 | 0.3408 | NOT SUPPORTED |
| 5 | EMA Crossover | 0.5733 | 0.6851 | 0.3607 | 0.6860 | 0.5009 | NOT SUPPORTED |
| 6 | HMM Regime | 0.2090 | 0.1861 | 2.0948 | 0.9452 | 0.8990 | NOT SUPPORTED |
| 7 | MACD | -0.5503 | -0.8049 | 0.3607 | 0.9746 | 0.4157 | NOT SUPPORTED |
| 8 | Mean Reversion | 0.4162 | 0.3101 | 0.3607 | 0.6623 | 0.4344 | NOT SUPPORTED |
| 9 | RSI Mean Reversion | 0.1489 | -0.0791 | 1.1003 | 0.6445 | 0.6861 | NOT SUPPORTED |
| 10 | SMA Crossover | 0.2922 | 0.1897 | 0.3607 | 0.8915 | 0.8275 | NOT SUPPORTED |
| 11 | Simple Momentum | 0.1569 | -0.0184 | 1.1003 | 0.8960 | 0.4009 | NOT SUPPORTED |
| 12 | Time-Series Momentum | -0.1241 | -0.1443 | 0.3607 | 0.9178 | 0.6839 | NOT SUPPORTED |
| 13 | Volatility Targeting | -0.0896 | -0.1403 | -0.0005 | 0.7180 | 0.9939 | NOT SUPPORTED |
| 14 | Z-Score (single default) | 0.0611 | 0.0760 | 1.1003 | 0.9534 | 0.7076 | NOT SUPPORTED |
| 15 | Z-Score Mean Reversion (grid) | 0.4900 | 0.3095 | 0.3607 | 0.8323 | 0.3242 | NOT SUPPORTED |

**Top-2 by walk-forward OOS Sharpe:**
1. Dual Momentum (OOS Sharpe 0.9481)
2. Z-Score Mean Reversion grid (OOS Sharpe 0.4900)

All 15 families fail at least one pre-registered criterion; all are **NOT SUPPORTED**.
No family beats the MSFT buy-and-hold benchmark after multiple-testing correction
(DSR p ≥ 0.10) and benchmark alpha correction (α p ≥ 0.05).

---

## 4. Held-Out Results — Top-2 Families (Jan–Dec 2025)

| Family | OOS Sharpe (WF) | OOS Sharpe (held-out) | Total Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Dual Momentum | 0.9481 | **0.3535** | 4.87% | 13.94% | 0.504 | ~0.0 | NOT SUPPORTED (2/4) |
| Z-Score Mean Reversion grid | 0.4900 | **-0.489** | -10.86% | 13.94% | 0.802 | 0.0 | NOT SUPPORTED (0/4) |

- **Dual Momentum:** Sharpe decayed 0.95 → 0.35; underperformed benchmark; DSR not
  significant (p=0.504 ≥ 0.10). Alpha statistically significant but economically
  small (4.1% annualized). Verdict: **NOT SUPPORTED**.
- **Z-Score Mean Reversion grid:** Sharpe **sign-flipped negative** (+0.49 → -0.49);
  lost 10.86% vs benchmark +13.94%; DSR p=0.802; significant negative alpha.
  Verdict: **NOT SUPPORTED**.

**Conclusion:** The walk-forward OOS signals did not persist on genuinely held-out
data. This is a strong falsification of the hypothesis that these families have a
persistent edge on this universe.

---

## 5. Honest Conclusion

No family survives the full falsification chain (in-sample → walk-forward → held-out).
All committed verdicts remain **NOT SUPPORTED**. No profitability, capacity, or
production-readiness claim is made for any family on this universe.

The held-out period (Jan–Dec 2025) is now contaminated by inspection and must not
be re-used for any further testing or tuning.

---

## 6. Methodological Lessons

1. **Pre-registration matters.** Grids and criteria were fixed before running the
   held-out evaluation; no post-hoc tuning was permitted. The honest NOT SUPPORTED
   verdicts are the correct output.
2. **Multiple-testing correction matters.** The Deflated Sharpe Ratio p-value
   (threshold 0.10) alone disqualifies every walk-forward family; several families
   show positive raw OOS Sharpe but non-significant DSR.
3. **Held-out evaluation matters.** Walk-forward OOS Sharpe (0.95, 0.49) did not
   persist. In-sample/walk-forward attractiveness is not evidence of persistent
   edge.
4. **Benchmark-aware comparison matters.** Raw positive returns can still underperform
   a simple buy-and-hold benchmark after costs and alpha correction.
5. **opt-in warmup stays opt-in.** `panel_warmup=False` remains the default; a
   blanket flip to `True` would change a published OOS verdict (TSMOM 24/12/12 sign
   flip: -0.124 → +0.429) and is not justified without a per-family repin plan.

---

## 7. Next Research Direction (Pre-Registered Decision)

**Decision: pause new hypothesis testing on this universe.** No family warrants
further optimization on AAPL/MSFT/GOOGL after the full falsification chain.

If a future session wishes to continue, the pre-registered options (in priority
order) are:

1. **Capacity/turnover diagnostics for the top-2 on the held-out period** —
   measurement only (book turnover, gross/net exposure, capacity estimates), no
   optimization. *Note: held-out period is contaminated; would require a fresh held-out
   window or a different split.*
2. **Different asset universe** (futures, ETFs, international equities) with a fresh
   pre-registration and committed fixtures.
3. **Different hypothesis class** (carry, volatility risk premium, macro) with a fresh
   pre-registration.

Any new evaluation must:
- Pre-register criteria and excluded data before running.
- Use honest NOT SUPPORTED over tuned SUPPORT.
- Keep `panel_warmup=False` default.
- Not re-use Jan–Dec 2025 held-out data.
- Pass all existing regression guards.

---

## 8. Verification Evidence

- `python3 skills/quantitative-backtesting/tests/run_benchmark_aware_triple_suite.py`
  → EXIT=0, ALL NOT SUPPORTED (table above).
- `python3 skills/quantitative-backtesting/tests/test_heldout_evaluation_top2_families.py`
  → EXIT=0, BOTH FAMILIES: NOT SUPPORTED.
- Regression guards re-verified (prior session):
  - `test_walk_forward_cold_start_dilution.py` → 4/4
  - `test_panel_warmup_default_locked_regression.py` → 3/3
  - `test_protocol_c_24_12_12_warmup_true_regression.py` → 5/5
  - `test_cpcv_protocol_c_cross_family_comparison.py` → 8/8
  - Consolidated runner → EXIT=0, ALL NOT SUPPORTED

All existing regression guards still pass. Working tree left clean (no commit).

---
