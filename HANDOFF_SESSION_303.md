# Handoff — Session 303: commodity diagnostic provenance reconciled, tally guard restored, next = capacity-threshold sensitivity

**Status:** The previous agent's assigned task (commodity fixed-selection diagnostic, sessions 301–302) is complete and reproducible, but its record had a provenance defect: the pre-registration was rewritten in commit `619699e` to a *different* design (all-fold freeze) after the results were produced and committed in `d9ed2a8`, and the results/JSON still referenced the pre-measurement lock. I restored the lock that matches the evidence, marked the unexecuted redesign clearly, and fixed a falsification-tally guard failure. No engine code, fixture, threshold, pin, or locked audit result was changed. No commit made (per constraint).

---

## What changed

1. **Restored the commodity fixed-selection pre-registration to its pre-measurement version.**
   - `git checkout d9ed2a8 -- NEXT_DIRECTION_PREREGISTRATION_COMMODITY_FIXED_SELECTION.md`
   - Restored sha256 `8c0f5cecb6088dc9358470d09ef49b06a798fbf1f890314cd42500e4015014a8`, which is exactly the sha recorded in `results/commodity_fixed_selection.json` and in `COMMODITY_FIXED_SELECTION_DIAGNOSTIC.md`.
   - The current working-tree pre-registration is the **fold-3-only** design: periods 0,1,2,4,5,6,7 select freely; fold 3 is forced to lookback 126; period 3's OOS test returns are stitched in. That is what was measured.
   - The commit `619699e` version (all-fold freeze, sha `f6e769898c1476af98bddd9126eb6e8847b7eff9435daf47e65886290d83758c`) remains recoverable via `git show 619699e:<path>`. The restore is staged (not committed).
2. **Marked `audit_commodity_fixed_selection.py` as an unexecuted alternative design.** Its docstring now states that it implements the 619699e all-fold-freeze variant, which was added after the results and never re-run; the recorded results come from `diagnose_commodity_fixed_selection.py` (fold-3-only). If the all-fold variant is pursued, it needs a fresh pre-registration and its own artifact.
3. **Fixed the falsification-chain tally.** The authoritative chain is **64/64 NOT SUPPORTED (V1–V64)**; there is no V65. Sessions 300–302 used "65/65" by mistakenly adding separate capacity strands to the chain total.
   - `HANDOFF_SESSION_CURRENT.md`: added a "Falsification chain status" section stating 64/64 and that sessions 300–302 capacity tests are separate non-numbered strands.
   - `HANDOFF_SESSION_300.md`, `HANDOFF_SESSION_301.md` (2 places), `HANDOFF_SESSION_302.md`: corrected "65/65" to "64/64" with the separate-strand clarification.
   - `test_falsification_chain_inventory_regression.py` now **4 passed** (previously `test_current_handoff_tally_matches` failed).

No other files modified. No commits.

---

## What was actually verified (evidence)

- **Diagnostic reproduces under the restored lock.** Re-ran `python3 diagnose_commodity_fixed_selection.py --output /tmp/fs_consistent.json`. Excluding wall-clock `elapsed_s`, it is **semantically identical** to `results/commodity_fixed_selection.json`. The canonical JSON's `pre_registration.sha256` (`8c0f5cec…`) now equals the restored pre-registration file sha on disk.
- **Classification unchanged: selection-induced (F1).** Fixed-selection OOS Sharpe: −0.2834251087 → −0.3191507621 → −0.3905917502 → −0.4620181295 (strictly decreasing at all three adjacent pairs). Total return strictly decreasing: −0.113396 → −0.132130 → −0.168419 → −0.203192. The free-selection mirror reproduces the locked audit commodity rows within 1e-9 and the locked fold-3 selection pattern (126 at 0.00; 63 at ≥0.01). Fold-3 OOS Sharpe at ≥0.01: free 63 = +0.2387/+0.1928/+0.1469 vs fixed 126 = +0.3240/+0.2779/+0.2319.
- **Guard test green:** `tests/test_falsification_chain_inventory_regression.py` → **4 passed**.
- **Working tree:** 5 modified handoffs/`audit_…py` + 1 staged pre-reg restore. Nothing committed.

---

## What remains unresolved / cautions

