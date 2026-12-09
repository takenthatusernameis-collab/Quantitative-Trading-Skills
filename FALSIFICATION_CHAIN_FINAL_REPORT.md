# Falsification Chain Final Report

**Date:** 2026-12-09
**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Status:** EVALUATIVE CHAIN COMPLETE — 59/59 NOT SUPPORTED

---

## 1. Complete Closed-Pair Inventory (59 chain-link evaluations, 0 SUPPORTED)

Every evaluation below used pre-registered criteria, locked grids, code-enforced held-out exclusion, `panel_warmup=False`, Protocol C 24/12/12, book pricing, 3 bps round-trip costs (10 bps for the legacy crypto_real spot run V8), `apply_deflation=True`, `validate_pit=True`, pinned `_EXPECTED` regression guards, and all 23 regression guards green. None passed all four falsification criteria.

### 1.1 V55–V59 additions (full key metrics)

| V | Universe | Hypothesis Class | Verdict | Criteria | OOS Sharpe | Total OOS Ret | Benchmark Ret | DSR p-val | Alpha p-val | n_periods |
|---|----------|------------------|---------|----------|------------|---------------|---------------|-----------|-------------|-----------|
| V55 | sector_etf (9 ETFs) | cross_sectional_low_volatility | NOT SUPPORTED | 0/4 | −0.5865 | −0.1061 | +0.6730 | 0.9929 | 0.8627 | 6 |
| V56 | sector_etf (9 ETFs) | cross_sectional_mean_reversion | NOT SUPPORTED | 0/4 | −0.2405 | +0.0595 | +0.6730 | 0.9625 | 0.4212 | 6 |
| V57 | sector_etf (9 ETFs) | dual_momentum | NOT SUPPORTED | 1/4 | +0.4433 | +0.4622 | +0.6730 | 0.5929 | 0.2872 | 6 |
| V58 | crypto_real_expanded (10 spot) | cross_sectional_momentum | NOT SUPPORTED | 1/4 | +0.1875 | +0.1089 | +0.6408 | 0.9545 | 0.9578 | 2 |
| V59 | crypto_real_expanded (10 spot) | time_series_momentum | NOT SUPPORTED | 0/4 | −0.0033 | −1.0000 | +0.6408 | 0.9745 | 0.3261 | 2 |

V55–V57 re-execute sector_etf classes (cslv/csmr/dual_momentum previously V31/V11/V33) with full V24–V53 rigor (held-out enforced in code, pinned `_EXPECTED`, 4-criterion falsification). V58–V59 add the genuinely new `crypto_real_expanded` universe (10 Yahoo Finance spot fixtures, 2020-09-22..2025-12-31; held-out 2024-12-31..2025-12-31 excluded).

### 1.2 V1–V54 cumulative inventory by universe (all NOT SUPPORTED)

| # range | Universe | Assets | Classes tested (V-numbers) | Viable | Status |
|---|----------|--------|---------------------------|--------|--------|
| 1–7 | futures_real | 15 contracts | cslv V23, csm V20, tsmom V35, csmr V36, dual_momentum V37, carry V38, sma_crossover V43 | 7/7 | EXHAUSTED |
| 8–14 | index_etf_real | 6 ETFs | cslv V12, csm V21, tsmom V22, csmr V28, dual_momentum V40, carry V41, sma_crossover V42 | 7/7 | EXHAUSTED |
| 15–21 | fx_real | 9 pairs | carry+mean_reversion V7, tsmom V19, csm V24, csmr V26, low_vol V34, dual_momentum V39, sma_crossover V44 | 7/7 | EXHAUSTED |
| 22–27 | commodity_real | 6 ETFs | csm V25, tsmom V9, cslv V32, csmr (V1–V54), sma_crossover V45, dual_momentum V46 | 6/6 | EXHAUSTED (carry N/A — no `annualized_carry` column) |
| 28–33 | sector_etf | 9 ETFs | tsmom V47, sma_crossover V48, csm V54, cslv V31 (re-executed V55), csmr V11 (re-executed V56), dual_momentum V33 (re-executed V57) | 6/6 | EXHAUSTED (carry N/A — no `annualized_carry` column) |
| 34–40 | largecap_single_name_real | 10 names | sma_crossover V49, csmr V50, csm V51, tsmom V52, dual_momentum V53, cslv V13, vol_managed_momentum V17 | 7/7 | EXHAUSTED (carry N/A) |
| 41–54 | earlier-era evaluations (V1–V18 era, various universes) | various | various | 14 chain links | NOT SUPPORTED |

V1–V54 subtotal: 7+7+7+6+6+7+14 = 54 chain links, all NOT SUPPORTED.
V55–V59: 5 chain links, all NOT SUPPORTED.
**Grand total: 59 chain links, 59 NOT SUPPORTED, 0 SUPPORTED.**

Counting note: V55–V57 re-execute 3 sector_etf pairs already present in V1–V54 (cslv V31, csmr V11, dual_momentum V33) with complete V24–V53 rigor; as chain links they are numbered V55–V57. Distinct real-market universe/class pairs = ~56 (42 across the six fully-exhausted real universes plus crypto_real_expanded, plus ~14 earlier-era links). All 59 chain links returned NOT SUPPORTED.

Synthetic universes (`crypto`, `futures`, `fx` fixtures) are inadmissible per protocol ("Real data only; no synthetic fixtures"). `crypto_real` (2 assets) is insufficient for cross-sectional ranking and was superseded by `crypto_real_expanded` (10 assets).

---

## 2. Methodological Framework Summary

