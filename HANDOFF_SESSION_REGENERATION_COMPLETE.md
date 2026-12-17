# Handoff — REGENERATION_PLAN executed & verified (capacity book normalization); chain exhausted, pre-existing suite failures confirmed fixed

**Session:** executing `REGENERATION_PLAN.md` (the outstanding implementation item pointed to by
`HANDOFF_SESSION_NEXT_EXECUTED.md`). Working tree: **uncommitted** (no commit per constraints —
review `git diff` before committing).

---

## What changed

All 18 committed `time_series_momentum` panel directories are now regenerated with the **normalized**
execution book (`_equal_weighted_portfolio_book` divides per-asset positions by asset count; per-period
max `gross_book` = 1.000, net/fw exposure = 1.000 in every regenerated dir). Reused `/tmp/qbtvenv`
numpy 2.5.4 / pandas 3.1.1. No strategy code, grid, pin, threshold, or `panel_warmup` touched.

| Dir | Config | capacity_book (normalized) | OOS ret | OOS Sharpe |
|---|---|---|---|---|
| 1 `results_capacity/time_series_momentum` | impact 1.0 | $9,547,472.26 | +22.54% | 0.8989 |
| 2 `.../at_capacity` | impact 1.0, max_impact 5bps, capital = dir1 cap | $9,547,472.26 | +22.54% | 0.8989 |
| 12 `.../maximpact` | copy of dir 1 | $9,547,472.26 | +22.54% | 0.8989 |
| 13 `.../maximpact_0005` | copy of dir 1 | $9,547,472.26 | +22.54% | 0.8989 |
| 18 `results_tsmom` | impact 0.0 (no capacity) | N/A | +22.55% | 0.8992 |
| 10 `.../max_impact` | impact 1.0, max_impact 5bps | $9,547,472.26 | +22.54% | 0.8989 |
| 11 `.../max_impact_5bps` | copy of dir 10 | $9,547,472.26 | +22.54% | 0.8989 |
| 16 `tsmom_max_impact_5bps` | copy of dir 10 | $9,547,472.26 | +22.54% | 0.8989 |
| 14 `.../regime_impact` | regime coeffs | $11,682,341.15 | +22.54% | 0.8990 |
| 15 `.../regimeimpact` | copy of dir 14 | $11,682,341.15 | +22.54% | 0.8990 |
| 17 `tsmom_regime_impact` | copy of dir 14 | $11,682,341.15 | +22.54% | 0.8990 |
| 3 `.../coeff100_at_100k` | impact 100, capital 100k | $95,474.72 | +21.79% | 0.8662 |
| 4 `.../coeff200_at_100k` | impact 200 | $47,737.36 | +13.79% | 0.6863 |
| 5 `.../coeff400_at_100k` | impact 400 | $23,868.68 | +12.64% | 0.6057 |
| 6 `.../coeff500_at_100k` | impact 500 | $19,094.94 | +12.07% | 0.5646 |
| 7 `.../coeff600_at_100k` | impact 600 | $15,912.45 | +11.51% | 0.5229 |
| 8 `.../coeff800_at_100k` | impact 800 | $18,711.40 | +3.79% | −0.1054 |
| 9 `.../coeff1000_at_100k` | impact 1000 | $14,969.12 | +2.88% | −0.1899 |

Matches `REGENERATION_PLAN.md` §9 expected headlines exactly (coeff 1000 Sharpe flips +0.13 → −0.19;
regime $11.68M; coeff 100 1.056→0.866).

