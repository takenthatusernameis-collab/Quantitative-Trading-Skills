# V64 Completion Record — crypto_real_expanded + cross_sectional_mean_reversion

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V64.md` (pre-registered **before** measurement; grid locked from pre-existing csmr source tests V29 crypto_real and V45 commodity_real)
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py` (held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V63 (63 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (0/4 pre-registered criteria passed; none passed) |
| **Universe** | 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| **Hypothesis Class** | cross_sectional_mean_reversion — rank by trailing `lookback`-day return; long bottom `long_quantile` (recent losers, expected to mean-revert upward), short top `short_quantile` (recent winners, expected to fade), equal notional `1/n_assets` per name; per-asset target book priced with `panel_pricing="book"`; monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-12-31..2025-12-31 excluded (enforced in code, `_build_panel` filters the common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63, 126, 252]`, `long_quantile=[0.2]`, `short_quantile=[0.4]`, `rebalance_freq=["M"]` — identical to the grid locked in the pre-existing csmr benchmark-aware source tests (V29 crypto_real, V45 commodity_real), adopted unchanged from source tests, not from any stale pinned metric. Monthly rebalance does not multiply trial count. |
| **Total Trials (DSR)** | n_trials = 6 (3 per period × 2 periods) |
| **OOS Observations** | n_periods = 2, periods_with_position = 2 (non-vacuous), n_observations = 727 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **−0.0605** | **FAIL** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.0408** vs **+0.6408** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9777** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) | **0.3936** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning; grid locked unchanged from the pre-existing csmr source tests).

The cross-sectional mean-reversion book earns a negative OOS Sharpe (−0.0605), so criterion 1 fails outright — and its total OOS return (+4.08%) falls far short of the equal-weight benchmark (+64.08%). Neither the multiple-testing bar (DSR p 0.9777; observed Sharpe far below the expected max under the null, 1.1196) nor the benchmark-alpha bar (alpha p 0.3936) is met. Because all four criteria must pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | -0.06053299713500587 |
| OOS Volatility (annualized) | 0.06558656050724922 |
| Total OOS Return | 0.04083824455061702 |
| Benchmark Total Return | 0.6407862290219042 |
| Benchmark Annualized Return | 0.187253538488785 |
| Alpha (annualized) | 0.03059942057498031 |
| Alpha p-value | 0.39359565987479284 |
| Correlation with Benchmark | -0.3749699376182872 |
| Beta | -0.04805364283941919 |
| R² | 0.1406024541174622 |
| Deflated Sharpe Ratio | 0.022336770654718896 |
| DSR p-value | 0.9776632293452812 |
| Expected Max Sharpe (under null) | 1.1196378175648178 |
| z_score | -2.00771541786428 |
| Skewness | -1.206824036808431 |
| Kurtosis | 16.5733681753919 |
| n_periods | 2 |
| periods_with_position | 2 |
| n_observations (OOS bars) | 727 |
| n_trials (DSR) | 6 |

Pinned in `_EXPECTED` of `test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py` (relative tolerance, never exact equality).

---

## 4. Walk-Forward Periods

Two Protocol C periods (train 24 months / test 12 months / step 12 months), held-out 2024-12-31..2025-12-31 excluded. Both periods carried a position (periods_with_position = 2). Only 2 full periods fit because the pre-held-out history (2020-09-22..2024-12-30) spans ~51 months: 24 months of training then two 12-month test windows. The aggregate OOS record (6 trials across the locked lookback/long_quantile/short_quantile grid) drives the DSR correction.

---

## 5. Data Provenance & Integrity

| Item | Verification |
|------|--------------|
| Source | Committed real-market crypto spot fixtures (offline; no live network at evaluation time) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/` |
| Symbols | BTC-USD.csv, ETH-USD.csv, SOL-USD.csv, ADA-USD.csv, DOGE-USD.csv, AVAX-USD.csv, LINK-USD.csv, DOT-USD.csv, ATOM-USD.csv, LTC-USD.csv |
| Columns | date, open, high, low, close, volume, adj_close (adj_close == close; no splits/dividends for crypto) |
| Common Index | 1927 daily dates (2020-09-22..2025-12-31, 7-day weeks incl. weekends); inner join from latest first-date; restricted to `< 2024-12-31` for walk-forward |
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-12-31`); verified by `test_walk_forward_benchmark_aware_cross_sectional_mean_reversion_crypto_real_expanded_held_out_excluded` (raw fixtures contain held-out rows; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; differs on the class axis from V58 (cross_sectional_momentum), V59 (time_series_momentum), V60 (sma_crossover), V61 (ema_crossover), V62 (dual_momentum) and V63 (cross_sectional_low_volatility, same universe — csmr is the logical inverse of cross_sectional_momentum), and on the universe axis from prior csmr evaluations (V11 sector_etf, V14/V50 largecap_single_name_real, V28 futures_real, V29 crypto_real, V45 commodity_real, V56 sector_etf) |
| Book Normalization | `CrossSectionalMeanReversion._mean_reversion_weight_frame` returns `±1/n_assets` per selected name; scalar signal is `(n_long - n_short)/n_assets`, so `sum(w) == signal` with disjoint long/short sets (2 long / 4 short on this panel at the locked quantiles, gross 0.6). Verified in `strategy_builder.py:1159-1271`. |
| Survivorship | 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead |

---

## 6. Regression Guards (All Passed)

The V64 test file adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); `panel_warmup` default NOT flipped.

**4/4 V64 tests pass** (~33s): runs, held-out excluded, falsification criteria, metrics pinned.

**Focused guard set (offline):** V64 test + panel-book normalization guard + V54–V63 tests + inventory guard must remain green (verified in §7 below).

---

## 7. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance | ✅ Done (re-verified exists this session) |
| 2 | Lock grid (lookback [63,126,252], long_quantile [0.2], short_quantile [0.4], rebalance ["M"]) and costs (3 bps) | ✅ Done (from pre-existing csmr source tests V29/V45; see pre-reg §0 chronology note re pre-registration-before-measurement) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_csmr_benchmark_aware_crypto_real_expanded.py`); csmr book convention documented, not assumed from cslv/dual_momentum |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 0/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm regression guards pass | ✅ Done (Section 6 above; focused checks re-run this session) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V64.md` | ✅ Done (this session, pre-registered before measurement) |
| 9 | Author `V64_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 8. Honest Assessment & Limitations

**The cross_sectional_mean_reversion hypothesis is NOT SUPPORTED on the committed real expanded crypto spot universe (held-out 2024-12-31..2025-12-31 excluded).**

Key observations:
- Negative OOS Sharpe (−0.0605) at low volatility (0.0656) — criterion 1 fails outright; the book lost money net of costs.
- Total OOS return (+4.08%) is far below buy-and-hold (+64.08%) — criterion 2 fails decisively.
- DSR p-value is 0.9777 (far above 0.10; expected max Sharpe under the null 1.1196, far above the observed −0.0605) and alpha is insignificant (alpha +0.0306 annualized, p 0.3936).
- 0/4 criteria pass → NOT SUPPORTED. No tuning performed; none of the four criteria can be cherry-picked as evidence of an edge.

**Limitations:**
- Only 2 Protocol C walk-forward periods fit the pre-held-out history (~51 months); small period count limits statistical power.
- Held-out period not evaluated per pre-registration (only triggered on SUPPORTED).
- Grid limited to 3 lookbacks × 1 long_quantile × 1 short_quantile = 3 combinations per period; monthly rebalance fixed.
- Transaction costs modeled at 3 bps round-trip; real crypto spot costs are typically higher and short borrow/funding on spot crypto is unmodeled — the cost assumption is favorable to the hypothesis; the verdict is driven by return/DSR/alpha failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 10 crypto spot fixtures.
- **Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance.
- **Framework limitation (same as V54–V63):** the walk-forward engine feeds single-asset data sequentially rather than a true synchronous multi-asset panel; the per-asset csmr positions are aggregated into a target book and priced on book. The PIT validation path exercises the single-asset fallback (documented UserWarning in `walk_forward.py:884`) without affecting the panel book result.

---

## 9. Next Steps (Per Falsification Chain Protocol)

The V64 direction joins V1–V63 as another honest NOT SUPPORTED result (**64/64 NOT SUPPORTED**). The (crypto_real_expanded, cross_sectional_mean_reversion) pair is now closed; do **not** re-open it.

With V64, `crypto_real_expanded` has all 7 of its viable classes tested (csm V58, tsmom V59, sma_crossover V60, ema_crossover V61, dual_momentum V62, cslv V63, csmr V64) — the real-market evaluative search space on current fixtures is **EXHAUSTED (7/7)**. Per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §10/§12, evaluative work on current fixtures is done; pivot to methodological work (final report §8.1–§8.5), or fix the two pre-existing suite failures (registry audit-params sync; stale CSMR commodity pin) for a fully green suite (pick one, not both).

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest evaluation of the V64 direction. Zero of four criteria pass; the verdict is **NOT SUPPORTED**. No parameter tuning was performed. All V64 tests pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session executing the V64 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 222) and `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12.
**Date:** 2026-12-09
**Status:** COMPLETE — V64 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (64/64 NOT SUPPORTED)

---

## Correction Note (2026-12-10, session 225) — provenance only, grid/verdict unchanged

The references above to "V45 commodity_real" as a CSMR source test (header,
§1 grid row, §5 No Reuse row, §7 checklist step 2) are **incorrect** and are
corrected here rather than rewritten: V45 owns commodity_real +
sma_crossover (fast=20, slow=50), not commodity_real +
`cross_sectional_mean_reversion`. No pre-registration or completion record
owns that pair; the V64 grid was adopted from its unregistered regression
guard (`test_walk_forward_csmr_benchmark_aware_commodity_real.py`,
re-pinned session 224 to measured NOT SUPPORTED 1/4, OOS Sharpe −1.0789) and
from the V29 crypto_real source test. The locked grid, V64's pinned metrics,
verdict (NOT SUPPORTED 0/4), and the 64/64 tally are unchanged.
