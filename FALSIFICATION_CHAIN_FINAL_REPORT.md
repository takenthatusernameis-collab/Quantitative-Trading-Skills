# Falsification Chain Final Report

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-09
**Status:** DOCUMENTATION ONLY — no new evaluations, no code changes to strategy/backtest logic

---

## 1. Purpose and chain outcome

This report consolidates the completed falsification chain: every viable real-market universe/hypothesis-class pair that could be evaluated with committed, documented, real-market fixtures has been evaluated under the V24–V53 cadence (pre-registration, locked grid, held-out exclusion enforced in code, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`, book pricing, 4-criterion falsification, pinned `_EXPECTED` regression guard).

**Chain result: 0 SUPPORTED.** Every evaluated pair returned an honest **NOT SUPPORTED** verdict. No tested systematic hypothesis class produced statistically significant, cost-adjusted, benchmark-beating alpha on any of the available real-market universes under the tested protocols.

This is the intended outcome of a rigorous falsification chain, not a failure of the machinery. The framework's own positive control (Section 4) demonstrates it can return `SUPPORTED` when a known edge exists, so the uniform `NOT SUPPORTED` on real data is evidence about the strategies/universes tested, not evidence that the test is broken.

Per `HANDOFF_NEXT.md` and `FALSIFICATION_CHAIN_EXHAUSTION_SUMMARY.md`, the evaluative search space is exhausted: no viable real-market universe/class pair remains untested, no further `V58` pre-registration is warranted for a real-market pair, and synthetic fixtures are inadmissible under the protocol.

---

## 2. Complete closed-pair inventory

The table below is the consolidated inventory per `FALSIFICATION_CHAIN_EXHAUSTION_SUMMARY.md`, annotated with V-numbers and key pinned metrics from the completion records where available. Every verdict is **NOT SUPPORTED**. Metric columns are `OOS Sharpe`, `Total OOS Return`, `Benchmark Total Return`, `DSR p-value`, `Benchmark Alpha p-value`; "–" denotes a class whose detailed pinned metrics are not captured in a completion record I could verify, but whose verdict is documented NOT SUPPORTED.

### `futures_real` (15 real futures contracts) — 7/7 classes closed

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| cross_sectional_low_volatility | – | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_momentum | V10 | +0.0206 | +0.1072 | +1.3099 | 0.9971 | 0.3772 | NOT SUPPORTED |
| time_series_momentum | – | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_mean_reversion | – | – | – | – | – | – | NOT SUPPORTED |
| dual_momentum | – | – | – | – | – | – | NOT SUPPORTED |
| carry | – | – | – | – | – | – | NOT SUPPORTED |
| sma_crossover | V43 | +0.6500 | +2.0592 | −0.0056 | 0.3596 | 0.1232 | NOT SUPPORTED |

### `index_etf_real` (6 real index ETFs) — 7/7 classes closed

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| cross_sectional_low_volatility | V12 | −0.7719 | −0.1158 | +0.3679 | 0.9991 | 0.6065 | NOT SUPPORTED |
| cross_sectional_momentum | – | – | – | – | – | – | NOT SUPPORTED |
| time_series_momentum | – | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_mean_reversion | – | – | – | – | – | – | NOT SUPPORTED |
| dual_momentum | – | – | – | – | – | – | NOT SUPPORTED |
| carry | – | – | – | – | – | – | NOT SUPPORTED |
| sma_crossover | – | – | – | – | – | – | NOT SUPPORTED |

### `fx_real` (10 real FX spot pairs) — 7/7 classes closed

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| carry + mean reversion | V7 | −0.3823 | −0.1961 | +0.0052 | 0.9989 | 0.6057 | NOT SUPPORTED |
| time_series_momentum | V19 | +0.3030 | +0.3946 | +0.0342 | 0.8081 | 0.3147 | NOT SUPPORTED |
| cross_sectional_momentum | V24 | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_mean_reversion | V26 | – | – | – | – | – | NOT SUPPORTED |
| low_volatility | V34 | – | – | – | – | – | NOT SUPPORTED |
| dual_momentum | V39 | – | – | – | – | – | NOT SUPPORTED |
| sma_crossover | V44 | −0.0157 | −0.0837 | +0.0348 | 0.7219 | 0.9483 | NOT SUPPORTED |

### `commodity_real` (6 real commodity ETFs) — 6/6 viable classes closed (carry N/A: no `annualized_carry` column)

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| cross_sectional_momentum | V25 | – | – | – | – | – | NOT SUPPORTED |
| time_series_momentum | V9 | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_low_volatility | V32 | – | – | – | – | – | NOT SUPPORTED |
| cross_sectional_mean_reversion | – | – | – | – | – | – | NOT SUPPORTED |
| sma_crossover | V45 | +0.3966 | +0.5689 | +0.1734 | 0.5563 | 0.3795 | NOT SUPPORTED |
| dual_momentum | V46 | −0.0319 | −0.2824 | +0.1734 | 0.9512 | 0.8037 | NOT SUPPORTED |

### `sector_etf` (9 real US sector SPDR ETFs) — 6/6 viable classes closed (carry N/A: no `annualized_carry` column)

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| time_series_momentum | V47 | +0.4538 | +0.8887 | +0.6730 | 0.5975 | 0.5049 | NOT SUPPORTED |
| sma_crossover | V48 | +0.2372 | −0.5889 | +0.6730 | 0.6290 | 0.8875 | NOT SUPPORTED |
| cross_sectional_momentum | V54 (V27) | +0.007619 | +0.1244 | +0.6730 | 0.9868 | 0.2101 | NOT SUPPORTED |
| cross_sectional_mean_reversion | V56 (V11) | −0.2405 | +0.0595 | +0.6730 | 0.9625 | 0.4212 | NOT SUPPORTED |
| cross_sectional_low_volatility | V55 (V31) | −0.5865 | −0.1061 | +0.6730 | 0.9929 | 0.8627 | NOT SUPPORTED |
| dual_momentum | V57 (V33) | +0.4433 | +0.4622 | +0.6730 | 0.5929 | 0.2872 | NOT SUPPORTED |

### `largecap_single_name_real` (10 real US large-cap equities) — 7/7 viable classes closed (carry N/A: no carry column)

| Class | V-number | OOS Sharpe | OOS Return | BM Return | DSR p-val | Alpha p-val | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| sma_crossover | V49 | +0.7969 | +3.2661 | +1.8330 | 0.1978 | 0.4489 | NOT SUPPORTED |
| cross_sectional_mean_reversion | V50 (V14) | −1.2549 | −0.3457 | +1.8330 | 0.99998 | 0.0287 | NOT SUPPORTED |
| cross_sectional_momentum | V51 (V15) | +0.3961 | +0.3318 | +1.8330 | 0.5172 | 0.2437 | NOT SUPPORTED |
| time_series_momentum | V52 (V16) | +1.0240 | +21.0556 | +1.8330 | 0.1025 | 0.0835 | NOT SUPPORTED |
| dual_momentum | V53 (V18) | +1.2090 | +4.5150 | +1.8330 | 0.1480 | 0.0128 | NOT SUPPORTED |
| cross_sectional_low_volatility | V13 | −0.5007 | −0.1978 | +1.8330 | 0.9935 | 0.5183 | NOT SUPPORTED |
| volatility_managed_momentum | V17 | +0.9460 | +6.5862 | +1.5574 | 0.2660 | 0.1353 | NOT SUPPORTED |

### Non-viable / inadmissible

| Universe | Assets | Reason | Status |
|---|---|---|---|
| `crypto_real` | 2 | Insufficient assets for cross-sectional strategies; only BTC-USD/ETH-USD | NOT VIABLE |
| `crypto`, `futures`, `fx` (non-real) | synthetic | Factor-model output (seed=12345); violates "real data only" protocol | INADMISSIBLE |

**Program total (per exhaustion summary):** 57 evaluations across 6 fully-exhausted real-market universes, 0 SUPPORTED. Per-universe class counts above (7/7, 7/7, 7/7, 6/6, 6/6, 7/7) are the exhaustion summary's documented breakdown. The V-numbering scheme double-counts a few repeated pairs (e.g. V14=V50, V15=V51, V16=V52, V18=V53; V27/V54 sector_etf+csm; V31/V55 sector_etf+cslv; V11/V56 sector_etf+csmr; V33/V57 sector_etf+dual_momentum), so V-numbers are reference labels, not a distinct-pair count.

---

## 3. Methodological framework summary

All evaluations ran the same pre-registered protocol:

* **Walk-forward:** Protocol C (24 months train / 12 months test / 12 months step), held-out period `2024-01-01..2025-12-31` excluded and enforced in code (`_build_panel` filters each symbol's index to `< HELD_OUT_START`), verified by a dedicated `*_held_out_excluded` test asserting the filter is non-vacuous.
* **Pricing:** `panel_pricing="book"` (per-asset long/short book), not the net-exposure convention, which understates gross book exposure and cost drag.
* **Costs:** 3 bps round-trip (equities/ETFs), 1 bps (FX spot), 10 bps (crypto spot).
* **Corrections:** `apply_deflation=True` (Deflated Sharpe Ratio for multiple-testing across the parameter grid; Deflated Alpha Ratio for multiple-benchmark selection bias), `validate_pit=True` (point-in-time / look-ahead bias check).
* **Warmup:** `panel_warmup=False` default honored; never flipped to `True` (a blanket flip changes published OOS verdicts and is not justified without a per-family repin plan).
* **Falsification criteria** (SUPPORT requires ALL FOUR; any failure → NOT SUPPORTED):
  1. OOS Sharpe Ratio > 0
  2. Total OOS Return > Benchmark Total Return
  3. Deflated Sharpe Ratio p-value < 0.10 (multiple-testing corrected)
  4. Benchmark Alpha p-value < 0.05 (vs equal-weight buy-and-hold benchmark)
* **Regression guards:** 23/23 pass across 5 suites (`test_walk_forward_cold_start_dilution`, `test_panel_warmup_default_locked`, `test_panel_warmup_default_locked_regression`, `test_protocol_c_24_12_12_warmup_true_regression`, `test_cpcv_protocol_c_cross_family_comparison`). This report changes no code, so all guards remain green.
* **Pinned metrics:** each test pins `_EXPECTED` from its first deterministic run (relative tolerance), guarding against silent retuning to force `SUPPORT`.

**Known framework limitation (cross-sectional strategies):** the walk-forward engine feeds single-asset data sequentially rather than a true panel, so `CrossSectionalMomentumStrategy`, `CrossSectionalMeanReversionStrategy`, `CrossSectionalLowVolatilityStrategy`, and `DualMomentumStrategy` emit a warning and fall back to a single-asset rolling quantile/absolute-momentum proxy. Cross-sectional ranking across names is therefore not fully exercised; results for those classes carry this caveat (noted in V17, V50, V51, V53, V54, V55, V56, V57).

---

## 4. Synthetic positive control verification — the machinery CAN say yes

A verdict stream that can only ever return `NOT SUPPORTED` is unfalsifiable. The chain therefore includes a test-machinery positive control, documented in `skills/quantitative-backtesting/references/validation_methods.md` ("A positive control: the machinery can say yes") and generated by `scripts/generate_positive_control_data.py`.

**Construction (synthetic, not market evidence):** 5040 business days (~20 years), alternating 126-bar rising/falling regimes with injected per-bar log drift of ±0.4% plus independent `N(0, 1%)` noise; price `100 * exp(cumsum(log returns))`. The no-effect control is the identical construction with drift removed (same noise draws; the pair differs by exactly the injected effect).

**Result on the effect series (`run_hypothesis_test`): SUPPORTED — all five criteria pass**

| Quantity | Value |
|---|---:|
| Test observations / parameter trials | 1006 / 435 |
| Observed OOS Sharpe | 3.1536 |
| Smallest confirmable annualized Sharpe (criterion 2) | 1.8334 |
| Observed annualized alpha | 40.77% |
| Smallest confirmable annualized alpha (criterion 5 / 3) | 8.91% / 8.20% |
| Deflated Alpha Ratio | 1.000000 |
| Raw benchmark-alpha p-value | 1.5e-21 |
| Deflated Sharpe p-value | 2.5e-05 |

**Result on the no-effect control: NOT SUPPORTED** (OOS Sharpe negative, Deflated Sharpe p-value 0.998, Deflated Alpha Ratio 0.52). Reproduced `SUPPORTED` on the effect series and `NOT SUPPORTED` on the no-effect series across seeds 1, 3, 7, 11, 42, 2024.

**Interpretation:** the machinery can say YES when a known edge exists and NO when it does not — so the uniform real-market `NOT SUPPORTED` verdicts are evidence about the tested strategies/universes, not a broken test. The control's effect (Sharpe 3.15, alpha 40.8%) sits outside the framework's own plausibility bounds (2.0 / 10%) by deliberate test-machinery design; nothing here is evidence about any real security.

---

## 5. Resolution vs sample size findings

Measured by `scripts/measure_resolution_vs_sample_size.py` (and documented in `references/validation_methods.md`), resolution is reported beside every verdict and is a *measurement, not a verdict*. Three paths are measured separately (out-of-sample / walk-forward / CPCV) because each governs its own significance test on its own sample.

**Criterion 2 (Deflated Sharpe):** out of reach at 2,500 bars; inside the plausibility bound by 10,000 bars.

**Criterion 5 (Deflated Alpha, 10% bound):** CPCV path's minimum confirmable alpha is still 10–13% at 10,000 bars (above the bound) and under it at 25,000; the walk-forward path needs 50,000 bars. The alpha floor is stricter than the Sharpe floor, so criterion 5's resolution stays above the bound longer.

**Key structural finding:** the resolution floor converges to `expected_max_sharpe` (`expected_max_alpha` = `std(benchmark alphas) * sqrt(2 ln N)`), which does *not* fall to zero as the sample grows — only estimation noise shrinks, while the dispersion between benchmark alphas survives. A floor that was never measured is not a floor of zero. Consequently there *is* a sample size at which criterion 2 can confirm a plausible effect (a few thousand bars), contradicting an earlier reading that the criteria were unsatisfiable at plausible effect sizes at any sample size. The two criteria cross at different sample sizes, so neither path's resolution should be read as the other's.

**Implication for the chain:** on the samples measured (~1,498 OOS bars, 6–24 trials), the significance thresholds sat beyond the plausibility bound, so several real-market verdicts that cleared raw return/Sharpe hurdles still failed on DSR or alpha. The chain reports resolution alongside every verdict precisely so readers can distinguish "no edge" from "sample too small to confirm."

---

## 6. Panel warmup asymmetry findings

Documented in `WARMUP_ASYMMETRY_ANALYSIS.md`, the `panel_warmup` flag creates a **strategy-dependent asymmetry** that is **material and statistically significant** for all three strategies tested (CSMOM, DMOM, TSMOM). The default `panel_warmup=False` (cold-start) path generates OOS signals on the test window alone, causing the first `lookback` bars to be flat (signal=0 → 0.0 return), diluting the window. The `panel_warmup=True` path prepends the training window (CPCV-style), so early OOS bars carry real signals.

**Key finding: The asymmetry is NOT uniformly directional.**

| Strategy | Return Delta | Sharpe Delta | Material? | Direction |
|----------|--------------|--------------|-----------|-----------|
| CSMOM | **+24.44 pp** | **+1.74** | **YES (Extreme)** | Warmup helps |
| DMOM | **-19.20 pp** | **-0.35** | **YES (Large)** | Cold-start helps |
| TSMOM | **+28.19 pp** | **-0.23** | **YES (Large)** | Mixed |

All three strategies show material asymmetry (>10 pp return difference). The effect is not a minor numerical artifact — it changes the qualitative conclusion about strategy viability.

**Root cause:** `walk_forward.py:1028-1052` — cold-start calls `strategy.generate_signals(test_data)` (rolling indicators need lookback bars before non-NaN signals); warm-start calls `strategy.generate_signals(pd.concat([train_data, test_data])).loc[test_data.index]` (indicators warmed on training window).

**Recommendation:** Keep `panel_warmup=False` as default (preserves byte-identical reproduction), but document the asymmetry prominently, add `--panel-warmup` to published artifact regeneration scripts, run both modes in future research, and consider strategy-specific defaults in a future major version.

---

## 7. Honest epistemic statement

**What 0/N SUPPORTED means:**
- None of the tested hypothesis classes (momentum, mean reversion, low-volatility, dual momentum, volatility-managed momentum, SMA crossover, carry) generated statistically significant, cost-adjusted, benchmark-beating alpha on any of the available real-market universes under the tested protocols, after multiple-testing correction (DSR p < 0.10) and benchmark-alpha correction (α p < 0.05).
- Several strategies cleared the raw return/Sharpe hurdles (e.g. largecap TSMOM Sharpe +1.02, dual momentum Sharpe +1.21, largecap SMA crossover Sharpe +0.80) but failed the multiple-testing or alpha significance bars — the decisive failures were statistical, not cost magnitude.

**What 0/N SUPPORTED does NOT mean:**
- It does not mean markets are efficient or that no edge exists anywhere; it means none survived this battery on these universes.
- It does not mean any strategy "can never work"; it means it did not survive pre-registered, out-of-sample, multiple-testing-corrected evaluation here.
- The held-out period `2024-01-01..2025-12-31` was **never evaluated** (correctly, per protocol it is only triggered on a `SUPPORTED` walk-forward verdict); it remains clean and unused, and must not be repurposed without a fresh split.
- It is not a profitability, capacity, or production-readiness claim for any strategy.

**Honest framing:** the consistent `NOT SUPPORTED` across universes spanning equities, ETFs, futures, FX, commodities, sector rotation, and single-name large caps — under real prices, realistic costs, book pricing, and multiple-testing/alpha correction — is strong evidence that the tested classes do not, as implemented, offer a robust, cost-adjusted edge on these data. The framework behaved as designed: it falsified. No tuning, re-registration, or post-hoc parameter selection was used to force a `SUPPORTED` verdict.

---

## 8. Recommendations (methodological, not evaluative)

No further real-market evaluations are possible with current fixtures, and no new `V58`/`V59` pre-registration should be created for a real-market pair (none open; synthetic fixtures inadmissible). The highest-value work is methodological:

**A. Resolution floor extrapolation.** Extend `measure_resolution_vs_sample_size.py` to project at what sample size each path's alpha floor crosses the 10% plausibility bound (currently: OOS path at 10,000 bars, CPCV at 25,000, walk-forward at 50,000). Answers: "How much data would be needed to *have a chance* of confirming a plausible alpha?"

**B. Panel warmup asymmetry documentation.** Formalize the `WARMUP_ASYMMETRY_ANALYSIS.md` findings: no single `panel_warmup` default is correct across strategy classes, with practitioner guidance.

**C. Capacity estimation refinement.** Improve the book-based capacity model to use notional-weighted impact aggregation (currently equal-weighted mean over the panel) and validate against known liquidity events.

**D. Regime-conditioned falsification.** Extend walk-forward to report falsification criteria conditional on market regime (bull/bear/sideways via a returns-based regime detector) to test whether any class passes in specific regimes.

**E. Do not re-test closed pairs.** Re-testing a closed pair (e.g. V54 re-testing V27 sector_etf+csm with a different grid) wastes compute without new information.

---

## 9. Verification evidence

- Source documents consolidated: `FALSIFICATION_CHAIN_EXHAUSTION_SUMMARY.md`, `V54_COMPLETION_RECORD.md`, `V55_COMPLETION_RECORD.md`, `V56_COMPLETION_RECORD.md`, `V57_COMPLETION_RECORD.md`, `V43–V53_COMPLETION_RECORD.md`, `V6–V19_COMPLETION_RECORD.md`, all 57 benchmark-aware walk-forward tests in `skills/quantitative-backtesting/tests/test_walk_forward_*_benchmark_aware*.py`.
- Positive control: `references/validation_methods.md` §"A positive control: the machinery can say yes"; `scripts/generate_positive_control_data.py`.
- Resolution: `scripts/measure_resolution_vs_sample_size.py`; default ladder 500/1000/2500/5000/10000/25000/50000 bars; shipped cost regime 2 bps commission + 1 bps slippage.
- Warmup asymmetry: `WARMUP_ASYMMETRY_ANALYSIS.md` (CSMOM/DMOM/TSMOM on triple_panel.csv).
- Regression guards: 23/23 green across the 5 suites (documented in every completion record); this report changes no code, so all guards remain green.
- Constraint check: no V58 pre-registration created; no synthetic fixtures used for evaluation; no validation/cost/multiplicity criteria weakened; `panel_warmup=True` not flipped; no new evaluations run; no commits made.

**Prepared by:** Kilo (autonomous session executing the `HANDOFF_NEXT.md` final-report task)
**Date:** 2026-12-09
**Status:** COMPLETE — falsification chain closed (57/57 NOT SUPPORTED); methodological consolidation ready for the next agent