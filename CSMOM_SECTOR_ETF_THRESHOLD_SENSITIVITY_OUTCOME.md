# Outcome — CSMOM `sector_etf` capacity decision-threshold sensitivity (A5 only)

**Date:** 2026-12-19
**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md` (locked before computation)
**Parent handoff:** `HANDOFF_SESSION_303.md` (next task)
**Status:** Complete. The threshold matrix was computed from the prior session-302 A5 aggregates; no backtest was re-run. No commit made (per the standing constraint).

---

## What changed

New durable artifacts:

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY.md` — pre-registration authored before measurement: A5-only scope, 5×5 threshold grid, parameterized five-criterion matrix, T1–T4 decision criteria, classification rule, constraints, deliverables.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py` — deterministic re-application script. It reads `results/sector_etf_csmom_capacity_impact_sensitivity.json`, validates the A5 baseline guard against the session-301 locked values, builds the 25-combo matrix, computes the continuous/grid frontiers and per-criterion flip thresholds, and classifies the verdict. It does not re-run the backtest.
- `results/sector_etf_csmom_capacity_threshold_sensitivity.json` — full 25-row matrix, summary, frontiers, per-criterion flip thresholds, classification, source SHA-256, and the A5 baseline-guard record.
- `CSMOM_SECTOR_ETF_THRESHOLD_SENSITIVITY_OUTCOME.md` — this note.
- `skills/quantitative-backtesting/tests/test_sector_etf_capacity_threshold_sensitivity.py` — regression guard for the matrix/frontier derivation, the committed-output determinism, and the A5 baseline guard.

No existing result, fixture, threshold pin, CLI default, locked audit, or 64/64 chain artifact was modified. The source sensitivity JSON is read-only for this diagnostic.

---

## What was actually verified (evidence)

**Source and baseline guard.**

- Source: `results/sector_etf_csmom_capacity_impact_sensitivity.json`, sha256 `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`.
- A5 (`impact_coefficient = 0.10`, `max_impact = 0.0005`) passes the baseline guard: `is_baseline=true`, final basket $18,944,129, `oos_min` $11,040,228, trend ratio 0.790, binding asset XLB, and `impact_capacity` $18,945,256.29 < `participation_capacity` $378,905,125.80. The guard would abort (exit 2) if A5 were missing or did not match; a tampered-source test confirms this.

**Determinism and syntax.**

- Two independent runs (default output and `/tmp/threshold_run2.json`) are **byte-identical**; `py_compile` passes. The output contains no wall-clock fields.

**Matrix arithmetic.**

- 25 combos (5 T_final × 5 T_oos_min); **1 SUPPORTED**, **24 NOT SUPPORTED**.
- The single SUPPORTED combo is `T_final = $10M, T_oos_min = $5M`.
- Locked pair `$50M / $25M` is **NOT SUPPORTED with 4/5 criteria failed**: final capacity, `oos_min` capacity, book final capacity, and book `oos_min` capacity. Only the fixed trend criterion (0.790 > 0.5) passes.
- Criterion pass counts across the 25 combos: final capacity 5, `oos_min` capacity 10, trend 25, book final 5, book `oos_min` 5.
- Continuous frontier (strict inequalities): `T_final < $18,032,549.17` and `T_oos_min < $8,416,533.86`, i.e. the binding aggregates are the book-based capacities (`min(final, book_final)` and `min(oos_min, book_oos_min)`).
- Grid frontier: maximum supported `T_final = $10M`, maximum supported `T_oos_min = $5M`; the supported set is a single point (`single_point_frontier = true`).
- Per-criterion flip thresholds: c1 at $18,944,128.66; c2 at $11,040,227.83; c3 never flips (fixed 0.5; measured 0.790); c4 at $18,032,549.17; c5 at $8,416,533.86.

**Full matrix** (P = pass, F = fail; strict `>`):

| T_final | T_oos_min | c1 | c2 | c3 | c4 | c5 | Passed | Verdict |
|---:|---:|:---:|:---:|:---:|:---:|:---:|:---:|---|
| $10M | $5M | P | P | P | P | P | 5/5 | SUPPORTED |
| $10M | $10M | P | P | P | P | F | 4/5 | NOT SUPPORTED |
| $10M | $25M | P | F | P | P | F | 3/5 | NOT SUPPORTED |
| $10M | $50M | P | F | P | P | F | 3/5 | NOT SUPPORTED |
| $10M | $100M | P | F | P | P | F | 3/5 | NOT SUPPORTED |
| $25M | $5M | F | P | P | F | P | 3/5 | NOT SUPPORTED |
| $25M | $10M | F | P | P | F | F | 2/5 | NOT SUPPORTED |
| $25M | $25M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $25M | $50M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $25M | $100M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $50M | $5M | F | P | P | F | P | 3/5 | NOT SUPPORTED |
| $50M | $10M | F | P | P | F | F | 2/5 | NOT SUPPORTED |
| $50M | $25M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $50M | $50M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $50M | $100M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $100M | $5M | F | P | P | F | P | 3/5 | NOT SUPPORTED |
| $100M | $10M | F | P | P | F | F | 2/5 | NOT SUPPORTED |
| $100M | $25M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $100M | $50M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $100M | $100M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $250M | $5M | F | P | P | F | P | 3/5 | NOT SUPPORTED |
| $250M | $10M | F | P | P | F | F | 2/5 | NOT SUPPORTED |
| $250M | $25M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $250M | $50M | F | F | P | F | F | 1/5 | NOT SUPPORTED |
| $250M | $100M | F | F | P | F | F | 1/5 | NOT SUPPORTED |

---

## T1–T4 results and classification

- **T1 (flip while impact binds):** Yes. 1 of 25 combos is SUPPORTED while the source A5 constraint remains impact-binding (`impact_capacity` $18,945,256.29 < `participation_capacity` $378,905,125.80; binding asset XLB). T2 holds for every combo because thresholds do not enter the capacity inputs.
- **T2 (binding constraint remains impact):** Holds for all 25 combos; the diagnostic records this as an invariant rather than re-measuring it per row.
- **T3 (flip thresholds / attribution):** The per-criterion flip thresholds are listed above. The **flip** is threshold-driven by construction: thresholds are the only varied input, and the measured aggregates are fixed. The **location** of the measured capacity is impact-model-driven: session 302 shows final capacity ranging from $4,736,032 (A7) to $75,776,515 (A3) across A1–A9, with A5 at $18,944,129 and A3/A6 above/below the $50M line respectively (A3 $75,776,515; A6 $37,888,257). This diagnostic cannot separate "impact-model-tight" from "genuinely low capacity" at A5; it only isolates the threshold dimension.
- **T4 (locked-pair robustness):** The locked `$50M / $25M` pair is NOT SUPPORTED. Exactly one grid combo (`$10M / $5M`) is SUPPORTED. The verdict is therefore **threshold-sensitive at A5 with a single-point frontier**, not threshold-robust within the grid.

**Classification:** `threshold-sensitive at A5: the binary verdict flips to SUPPORTED under at least one pre-registered threshold combo`. The locked NOT SUPPORTED is a statement about the $50M/$25M cutoffs relative to the measured book-based capacities, not a capacity estimate and not a strategy verdict. The recommended reporting convention is a capacity frontier (the threshold pair at which the verdict would flip) alongside the point estimate, not a binary alone.

**Cross-reference (prior session-302 measurement, not part of this diagnostic):** the impact model can move the level across the $50M line — A3 (0.05 / 10 bps) reaches $75,776,515 and is the only arm above it; A6 (0.10 / 10 bps) is $37,888,257. The locked A5 value is $18,944,129. This is why the binary verdict is sensitive to both dimensions, but only the threshold dimension was varied here.

---

## Limitations and non-claims

- This is a re-application of decision thresholds to prior aggregates, not a new backtest and not independent out-of-sample evidence. It does not create new capacity measurements.
- The threshold grid is descriptive; a SUPPORTED result at `$10M / $5M` does **not** mean the strategy is SUPPORTED, profitable, robust, or production-ready. Capacity is not return.
- The impact model remains an assumption. Session 302 shows the measured level is sensitive to it; this diagnostic does not test that sensitivity.
- No held-out evaluation (`QUANT_ALLOW_HELDOUT` unset); full committed history; no synthetic or live data; no carry proxy; no fabricated results.
- This is not a V-number and does not extend the 64/64 falsification chain.
- The source JSON is the session-302 artifact; if it is replaced or its A5 arm changes, the baseline guard must fail and the result must be regenerated under a fresh pre-registration.

---

## Reproduction

From the repository root:

```bash
python3 skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py
```

Expected: exit 0, the 25-row matrix, 1 SUPPORTED / 24 NOT SUPPORTED, locked pair NOT SUPPORTED (4 failed), continuous frontier `T_final < $18,032,549` and `T_oos_min < $8,416,534`, classification `threshold-sensitive at A5`. Determinism check:

```bash
python3 skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py --output /tmp/threshold_run2.json
cmp results/sector_etf_csmom_capacity_threshold_sensitivity.json /tmp/threshold_run2.json
```

Test:

```bash
python3 -m pytest skills/quantitative-backtesting/tests/test_sector_etf_capacity_threshold_sensitivity.py -q
```

---

## Approaches already failed / do not repeat

- Do not re-run the session-301 or session-302 backtests and call this new evidence; the capacity measurements are deterministic and already recorded.
- Do not vary the impact model in this diagnostic; that is session 302's dimension. A5-only is the point.
- Do not loosen the locked $50M/$25M cutoffs or relabel the `$10M / $5M` pass as a SUPPORTED strategy evaluation; it is a threshold-sensitivity result.
- Do not edit the source JSON, its A5 arm, the locked audit, or the 64/64 chain.
- Do not treat this as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates.
- Do not commit unless explicitly asked.

---

## Reporting-convention integration (this session)

The assigned integration task is complete. No locked result, threshold, pin, fixture, CLI default, source JSON, or 64/64 chain artifact was changed. The derived threshold-sensitivity artifact was regenerated with additive reporting fields only; its matrix and summary core are equal to the prior values.

- `skills/quantitative-backtesting/scripts/reporting.py`: added `_impact_grid_range_problems` and strengthened `validate_capacity_reporting_convention` so (c) requires a machine-readable block that is either embedded (`used_in_measurement: true`) or an explicitly labeled prior-context cross-reference (`prior_context.source_path` + `source_sha256`); bare min/max blocks and inverted ranges are rejected.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_threshold_sensitivity.py`: imports both helpers, builds the helper cross-check, aborts if the shared helper's frontier/flips disagree with the example derivation, adds `summary.impact_grid_range` (labeled prior context, not used in the matrix), runs the validator before writing, and records `reporting.cross_check` (including `validator_missing: []`).
- `results/sector_etf_csmom_capacity_threshold_sensitivity.json`: regenerated with the additive `reporting` and `summary.impact_grid_range` blocks. Matrix (25 rows) and summary core unchanged; source SHA-256 unchanged (`54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`).
- `skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py`: added tests for the real artifact passing the validator, the labeled prior-context fields, unlabeled/inverted range rejection, and example/shared-helper agreement; updated the well-formed synthetic test to use `used_in_measurement: true`.
- Docs: `references/capacity_frontier_reporting.md` and `results_capacity/CAPACITY_FRONTIER_REPORTING_CONVENTION.md` now specify the machine-readable block, the labeling rule, the validator enforcement, and the example integration; the worked examples show the block.