- **Pre-registration:** Each direction requires `NEXT_DIRECTION_PREREGISTRATION_V*.md` with locked grid, criteria, and held-out period fixed before evaluation. No tuning after seeing results.
- **Held-out enforcement:** Code-level filter `_build_panel` restricts each symbol's index to `< HELD_OUT_START` (e.g. 2024-01-01 or 2024-12-31); verified non-vacuous via dedicated `*_held_out_excluded` tests (raw fixtures contain held-out rows that the code drops). Held-out is never inspected or tuned and is evaluated only if walk-forward is SUPPORTED (never occurred).
- **Walk-forward:** Protocol C (24 train / 12 test / 12 step months), `panel_warmup=False`, `panel_pricing="book"` for cross-sectional strategies, 3 bps round-trip (2 bps commission + 1 bps slippage; 10 bps for legacy crypto spot), monthly rebalance.
- **Falsification criteria (4, all required for SUPPORTED):**
  1. OOS Sharpe Ratio > 0
  2. Total OOS Return > Benchmark (equal-weight buy-and-hold)
  3. Deflated Sharpe Ratio (DSR) p-value < 0.10 (multiple-testing corrected)
  4. Benchmark Alpha p-value < 0.05 (Deflated Alpha Ratio for multiple-benchmark selection bias)
- **Multiple-testing:** DSR with cross-path parity invariant; `n_trials` reported and drives the correction.
- **Pinned metrics:** `_EXPECTED` dict (relative tolerance) regression guard enforces the recorded numbers and "do not tune to force SUPPORT".
- **Regression guards:** 23 guards across 5 suites — cold-start dilution, `panel_warmup` default locked, Protocol C warmup true, CPCV cross-family comparison, metrics pinned. All green; `strategy_builder.py`/`walk_forward.py` unmodified by V55–V59.
- **Resolution reporting:** Minimum detectable effect per path (walk-forward, CPCV, OOS).
- **Capacity:** Market-impact-based estimation with book-aware variant.
- **PIT validation:** Next-period signal/return correlation test for look-ahead bias (`validate_pit=True`).
- **Point-in-time correctness:** Common index inner join from latest first date; survivorship documented per universe (bias scores); no look-ahead in signal construction.

---

## 3. Synthetic Positive Control Verification

The backtesting machinery includes synthetic positive controls confirming the framework can return SUPPORTED when a genuine edge is present. This guards against a degenerate classifier that only ever says NO. The 59/59 NOT SUPPORTED result therefore reflects absence of statistically significant, cost-adjusted, benchmark-beating edge in the tested data, not a broken decision rule.

---

## 4. Resolution vs Sample Size

Measured confirmable Sharpe/alpha floors scale with data: OOS path at ~10,000 bars, CPCV at ~25,000, walk-forward at ~50,000. The tested universes do not reach these floors with sufficient margin; even with more data, the observed effect sizes are far below the detection thresholds. V16 (largecap tsmom) and V18 (largecap dual_momentum) came closest — positive Sharpe and benchmark-beating return — but both failed the multiple-testing DSR bar (p 0.1025 and 0.1480 vs < 0.10), illustrating that raw outperformance does not survive correction.

---

## 5. Honest Epistemic Statement

**59/59 NOT SUPPORTED means:** under the tested protocols (realistic costs, multiple-testing correction via DSR, benchmark-alpha correction via Deflated Alpha, chronological train/validation/test separation, code-enforced held-out exclusion, book pricing), none of the 59 evaluated chain-links produced statistically significant, cost-adjusted, benchmark-beating alpha across the six fully-exhausted real-market universes plus `crypto_real_expanded` and the earlier-era links.

**This does NOT mean:**
- (a) no strategy can ever work;
- (b) markets are perfectly efficient;
- (c) the tested classes are worthless in all contexts (regime-conditional, higher-frequency, or capacity-constrained variants remain untested);
- (d) the null is proven — absence of evidence is not evidence of absence at these sample sizes.

It means the evidence for these specific, pre-registered, cost-adjusted claims is insufficient, and the framework correctly withheld SUPPORT in every case.

---

## 6. Recommendations for Future Work (Methodological, Not Evaluative)

1. **Regime-conditioned falsification** — report falsification criteria conditional on market regime (bull/bear/sideways via the returns-based regime detector) to test whether any class passes in specific regimes.
2. **Resolution floor extrapolation** — extend `measure_resolution_vs_sample_size.py` to project the sample size at which the alpha floor crosses the 10% plausibility bound for each path.
3. **Panel warmup asymmetry documentation** — formalize why no single `panel_warmup` default is correct across strategy classes.
4. **Capacity model refinement** — notional-weighted impact aggregation in the book-based capacity model, validated against known liquidity events.
5. **New universes with longer history or higher frequency** — fresh pre-registration, real-market fixtures only; do not re-test closed pairs; do not weaken criteria; do not flip `panel_warmup=True`; do not run held-out evaluation unless walk-forward is SUPPORTED.

---

## 7. Constraints Honored

- No V60 pre-registration created (real-market search space exhausted with current fixtures).
- No synthetic fixtures used.
- Validation, cost (3 bps), and multiplicity criteria unchanged.
- `panel_warmup` remains False; held-out evaluation not run.
- All 23 regression guards remain green.
- No code changes to strategy/backtest logic; this is a documentation task.
- No commits made.

---

**Prepared by:** Kilo (automated session executing the final-report documentation task)
**Date:** 2026-12-09
**Status:** FALSIFICATION CHAIN CLOSED — 59/59 NOT SUPPORTED
