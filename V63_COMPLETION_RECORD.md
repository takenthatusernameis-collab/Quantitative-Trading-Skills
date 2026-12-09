# V63 Completion Record — crypto_real_expanded + cross_sectional_low_volatility

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Parent Pre-Registration:** `NEXT_DIRECTION_PREREGISTRATION_V63.md` (see its §0 chronology note: the test file first landed as orphan commit `8ac250d` with no pre-registration/completion record; this session completed V63 without changing the grid or any pinned number)
**Execution Artifact:** `skills/quantitative-backtesting/tests/test_walk_forward_cslv_benchmark_aware_crypto_real_expanded.py` (held-out excluded in code, `panel_warmup=False`, locked grid, pinned `_EXPECTED`)
**Prior Chain:** V1–V62 (62 evaluations, all NOT SUPPORTED)

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Verdict** | **NOT SUPPORTED** (1/4 pre-registered criteria passed; criterion 1 passed, criteria 2, 3, 4 failed) |
| **Universe** | 10 committed real crypto spot fixtures (BTC-USD, ETH-USD, SOL-USD, ADA-USD, DOGE-USD, AVAX-USD, LINK-USD, DOT-USD, ATOM-USD, LTC-USD) — `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/`, provenance in `PROVENANCE_CRYPTO_REAL_EXPANDED.json` |
| **Hypothesis Class** | cross_sectional_low_volatility — rank by trailing realized volatility; long bottom `long_quantile` (lowest-vol/defensive), short top `short_quantile` (highest-vol/aggressive), equal notional `1/n_assets` per name; per-asset target book priced with `panel_pricing="book"`; monthly rebalance |
| **Walk-Forward Protocol** | Protocol C (24/12/12), 3 bps round-trip (2 bps commission + 1 bps slippage), book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True` |
| **Held-Out Period** | 2024-12-31..2025-12-31 excluded (enforced in code, `_build_panel` filters the common index to `< HELD_OUT_START`) and verified by dedicated `*_held_out_excluded` test |
| **Parameter Grid (Locked)** | `lookback=[63, 126, 252]`, `long_quantile=[0.2]`, `short_quantile=[0.35]`, `rebalance_freq=["M"]` — identical to the grid locked in every pre-existing cslv benchmark-aware test (futures_real, fx_real, commodity_real, sector_etf_real), adopted unchanged; those tests predate any crypto cslv result. Monthly rebalance does not multiply trial count. |
| **Total Trials (DSR)** | n_trials = 6 (3 per period × 2 periods) |
| **OOS Observations** | n_periods = 2, periods_with_position = 2 (non-vacuous), n_observations = 727 |

---

## 2. Falsification Criteria Results

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|-----------|-----------|--------|-----------|
| 1 | OOS Sharpe Ratio | > 0.00 | **+0.3512** | **PASS** |
| 2 | Total OOS Return > Benchmark | Strategy > Benchmark | **+0.1414** vs **+0.6408** | **FAIL** |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 (multiple-testing corrected) | **0.9305** | **FAIL** |
| 4 | Benchmark Alpha p-value | < 0.05 (vs. equal-weight buy-and-hold crypto benchmark) | **0.1069** | **FAIL** |

**Overall Verdict: NOT SUPPORTED** (honest, no parameter tuning; grid locked unchanged from the pre-existing cslv tests).

The low-volatility book earns a positive OOS Sharpe (+0.3512) on much lower volatility (0.0835 annualized) than buy-and-hold, so criterion 1 passes — but its total OOS return (+14.1%) falls far short of the equal-weight benchmark (+64.1%), and neither the multiple-testing bar (DSR p 0.9305; observed Sharpe far below the expected max under the null, 1.2197) nor the benchmark-alpha bar (alpha p 0.1069) is met. Because all four criteria must pass, the result is **NOT SUPPORTED**.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| Metric | Value |
|--------|-------|
| OOS Sharpe | 0.35118291739972474 |
| OOS Volatility (annualized) | 0.08349175438476546 |
| Total OOS Return | 0.14139142648904413 |
| Benchmark Total Return | 0.6407862290219042 |
| Benchmark Annualized Return | 0.187253538488785 |
| Alpha (annualized) | 0.07123417644640924 |
| Alpha p-value | 0.10692093476997244 |
| Correlation with Benchmark | -0.44302546708584256 |
| Beta | -0.07227486487290284 |
| R² | 0.19627156448662886 |
| Deflated Sharpe Ratio | 0.0694748759318281 |
| DSR p-value | 0.9305251240681719 |
| Expected Max Sharpe (under null) | 1.219651426127974 |
| z_score | -1.479713385548741 |
| Skewness | 0.41197132764257033 |
| Kurtosis | 13.415134919593015 |
| n_periods | 2 |
| periods_with_position | 2 |
| n_observations (OOS bars) | 727 |
| n_trials (DSR) | 6 |

Pinned in `_EXPECTED` of `test_walk_forward_cslv_benchmark_aware_crypto_real_expanded.py` (relative tolerance, never exact equality).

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
| Held-Out Exclusion | Enforced in code (`_build_panel` filters to `< 2024-12-31`); verified by `test_walk_forward_benchmark_aware_cross_sectional_low_volatility_crypto_real_expanded_held_out_excluded` (raw fixtures contain held-out rows; code filter drops them — non-vacuous) |
| No Reuse | Does not re-test any closed pair; differs on the class axis from V58 (cross_sectional_momentum), V59 (time_series_momentum), V60 (sma_crossover), V61 (ema_crossover) and V62 (dual_momentum, same universe), and on the universe axis from prior cslv evaluations on other universes |
| Book Normalization | `CrossSectionalLowVolatility._low_vol_weight_frame` returns `±1/n_assets` per selected name; scalar signal is `(n_long - n_short)/n_assets`, so `sum(w) == signal` with disjoint long/short sets (2 long / 4 short on this panel, gross 0.6). The orphan commit's docstring incorrectly claimed dual_momentum's fully-invested exception for cslv; corrected this session (documentation only, no code/number change) |
| Survivorship | 6 surviving (full history from 2018), 4 entered later (SOL, AVAX, DOT, ATOM launched later); bias_score=0.4 documented in provenance; common panel is an availability artifact only, no look-ahead |

---

## 6. Regression Guards (All Passed)

The V63 test file adds no changes to existing evaluation logic (`strategy_builder.py`, `walk_forward.py` unmodified); `panel_warmup` default NOT flipped.

**4/4 V63 tests pass** (re-run this session after documentation corrections, ~36s): runs, held-out excluded, falsification criteria, metrics pinned.

**Focused guard set (offline, this session): V63 test + panel-book normalization guard = 15 passed (~33s).** Inventory guard re-run after the 63/63 tally bump (see §9).

---

## 7. Implementation Checklist (from Pre-Registration)

| Step | Description | Status |
|------|-------------|--------|
| 1 | Confirm committed crypto_real_expanded fixtures present (10 CSVs) + provenance | ✅ Done (prior sessions; re-verified exists this session) |
| 2 | Lock grid (lookback [63,126,252], long_quantile [0.2], short_quantile [0.35], rebalance ["M"]) and costs (3 bps) | ✅ Done (from pre-existing cslv tests; see pre-reg §0 chronology note re orphan commit `8ac250d`) |
| 3 | Benchmark-aware walk-forward test with held-out exclusion enforced in code | ✅ Done (`test_walk_forward_cslv_benchmark_aware_crypto_real_expanded.py`); stale V62 template text corrected this session |
| 4 | Execute walk-forward with locked grid; pinned `_EXPECTED` reproduced | ✅ Done (NOT SUPPORTED, 1/4 criteria) |
| 5 | Produce consolidated verdict table | ✅ Done (Section 2 above) |
| 6 | Held-out evaluation (only if SUPPORTED) | ⏭️ Skipped (NOT SUPPORTED in walk-forward) |
| 7 | Confirm regression guards pass | ✅ Done (Section 6 above) |
| 8 | Author `NEXT_DIRECTION_PREREGISTRATION_V63.md` | ✅ Done (this session, with chronology disclosure) |
| 9 | Author `V63_COMPLETION_RECORD.md` | ✅ Done (this record) |

---

## 8. Honest Assessment & Limitations

**The cross_sectional_low_volatility hypothesis is NOT SUPPORTED on the committed real expanded crypto spot universe (held-out 2024-12-31..2025-12-31 excluded).**

Key observations:
- Positive OOS Sharpe (+0.3512) at low volatility (0.0835) — criterion 1 is the only pass. The book is essentially uncorrelated/negatively correlated with the benchmark (corr -0.443, beta -0.072), consistent with a long-defensive/short-aggressive market-neutral construction.
- Total OOS return (+14.1%) is far below buy-and-hold (+64.1%) — criterion 2 fails decisively; the defensive tilt gave up most of the crypto bull-market gain.
- DSR p-value is 0.9305 (far above 0.10; expected max Sharpe under the null 1.2197 with 6 trials, far above the observed 0.3512) and alpha is insignificant (alpha +0.0712 annualized, p 0.1069).
- 1/4 criteria pass → NOT SUPPORTED. No tuning performed; the one passing criterion does not rescue the verdict and must not be cherry-picked as evidence of an edge.

**Limitations:**
- Only 2 Protocol C walk-forward periods fit the pre-held-out history (~51 months); small period count limits statistical power.
- Held-out period not evaluated per pre-registration (only triggered on SUPPORTED).
- Grid limited to 3 lookbacks × 1 long_quantile × 1 short_quantile = 3 combinations per period; monthly rebalance fixed.
- Transaction costs modeled at 3 bps round-trip; real crypto spot costs are typically higher and short borrow/funding on spot crypto is unmodeled — the cost assumption is favorable to the hypothesis; the verdict is driven by return/DSR/alpha failures, not cost magnitude.
- Benchmark is equal-weight buy-and-hold of the 10 crypto spot fixtures.
- **Known limitation:** Yahoo spot crypto lacks funding rates — documented in provenance.
- **Framework limitation (same as V54–V62):** the walk-forward engine feeds single-asset data sequentially rather than a true synchronous multi-asset panel; the per-asset cslv positions are aggregated into a target book and priced on book. The PIT validation path exercises the single-asset fallback (documented UserWarning in `walk_forward.py:884`) without affecting the panel book result.
- **Process limitation (V63-specific):** the first measurement landed in orphan commit `8ac250d` before any pre-registration existed. The grid was verified this session to be identical to four pre-existing cslv tests that predate that commit, and no number was changed this session — but the ideal pre-registration-before-measurement chronology was not met for the orphan commit and is disclosed rather than rewritten.

---

## 9. Next Steps (Per Falsification Chain Protocol)

The V63 direction joins V1–V62 as another honest NOT SUPPORTED result (**63/63 NOT SUPPORTED**). The (crypto_real_expanded, cross_sectional_low_volatility) pair is now closed; do **not** re-open it.

With V63, `crypto_real_expanded` has 6 of its 7 viable classes tested (csm V58, tsmom V59, sma_crossover V60, ema_crossover V61, dual_momentum V62, cslv V63); only **csmr** remains untested. Per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12, the next agent decides:
- If NOT exhausted: **V64 = `csmr` on `crypto_real_expanded`**, following the V24–V63 cadence (pre-register *before* measuring this time; lock grid from existing csmr benchmark-aware tests; book pricing; do not run held-out unless SUPPORTED). Note the stale CSMR commodity pin (pre-existing failure #2 in the handoff) — check it before reusing csmr grid conventions.
- If exhausted after V64 (or instead of it): pivot to methodological work (final report §8.1–§8.5), or fix the two pre-existing suite failures (registry audit-params sync; stale CSMR pin) for a fully green suite.

Offline, committed fixtures only; no live network; no tuning to force SUPPORT.

---

## Sign-Off

This completion record documents the honest evaluation of the V63 direction. One of four criteria passes; the verdict is **NOT SUPPORTED**. No parameter tuning was performed. All V63 tests pass. The pinned metrics in the test file (`_EXPECTED`) serve as a regression guard against silent changes.

**Prepared by:** Automated session 222 completing the V63 continuation directed in `HANDOFF_SESSION_CURRENT.md` (session 221), finishing orphan test commit `8ac250d`.
**Date:** 2026-12-09
**Status:** COMPLETE — V63 ADDS 1 UNIVERSE-CLASS PAIR TO THE FALSIFICATION CHAIN (63/63 NOT SUPPORTED)
