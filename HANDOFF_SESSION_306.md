# Handoff — Session 306: joint impact-grid × threshold frontier mapping complete (A1-A9)

**Date:** 2026-12-19
**Status:** The assigned task from `HANDOFF_SESSION_305.md` — joint impact-grid × threshold frontier mapping on the committed session-302 A1–A9 aggregates — is complete. Pre-registration was authored and locked before any computation; no backtest was re-run; no commit made (standing constraint). Working tree has 4 new tracked files plus this handoff.

---

## What changed

New durable artifacts:

- `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD.md` — pre-registration (locked before measurement): A1–A9 scope, locked 5×5 threshold grid per arm (225 combos total), five criteria reused from the locked base experiment, J1–J5 decision criteria, classification rule, constraints, deliverables, no-re-run constraint.
- `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_joint_impact_threshold.py` — deterministic script: source SHA-256 check, per-arm validity guards incl. A5 session-301 baseline guard, per-arm 25-combo matrix, shared-helper (`compute_capacity_frontier`) cross-check with abort on disagreement, per-arm and top-level `validate_capacity_reporting_convention` with abort on missing elements, embedded `impact_grid_range` with per-arm values, writes `results/sector_etf_csmom_capacity_joint_impact_threshold.json`. Does not re-run the backtest.
- `results/sector_etf_csmom_capacity_joint_impact_threshold.json` — the 225-combo artifact (20 SUPPORTED / 205 NOT SUPPORTED).
- `skills/quantitative-backtesting/tests/test_sector_etf_capacity_joint_impact_threshold.py` — regression guard (8 tests).
- `CSMOM_SECTOR_ETF_JOINT_IMPACT_THRESHOLD_OUTCOME.md` — outcome note with reproduction commands.

No existing result, fixture, threshold pin, CLI default, locked audit, or 64/64 chain artifact was modified. Source JSON is read-only.

---

## What was actually verified (evidence)

- **Focused tests:** `test_sector_etf_capacity_joint_impact_threshold.py` + `test_capacity_frontier_reporting.py` + `test_sector_etf_capacity_threshold_sensitivity.py` → **25 passed**.
- **Broader slice:** `test_reporting.py` + `test_falsification_chain_inventory_regression.py` → **67 passed, 11 skipped** (baseline unchanged).
- **Determinism:** two independent CLI runs are **byte-identical**; `py_compile` passes; no wall-clock fields in output.
- **Convention:** `validate_capacity_reporting_convention` returns `[]` for all 9 arm slices and the top-level artifact; `validator_missing_per_arm == {A1..A9: []}`, top level `[]`.
- **Helper agreement:** all 9 arms match `compute_capacity_frontier` on continuous frontier, per-criterion flips, impact-binding flag, binding asset (XLB).
- **Abort paths:** missing arm → exit 2, no output; NaN-tampered arm → exit 2, no output.
- **Result consistency:** A5 (locked baseline) reproduces the session-304 A5-only result exactly (1/25 SUPPORTED at `$10M/$5M`, locked `$50M/$25M` NOT SUPPORTED, 4/5 failed). A3 is SUPPORTED even at the locked pair.

**Classification:** `threshold- and impact-sensitive over A1-A9` (joint SUPPORTED set non-empty). Not a strategy verdict; not profitability; not independent out-of-sample evidence. Chain stays 64/64 NOT SUPPORTED; no V65.

---

## What remains unresolved

None from this task. The full joint mapping is computed, verified, and recorded.

**Known pending items (separate, not substitutes):**

1. The seven stale TSMOM documentation files from session 287's follow-up still carry pre-normalization figures and `[STALE]` markers; use the current normalized 18-directory table in `HANDOFF_SESSION_287.md`. Do not bulk-regenerate.
2. The commodity fixed-selection diagnostic from `HANDOFF_SESSION_CURRENT.md` (fold 3 held at lookback 126, locked cost levels, committed commodity fixtures only) remains unexecuted as a separate strand.
3. The `resolution_floor/` HEAD recapture pre-registration from `HANDOFF_SESSION_NEXT.md` remains unexecuted.

---

## Approaches already failed / do not repeat

- Do not re-run session-301/302 backtests and call this new evidence; measurements are deterministic and already recorded.
- Do not vary the impact model beyond reading committed A1–A9 arms (session 302's dimension).
- Do not loosen locked `$50M/$25M` cutoffs or relabel a pass as a SUPPORTED strategy evaluation.
- Do not edit `results/sector_etf_csmom_capacity_impact_sensitivity.json` or any arm.
- Do not treat this as independent out-of-sample evidence; it is a re-application of cutoffs to prior aggregates across two swept dimensions.
- Do not commit unless explicitly asked.

---

## One precise next task (restated from §10 of the pre-registration)

**Extend `validate_capacity_reporting_convention` in `skills/quantitative-backtesting/scripts/reporting.py` so every capacity artifact — single-arm and multi-arm — reports (a) point estimates at locked thresholds, (b) the threshold frontier at which the verdict flips, and (c) the impact-grid range of the capacity level, so a binary SUPPORTED/NOT SUPPORTED label is never the only capacity claim.** Scope: shared reporting helper + its tests (`test_capacity_frontier_reporting.py`); do not change locked results or add a V-number. Verify with the focused capacity test slice; no commits unless asked.
