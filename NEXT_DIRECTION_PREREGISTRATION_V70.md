# V70 Pre-registration — correction of V69 pre-registration text (no new measurement)

**Repository:** Quantitative-Trading-Skills
**Skill:** `skills/quantitative-backtesting/`
**Line:** V70 (V69 corrected expected-max estimator diagnostic is COMPLETE; prior chain V1–V64 is 64/64 NOT SUPPORTED)
**Authored:** 2026-12-30
**Status:** CORRECTION PRE-REGISTRATION — SUPERSEDES THE TEXT OF `NEXT_DIRECTION_PREREGISTRATION_V69.md`. It is **not** authorization for a new measurement and does not change any V69 result, seed, estimator, threshold, or verdict. Execution requires explicit authorization plus methodology review (see §7).

**sha256 of the frozen V69 pre-registration at authoring:**
`f883007d64bc2dfb53dea4d81e7e67a2b06366f43d65aab9f40f46835d777fdf`
This V70 document does **not** edit that file. The V69 runner, results JSON, and guard are also frozen (hashes in §6).

---

## 0. Prior work and scope

V69 measured the empirical size of three corrected expected-max DSR variants (C1–C3) under a synthetic i.i.d. normal null at `alpha = 0.10`. Its completion record concludes that no variant supports changing the repository's expected-max estimator: C1 stays uniformly conservative; C2 and C3 inflate above nominal in some cells. V69 is complete and its four artifacts are frozen.

V69's locked pre-registration contains two internal text inconsistencies with its committed implementation. Neither affects any V69 number: the runner, guard, and results JSON are mutually consistent. This V70 document records the corrected text so that the design record is self-consistent, and it explicitly prevents the slips from being copied into any future document or execution.

**This V70 document reports no V70 measurement.** It does not reproduce V69 results and makes no claim about any strategy, asset class, capacity, cost, or economic result.

## 1. Why this document exists

The V69 record documents two slips:

1. The §4 fixed-cell-order table in the V69 pre-registration lists `T` as `{500, 250, 1000, 2500}` (index 0 = `(500, 5)`), while the design text and the implementation use ascending `T = {250, 500, 1000, 2500}`. Because the runner derives each replication's RNG from `SeedSequence([MASTER_SEED, cell_index, rep])` and `cell_index` is the position in the fixed order, the order changes which seeds map to each `(T, N)` and changes every realized draw and per-cell number. V69 executed in ascending order. V67/V68 executed 500-first; V69 is therefore not seed-identical cell-by-cell to V67/V68, and cross-version cell-level comparisons must not assume identical seeds.
2. The §3 C3 formula in the V69 pre-registration writes `p = 1 - Phi(SR_hat * sqrt(T))^N`. The implementation uses the annualized form `1 - Phi(SR_annualized)^N` = `1 - Phi(SR_hat * sqrt(252))^N`, matching the pre-registration's own `= 1 - Phi(SR_annualized)^N` equation and the results JSON design text. The `sqrt(T)` form is invalid generally because `T != 252`.

## 2. Corrected fixed cell order (supersedes the V69 §4 table)

The locked order is `T` outer ascending `(250, 500, 1000, 2500)` and `N` inner ascending `(5, 20, 100, 1000)`. This is the order used by the V69 runner and the order under which V69's seeds and results were produced. Primary cells: 12 (`N in {5, 20, 100}`); exploratory: 4 (`N = 1000`, wider intervals, reported but not driving the conclusion).

| Index | T | N | Role | M |
|---|---|---|---|---|
| 0 | 250 | 5 | primary | 2000 |
| 1 | 250 | 20 | primary | 2000 |
| 2 | 250 | 100 | primary | 2000 |
| 3 | 250 | 1000 | exploratory | 500 |
| 4 | 500 | 5 | primary | 2000 |
| 5 | 500 | 20 | primary | 2000 |
| 6 | 500 | 100 | primary | 2000 |
| 7 | 500 | 1000 | exploratory | 500 |
| 8 | 1000 | 5 | primary | 2000 |
| 9 | 1000 | 20 | primary | 2000 |
| 10 | 1000 | 100 | primary | 2000 |
| 11 | 1000 | 1000 | exploratory | 500 |
| 12 | 2500 | 5 | primary | 2000 |
| 13 | 2500 | 20 | primary | 2000 |
| 14 | 2500 | 100 | primary | 2000 |
| 15 | 2500 | 1000 | exploratory | 500 |

`M = 2000` for `N in {5, 20, 100}` and `M = 500` for `N = 1000`. Master seed is `20261228`; per-replication RNG is `numpy.random.default_rng(numpy.random.SeedSequence([20261228, cell_index, r]))` with `r in [0, M)`.

## 3. Corrected C3 formula (supersedes the V69 §3 slip)

