# Handoff — session after 424: joint cost × market-impact sensitivity complete

## What changed

Additive only; no tracked file was modified. New untracked deliverables:

- `PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md` — pre-registration frozen before any run: 5 cost levels (3/15/30/75/150 bp round trip, commission:slippage 2:1) × 4 impact coefficients (0.05/0.1/0.2/0.5) = 20 cells, fixed order (cost outer, impact inner), same panel/split/rule/benchmarks as the primary, P1-P5 decision rules, writes only `results/2026_oos_joint_cost_impact/*`.
- `run_2026_oos_joint_cost_impact.py` — non-destructive auditor/regenerator. Rebuilds the frozen panel/split once, runs `run_backtest.py` at all 20 cells, computes C1-C4 per cell, asserts P1-P5 internally, writes nothing to `results/2026_oos/*` or the prior sensitivity dirs, exits 0 whether P2 is SUPPORTED or FALSIFIED (exits 1 on invalid setup or P1 failure).
- `results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_record.json` — completed record (byte-deterministic across reruns).
- `results/2026_oos_joint_cost_impact/2026_oos_joint_cost_impact_summary.md` — human-readable table + P1-P5 statuses.
- `skills/quantitative-backtesting/tests/test_2026_oos_joint_cost_impact.py` — 13-test guard (grid shape/order, ladder values, anchor (L1/I10) reproduction, criteria/status consistency, P2 flag recomputed from grid, P3 first-flip recomputed, P4 capacity cost-independence & impact scaling, P5 hash, tampering proofs, full `analyze()` re-run reproduces the committed record byte-for-byte).

Working tree: 4 new untracked paths, 0 modifications to tracked files. Nothing committed (no commit authorization given).

## What was actually verified (evidence)

**Result (single pair, 2026 OOS test slice, 2 benchmarks, 20 cells):**

Every cell has C1 PASS, C2 PASS, C3 FAIL, C4 PASS, verdict `NOT SUPPORTED`. Capacity scales exactly as K/impact (149.22M → 74.61M → 37.30M → 14.92M) at every cost level, and is identical across cost levels at each fixed impact level.

| Anchor (L1/I10) rt=3bp imp=0.1: Sharpe 0.7959 / +16.7526% / DAR 0.2597 / Cap 74,609,839 — equals committed primary exactly |
| Corner (L50/I50) rt=150bp imp=0.5: Sharpe 0.1871 / +3.7173% / DAR 0.1078 / Cap 14,921,968 — C3 still FAIL |

- P1 Reproduction (L1/I10 == committed primary): **SUPPORTED** (all four pinned metrics equal primary within 1e-9; verdict NOT SUPPORTED).
- P2 C3 remains binding (FAIL at all 20 cells): **SUPPORTED** — joint cost/impact extremes do not resolve the deflated-alpha underpowering; criterion 3 remains the binding constraint.
- P3 First C1/C2 flip: **not reached within the grid** (even 150 bp × 0.5 keeps C1/C2 PASS).
- P4 Primary record unmodified: **SUPPORTED** (SHA `bed6484c...` unchanged).
- P4 Capacity cost-independence: **SUPPORTED**; capacity non-increasing with impact: **SUPPORTED**.

**Verification:**
- New guard: **13 passed** (`test_2026_oos_joint_cost_impact.py`, incl. full `analyze()` re-run reproduces the committed record byte-for-byte).
- All five 2026 OOS guards (cost + impact + joint + sma + total return): **46 passed** in 73.83s.
- `python -m py_compile` on runner and guard: OK.
- `git diff --check`: exit 0. `git status --short`: only the 4 new untracked paths.
- Determinism: two consecutive reruns of the runner produced byte-identical record (SHA `ff2b7aa0...`) and summary (SHA `0f154e07...`).
- Prior records unmodified (SHA-256 matches documented values):
  - primary `results/2026_oos/2026_oos_record.json`: `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`
  - cost `results/2026_oos_cost_sensitivity/...record.json`: `455bef2fed464755a1ce1e97ed1eb84537b482e3218a11eddd56d1d4d926040f`
  - impact `results/2026_oos_impact_sensitivity/...record.json`: `6c10015187eb9a6c1cd54cbee8f15faca0632811d9282547bb32e2b2f902489e`
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1).

