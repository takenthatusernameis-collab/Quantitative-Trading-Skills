# Handoff — session 294: ETF common-window parity gate added and verified; audit report and prior fixes confirmed

## What changed

1. **New: `skills/quantitative-backtesting/tests/verify_etf_common_window_benchmark_parity.py`**
   - Loads the four implemented ETF class modules plus the Carry stub, runs each
     class, intersects the four realized OOS windows, recomputes each class's
     equal-weight benchmark return over the intersection, and asserts all four
     values are identical within `1e-12`.
   - Requires every implemented class to be NOT SUPPORTED; requires Carry to be
     explicitly NOT IMPLEMENTED with **no fabricated metrics**; excludes Carry
     from the parity intersection.
   - Exit 0 only on full parity; exit 1 with a full-precision `FAIL:` line otherwise.

2. **New: `skills/quantitative-backtesting/tests/test_verify_etf_common_window_parity_logic.py`**
   - 13 pure-logic tests: identical benchmarks pass, divergence beyond/within
     tolerance, missing class, empty common window, execution error, SUPPORTED
     verdict, non-finite return, empty registry, allowed not-implemented class
     excluded, not-implemented-not-allowed, not-implemented-with-fabricated-metrics,
     all-not-implemented.

3. **No production code changes.** `git status` shows only the two new untracked
   test files and this handoff. No commits (constraint: no commits unless
   explicitly asked).

## What was actually verified (evidence)

### Audit report consolidation (previous assignment, already done)

- `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` (committed `1d33914`) matches
  `/tmp/borrow_cost_audit_results.json` exactly: all 6 classes × 4 levels,
  Sharpe/return/DSR p/alpha p values, and criteria flags. Verified by parsing
  the report tables and comparing to the JSON; `ALL MATCH`.
- The report's directional-claim result is 5/6 PASS, commodity FAIL at the
  0.00→0.01 Sharpe step; no class passes c4/c5; no profitability claim.
- `git status` was clean at start; report is committed.

### Book-diagnostic / max_impact fix (assignment in `HANDOFF_SESSION_293.md`, already implemented)

- `skills/quantitative-backtesting/scripts/walk_forward.py:5042`
  (`_window_book_diagnostic`) scales the held book by the same book-mode
  `max_impact` cap before `compute_book_diagnostic`; `_window_book_capacity`
  (line 4939) reflects the run cap; `out_of_sample_validation` threads it at
  both call sites.
- `test_walk_forward_book_diagnostic_max_impact.py` → **4 passed**.
- `COST_CAP_BINDINESS_EXPERIMENT.md:178-212` records the post-fix ground truth:
  5 bps gross_book 1.0000 / capacity $11,200,064.75 vs 0.05 bps gross_book
  0.8685 / capacity $112,000.65; OOS return 8.04% vs 7.74% (0.30 pp).
  The defect reported in 291/292/293 is fixed; do not re-open it.

### ETF carry vacuous-pass fix (assignment in `HANDOFF_SESSION_292.md`, done in 293)

- Carry stub carries `not_implemented=True` and `None`/empty metrics; both
  runners classify it `NOT IMPLEMENTED` and print
  `ALL IMPLEMENTED CLASSES NOT SUPPORTED (4/5)`.
- `test_etf_carry_not_implemented.py` → **4 passed** (including mutation check).
- Both runners exit **0** in this state. This matches 293's completed work and
  the docs (`ETF_FALSIFICATION.md`, `FALSIFICATION_CHAIN*.md` say `EXIT=0`).
  Note: 292's original scope said "exit nonzero"; 293/293-era docs settled on
  exit 0. If the team wants 292's original nonzero-exit spec, that is a separate
  decision, not silently changed here.

### New ETF parity gate (this session)

- Logic tests: **13 passed** in 0.23 s.
- End-to-end gate (`env -u QUANT_ALLOW_HELDOUT python3 .../verify_etf_common_window_benchmark_parity.py`):
  - exit **0**
  - 4/4 implemented classes NOT SUPPORTED; Carry NOT IMPLEMENTED and excluded
  - Common OOS window: **2017-12-21 to 2024-01-01, 811 bars**
  - Common-window benchmark return: **0.314508**, identical across all 4
    implemented classes (full-precision check, tolerance 1e-12)
