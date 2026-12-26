# V65 Completion Record — commodity fixed-selection line: all-period fixed, fold-3-only, fold-3 pin-sensitivity

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Date:** 2026-12-26
**Line:** Commodity fixed-selection diagnostic (commodity class, 6 symbols: DBA, DBC, GLD, SLV, UNG, USO)
**Status:** COMPLETE — no further commodity fold-3 pin work warranted

---

## 1. Executive Summary

| Item | Result |
|------|--------|
| **Universe** | commodity_real, 6 committed fixtures (n_symbols=6), file SHAs locked in each artifact |
| **Strategy** | time_series_momentum, `allow_short=true`, lookback grid [63, 126, 252] |
| **Walk-Forward Protocol** | Protocol C (24/12/12 train/test/step months), `panel_pricing="book"`, commission 2 bp + slippage 1 bp (3 bps round-trip), borrow=funding ∈ {0.00, 0.01, 0.03, 0.05}, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`, `held_out_start=null` |
| **Variants** | (a) canonical all-period fixed; (b) fold-3-only (fold 3 pinned at 126, others free); (c) fold-3 pin-sensitivity (fold 3 pinned at 63 / 126 / 252, others free) |
| **Core finding** | Normal (free-selection) mode shows a 0.00→0.01 Sharpe uptick (−0.283425 → −0.275137) coinciding with a fold-3 selection switch (126 → 63). Freezing fold 3 at ANY grid value removes the uptick and restores strict monotone cost degradation. The uptick is **selection-induced, not a direct cost-model violation**. |
| **Verdict** | NOT SUPPORTED (all fixed-mode Sharpe negative; DSR p ≥ 0.10, benchmark-alpha p ≥ 0.05 at all levels; no significance/profitability claim). |

No profitability claim is made. All fixed-mode Sharpe ratios are negative; no criterion c4/c5 is met at any level in any variant.

---

## 2. Line of Evidence — Variants

### 2.1 Canonical all-period fixed (`commodity_fixed_selection_fold3.json`)

| Field | Value |
|-------|-------|
| Artifact path | `results/commodity_fixed_selection_fold3.json` |
| Artifact sha256 | `258825e2e6b0190814bd148f7bb81a8703f0c6e05831214f1310301995af768f` |
| Pre-registration | `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md` (sha256 `d72b85df1acc0e01cfb4d4fa697efd2e2b70ece581ddabbcacf9b8fb53c1fb0e`) |
| Fixed selection | All 8 periods pinned at frictionless selection (lookback 63 folds 0–1, 126 folds 2–7) |
| Guard | `skills/quantitative-backtesting/tests/test_commodity_fixed_selection_strict_monotonic_guard.py` (sha256 `5e356f7f34a36771360252e15fbea2dc8b4b02acdcb213eeaccf1d71d9e845eb`) — **7 passed** |

Normal Sharpe: −0.2834251087 → −0.2751372904 (uptick) → −0.3435328892 → −0.4119193545
Fixed Sharpe: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295
Fixed total return: −0.1133962320 → −0.1321297150 → −0.1684188121 → −0.2031921205 (strictly down)
`uptick_disappears: true`, classification **selection-induced**

### 2.2 Fold-3-only (`commodity_fixed_selection_fold3_only.json`)

| Field | Value |
|-------|-------|
| Artifact path | `results/commodity_fixed_selection_fold3_only.json` |
| Artifact sha256 | `ce8d7978108ad8c12aa891ff00557ec3d4e4eb01047fd0d17894175896028915` |
| Pre-registration | `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_ONLY.md` (sha256 `44415b5ec739683463f8fdd3a98195aaf6499ea2657e4b0fcdde91b04d709df1`) |
| Runner | `audit_commodity_fold3_only.py` (sha256 `20923d800b62ae2da95603d2d0412d4b8aefc61fb05521b89547a0545ea76880`) |
| Fixed selection | Fold 3 pinned at 126 (frictionless); periods 0,1,2,4,5,6,7 free selection |
| Guard | `skills/quantitative-backtesting/tests/test_commodity_fold3_only_strict_monotonic_guard.py` (sha256 `60b6a62ade898300ae7e3a96f3b6abb94b4c753b89e514371a677f7fb87439e6`) — **7 passed** |

Fixed Sharpe: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295
`max_deviation_from_canonical_sharpe: 0.0`, `within_1e-9_of_canonical: true`
`uptick_disappears: true`, classification **selection-induced**
Freezing only fold 3 is sufficient; no need to freeze all periods. Normal rows reproduce the locked audit pattern (fold 3 126 at 0.00 → 63 at ≥0.01) within 1e-9.

### 2.3 Fold-3 pin-sensitivity (`commodity_fixed_selection_fold3_pin_sensitivity.json`)

| Field | Value |
|-------|-------|
| Artifact path | `results/commodity_fixed_selection_fold3_pin_sensitivity.json` |
| Artifact sha256 | `276eea89e4a3811dfc91da196f29e9b8ed900d77b8f3bb6c3e4b40058e810dae` |
| Pre-registration | `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3_PIN_SENSITIVITY.md` (sha256 `99151388ae093784b033c7de55ab22103ff570e0dff0fb3341d60ceaf29642b1`) |
| Runner | `audit_commodity_fold3_pin_sensitivity.py` (sha256 `05c67231b4e62ab17e374ded805073c247f9f842266cb84fe9b7b26104441185`) |
| Pins (fold 3) | {63, 126, 252}; periods 0,1,2,4,5,6,7 free selection |
| Guard | `skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py` (sha256 `14e57afef626569be9eac332c88358848578994cf085e94a7cdf370048b79f42`) — **7 passed** |

| Pin | Fixed Sharpe (0.00→0.05) | c1 monotonic down | uptick disappears | Classification |
|-----|--------------------------|-------------------|-------------------|----------------|
| 63 | −0.2409363701 → −0.2751372904 → −0.3435328892 → −0.4119193545 | true | true | selection-induced |
| 126 | −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295 | true | true | selection-induced |
| 252 | −0.3847285405 → −0.4225849755 → −0.4982862674 → −0.5739711817 | true | true | selection-induced |

- `uptick_disappears_by_pin`: `{'63': True, '126': True, '252': True}`
- `classification_by_pin`: all `selection-induced`
- Pin 126 fixed sequence equals fold-3-only canonical within 1e-9 (`max_deviation_from_fold3_only_canonical_sharpe: 0.0`); internal consistency holds.
- `selection_stability_precondition: true`; `locked_audit_pattern_reproduced: true`

---

## 3. Guard Summary

| Guard | Passes |
|-------|--------|
| `test_commodity_fixed_selection_strict_monotonic_guard.py` | 7 |
| `test_commodity_fold3_only_strict_monotonic_guard.py` | 7 |
| `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py` | 7 |
| **Total** | **21 passed** |

Both determinism re-runs (to /tmp, excluding per-row `elapsed_s`) were byte-identical to the committed artifacts for fold-3-only and pin-sensitivity; canonical determinism previously verified. `git diff --check` exit 0; no canonical file edited (`audit_commodity_fixed_selection.py`, `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md`, `results/commodity_fixed_selection_fold3.json`, `audit_cross_asset_borrow_cost_realism.py`, `results/cross_asset_borrow_cost_realism.json` untouched).

---

## 4. Interpretation

The normal-mode 0.00→0.01 Sharpe uptick (−0.283425 → −0.275137) is **selection-induced**: free selection changes fold-3 parameters at ≥0.01 (126 → 63), and the apparent improvement disappears whenever fold 3 is frozen. It is **not** uniquely tied to the 126→63 switch — pinning fold 3 at 63, 126, or 252 all remove the uptick. Any fold-3 pin at a grid value suffices; freezing all periods is unnecessary.

Cost sensitivity itself is real (Sharpe and total return decline with cost once selection is frozen), but the direction is uniformly negative (all fixed-mode Sharpe < 0), DSR p ≥ 0.10 and benchmark-alpha p ≥ 0.05 at every level in every variant, so the hypothesis remains NOT SUPPORTED with no profitability claim.

---

## 5. Limitations

- Frozen frictionless selection is a diagnostic, not a deployable strategy; it isolates the selection mechanism.
- Pin-63's 0.00 fixed baseline (−0.2409) differs from free 0.00 (−0.2834) because 63 is the ≥0.01 free selection; monotonicity holds across levels regardless.
- Six cost-level rows per variant; no multiple-testing adjustment across the diagnostic itself.
- Does not recompute the locked audit's c3–c5 verdicts and does not alter the 64/64 falsification tally.
- Offline, committed fixtures only; no synthetic/live carry data; `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation.

---

## 6. Conclusion

The commodity fixed-selection line is closed:
1. All-period fixed canonical: uptick removed, selection-induced.
2. Fold-3-only: identical fixed sequence to canonical within 1e-9; one pinned fold suffices.
3. Pin-sensitivity (63/126/252): any fold-3 pin removes the uptick; all classify selection-induced.

**No further commodity fold-3 pin work is warranted.** Do not re-open carry sourcing, §8.5, V66, or the 64/64 chain. Do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, weaken validation, or edit canonical files.

---

## Sign-Off

This completion record synthesizes the commodity fixed-selection line of evidence across all three variants. All guards pass (21/21); artifacts are deterministic and pinned by SHA; interpretation is limited to selection mechanism with no profitability claim.

**Prepared by:** Automated session executing the continuation directed in `HANDOFF_SESSION_CURRENT.md`
**Date:** 2026-12-26
**Status:** COMPLETE — V65 ADDS THE COMMODITY FIXED-SELECTION SYNTHESIS; LINE CLOSED
