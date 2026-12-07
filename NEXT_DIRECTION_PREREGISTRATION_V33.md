# Next Research Direction v33 — Pre-Registration

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-07
**Parent Reports:** `V32` (NOT SUPPORTED), `HANDOFF_SESSION_CURRENT.md`

---

## 0. Why this direction is genuinely distinct

V33 differs from all 32 prior directions on at least one axis:

- **Universe:** real US sector ETFs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY) committed fixtures — 9 sector SPDRs; XLC and XLRE excluded per provenance (partial-history survivorship, no common 2015-2025 panel).
- **Hypothesis class:** dual momentum (absolute + relative momentum) — tested on real large-cap/single-name and index ETF universes, but **never on real US sector ETFs**. The (real sector ETFs, dual momentum) pair is new.

Does not re-test any closed universe/class pair.

---

## 1. Chosen Direction

Real US sector ETFs testing a dual momentum hypothesis class under a fresh pre-registration.

- Universe: 9 real US sector ETFs (XLC and XLRE excluded per provenance — see section 9).
- Hypothesis class: dual momentum — absolute momentum filter plus relative momentum ranking; go long top quantile, monthly rebalance.
- Benchmark: equal-weight buy-and-hold of all 11 sector ETFs.

---

## 2. Pre-Registered Evaluation Criteria

All criteria must pass for SUPPORTED. Any failure → NOT SUPPORTED.

| # | Criterion | Threshold |
|---|-----------|-----------|
| 1 | OOS Sharpe Ratio | > 0 |
| 2 | Total OOS Return vs. Benchmark | Total OOS return > Benchmark total return |
| 3 | Deflated Sharpe Ratio (DSR) p-value | < 0.10 |
| 4 | Benchmark Alpha p-value | < 0.05 |

- `panel_warmup=False`
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage).
- Pricing: `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`.
- Walk-forward: Protocol C 24/12/12.
- Held-out: 2024-01-01 to 2025-12-31 (excluded).

---

## 3. Held-Out Period

2024-01-01 to 2025-12-31. Excluded from all walk-forward windows.

---

## 4. Universe Specification

Reuses `skills/quantitative-backtesting/assets/example_data/real_market_data/sector_etf/`. No new fetch. Universe is 9 sector ETFs (XLC and XLRE excluded per provenance).

---

## 5. Hypothesis & Falsification

- Hypothesis: dual momentum on real US sector ETFs produces positive risk-adjusted OOS returns net of costs.
- Falsification: any of criteria 1–4 failing → NOT SUPPORTED.

---

## 6. Methodological Controls

- `validate_pit=True`, `apply_deflation=True`, `panel_pricing="book"`, `panel_warmup=False`.
- Held-out exclusion enforced in code.

---

## 7. Implementation Notes

- Builder: `dual_momentum` must be registered in `STRATEGY_REGISTRY`; verify before execution.
- Test file: `test_walk_forward_dual_momentum_benchmark_aware_sector_etf_real.py`.
- `_EXPECTED` pinned from first locked-grid run.

---

## 8. Locked Grid

| Parameter | Values |
|---|---|
| lookback | 63, 126, 252 |
| top_quantile | 0.4 (fixed) |
| rebalance | monthly |
| commission | 0.0002 |
| slippage | 0.0001 |

---

## 9. Data Provenance

Reuses committed sector ETF fixtures. No new fetch.

---

## 10. Sign-Off

Pre-registration complete. Awaiting execution.

**Prepared by:** Automated session
**Date:** 2026-12-07
**Status:** EXECUTED — NOT SUPPORTED (1/4 criteria: OOS Sharpe 0.4433 PASS; return 0.4622 vs Benchmark 0.6730 FAIL; DSR p=0.5929 FAIL; alpha p=0.2872 FAIL). `_EXPECTED` pinned. Regression guards green (16/16).
""" filePath">
/home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/NEXT_DIRECTION_PREREGISTRATION_V33.md