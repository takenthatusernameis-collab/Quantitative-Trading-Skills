# Next Methodological Direction — Pre-Registration: Commodity Futures Time-Series Momentum with Regime Conditioning

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-18
**Type:** Methodological pre-registration for a falsifiable hypothesis test
**Chronology:** Authored before any measurement; grid and criteria locked here, not tuned to any result.

---

## 0. Why this direction is genuinely distinct

The falsification chain is closed: V1–V64 all NOT SUPPORTED on equity strategies (SMA, EMA, Bollinger, mean reversion, RSI, Donchian, MACD, dual momentum, cross-sectional momentum, time-series momentum on equities, volatility targeting, Kelly, z-score/pairs). The existing `time_series_momentum_hypothesis.py` tests equities only. The `hmm_regime_hypothesis.py` tests SMA on AAPL with HMM regime overlay but no regime conditioning of the signal itself.

This pre-registration tests a **genuinely new combination**:
- **Asset class:** Commodity futures (committed `commodity_real/` fixtures: DBA, DBC, GLD, SLV, UNG, USO) — not equities
- **Strategy class:** Time-series momentum (TSMOM) — distinct from cross-sectional momentum already tested on equities
- **Regime conditioning:** Signal is only active when HMM-identified regime is "bull" or "trending" — a conditional signal that has not been falsified on any asset class
- **Pricing:** `panel_pricing="book"` with full cost model (commission, slippage, borrow on shorts, funding on gross exposure, market impact)

No profitability claim is made. The test is a falsification exercise against pre-registered criteria.

---

## 1. Hypothesis (Pre-Registered, Bounded)

**HYPOTHESIS:** A regime-conditioned time-series momentum strategy on the committed commodity futures panel (DBA, DBC, GLD, SLV, UNG, USO) produces positive out-of-sample risk-adjusted returns (Sharpe > 0) and positive total return net of 3 bps round-trip trading costs (2 bps commission + 1 bps slippage) on the held-out test split, AND the regime-conditioned signal outperforms the unconditional TSMOM baseline on the same panel.

**FALSIFICATION CRITERIA (hypothesis NOT SUPPORTED if ANY fails):**

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | Regime-conditioned TSMOM: Walk-forward pooled OOS Sharpe > 0 (net of costs) | Must pass |
| 2 | Regime-conditioned TSMOM: Walk-forward pooled OOS total return > 0 (net of costs) | Must pass |
| 3 | Regime-conditioned TSMOM: Deflated Sharpe Ratio p-value < 0.10 across pre-registered grid | Must pass |
| 4 | Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS Sharpe | `sharpe_regime > sharpe_unconditional` |
| 5 | Regime-conditioned TSMOM beats unconditional TSMOM on pooled OOS total return | `return_regime > return_unconditional` |
| 6 | HMM regime concentration diagnostic is not 'fragile' | `regime_robustness != "fragile"` |

**Validation design:**
- Chronological walk-forward analysis on committed commodity real data only (no live fetch/network), with train 12 / test 3 / step 3 months
- Pre-registered parameter grid for TSMOM: `lookback ∈ {63, 126, 252}`, `allow_short ∈ {True, False}` (6 combinations)
- Pre-registered HMM config: `n_states=3`, `min_regime_length=21`, `train_frac=0.7`, `use_returns=True`, `use_volatility=True`
- Point-in-time validation engaged
- Regime conditioning: TSMOM signal is zeroed (flat) when HMM regime ≠ "bull" (post-hoc label from state mean return); signal active only in bull/trending regime
- Secondary CPCV diagnostic (same strategy/costs) reported for robustness context; CPCV outcome does not change the pre-registered verdict

---

## 2. Locked Parameter Grid (Fixed Before Measurement)

**TSMOM parameter grid (6 combinations):**
```
lookback = [63, 126, 252]
allow_short = [True, False]
```

**HMM regime detection config (locked):**
```
n_states = 3
n_iter = 100
tol = 1e-4
covariance_type = "diag"
random_state = 42
refit_window = None
train_frac = 0.7
min_regume_length = 21
use_returns = True
use_volatility = True
vol_window = 21
use_trend = False
```

**Walk-forward window (locked):**
```
train_months = 12
test_months = 12
step_months = 12
```

**Cost settings (locked):**
```
commission = 0.0002 (2 bps)
slippage = 0.0001 (1 bps)
impact_coefficient = 0.1
borrow_cost = 0.03 (3%/yr on short legs)
funding_cost = 0.03 (3%/yr on gross exposure > 1x)
panel_pricing = "book"
```

**Commodity panel (locked, from committed fixtures):**
```
DBA.csv, DBC.csv, GLD.csv, SLV.csv, UNG.csv, USO.csv
```
(6 commodities, equal-weight allocation by default in TSMOM)

**Number of TSMOM parameter trials (for Deflated Sharpe):** `N_TRIALS = 6`

---

## 3. Chronology Note (Honesty Disclosure)

This pre-registration is authored before any measurement on the commodity futures panel with regime-conditioned TSMOM. The grid, criteria, and cost convention are adopted from the pre-existing equity TSMOM and HMM regime tests; no number is tuned to any commodity measurement. The equity TSMOM and HMM regime results are treated as separate baselines and are not re-derived as part of this pre-registration's claims.

---

## 4. Constraints (Unchanged from the Chain)

- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation unless a SUPPORTED verdict exists (none does, so held-out stays unevaluated)
- Offline, committed real fixtures only; no live network; no synthetic data for the evaluation
- No V65; do not extend the falsification evaluation chain
- Do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change CLI defaults
- Real data only for evaluations; no profitability claim
- All regression guards must remain green; do not commit unless explicitly asked

---

## 5. Deliverable

A falsifiable hypothesis test script following the established pattern (`falsifiable_hypothesis_example.py`, `simple_momentum_hypothesis.py`, `hmm_regime_hypothesis.py`) that:
1. Runs the pre-registered regime-conditioned TSMOM on the commodity panel
2. Runs the unconditional TSMOM baseline on the same panel
3. Reports all 6 falsification criteria with pass/fail
4. Reports walk-forward OOS metrics, HMM regime analysis, and CPCV diagnostic
5. Runs cost sensitivity sweep (5 levels) and borrow/funding sensitivity sweep (4 levels) as regression guards
6. Outputs structured JSON result with verdict (SUPPORTED / NOT SUPPORTED)

This pre-registration is the execution boundary: measurement happens only in a subsequent session, against this locked grid and criteria.

---

**End of pre-registration.** Grid, seeds, windows, and criteria locked as of 2026-12-18. No measurements have been run for this hypothesis.