- End-to-end mutation check: perturbing one class's in-window benchmark return
  by `1e-9` makes the gate exit **1** with
  `FAIL: common-window benchmark returns differ by 1.2985013064792383e-09`.
  (Perturbing the last date of the full benchmark series, 2024-12-31, is outside
  the common window and silently passes — do not use that as a mutation.)
- Related regressions: futures + crypto parity logic tests and the ETF carry
  test → **22 passed**; `test_walk_forward_benchmark_common_window.py` +
  `test_committed_json_artifacts_strict.py` +
  `test_walk_forward_book_diagnostic_max_impact.py` → **36 passed** (14.55 s).
- `python3 -m py_compile` clean on both new files; `git diff --check` clean.

## What remains unresolved

- The new gate is not yet wired into any documented verification command, CI
  job, or aggregate runner. There is no committed end-to-end CLI regression
  test (only the pure logic tests and an ad hoc mutation check).
- The common window is **811 bars**, not the 1561 bars quoted in
  `HANDOFF_SESSION_292.md`: 1561 was the CSM/TSM intersection only. VRP's
  realized OOS index has 937 bars and is not a subset of the other classes, so
  the correct four-class intersection is 811 bars (2017-12-21..2024-01-01).
- ETF suite runners still exit 0 with a NOT IMPLEMENTED class; docs reflect
  EXIT=0. Revisiting 292's nonzero-exit spec is a separate decision.
- §8.5 crypto funding-rate limitation remains chronology-locked (Yahoo spot
  lacks funding rates). Falsification tally remains 64/64 NOT SUPPORTED; no
  V65; `QUANT_ALLOW_HELDOUT` unset.
- §18 documented provenance gap (`resolution_floor/` skill copies not
  reproducing at HEAD; 187 differing leaves) remains open and was not touched.

## Approaches already failed / avoided (do not repeat unchanged)

- Re-running the intact ETF suite expecting 5/5 or a fabricated Carry pass: the
  stub is now correctly NOT IMPLEMENTED; the suite is intentionally 4/5.
- Mutating the last date of the full benchmark series (2024-12-31) to test the
  gate: it lies outside the 811-bar common window and silently passes. Mutate
  an in-window date or use the pure logic test.
- Assuming 292's 1561-bar intersection includes VRP: it does not; the
  four-class intersection is 811 bars.
- Re-opening the book-diagnostic/max_impact defect: code, tests, and the
  post-fix experiment doc show it is fixed.
- Re-opening §8.5 crypto funding rates or authoring V65: rejected by
  chronology/chain protocol.

## One precise next task

**Wire the new ETF parity gate into the documented ETF verification path and
add an end-to-end CLI regression test.**

1. Add the gate to the ETF verification commands in `ETF_FALSIFICATION.md` (and
   any `FALSIFICATION_CHAIN*` section that documents the ETF suite), recording
   the 811-bar common window and the 0.314508 common-window benchmark return.
2. Add `skills/quantitative-backtesting/tests/test_etf_parity_gate_cli.py` that
   runs the gate as a subprocess (or imports and calls `main`) and asserts:
   - intact gate exit 0 and stdout contains `common-window benchmark parity holds`;
   - with an in-window `1e-9` benchmark perturbation injected via a test hook
     (or a temporary monkeypatched copy), exit 1 and a full-precision
     `differ by` FAIL line.
3. Run the new CLI test, the 13 logic tests, the ETF carry test, and the
   common-window/artifact/book-diagnostic regressions; confirm the gate still
   exits 0 intact.
4. Do not change class verdicts, thresholds, fixtures, pins, or `QUANT_ALLOW_HELDOUT`
   behavior; do not implement the carry strategy; do not author V65.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no
V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/
fixtures, or change CLI defaults; tally 64/64; no commits unless explicitly
asked; real data only for evaluations.

(End of file)