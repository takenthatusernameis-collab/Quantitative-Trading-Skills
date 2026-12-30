# CSLV Borrow/Funding Cost Sensitivity — Completion Record

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-30
**Parent Pre-Registration:** `PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md` (frozen 2026-12-30)
**Implementation:** `skills/quantitative-backtesting/examples/cslv_borrow_funding_cost_sweep.py` +
`run_cslv_borrow_funding_cost_sweep.py` +
`tests/test_cslv_borrow_funding_cost_sweep_guard.py` (committed in `181307b`)
**Artifacts:** `results/cslv_borrow_funding_cost_sweep/record.json`, `summary.md`;
`results/gate_serial_450/` (fresh gate manifest row)

---

## 1. Executive Summary

| Item | Result |
|---|---|
| **Verdict** | **NOT SUPPORTED** (3/4 pre-registered criteria passed; K4 failed) |
| **Universe** | Committed AAPL / MSFT / GOOGL triple panel, book-priced |
| **Signal Class** | `cross_sectional_low_volatility` — long the lowest-volatility `long_quantile=0.2` / short the highest-volatility `short_quantile=0.35`, equal 1/3 notional |
| **Lookbacks** | `[20, 60, 126]` |
| **Walk-Forward Protocol** | train 12 / test 12 / step 12 months, 4 chronological folds (non-overlapping) |
| **Cost Model** | commission 2 bps + slippage 1 bps per trade; annualized borrow/funding ladder `(0,0)`, `(0.01,0.01)`, `(0.03,0.03)`, `(0.05,0.05)` |
| **Risk-Free (Sharpe)** | 2% annual |
| **OOS Observations** | n_periods = 997 per rung; positioned_periods = 925 per rung |
| **Deterministic** | Yes — no bootstrap, no randomness; byte-identical metrics JSON on rerun |

---

## 2. Falsification Criteria Results (pre-registered §4–§5)

| # | Criterion | Threshold | Actual | Pass/Fail |
|---|------|---|---|---|
| K1 | Non-vacuity — finite Sharpe/total return and positioned periods > 0 at every rung | finite, > 0 | all rungs finite, positioned 925 > 0 | **PASS** |
| K2 | Discriminating power — at least one non-base rung with nonzero borrow/funding drag | drag != 0 | drag 1.2968% / 3.8168% / 6.2420% at 1%/3%/5% | **PASS** |
| K3 | Directional non-improvement — Sharpe/total return non-increasing as cost rises | tolerance 1e-12 | Sharpe -1.2995 → -1.5779; return -31.8930% → -38.1350% | **PASS** |
| K4 | Advertised-level sign — at base rung (0 borrow / 0 funding), Sharpe > 0 AND total return > 0 | Sharpe > 0, return > 0 | Sharpe -1.299547, return -31.8930% | **FAIL** |

**Overall Verdict: NOT SUPPORTED** — K2 passes (the sweep is discriminating; borrow is the binding cost, funding is inert at 1x gross exposure), K3 holds (higher borrow/funding never improves net OOS performance), but K4 fails because the base CSLV book is net negative on the three-asset sample. That is a recorded falsification outcome, not a profitability claim, and is not converted to SUPPORTED.

First failure: rung 0 / `K4_advertised_level_sign`.

---

## 3. Detailed Metrics (Pinned for Regression Guard)

| rung | borrow /yr | funding /yr | Sharpe | Total return | Drag vs base (return) | Drag vs base (Sharpe) | positioned periods | n_periods |
|---|---|---|---|---|---|---|---|---|
| 0 | 0.0000 | 0.0000 | −1.299547 | −31.8930% | 0.0000% | 0.0000 | 925 | 997 |
| 1 | 0.0100 | 0.0100 | −1.355231 | −33.1898% | +1.2968% | −0.0557 | 925 | 997 |
| 2 | 0.0300 | 0.0300 | −1.466578 | −35.7099% | +3.8168% | −0.1670 | 925 | 997 |
| 3 | 0.0500 | 0.0500 | −1.577895 | −38.1350% | +6.2420% | −0.2783 | 925 | 997 |

Pinned in `results/cslv_borrow_funding_cost_sweep/record.json` (deterministic; byte-identical on rerun).

---

## 4. Walk-Forward Periods

Four Protocol 12/12/12 periods (train 12 months / test 12 months / step 12 months):
- fold 0: 2021-01-02 .. 2022-01-02
- fold 1: 2022-01-02 .. 2023-01-02
- fold 2: 2023-01-02 .. 2024-01-02
- fold 3: 2024-01-02 .. 2025-01-02

The three lookbacks are collapsed within each fold by equal-weight averaging; the four non-overlapping folds are concatenated (verified chronologically disjoint).

---

## 5. Data Provenance & Integrity

