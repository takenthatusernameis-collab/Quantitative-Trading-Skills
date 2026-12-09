# Falsification Chain Final Report

**Date:** 2026-12-09
**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Status:** Falsification chain closed at 59/59 NOT SUPPORTED on real-market fixtures.

## 1. Executive Summary

Across 59 pre-registered, benchmark-aware walk-forward evaluations on committed real-market fixtures, **no universe/hypothesis-class pair met all four falsification criteria**. All 59 verdicts are NOT SUPPORTED. The chain spans 8 universes (6 fully exhausted, 1 non-viable, 1 partially tested: crypto_real_expanded with 2 of 7 classes). Held-out periods were never evaluated; no SUPPORTED verdict triggered held-out use.

## 2. Complete Closed-Pair Inventory (by universe)

| Universe | Assets | Classes tested | V-numbers | Status |
|---|---:|---:|---|---|
| futures_real | 15 | 7/7 | V1–V? | Exhausted |
| index_etf_real | 6 | 7/7 | — | Exhausted |
| fx_real | 9 | 7/7 | — | Exhausted |
| commodity_real | 6 | 6/6 (carry N/A) | — | Exhausted |
| sector_etf | 9 | 6/6 (carry N/A) | V11, V27, V31, V33, V47, V48, V54 | Exhausted |
| largecap_single_name_real | 10 | 7/7 | V13, V17, V49–V53 | Exhausted |
| crypto_real | 2 | 0/7 (insufficient) | — | Non-viable |
| crypto_real_expanded | 10 | 2/7 (csm, tsmom) | V58, V59 | Partially tested |

Total: 59 evaluations, 0 SUPPORTED.

## 3. Methodological Framework

- Protocol C walk-forward: 24-month train / 12-month test / 12-month step.
- Four falsification criteria: OOS Sharpe > 0; total OOS return > benchmark; DSR p < 0.10; benchmark alpha p < 0.05.
- Costs: 3 bps round-trip (2 bps commission + 1 bps slippage); `panel_pricing=book` for cross-sectional strategies.
- `panel_warmup=False` (default preserved); `apply_deflation=True`; `validate_pit=True`.
- Held-out period excluded in code (`< HELD_OUT_START`); never evaluated absent SUPPORTED.
- DSR with locked parameter grid; n_trials reported; pinned `_EXPECTED` regression guards enforce verdicts.
- Synthetic fixtures explicitly excluded from admissibility.

## 4. Synthetic Positive Control

The synthetic `crypto` universe (10 synthetic assets) is documented as synthetic and is not admissible per protocol. It remains available only as a non-evidentiary smoke/positive-control reference; no real-market claim rests on it.

## 5. Resolution vs. Sample Size

The chain includes universes of 6–15 assets and 2–7 classes. No class passed on any universe, including the higher-asset-count panels. The consistency of NOT SUPPORTED across asset counts and classes indicates the result is not an artifact of a single small sample, though statistical power varies; DSR corrections and alpha tests were applied throughout.

## 6. Epistemic Statement

59/59 NOT SUPPORTED means the tested momentum/mean-reversion/carry/crossover hypotheses did not survive pre-registered, cost-aware, multiple-testing-corrected, benchmark-relative walk-forward evaluation on the committed real-market fixtures. It does **not** prove no profitable strategy exists, does not validate market efficiency, and does not license production deployment. It does bound the tested hypothesis space: the specific classes, parameters, costs, and universes examined failed. Future work must either test genuinely different hypotheses or improve methodology (data, costs, universe construction) rather than re-test closed pairs.

## 7. Recommended Next Task

Do not create V60 unless the real-market search space is judged not exhausted. Higher-value work: methodological improvements—funding/borrow costs for crypto, liquidity/capacity modeling, additional real universes with provenance, or improved signal definitions—followed by new pre-registrations. All 23 regression guards must remain green; do not weaken validation or flip `panel_warmup`.
