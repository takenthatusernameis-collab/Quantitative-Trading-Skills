# 2026 OOS Multiplicity Diagnostic Result — Pre-registered

Pre-registration: `PREREGISTRATION_2026_OOS_MULTIPLICITY_DIAGNOSTIC.md`
Primary 2026 record: `results/2026_oos/2026_oos_record.json` (unchanged)
Total-return 2026 record: `results/2026_oos_total_return/2026_oos_total_return_record.json` (unchanged)
Panel: AAPL vs MSFT, 2020-01-02..2026-12-24 (1754 rows), 2 benchmarks, date-defined split.

## Decision

**ROBUSTNESS_SUPPORTED** — the C3 failure is robust to any multiplicity adjustment with N >= 2 and is not an artifact of the pre-registered N = 2

Primary verdict remains `NOT SUPPORTED`; this diagnostic does not re-vote on it.

## Variants

| Variant | Primary DAR (N=2 cross-sectional) | Effective i.i.d. N | N crossing (DAR=0.5) | C3 PASS at N=1 | C3 FAIL for all N>=2 |
|---|---|---|---|---|---|
| price_only | 0.2597434247268515 | 1.267191268268439 | 1.000902465291110 | YES | YES |
| total_return | 0.2583087950177034 | 1.273130016972447 | 1.001003007108392 | YES | YES |

## N ladder (i.i.d.-normal fallback DAR)

| N | Price-only DAR | Price-only C3 | Total-return DAR | Total-return C3 |
|---|---|---|---|---|
| 1 | 0.5168985470912653 | PASS | 0.5178135309411609 | PASS |
| 2 | 0.1287834988453938 | FAIL | 0.1292727355710408 | FAIL |
| 5 | 0.0402870029365913 | FAIL | 0.0404902349633429 | FAIL |
| 10 | 0.0179371864983091 | FAIL | 0.0180411021760101 | FAIL |
| 20 | 0.0082111733197682 | FAIL | 0.0082641631655961 | FAIL |
| 28 | 0.0056566580957546 | FAIL | 0.0056948448334256 | FAIL |
| 31 | 0.0050570479890842 | FAIL | 0.0050916292840907 | FAIL |
| 50 | 0.0029985486728870 | FAIL | 0.0030202446505609 | FAIL |
| 100 | 0.0014175971162645 | FAIL | 0.0014286222526685 | FAIL |
| 1000 | 0.0001234453004395 | FAIL | 0.0001246020075702 | FAIL |

## 2026 evidence-base corroboration

- Pre-registered 2026 runs: 31 (primary 1 + total-return 1 + cost 5 + impact 4 + joint 20).
- Unique configurations: 28 (3 duplicate anchors: cost L1, impact I10, joint L1/I10).
- Distinct DAR values at double precision: 20.
- N=2 DAR range across the 31 runs: 0.1077597478599848 .. 0.2597486609088170; all < 0.5: YES.
- Anchor DAR differences from primary: cost_L1=0.000e+00, impact_I10=0.000e+00, joint_L1_I10=0.000e+00.

## Pre-registered checks

- D1 input integrity: PASS
- D2 estimator validation: PASS
- D3 multiplicity robustness: PASS
- D4 non-alteration: PASS
- D5 determinism: PASS

## Interpretation

The primary C3 failure is not an artifact of stopping at N = 2. For both the price-only and total-return variants, the i.i.d.-normal DAR is above 0.5 only at N = 1 (no multiple-testing correction) and below 0.5 for every N >= 2; the analytic crossing is just above 1 (1.0009024652911105 and 1.0010030071083922). The full 2026 pre-registered run count (31) and the unique-configuration count (28) are far above the crossing. All 31 committed N = 2 DAR values are below 0.5 (min 0.1077597478599848, max 0.2597486609088170). The primary verdict remains NOT SUPPORTED; the diagnostic strengthens the multiplicity interpretation without changing any threshold, pin, or verdict.

## Limitations

- The i.i.d. fallback is a different estimator from the engine's cross-sectional DAR; it is a conservative sensitivity, not a replacement.
- N = 1 is not the pre-registered protocol; it is reported only to locate the 0.5 crossing.
- The 31-run count includes three duplicate anchors; 28 is the unique-configuration count.
- The grid's near-duplicate DAR values are a property of the cost/impact grid, not evidence of independent strategies.
- Price returns exclude dividends; single pair, single ~1-year window; no generalization to other symbols, periods, or return bases.
