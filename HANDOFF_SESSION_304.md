# Handoff — Session 304: A5 capacity decision-threshold sensitivity complete

**Date:** 2026-12-19
**Status:** The previous session's assigned task (pre-register and run the capacity-threshold sensitivity on the sector ETF CSMOM A5 capacity result) is complete. No engine code, fixture, threshold, pin, CLI default, locked audit, or 64/64 chain artifact was changed. No commit made (per standing constraint). Working tree has 5 new work artifacts plus this handoff (6 new untracked files).

---

## What changed

New durable artifacts:

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md` — pre-registration authored before measurement: A5-only scope, locked 5×5 threshold grid, parameterized five-criterion matrix, T1–T4 decision criteria, classification rule, constraints, deliverables.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py` — deterministic re-application script. It reads `results/sector_etf_csmom_capacity_impact_sensitivity.json`, validates the A5 baseline guard against the session-301 locked values, builds the 25-combo matrix, computes continuous/grid frontiers and per-criterion flip thresholds, and classifies. It does **not** re-run the backtest and contains no wall-clock fields.
- `results/sector_etf_csmom_capacity_threshold_sensitivity.json` — full 25-row matrix, summary, frontiers, flip thresholds, classification, source SHA-256, baseline-guard record.
- `CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY_OUTCOME.md` — outcome note with the full matrix, T1–T4 results, classification, limitations, reproduction, and next task.
- `skills/quantitative-backtesting/tests/test_sector_etf_capacity_threshold_sensitivity.py` — regression guard for the matrix/frontier derivation, byte-identical CLI reproduction, and the tampered-A5 baseline guard (3 tests).

The source sensitivity JSON and all session-301/302 artifacts are untouched.

---

## What was actually verified (evidence)

- **Source:** `results/sector_etf_csmom_capacity_impact_sensitivity.json`, sha256 `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`.
- **A5 baseline guard:** passes — `is_baseline=true`, final $18,944,129, `oos_min` $11,040,228, trend 0.790, binding asset XLB, `impact_capacity` $18,945,256.29 < `participation_capacity` $378,905,125.80. A tampered source (final capacity + $1M) aborts with exit 2 and writes no output (tested).
- **Determinism:** two runs (default and `/tmp/threshold_run2.json`) are **byte-identical**; `py_compile` passes for both new Python files.
- **Matrix:** 25 combos; **1 SUPPORTED** (`$10M / $5M`); **24 NOT SUPPORTED**. Locked `$50M / $25M` is NOT SUPPORTED with **4/5 criteria failed** (final capacity, `oos_min` capacity, book final, book `oos_min`); only the fixed trend criterion (0.790 > 0.5) passes.
- **Criterion pass counts:** final capacity 5, `oos_min` capacity 10, trend 25, book final 5, book `oos_min` 5.
- **Continuous frontier (strict):** `T_final < $18,032,549.17` and `T_oos_min < $8,416,533.86` — the binding aggregates are the book-based capacities (`min(final, book_final)`, `min(oos_min, book_oos_min)`).
- **Grid frontier:** max supported `T_final = $10M`, max supported `T_oos_min = $5M`; supported set is a single point (`single_point_frontier = true`).
- **Per-criterion flip thresholds:** c1 $18,944,128.66; c2 $11,040,227.83; c3 never flips (fixed 0.5; measured 0.790); c4 $18,032,549.17; c5 $8,416,533.86.
- **Tests:** new threshold-sensitivity test file **3 passed**; `test_falsification_chain_inventory_regression.py` **4 passed** (combined 7 passed in 0.25s). The broad `test_examples_coverage.py` suite is pre-existing slow: a 180s run reached 22 passed before the tool timeout, not a failure of these changes; the focused new test runs in ~0.22s.
- **Classification:** `threshold-sensitive at A5: the binary verdict flips to SUPPORTED under at least one pre-registered threshold combo`. The locked NOT SUPPORTED is a statement about the $50M/$25M cutoffs relative to the measured book-based capacities, not a capacity estimate or strategy verdict.

**Interpretation:** the *flip* is threshold-driven by construction (thresholds are the only varied input). The *location* of the measured capacity is impact-model-driven: session 302 shows final capacity from $4,736,032 (A7) to $75,776,515 (A3), with A5 at $18,944,129 and A3 the only arm above $50M (A6 $37,888,257). This diagnostic cannot separate "impact-model-tight" from "genuinely low capacity" at A5; it isolates only the threshold dimension.

---

## Falsification chain status

The numbered chain remains **64/64 NOT SUPPORTED (V1–V64)**; no V65. This threshold sensitivity is a separate pre-registered strand and is not counted in the chain. Sessions 300–302 capacity strands (futures/sector TSMOM/CSMOM and the impact sensitivity) are separate non-numbered strands.

---

## What remains unresolved / next task

**One precise next task:** **Integrate the capacity frontier into the reporting convention for future capacity experiments** (methodology/reporting, not a new strategy test): require every capacity pre-registration/results to report (a) point estimates at locked thresholds, (b) the threshold frontier at which the verdict would flip, and (c) the impact-grid range of the capacity level, so a binary SUPPORTED/NOT SUPPORTED label is never the only capacity claim. Scope it to documentation and any shared reporting helper; do not change locked results, thresholds, pins, fixtures, or the 64/64 chain, and do not add a V-number. Evidence: this diagnostic's 1/25 SUPPORTED result, the continuous frontier (`$18,032,549.17` / `$8,416,533.86`), and the session-302 impact range (`$4,736,032–$75,776,515`).

**Other known pending item (separate, not a substitute):** the seven stale TSMOM documentation files from session 287's follow-up still carry pre-normalization figures and `[STALE]` markers. That reconciliation remains unexecuted; use the current normalized 18-directory table in `HANDOFF_SESSION_287.md` (c=1 baseline: +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.

**Chronology caveat for any follow-up:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not. Any held-out-excluded variant needs a new pre-registration and a uniform window; do not present it as a replication of locked results.

---

## Approaches already failed / do not repeat

- Do not re-run the session-301 or session-302 backtests and call this new evidence; the capacity measurements are deterministic and already recorded.
- Do not vary the impact model in this diagnostic; that is session 302's dimension. A5-only is the point.
- Do not loosen the locked $50M/$25M cutoffs or relabel the `$10M / $5M` pass as a SUPPORTED strategy evaluation; it is a threshold-sensitivity result.
- Do not edit the source JSON, its A5 arm, the locked audit, or the 64/64 chain.
- Do not treat this as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates.
- Do not commit unless explicitly asked.
- Do not repeat the broad coverage-suite run expecting a quick result; it is pre-existing slow. Use the focused new test for fast verification.

---

## One precise next task (restated)

**Integrate the capacity frontier into the capacity-reporting convention** as described above, with the evidence and constraints listed. If the next agent prefers a different bounded task, it should first inspect this handoff and the new artifacts rather than re-running the identical threshold matrix.

(End of file)