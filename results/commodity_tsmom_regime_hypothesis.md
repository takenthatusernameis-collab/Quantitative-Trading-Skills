# Commodity Futures TSMOM + Regime Conditioning — Falsification Record

**Verdict: NOT SUPPORTED** — the hypothesis is falsified on this fixture (3 of 6 pre-registered criteria fail).

This is a **falsification exercise**, not a claim of profitability. The result must **not** be described as profitable, robust, or production-ready. The fixture is the committed `commodity_real/` panel (DBA, DBC, GLD, SLV, UNG, USO, 2015-01-02..2025-12-30, 6 assets); it is not evidence about any real market's future. The record is reproducible by re-running `skills/quantitative-backtesting/examples/commodity_tsmom_regime_hypothesis.py` (offline, committed fixtures only, `QUANT_ALLOW_HELDOUT` unset).

## Hypothesis (pre-registered)

A regime-conditioned time-series momentum strategy on the committed commodity futures panel produces positive out-of-sample risk-adjusted returns (Sharpe > 0) and positive total return net of 3 bps round-trip trading costs on the held-out test split, AND the regime-conditioned signal outperforms the unconditional TSMOM baseline on the same panel.

## Falsification criteria (pre-registered)

| # | Criterion | Threshold | Observed | Pass? |
|---|-----------|-----------|----------|-------|
| 1 | Regime-conditioned TSMOM: pooled OOS Sharpe > 0 (net of costs) | > 0 | +0.0150 | PASS |
| 2 | Regime-conditioned TSMOM: pooled OOS total return > 0 (net of costs) | > 0 | -1.46% | FAIL |
| 3 | Regime-conditioned TSMOM: Deflated Sharpe p-value < 0.10 (N=6) | < 0.10 | 0.9684 | FAIL |
| 4 | Regime-conditioned beats unconditional on pooled OOS Sharpe | regime > unconditional | +0.0150 vs -0.2938 | PASS |
| 5 | Regime-conditioned beats unconditional on pooled OOS total return | regime > unconditional | -1.46% vs -23.10% | PASS |
| 6 | HMM regime concentration diagnostic != 'fragile' | not fragile | fragile | FAIL |

Verdict: **NOT SUPPORTED** (criteria 2, 3, 6 fail; criteria 1, 4, 5 pass).

## Out-of-sample performance (net of costs)

- Unconditional TSMOM baseline: Sharpe -0.2938, total return -23.10%, 9 walk-forward periods, 1310 OOS observations
- Regime-conditioned TSMOM: Sharpe +0.0150, total return -1.46%, same periods/observations
- Deflated Sharpe Ratio: 0.0316, p-value 0.9684
- Commission 2 bps + slippage 1 bps, impact_coefficient 0.1, borrow 3%/yr on shorts, funding 3%/yr on gross > 1x, panel_pricing="book"

## HMM regime analysis (pooled OOS window, point-in-time filtered probabilities)

- HMM: n_states=3, min_regime_length=21, train_frac=0.7, use_returns=True, use_volatility=True, vol_window=21, use_trend=False, random_state=42; converged, log-likelihood 4675.29
- Regime distribution: bear 21, bull 396, sideways 893
- Regime performance: bear Sharpe 4.89 (n=21, thin), bull Sharpe -0.056 (n=396), sideways Sharpe -0.749 (n=893)
- Regime concentration diagnostic: fragile → criterion 6 fails. The bull regime (where the signal is active) contains 396 observations but itself has a negative Sharpe, so regime conditioning does not isolate a profitable regime on this sample.

## Methodology controls

- Validation: chronological walk-forward, train 12 / test 12 / step 12 months on committed real data only (no network)
- Point-in-time validation: passed
- Selection: Deflated Sharpe across the pre-registered 6-combo grid (N_TRIALS=6); no held-out evaluation (`QUANT_ALLOW_HELDOUT` unset)
- CPCV diagnostic (secondary, not part of verdict): 5 folds, Sharpe -0.3636

## Regression guards (observed, not asserted as monotonic)

- Cost sensitivity sweep (0/1/2/5/10 bp commission; slippage 0/0/1/2.5/5 bp): regime Sharpe 0.0396 / 0.0314 / 0.0150 / 0.1784 / 0.1161; total return -0.30% / -0.69% / -1.46% / +6.06% / +3.20%. Non-monotonic at higher cost because regime filtering changes trade timing; reported honestly, not asserted.
- Borrow/funding sensitivity sweep (0/100/300/500 bp/yr): regime Sharpe 0.1594 / 0.1409 / 0.0150 / 0.0049; total return +5.19% / +4.34% / -1.46% / -1.88%. Degrades as costs rise, consistent with the cost model being applied.

## Honest assessment (one paragraph)

The implementation faithfully follows the pre-registered grid, HMM configuration, walk-forward window, and cost convention on committed commodity fixtures only, with point-in-time validation engaged and no held-out evaluation. The verified result is NOT SUPPORTED: while regime-conditioned TSMOM edges above zero Sharpe (+0.0150) and beats the unconditional baseline (Sharpe -0.2938, return -23.10%), it fails the positive-total-return criterion (-1.46%), the Deflated Sharpe criterion (p=0.9684, far above 0.10), and the HMM regime-concentration robustness criterion (diagnostic reads 'fragile'; the bull regime itself has negative Sharpe). The HMM finds the bull regime dominates (396 of 1310 observations) but is not profitable, so conditioning the signal on it neither produces positive OOS returns nor survives multiple-testing correction. No profitability claim is made; the outcome is consistent with the broader falsification chain (all prior directions NOT SUPPORTED). Unresolved assumptions: HMM state-to-label mapping is post-hoc from fitted state mean returns, and the thin bear regime (n=21) drives the high bear Sharpe without supporting a tradeable regime filter; results may be sensitive to sklearn/hmmlearn versions (log-likelihood differs at 1e-9 from the prior committed capture due to environment drift).

## Artifact

Machine-readable record: `results/commodity_tsmom_regime_hypothesis.json`.

Regenerate: run `skills/quantitative-backtesting/examples/commodity_tsmom_regime_hypothesis.py` from the repository root with `QUANT_ALLOW_HELDOUT` unset (exits 0; committed fixtures only; no network).