| Item | Verification |
|---|---|
| Source | Committed real-market fixtures (offline; no live network) |
| Fixture Directory | `skills/quantitative-backtesting/assets/example_data/real_market_data/` |
| Symbols | AAPL.csv, MSFT.csv, GOOGL.csv |
| Panel Pricing | `book` (true per-asset book return `sum_i w_i r_i`; costs charged on the book) |
| Borrow | Applies to short exposure (live — 2 of 3 assets short) |
| Funding | Applies to gross exposure above 1x (inert — book gross exposure is 1x) |
| No Look-Ahead | Point-in-time validation via the engine; signals/books built causally per fold |

---

## 6. Regression Guards (All Passed)

| Test Suite | Status |
|---|---|
| Guard set 1 (committed-JSON / held-out / benchmark guards) | 36 passed |
| Guard set 2 (commodity fold3 pin, 3 capacity regressions, 2026 OOS SMA) | 24 passed |
| `test_cslv_borrow_funding_cost_sweep_guard` (this task's guard) | 3 passed |

**63/63 guard tests pass.** The implementation is additive only: `examples/cslv_borrow_funding_cost_sweep.py`, `run_cslv_borrow_funding_cost_sweep.py`, and the guard test were committed in `181307b`; no existing evaluation logic (`strategy_builder.py`, `walk_forward.py`, `utils.py`) was modified. No fixture, threshold, grid, pin, or CLI default was changed.

Working-tree note: the guard test's `per_lookback` count assertion was corrected from `== 3` to `== 4 * len(lookbacks)` (= 12) to match the implementation's fold x lookback secondary-metrics recording; this is a correctness fix (no criterion relaxed, no validation weakened). This session did not commit (no commit authorization).

---

## 7. Test Suite (This Task)

| Test | Status |
|---|---|
| `test_cslv_sweep_structure_ladder_and_k1_no_vacuity` | ✅ passed |
| `test_cslv_sweep_k2_k3_k4_and_decision_rule` | ✅ passed (NOT SUPPORTED enforced) |
| `test_cslv_sweep_deterministic_and_output_contract` | ✅ passed (byte-identical rerun; writes only record.json + summary.md) |

Verified via `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short` (3 passed in 6.72s).

---

## 8. Implementation Checklist (from Pre-Registration §7)

| Step | Description | Status |
|---|---|---|
| 1 | Pre-registration frozen (no results) | ✅ Done (`PREREGISTRATION_CSLV_BORROW_FUNDING_COST_SWEEP.md`) |
| 2 | `run_cslv_borrow_funding_cost_sweep.py` implementing §3–§5, writing only to `results/cslv_borrow_funding_cost_sweep/` | ✅ Done (committed in `181307b`) |
| 3 | Guard test mirroring the CSM sweep with K2 + K3 + no-vacuity | ✅ Done (committed in `181307b`; `per_lookback` count fixed in working tree) |
| 4 | Fresh gate manifest row `results/gate_serial_450/` | ✅ Done |
| 5 | Completion record with measured rungs, K1–K4, verdict, reproduction commands | ✅ Done (this record) |
| 6 | Commit | ⏭️ Skipped (no commit authorization) |

---

## 9. Honest Assessment & Limitations

- The CSLV borrow/funding sweep is **NOT SUPPORTED** on the committed three-asset sample because the advertised-cost base rung is net negative (K4 fails). This is consistent with the CSLV multiplicity-control study (also NOT SUPPORTED).
- The sweep IS discriminating (borrow drag rises 1.30% → 3.82% → 6.24% across the ladder) and monotone (K3 passes), so the cost model genuinely bites and higher cost never improves net OOS performance. Funding is inert at 1x gross exposure.
- Three assets is a thin cross-section; borrow/funding behavior on 3 names need not generalize. This is a mechanics/robustness check, not a universe estimate.
- Held-out (2024-12-31..2025-12-31) remains gated (`QUANT_ALLOW_HELDOUT` unset) and was not evaluated.
- No bootstrap is used; reruns are deterministic (byte-identical metrics JSON; any numeric difference above 1e-12 is a failure).

---

## 10. Reproduction Commands

```
/tmp/quant_venv/bin/python run_cslv_borrow_funding_cost_sweep.py
# writes results/cslv_borrow_funding_cost_sweep/{record.json,summary.md}; verdict: NOT SUPPORTED
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_cslv_borrow_funding_cost_sweep_guard.py \
  -q -p no:cacheprovider --tb=short   # 3 passed
git diff --check                      # exit 0
git status --short                    # uncommitted working-tree changes only
```

**Sign-Off:** This completion record documents the honest, pre-registered CSLV borrow/funding cost sensitivity evaluation. Verdict: **NOT SUPPORTED**. No parameter tuning, no threshold/grid/fixture/pin/CLI-default changes, no commit.

**Prepared by:** Automated session executing the CSLV borrow/funding sweep protocol
**Date:** 2026-12-30
**Status:** COMPLETE (code committed in `181307b`; verification done this session; no commit this session)
