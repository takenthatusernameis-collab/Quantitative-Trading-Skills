# Outcome — Joint impact-grid x decision-threshold frontier mapping for sector_etf CSMOM (A1-A9)

**Date:** 2026-12-19
**Pre-registration:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md` (locked before computation)
**Parent handoff:** `HANDOFF_SESSION_305.md` (next task)
**Status:** Complete. The 9x25 = 225-combo joint matrix was computed from the committed session-302 A1-A9 aggregates; no backtest was re-run. No commit made (per the standing constraint).

---

## What changed

New durable artifacts:

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md` — pre-registration authored before measurement: A1-A9 scope, locked 5x5 threshold grid per arm (225 combos), five criteria reused from the locked base experiment, J1-J5 decision criteria, classification rule, constraints, deliverables.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_joint_impact_threshold.py` — deterministic re-application script. It reads `results/sector_etf_csmom_capacity_impact_sensitivity.json`, runs per-arm validity guards including the A5 session-301 baseline guard, builds the matrix per arm, cross-checks each arm against the shared `compute_capacity_frontier` helper (abort on disagreement), validates each arm slice and the top-level artifact with `validate_capacity_reporting_convention` (abort on missing elements), and writes the result JSON. It does not re-run the backtest.
- `results/sector_etf_csmom_capacity_joint_impact_threshold.json` — full 225-combo matrix labeled per arm, per-arm summaries and frontiers, joint summary (SUPPORTED set, per-arm threshold frontiers, per-threshold-combo impact frontiers, dimension attribution, locked-pair behavior), embedded `impact_grid_range` with per-arm values, source provenance/SHA-256, classification.
- `skills/quantitative-backtesting/tests/test_sector_etf_capacity_joint_impact_threshold.py` — regression guard: matrix shape, independently re-derived SUPPORTED set, per-arm frontier vs shared helper, all arms impact-binding with XLB, locked-pair behavior (A5 NOT SUPPORTED, A3 SUPPORTED at $50M/$25M), convention pass per arm and top level, byte-identical CLI reproduction, abort guards for missing/tampered arms.
- `CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD_OUTCOME.md` — this note.

No existing result, fixture, threshold pin, CLI default, locked audit, or 64/64 chain artifact was modified. The source sensitivity JSON is read-only for this diagnostic.

---

## What was actually verified (evidence)

**Source and guards.** Source `results/sector_etf_csmom_capacity_impact_sensitivity.json`, sha256 `54c73d0365648bbc33e26d3c54df9738b7b5d844b34e3bc6defd527db6d593f5`. A5 baseline guard PASS (final basket $18,944,129; oos_min $11,040,228; trend 0.790; binding XLB; impact_capacity < participation_capacity). All 9 arms pass the per-arm validity guard (finite aggregates, binding asset XLB, impact binding).

**Joint matrix (225 combos).** 20 SUPPORTED, 205 NOT SUPPORTED. The independently re-derived SUPPORTED set (grid points strictly below each arm's binding minima, trend fixed at 0.790 > 0.5) matches the committed output exactly.

**Per-arm threshold frontiers** (continuous, strict; grid maxima in parentheses):
- A1 (0.05 / 2.5 bps): SUPPORTED 1/25, locked NOT SUPPORTED, T_final < $18,032,549 / T_oos_min < $8,416,534
- A2 (0.05 / 5 bps): SUPPORTED 4/25, locked NOT SUPPORTED, T_final < $36,065,098 / T_oos_min < $16,833,068
- A3 (0.05 / 10 bps): SUPPORTED 9/25, locked **SUPPORTED**, T_final < $72,130,197 / T_oos_min < $33,666,135
- A4 (0.10 / 2.5 bps): SUPPORTED 0/25, locked NOT SUPPORTED, T_final < $9,016,275 / T_oos_min < $4,208,267
- A5 (0.10 / 5 bps, baseline): SUPPORTED 1/25 (`$10M/$5M`), locked NOT SUPPORTED (4/5 failed) — identical to the session-304 A5-only result
- A6 (0.10 / 10 bps): SUPPORTED 4/25, locked NOT SUPPORTED
- A7 (0.20 / 2.5 bps): SUPPORTED 0/25, locked NOT SUPPORTED, T_final < $4,508,137 / T_oos_min < $2,104,133
- A8 (0.20 / 5 bps): SUPPORTED 0/25, locked NOT SUPPORTED
- A9 (0.20 / 10 bps): SUPPORTED 1/25, locked NOT SUPPORTED

**Impact frontier per threshold combo** (arms SUPPORTED at that combo): e.g. `$10M/$5M` → A1, A2, A3, A5, A6, A9; `$10M/$10M` → A2, A3, A6; `$25M/$25M` → A3; `$50M/$5M` through `$50M/$25M` → A3 only; all other combos → none.

**Dimension attribution:** 26 impact-driven verdict changes (arm-to-arm at fixed combo) vs 14 threshold-driven changes (combo-to-combo within an arm). The flip location is impact-model-driven; whether a given cell flips is threshold-driven by construction.

**Locked pair:** A3 is SUPPORTED at `$50M/$25M` (its capacity clears the cutoffs); A5 is NOT SUPPORTED, matching session 301/304. Exactly 1 of 9 arms is SUPPORTED at the locked pair.

**Classification:** `threshold- and impact-sensitive over A1-A9: the joint SUPPORTED set is non-empty`. Not a strategy verdict, not profitability, not independent out-of-sample evidence.

**Checks:**
- `test_sector_etf_capacity_joint_impact_threshold.py` + `test_capacity_frontier_reporting.py` + `test_sector_etf_capacity_threshold_sensitivity.py` → **25 passed**.
- `test_reporting.py` + `test_falsification_chain_inventory_regression.py` → **67 passed, 11 skipped** (unchanged baseline).
- Two independent CLI runs are **byte-identical**; `py_compile` passes; output has no wall-clock fields.
- `validate_capacity_reporting_convention` returns `[]` for every arm slice and for the top-level artifact; `reporting.cross_check.validator_missing_per_arm` is `{A1..A9: []}`, top level `[]`.
- Helper agreement: all 9 arms' continuous frontiers, per-criterion flips, impact-binding flags, and binding assets match the shared `compute_capacity_frontier` derivation.
- Abort paths: missing arm → exit 2, no output; NaN-tampered arm → exit 2, no output.

---

## Limitations and non-claims

- Re-application of decision thresholds to prior session-302 aggregates across two swept dimensions; not a new backtest, not new capacity measurements, not independent out-of-sample evidence.
- A SUPPORTED cell (including A3 at the locked `$50M/$25M` pair) is a statement about cutoffs and the impact configuration, not about strategy quality, robustness, or production readiness. Capacity is not return.
- Cannot by itself separate "impact-model-tight" from "genuinely low capacity."
- `QUANT_ALLOW_HELDOUT` unset; full committed history; no synthetic/live data; no carry proxy; no fabricated results. Not a V-number; chain stays 64/64.

---

## Reproduction

From the repository root:

```bash
python3 skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_joint_impact_threshold.py
```

Expected: exit 0, 20 SUPPORTED / 205 NOT SUPPORTED, classification threshold- and impact-sensitive, all convention checks `[]`. Determinism check:

```bash
python3 skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_joint_impact_threshold.py --output /tmp/joint_run2.json
cmp results/sector_etf_csmom_capacity_joint_impact_threshold.json /tmp/joint_run2.json
```

Test:

```bash
python3 -m pytest skills/quantitative-backtesting/tests/test_sector_etf_capacity_joint_impact_threshold.py skills/quantitative-backtesting/tests/test_capacity_frontier_reporting.py skills/quantitative-backtesting/tests/test_sector_etf_capacity_threshold_sensitivity.py -q
```

Expected: 25 passed.

---

## Next task (for the next agent)

Extend the capacity reporting convention (`validate_capacity_reporting_convention` in `skills/quantitative-backtesting/scripts/reporting.py`) so every capacity pre-registration/results artifact — single-arm **and** multi-arm — reports (a) the point estimates at locked thresholds, (b) the threshold frontier at which the verdict would flip, and (c) the impact-grid range of the capacity level, so a binary SUPPORTED/NOT SUPPORTED label is never the only capacity claim. Scope: the shared reporting helper and its tests; do not change locked results or add a V-number. This is the pre-registered follow-up in §10 of the joint pre-registration.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; no validation weakening, `panel_warmup` flip, threshold/pin/fixture/CLI-default moves; real data only; no profitability claims; no commits unless explicitly asked.