**One doc fix** (deviation from the literal "annotate" in §4.3, justified by §6's "must be re-derived
from the new normalized capacity"): `results_capacity_at_scale/README.md:68` reproduction command now
uses `--initial-capital 9547472.25947056` (was stale `3182491`) so it reproduces regenerated dir 2.

**No other edits.** `capacity_sensitivity.json` was NOT modified — its TSMOM block (coeff 0.5/1.0/2.0/5.0)
already showed normalized values and a fresh 4-point re-run matched bit-for-bit (§3 was already satisfied
by a prior session). The 27 doc STALE tags and 6 handoff STALE annotations were already applied by prior
sessions (verified line-by-line).

---

## What was actually verified (evidence)

- `test_committed_json_artifacts_strict.py` → **3 passed**; `test_panel_book_normalization_regression.py` → **19 passed** (22 total, 1 pre-existing warning about symmetric csm quantiles, unrelated).
- All 18 dirs: `walk_forward_summary.json` capacity_book / Sharpe / gross_book match plan §9 (spot-checked 1, 2, 3, 4, 9, 10, 14, 18; duplicates verified equal to their source dirs).
- `capacity_sensitivity.json` fresh re-run (coeff 0.5/1.0/2.0/5.0) → **all MATCH** existing block.
- Two formerly-listed pre-existing suite failures confirmed **FIXED** (do not re-open): registry/audit tests **6 passed**; `test_walk_forward_csmr_benchmark_aware_commodity_real.py` **4 passed** (~99 s).
- Held-out gating confirmed present (`QUANT_ALLOW_HELDOUT` opt-in + `pytest.skip`, lines 36/70/282/359) and docstring Sharpes correctly labeled (0.948 dual-mom "unaffected by multi-pair fix", 0.263 z-score post-norm, 0.490 pre-norm; line 15–18 clarifies these are training-window grid values, not held-out). HANDOFF_SESSION_231's next task is complete.
- `git diff --check` clean; no `.py` code changes; `git status` shows only the 18 result dirs' JSON/PNG artifacts + the one README line.

**Honest note on the plan's premise:** REGENERATION_PLAN §1 claimed *all* 18 committed dirs were stale
(raw-unit). In reality ~10 of the 18 `walk_forward_summary.json` files were **already normalized**
(0-diff when regenerated — e.g. dirs 1, 4, 6, 7, 8, 9, 10, 16, 17, 18); the other ~8 were stale and were
corrected by this session (dirs 2, 3, 5, 11, 12, 13, 14, 15). Net effect: all 18 are now confirmed
normalized. The plan's "all stale" premise was partially wrong (same class of false premise as the prior
capacity_book option (b) finding). No action needed beyond what was done.

---

## What remains unresolved

- Falsification chain: **64/64 NOT SUPPORTED**, `crypto_real_expanded` 7/7 classes exhausted. No V65; `QUANT_ALLOW_HELDOUT` unset.
- §8.5 crypto funding-rate limitation remains chronology-locked (Yahoo spot lacks funding rates).
- §18 documented gaps (unchanged, labelled, do not regenerate in place): `data_provenance.json`/`benchmark_provenance.json` describe a dead 2010–2019 AAPL vintage; `resolution_floor/` skill copies are Oct captures that do not reproduce at HEAD (187 differing leaves) — §18 says a HEAD recapture via `capture_resolution_floor.py` is a separate task, not an overwrite.
- Working tree has **uncommitted** changes (18 dirs + README line 68). Nothing committed.

---

## Approaches tried that worked / failed (do not repeat unchanged)

- (Worked) Regenerating all 18 via the plan's exact commands; copying outputs to exact-duplicate dirs (12/13←1, 11/16←10, 15/17←14) is deterministic and byte-identical to re-running.
- (Worked) Spot-checking a few dirs vs plan §9 caught that the "all stale" premise was partly false — verify per-dir rather than assuming.
- (Failed/avoided) Regenerating `capacity_sensitivity.json` — already normalized; re-running would be a no-op (confirmed MATCH). Do not churn it.
- (Rejected) Committing — constraints require no commit unless explicitly asked.

---

## One precise next task

The chain is exhausted and the concrete blockers are resolved/locked, so the next agent should **pivot to a methodological pre-registration** per `FALSIFICATION_CHAIN_FINAL_REPORT.md` §12/§13 (§16–§18 corrections), **not** another evaluation:

1. **Primary:** Produce a methodological pre-registration (grid + criteria locked BEFORE any measurement) for one §8.x methodological item or the §18 documented provenance gap. The most concrete documented candidate is the **`resolution_floor/` skill-copy non-reproduction at HEAD** (187 differing leaves; §18: a `capture_resolution_floor.py` HEAD recapture is a separate task, not an overwrite). Frame it as a pre-registration, not an overwrite, and do not touch the labelled dead-vintage `data_provenance.json`/`benchmark_provenance.json`.
2. If a fresh evaluation direction is genuinely wanted (new universe/class pair, not current fixtures), author a new `NEXT_DIRECTION_PREREGISTRATION_*` pre-registered BEFORE measurement — but note current-fixture evaluative space is exhausted (64/64).

**Constraints (preserve):** do not commit unless explicitly asked; do not author V65 or re-open the 64/64 tally; do not run held-out unless SUPPORTED (none exists); do not weaken validation, flip `panel_warmup=True`, or move thresholds/pins/fixtures; real data only for evaluations; do not re-open the two confirmed-fixed suite failures or the held-out gating; keep green: inventory 4/4, anti-vacuous 4/4, extrapolation 8/8, normalization 15/15, `test_run_backtest.py`, V54–V64 benchmark-aware tests, commodity CSMR guard.

(End of file)
