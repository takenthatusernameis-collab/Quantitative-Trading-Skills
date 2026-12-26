# Strict-Semantics Addendum — Commodity Fold-3 Fixed-Selection Diagnostic

**Date:** 2026-12-26
**Scope:** Clarification of tie behavior for the canonical fold-3 fixed-selection diagnostic; not a revision of the locked pre-registration.
**Locked pre-registration:** `FIXED_SELECTION_PREREGISTRATION_COMMODITY_FOLD3.md` (SHA-256 `d72b85df1acc0e01cfb4d4fa697efd2e2b70ece581ddabbcacf9b8fb53c1fb0e`), authored before measurement.
**Status:** Clarification only. The locked grid, fixtures, fixed-selection map, cost levels, protocol, and pre-registered decision rule are unchanged. No metric in `results/commodity_fixed_selection_fold3.json` was edited.

---

## 1. c1–c5 mapping and tie behavior

| Pre-registration | Audit c1–c5 | Rule |
|---|---|---|
| F1 fixed Sharpe monotonic down | c1 | Strict decrease at every adjacent pair; equal fails |
| F2 fixed total return monotonic down | c2 | Strict decrease at every adjacent pair; equal fails |
| F3 uptick disappears | — | Non-strict by design: `fixed_sharpe[0.01] <= fixed_sharpe[0.00]`; equality means no uptick. This is not a monotonicity criterion. |
| F4 remaining pairs decline | c1 analogue | Strict decrease for 0.01→0.03 and 0.03→0.05; equal fails |
| F5 fixed c1 passes | c1 | Same strict rule as F1 |
| F6/F7 DSR/alpha context | c4/c5 | Significance context; not classification criteria |

The 2026-12-26 runner correction replaces the previous non-strict `>=` comparisons in c1/c2/f1/f2/f4/f5 with strict `>`. F3 remains `<=` by pre-registration. A tie at any adjacent pair therefore fails the monotonicity/c1 criteria, including the 0.00 → 0.01 tie.

## 2. Classification rule strengthened

The pre-registered decision rule used F3 alone. Because F3 is non-strict, a tie at 0.00 → 0.01 would have produced F3 = PASS and the old classification "selection-induced" despite failing strict c1. The runner now classifies as `selection-induced` only when F3 AND F1 AND F2 AND F4 AND F5 are all true; otherwise it reports `genuine-finite-sample-or-cost-model`. The committed fixed rows satisfy every condition, so the recorded classification is unchanged.

## 3. Invariance evidence (committed rows)

- Fixed Sharpe: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295: strictly decreasing at all three adjacent pairs.
- Fixed total return: −0.1133962320 → −0.1321297150 → −0.1684188121 → −0.2031921205: strictly decreasing.
- No committed adjacent pair is equal, so strict and non-strict criteria agree on every recorded boolean.
- Normal (free-selection) rows reproduce the locked audit commodity rows exactly (within 1e-9) and retain the fold-3 selection change (lookback 126 at 0.00; lookback 63 at ≥ 0.01).
- A re-run of the corrected runner reproduces the committed JSON after excluding per-row wall-clock `elapsed_s`; classification and all criteria booleans are identical.

## 4. Guard

`skills/quantitative-backtesting/tests/test_commodity_fixed_selection_strict_monotonic_guard.py` exercises the real `_criteria`/`_classification` helpers with ties and increases, recomputes the committed JSON strictly, pins the pre-registration SHA/locked grid/fixed-selection map, checks normal-vs-audit reproduction, and re-runs the diagnostic to a temporary path.

## 5. Constraints honored

No threshold/pin/fixture/CLI-default moves; no weakened validation; no synthetic carry; no re-opening the 64/64 chain; no edits to the locked pre-registration or to any metric in the canonical results JSON; commit only if explicitly authorized.