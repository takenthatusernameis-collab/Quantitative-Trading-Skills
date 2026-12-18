# Commodity Fixed-Selection Diagnostic Report

**Date:** 2026-12-18
**Skill:** `skills/quantitative-backtesting/`
**Status:** Complete. Diagnostic only; no profitability claim and no change to the locked audit grid or results.

## 1. Headline result

The locked cross-asset borrow/cost audit (`AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md`) found commodity fails criterion 1 at the single **0.00 → 0.01** step: OOS Sharpe rises **−0.2834 → −0.2751** while total return falls (−0.1134 → −0.1271). The audit's JSON shows this coincides with walk-forward **fold 3 switching its selected lookback from 126 (frictionless) to 63 at ≥ 0.01** — commodity is the only class with any cost-level parameter-selection change.

This diagnostic pre-registered in `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md` (sha256 `8c0f5cecb6088dc9358470d09ef49b06a798fbf1f890314cd42500e4015014a8`, authored before measurement) holds **fold 3 at lookback 126** while sweeping borrow/funding at the locked levels on committed commodity fixtures only.

**Classification: the commodity criterion-1 failure is selection-induced.** Under fixed selection the Sharpe sequence is −0.2834 → −0.3192 → −0.3906 → −0.4620: strictly decreasing at every step, so the 0.00 → 0.01 uptick **disappears**. The locked audit grid and results are unchanged; this diagnostic is recorded as a separate artifact.

## 2. Design (locked in the pre-registration, before measurement)

| Item | Locked value |
|---|---|
| Class / fixtures | commodity (`commodity_real/`, 6 symbols: DBA, DBC, GLD, SLV, UNG, USO), committed real fixtures only |
| Strategy | `time_series_momentum`, `allow_short=True`, lookback grid `[63, 126, 252]` |
| Walk-forward | Protocol C: train 24m / test 12m / step 12m; 8 periods, full committed history through 2025-12-30 (`held_out_start: null`) |
| Pricing / costs | `panel_pricing="book"`, 3 bps round-trip (2 bps commission + 1 bps slippage) |
| Cost sweep | `borrow_cost == funding_cost ∈ {0.00, 0.01, 0.03, 0.05}` (annual decimals) |
| Validation | `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False` |
| Diagnostic construction | At each level: (A) free selection over the full grid (reproduces the locked rows); (B) fixed selection over lookback `[126]` only; fold 3's OOS test returns from (B) stitched into (A)'s periods 0,1,2,4,5,6,7. Period boundaries asserted identical between (A) and (B). |
| Fold held fixed | Fold index 3 at lookback 126 (the frictionless selection) |

## 3. Results

**Diagnostic (fold 3 fixed at lookback 126):**

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p | n_trials |
|---|---:|---:|---:|---:|---:|
| 0.00 | −0.2834251087 | −0.1133962320 | 0.9673491752 | 0.7750733146 | 15 |
| 0.01 | −0.3191507621 | −0.1321297150 | 0.9730730298 | 0.7180733169 | 15 |
| 0.03 | −0.3905917502 | −0.1684188121 | 0.9821194372 | 0.6089414589 | 15 |
| 0.05 | −0.4620181295 | −0.2031921205 | 0.9885108871 | 0.5079134238 | 15 |

**Free-selection mirror (run A; reproduces the locked audit commodity rows exactly):**

| Borrow/Funding | OOS Sharpe | Total Return | DSR p | Alpha p |
|---|---:|---:|---:|---:|
| 0.00 | −0.2834251087 | −0.1133962320 | 0.9713567341 | 0.7750733146 |
| 0.01 | −0.2751372904 | −0.1271422809 | 0.9740613684 | 0.8123255808 |
| 0.03 | −0.3435328892 | −0.1659805117 | 0.9828316508 | 0.6994575974 |
| 0.05 | −0.4119193545 | −0.2030923666 | 0.9889983248 | 0.5928914197 |