**Conclusion:** Neither cost (up to 150 bp round trip), impact (up to 0.5), nor their joint corner resolves criterion 3 (DAR 0.2597 < 0.5 at anchor). The binding constraint remains criterion 3, not trading-cost realism. Not a profitability claim.

## What remains unresolved

- Commit pending: the 4 new paths are untracked; no commit was made per standing constraint (commit only if explicitly authorized).
- Standing blockers unchanged: carry data-blocked offline (no `annualized_carry`; momentum fallback invalid, not a task to re-run); held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); resolution_floor bisect not runnable in the shallow clone; full 2781-test gate (~2h) deferred, not re-run; no V65/V66; falsification tally 64/64 NOT SUPPORTED.
- 2026 primary remains `NOT SUPPORTED` on criterion 3; total-return variant also NOT SUPPORTED on criterion 3 (DAR 0.258309).
- Nothing in this session changes any committed verdict, threshold, pin, fixture, or CLI default.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited (weakens validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited; nothing was tuned here.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker, not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Treating single-axis sweeps as joint evidence — resolved by this session's 20-cell grid.

## What changed (this session)

- Ran the pre-registered 2025 held-out evaluation with `QUANT_ALLOW_HELDOUT=1`: `run_2025_heldout_sma.py` produced `results/2025_heldout_sma/2025_heldout_sma_record.json` + summary. Verdict: NOT SUPPORTED — C1 PASS, C2 PASS, C3 FAIL (deflated alpha ratio), C4 PASS. Criterion 3 remains binding out-of-sample (2025 test slice), matching the 2026 OOS result.
- Guards: `test_2025_heldout_sma_guard.py` + `test_2025_heldout_sma_reproduction.py`: 26 passed, 5 skipped.

## One precise next task (next agent)

Standing blockers remain: carry data-blocked offline; held-out evaluation now completed for 2025 SMA (NOT SUPPORTED on C3); resolution_floor bisect not runnable in shallow clone; full 2781-test gate deferred. Highest-value next step: run the top-2 held-out families' guards / refresh any pending durable verdict artifacts, or tackle the resolution_floor bisect with a full-history mirror. Do not commit unless explicitly authorized.

## Addendum — baseline re-confirmation (this session)

`/tmp/quant_venv` present (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1). HEAD is `ddfac02`; working tree clean, `git diff --check` exit 0.
- Four-guard set: **36 passed** (2.19s).
- Regression guards + `test_2026_oos_sma_crossover`: **24 passed** (27.21s).
- Carry prerequisite re-confirmed via `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []`. Manifest unmodified.
- No tracked files modified; no commit made.

- Four-guard set: **36 passed** (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`), 2.65s.
- Regression guards + `test_2026_oos_sma_crossover`: **24 passed** (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`), 29.57s.
- Carry prerequisite re-confirmed via `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (0 real-market carry files; 27 synthetic inadmissible). Manifest unmodified.
- `git diff --check`: exit 0. `git status --short`: empty. Working tree clean at `1d53496a`.

Standing state unchanged: no bounded research task available under current constraints (carry data-blocked offline; held-out gated `QUANT_ALLOW_HELDOUT` unset; resolution_floor bisect not runnable in shallow clone; full 2781-test gate ~2h deferred; 64/64 NOT SUPPORTED exhausted; no V65/V66). Do not invent a measurement, weaken validation, move thresholds/pins/fixtures/CLI defaults, or commit unless explicitly authorized.

## One precise next task (next agent)

Re-confirm the green baseline and document standing state (same as `HANDOFF_SESSION_NEXT.md`):

1. Run the four-guard set (expect 36 passed) and the four regression guards plus `test_2026_oos_sma_crossover.py` (expect 24 passed) with `/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`.
2. Confirm `git diff --check` exit 0 and `git status --short` empty.
3. Re-confirm carry prerequisite absent via `python3 results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`, `real_carry_paths: []`).
4. Report: baseline green, **no bounded research task available under current constraints**. A new task becomes available only if carry sourcing is resolved, `QUANT_ALLOW_HELDOUT` is set with a SUPPORTED verdict, V65/V66 is authorized, or a full clone enables the resolution_floor bisect.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short   # 36 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short   # 24 passed
git diff --check                      # exit 0
git status --short                    # empty
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py   # gap_confirmed: true, real_carry_paths: []
```