- **The 619699e all-fold-freeze redesign is unexecuted and is NOT a clean follow-up to the fold-3-only result.** It freezes *all* folds at 126, but folds 0 and 1 select lookback 63 even at the frictionless 0.00 level, so the all-fold design changes the baseline and is a different experiment, not a stricter re-run of the same test. Do not re-run it and present it as the locked/recorded result. If pursued, it needs a fresh pre-registration and its own results artifact.
- **Examples coverage suite is slow, not failing.** `tests/test_examples_coverage.py` reaches 30+ passing tests; `test_trading_costs_robustness_example_runs` takes ~80s (background run: "1 passed in 79.68s"). A 45s foreground timeout was simply too short. It is pre-existing slowness and does not exercise the files changed here.
- **Stale TSMOM documentation remains pending (hygiene, low priority).** Seven files still carry pre-normalization figures and `[STALE]` markers: `skills/quantitative-backtesting/results_capacity/README.md`, `results_capacity_at_scale/README.md`, `results_capacity_impact_cost/README.md`, `results_capacity_impact_cost/comparison.md`, `results_capacity_impact_cost/COMPARISON_REAL_IMPACT_COST.md`, `results_capacity_impact_cost/REAL_IMPACT_COST_COMPARISON.md`, `results_cross_sectional_book/BASELINE_CONVENTION.md`. The exact replacement numbers are in `HANDOFF_SESSION_287.md` §"Doc correction list" (current c=1 baseline: +22.5385% / Sharpe 0.898909 / DSR p 0.180550 / capacity $9,547,472.26). Do not bulk-regenerate.
- **Chronology caveat:** `index_etf_real` and `largecap_single_name_real` document a 2024-01-01..2025-12-31 held-out period; the other four classes do not. Any held-out-excluded variant needs a new pre-registration and a uniform window; do not present it as a replication of locked results.

---

## Approaches already failed / do not repeat

- Do NOT re-run the identical fold-3-only commodity diagnostic and call it new evidence — it is deterministic and already recorded.
- Do NOT treat `audit_commodity_fixed_selection.py` (all-fold freeze) as the source of the recorded results — it was never executed.
- Do NOT restore the 619699e all-fold pre-registration as if it were the lock for the recorded results; that would misrepresent what was measured.
- Do NOT move the locked grid/thresholds/pins/CLI defaults, flip `panel_warmup`, enable held-out, or weaken validation to move a verdict.
- Do NOT commit unless explicitly asked. Do NOT count control-marker-only commits as progress.

---

## One precise next task

**Pre-register (before any measurement) and run a capacity-threshold sensitivity diagnostic on the sector ETF CSMOM capacity result**, to separate "the impact model binds" from "the $50M/$25M verdict thresholds do the work."

**Files/context:** `NEXT_DIRECTION_PREREGISTRATION_CSMOM_SECTOR_ETF_IMPACT_SENSITIVITY.md` (session-302 lock), `results/sector_etf_csmom_capacity_impact_sensitivity.json`, `skills/quantitative-backtesting/examples/sector_etf_csmom_capacity_impact_sensitivity.py`.

**Question:** Session 302 found capacity spans ~$4.74M–$75.78M across the impact grid and a NOT SUPPORTED verdict (1/5 criteria) at the locked $50M final / $25M oos_min thresholds. Is the NOT SUPPORTED verdict driven by the impact model or by the choice of threshold?

**Design (pre-register before measuring):**
- Panel/fixtures: committed `sector_etf` (9 ETFs), same CSMOM grid, walk-forward, cost model, and capacity model as session 302.
- Hold the impact model at the session-302 baseline A5 (0.10 / 5 bps) and sweep only the two decision thresholds, e.g. `final_capacity` ∈ {$10M, $25M, $50M, $100M, $250M} and `oos_min_capacity` ∈ {$5M, $10M, $25M, $50M, $100M} (or a bounded diagonal/frontier to keep the grid small). Evaluate each combo from the already-measured per-period capacity/trend/book numbers by re-applying thresholds — no new backtest re-run unless the JSON lacks a needed input.
- Pre-register explicitly that this is a **descriptive sensitivity of the verdict to the decision thresholds**, not a change to the locked criteria and not a re-scoring of the locked verdict. A pass under a looser threshold is **not** a SUPPORTED claim; report the full 5-criterion matrix and the capacity frontier.
- Pre-register falsification criteria, e.g.: (T1) Does the verdict flip from NOT SUPPORTED to SUPPORTED for any pre-registered threshold combo while impact remains the binding constraint? (T2) Is the binding asset/constraint still impact at every threshold combo? (T3) At what threshold does each criterion flip, and how much of the NOT SUPPORTED verdict is threshold-driven vs impact-driven?
- Deliver: pre-registration; threshold-sensitivity table (capacity + per-criterion pass/fail + verdict per combo); honest classification (verdict threshold-driven vs robustly not-supported); recommendation to report capacity as a frontier rather than a binary.
- Constraints: committed real fixtures only; `QUANT_ALLOW_HELDOUT` unset; no V65; no `panel_warmup=True`; no threshold/pin/fixture/CLI-default moves on the locked grid; real data only; no profitability claim; no commits unless asked; do not relabel a threshold pass as SUPPORTED.

**Secondary (hygiene, not a substitute):** reconcile the seven stale TSMOM docs listed above using the current normalized numbers, removing `[STALE]` markers only where verified and keeping a short current-vs-historical note.

(End of file)