The free-selection mirror matches `results/cross_asset_borrow_cost_realism.json` (locked audit) on Sharpe, total return, DSR p, and alpha p within 1e-9 at all four levels, and reproduces the locked selection pattern (fold 3: lookback 126 at 0.00; lookback 63 at ≥ 0.01). That match is enforced by assertions inside the runner; the run exited 0.

**Period-3 direct evidence (fold 3 OOS test Sharpe, lookback 63 free vs lookback 126 fixed):**

| Level | Free selection → 63 | Fixed at 126 |
|---|---:|---:|
| 0.00 | +0.3469941755 (both 126) | +0.3469941755 |
| 0.01 | +0.2386753952 | +0.3239653948 |
| 0.03 | +0.1927856986 | +0.2779098768 |
| 0.05 | +0.1468910124 | +0.2318574349 |

At every level ≥ 0.01 the free selection switched fold 3 to lookback 63 even though lookback 126's fold-3 OOS Sharpe is higher — the switch was driven by the in-sample training Sharpe under cost, which reshuffled at 0.01. That selection change is what produced the apparent Sharpe uptick in the locked aggregate (−0.2834 → −0.2751). With fold 3 pinned at 126, the aggregate degrades monotonically with cost.

## 4. Pre-registered criteria check

| # | Criterion (pre-registered) | Result |
|---|---|---|
| D1 (primary) | 0.00 → 0.01 Sharpe uptick disappears under fixed selection; full sequence weakly decreasing | **PASS** — Sharpe: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295; strictly decreasing at all three adjacent pairs |
| D2 | Total return strictly decreasing at every step | **PASS** — −0.1133962320 → −0.1321297150 → −0.1684188121 → −0.2031921205 |
| D3 | Period-3 evidence (reported, not pass/fail) | Reported above: free selection picked 63 at ≥ 0.01 despite 126's higher fold-3 OOS Sharpe |
| D4 | Significance context (reported, not pass/fail) | DSR p ∈ [0.9673, 0.9885], alpha p ∈ [0.5079, 0.7751] — all non-significant, consistent with the locked run |

## 5. Classification

Per the pre-registration's classification rule: **D1 passes → the locked audit's commodity criterion-1 FAIL is classified as selection-induced.** The cost change altered fold 3's selected lookback (126 → 63 at ≥ 0.01), and lookback 63's fold-3 OOS return masked the borrow-cost degradation. The c1 failure is annotated as selection-induced; `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` and `results/cross_asset_borrow_cost_realism.json` are **not** edited (per the pre-registration's locking rule, a material variant is recorded as a separate artifact, not as a rewrite of history).

No profitability claim is made: every diagnostic Sharpe is negative, no class passes criteria 4 or 5, and the diagnostic is a sensitivity check on committed fixtures only.

## 6. Reproducibility and artifacts

| Artifact | Path | sha256 |
|---|---|---|
| Pre-registration | `NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md` | `8c0f5cecb6088dc9358470d09ef49b06a798fbf1f890314cd42500e4015014a8` |
| Diagnostic runner | `diagnose_commodity_fixed_selection.py` | `c6b239b485c09c99c918f2d87bce6b64285ed98b9c046dfe91b01ed8158f6425` |
| Results | `results/commodity_fixed_selection.json` | `1c3aaaacef6181eceda6dbda49aacbe81c3b28aafc49e06ccd94e2dcab5374b0` |

- Determinism: a second full run to `/tmp/commodity_fixed_selection_repro.json` produced **0 non-timing differences** across the 4-row table (wall-clock `elapsed_s` excluded).
- The runner's reproducibility assertions passed: free run reproduces the locked audit commodity rows exactly, period boundaries match between the free and fixed runs, and the fold-3 selection pattern matches the locked grid.
- No skill code, fixture, threshold, pin, or CLI default was changed. `QUANT_ALLOW_HELDOUT` remains unset; no held-out evaluation; no V65; nothing committed.

## 7. What was not done

- No edit to `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` or `results/cross_asset_borrow_cost_realism.json` (locked historical results preserved).
- No held-out carve-out; the diagnostic, like the locked audit, uses full committed history through 2025-12-30.
- No extension of the 64/64 falsification chain; this is not a V-number.

(End of file)