Let `SR_hat` be the best trial's per-period Sharpe and `SR_annualized = SR_hat * sqrt(252)`.

- **C3 — exact max-of-N p-value (corrected):**
  `p = 1 - Phi(SR_annualized)^N`.
  Reject if `p < 0.10`, equivalently `SR_annualized > Phi^{-1}(0.90^(1/N))`.
- The form `1 - Phi(SR_hat * sqrt(T))^N` is **not** used and is invalid when `T != 252`. It appears above only to identify the superseded slip.

C1 and C2 are unchanged from V69: C1 uses exact `E[M_N]/sqrt(T)` with the repository z formula (`sqrt(T-1)` denominator and the repository variance term); C2 uses exact `E[M_N]/sqrt(T)` standardized by `sd[M_N]`. The classification rule (`CONSERVATIVE` if Wilson 95% upper < 0.10; `INFLATED` if lower > 0.10; otherwise `CONSISTENT_WITH_NOMINAL`) and the informational decision rule are unchanged.

## 4. Reconciliation with the session 441 handoff

The session 441 handoff described V70 as using the "locked 500-first cell order". That phrase is inconsistent with `V69_COMPLETION_RECORD.md`, which states that V69 executed in ascending order and that the 500-first table is the text slip. This V70 therefore adopts ascending order, matching the implementation and the record.

If the intent was instead to adopt 500-first deliberately for a new study, that is a design change from the V69 execution, not a correction of V69 text. It would require a separate new pre-registration, explicit authorization, and a new result set with its own seeds; it must not be substituted into this correction document as a "locked" order. The next agent should resolve this ambiguity before any execution.

## 5. Design unchanged from V69's executed design

No design parameter changes with this correction: same `T`, `N`, `M`, master seed, per-replication RNG construction, null distribution, return scaling, per-replication statistics, variant definitions, classification rule, decision rule, and artifact structure as V69. The only changes in this document are the corrected cell-order table and the corrected C3 equation. V70 adds no new cells, variants, replications, seeds, or analysis.

## 6. Artifacts and frozen hashes

- V69 pre-registration (frozen, not edited): `NEXT_DIRECTION_PREREGISTRATION_V69.md`
  sha256 `f883007d64bc2dfb53dea4d81e7e67a2b06366f43d65aab9f40f46835d777fdf`
- V69 runner (frozen): `skills/quantitative-backtesting/scripts/v69_dsr_expected_max_diagnostic.py`
  sha256 `2f0baae15bd69409fdc6d25cd24f0b20146f4adc43177d1064d05087cce40e4a`
- V69 results (frozen): `skills/quantitative-backtesting/results/v69_dsr_expected_max_diagnostic.json`
  sha256 `6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4`
- V69 guard (frozen): `skills/quantitative-backtesting/tests/test_v69_dsr_expected_max_diagnostic.py`
  sha256 `302e13adfa6ba43d4c28cfe3e4f18a44cc8c4f62ca93ff3750b6196b1dda80ac`
- V69 completion record: `V69_COMPLETION_RECORD.md` (contains the two slips and the amendment note)

V70 itself is a new, untracked-at-authoring document; its hash is not pinned here because it is the document being created.

## 7. Execution authorization and post-execution requirements

This document does not authorize execution. A future execution is permitted only if all of the following are explicitly granted:

1. Explicit authorization to execute, plus a methodology review that accepts the corrected text and confirms no other change.
2. A decision on the §4 ambiguity: ascending order for a V69 reproduction, or a separate new pre-registration if 500-first is deliberately adopted.
3. If executed: a new result file and completion record, provenance hashes for every artifact, and a focused test run. The execution must not change seeds, `M`, `T`, `N`, `alpha`, the null distribution, the variants, or the classification rule. If the intent is to reproduce V69, it must use the ascending order above and master seed `20261228`; a reproduction should be deterministic and compared to the committed V69 JSON.
4. No editing of the frozen V69 pre-registration, runner, results JSON, or guard. If a defect is found before execution, fix it, re-run from the locked seeds, and record the deviation and both result sets in a new completion record.

## 8. What this document cannot show

- It is a text correction, not a new experiment. It contains no measurement and no result.
- Any V69 finding is synthetic i.i.d. normal-null evidence only; it says nothing about a strategy, asset class, capacity, transaction cost, borrow cost, or economic significance.
- It does not validate any backtest and does not make any V1–V68 verdict positive.

## 9. No post-hoc changes

If this document is used for a future execution, its corrected order and C3 formula are locked for that execution. Any change after a valid result requires a new pre-registration and must be reported as a deviation. Do not silently edit the frozen V69 pre-registration, and do not tune thresholds, pins, fixtures, or CLI defaults to force nominal or SUPPORT.
