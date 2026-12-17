# Handoff — session complete (ETF carry vacuous pass removed)

## What changed

1. **`skills/quantitative-backtesting/tests/test_walk_forward_etf_carry_benchmark_aware.py`**: Replaced hardcoded fabricated NOT SUPPORTED metrics (−1.0000/−0.1000/0.0000/1.0/1.0) with an explicit `not_implemented: True` marker and `None`/empty metric fields. The warning message "Carry strategy not implemented in strategy_builder.py" is preserved in stdout.

2. **`skills/quantitative-backtesting/tests/run_benchmark_aware_etf_suite.py`**: Updated `run_class_test` to detect the `not_implemented` marker and return verdict `NOT IMPLEMENTED` (not `NOT SUPPORTED`). Table formatting handles `None` metrics as `N/A`. Final verdict line now reads `ALL IMPLEMENTED CLASSES NOT SUPPORTED (4/5)` with a note about the not-implemented class.

3. **`scripts/run_benchmark_aware_etf_suite.py`**: Applied the same fix consistently — `run_hypothesis_test` detects `not_implemented`, returns `NOT IMPLEMENTED`, table shows `N/A`, final verdict line matches the skills runner.

4. **`skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py`** (new): Regression test asserting:
   - Stub carries `not_implemented=True` and no fabricated metrics.
   - Both runners classify it as `NOT IMPLEMENTED` (not `NOT SUPPORTED`).
   - Mutation check: reverting to the old hardcoded dict makes the test fail (old stub produces `NOT SUPPORTED`).
   - All 4 tests pass.

5. **Documentation updates** (re-scoped "5/5 ALL NOT SUPPORTED" → "4/5 implemented, carry not implemented"):
   - `FALSIFICATION_CHAIN_COMPLETE.md:250`
   - `FALSIFICATION_CHAIN_COMPLETE_V2.md:289`
   - `FALSIFICATION_CHAIN_COMPLETE_V3.md:327`
   - `ETF_FALSIFICATION.md:53, 76, 90-94, 108` (table, verified result, honest conclusion, verification evidence)

## What was actually verified (evidence)

Environment: venv `/home/runner/work/_temp/kilo-tmp/kilo/venv` (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). All runs via `env -u QUANT_ALLOW_HELDOUT` from repo root.

**ETF suite (skills runner):**
- Exit 0, verdict `ALL IMPLEMENTED CLASSES NOT SUPPORTED (4/5)`
- Carry row: `N/A` across metrics, verdict `NOT IMPLEMENTED`
- Four implemented classes numerically identical to prior run:
  - CSM: Sharpe −0.0593, Return 0.1231, BM 0.2161, DSR p 0.9790, alpha p 0.4450
  - TSM: Sharpe −0.3240, Return −0.0021, BM 0.1299, DSR p 1.0000, alpha p 0.7486
  - VRP: Sharpe 0.0115, Return 0.0685, BM 0.4518, DSR p 0.9998, alpha p 0.1725
  - Macro: Sharpe 0.1384, Return 0.2086, BM 0.2161, DSR p 1.0000, alpha p 0.2927

**ETF suite (scripts runner):**
- Exit 0, identical output and numbers.

**Regression test:**
- `pytest skills/quantitative-backtesting/tests/test_etf_carry_not_implemented.py -v` → **4 passed**.

**Core regression guards (unchanged):**
- `pytest skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py` → **29 passed** (7.5s).
- `pytest skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → **3 passed**.

## What remains unresolved

- **Higher-risk core fix from session 291:** `_window_book_diagnostic` in `skills/quantitative-backtesting/scripts/walk_forward.py` (~line 5023) still regenerates uncapped target book and does not apply `max_impact`, so `capacity_book` under a binding cap is the uncapped-target value. Fix + regression test remain open (see `HANDOFF_SESSION_291.md` for full scope).
- ETF common-window parity gate not added (secondary follow-up; the four implemented classes have heterogeneous OOS windows with intersection 2017-12-21..2024-01-01).
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains chronology-locked.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65.

## Approaches already failed / avoided (do not repeat)

- "Fixing" the ETF carry numbers by rerunning: the class has no strategy, so any rerun reproduces the same literals.
- Leaving one runner reporting a fabricated pass: both runners now consistently mark `NOT IMPLEMENTED`.
- Treating the stub's negative constants as a real result: they were literals, not computed from data.
- Overwriting existing handoff files: new handoff created with fresh number.

## One precise next task

**Fix the book-diagnostic/execution mismatch under `max_impact`** (from `HANDOFF_SESSION_291.md`):

1. In `skills/quantitative-backtesting/scripts/walk_forward.py`, make `_window_book_diagnostic` (line ~5023) apply the same book-mode `max_impact` scaling before `compute_book_diagnostic`, or pass the already-capped `held_book` from the execution path into the per-period diagnostic. Optional parameters with defaults must keep uncapped/default behavior byte-identical.
2. Add a fast regression test (synthetic panel/book) asserting:
   - When the cap binds, per-period gross book/net exposure/turnover/capacity book change and match the capped execution book.
   - When the cap is inert or unset, diagnostics are unchanged.
   - Uncapped/default walk-forward outputs are byte-identical to the current baseline.
3. Run the focused cost/book/walk-forward tests, then the broader quant suite if time permits. Confirm no committed capped artifact needs regeneration; if one does, regenerate it with the same pinned config and document the delta.
4. Record the actual capped capacity book and the binding threshold.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; do not change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked.

---

This task removes a demonstrated vacuous pass from a report that claimed five tested hypotheses — a direct integrity defect in the repo's honest-reporting objective — and is bounded to one stub, two runners, one test, and doc re-scoping.