## What was actually verified

- `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py skills/quantitative-backtesting/tests/test_sector_etf_capacity_threshold_sensitivity.py -q` → **15 passed**.
- `test_reporting.py` + `test_falsification_chain_inventory_regression.py` → **67 passed, 11 skipped** (0.36s).
- The regenerated artifact passes `validate_capacity_reporting_convention` with `[]`; the pre-integration artifact failed only on `impact-grid range of the capacity level`.
- The matrix and summary core are equal to the prior committed values (checked programmatically); the source SHA-256 is unchanged.
- The script exits 2 and writes no output if the A5 baseline guard fails, if the shared helper disagrees with the example derivation, or if the validator reports a missing element.

## Next task (for the next agent)

**Joint impact-grid × threshold frontier mapping on the committed session-302 A1–A9 aggregates** (pre-register before computing; no backtest re-run). Use the source JSON's per-arm aggregates (`final_capacity`, `final_capacity_book`, `oos_min_capacity`, `oos_min_capacity_book`, `capacity_trend.min_to_median_ratio`) to build a 9×25 matrix of the same five criteria and report: the joint SUPPORTED set; the threshold frontier within each arm and the impact frontier within each threshold combo; which dimension (impact or threshold) drives each verdict change; and a machine-readable `impact_grid_range` plus a labeled per-arm matrix. Pre-register the grid, criteria, classification, and the no-re-run constraint before any computation. Do not relabel a loose-threshold pass as a SUPPORTED strategy evaluation; do not change locked results/thresholds/pins/fixtures; no V65; no commits unless asked.

**Other known pending item (separate, not a substitute):** the seven stale TSMOM documentation files from session 287's follow-up still carry pre-normalization figures and `[STALE]` markers. That reconciliation remains unexecuted; use the current normalized 18-directory table in `HANDOFF_SESSION_287.md` (c=1 baseline: +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.

**Chronology caveat for any follow-up:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not. Any held-out-excluded variant needs a new pre-registration and a uniform window; do not present it as a replication of locked results.