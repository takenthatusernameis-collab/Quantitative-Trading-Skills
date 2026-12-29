# Handoff — session 427: pre-registered 2026 OOS multiplicity diagnostic executed; promised guard added

## What changed

Additive only; no tracked file was modified. Four new untracked paths:

- `results/2026_oos_multiplicity_diagnostic/2026_oos_multiplicity_diagnostic_record.json`
  — completed record (byte-deterministic across reruns). Executed the runner that was
  committed in `b995c72` together with its pre-registration; the pre-registration's
  §5 outputs and §7 guard had no result or test behind them.
- `results/2026_oos_multiplicity_diagnostic/2026_oos_multiplicity_diagnostic_summary.md`
  — human-readable decision table, N ladder, sensitivity corroboration, D1-D5 statuses.
- `skills/quantitative-backtesting/tests/test_2026_oos_multiplicity_diagnostic.py`
  — 24-test guard: record shape/decision, pinned input SHAs, recomputed ladder and
  analytic quantities from the record moments, C3-only-at-N=1 and crossing in (1,2),
  recomputed 31-run/28-unique/20-distinct sensitivity corroboration, decision/flag
  consistency, non-alteration hashes, fresh `analyze()` reproduction of the committed
  artifacts in a temp dir, two-run determinism, and tampering proofs.
- `HANDOFF_SESSION_427.md` — this handoff.

No committed verdict, threshold, pin, fixture, CLI default, or pre-registered
decision rule was changed. The runner's D5 flag is still hardcoded `True` in
`analyze()`; this handoff does not hide that — the guard independently proves the
D5 property by two fresh runs, but the runner itself does not self-test it. That
is noted as a minor runner-code limitation, not a result change.

Working tree: 2 new untracked files under `results/2026_oos_multiplicity_diagnostic/`
plus the new guard and this handoff. 0 modifications to tracked files. Nothing
committed (no commit authorization given).

## What was actually verified (evidence)

**Decision:** `ROBUSTNESS_SUPPORTED` — the C3 failure is robust to any multiplicity
adjustment with N >= 2 and is not an artifact of the pre-registered N = 2. The
primary 2026 verdict remains `NOT SUPPORTED`; this diagnostic does not re-vote.

| Variant | Primary DAR (N=2 cross-sectional) | Effective i.i.d. N | N crossing (DAR=0.5) | C3 PASS at N=1 | C3 FAIL for all N>=2 |
|---|---|---|---|---|---|
| price_only | 0.2597434247268515 | 1.2671912682684392 | 1.0009024652911105 | YES | YES |
| total_return | 0.25830879501770343 | 1.2731300169724473 | 1.0010030071083922 | YES | YES |

N ladder (i.i.d.-normal fallback DAR): N=1 is 0.5168985470912653 (price) /
0.5178135309411609 (total return) — the only PASS; N>=2 is below 0.5 at every
level, down to 0.0001234453004395 / 0.0001246020075702 at N=1000.

Sensitivity corroboration: 31 pre-registered 2026 runs (1 primary + 1 total-return
+ 5 cost + 4 impact + 20 joint), 28 unique configurations (3 duplicate anchors:
cost L1, impact I10, joint L1/I10), 20 distinct DAR values at double precision.
N=2 DAR range 0.10775974785998477 .. 0.2597486609088170; all < 0.5. Anchor
differences from primary are exactly 0.0.

**Pre-registered checks:** D1-D5 all PASS (`d1_input_integrity`,
`d2_estimator_validation`, `d3_multiplicity_robustness`, `d4_non_alteration`,
`d5_determinism`).

**Verification:**
- New guard: **24 passed** (`test_2026_oos_multiplicity_diagnostic.py`), including
  a fresh `analyze()` in a temp dir reproducing the committed record/summary
  byte-for-byte and two consecutive runs being byte-identical.
- Focused regression suite: **116 passed in 63.09s** — new guard (24), joint
  cost×impact (13), cost sensitivity (10), impact sensitivity (10), 2025 held-out
  SMA guard (26), 2025 gated reproduction (5), durable-verdicts guard (14), gated
  top-2 held-out evaluation (2), and `test_protocol_multiplicity.py` (22).
- Real-run determinism: two consecutive `run_2026_oos_multiplicity_diagnostic.py`
  invocations produced byte-identical record and summary:
  - record SHA-256 `613b5d234d52a5d4f2ec925033a4894a0b0407d07700a8ea9f4be9e67081545d`
  - summary SHA-256 `71132e0b410f81dbf0198e1f67678aa13999293b622aaa56172ec03695f597f6`
- Input records pinned and unchanged:
  - primary `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`
  - total-return `fcd9a0ad9e3d2583691467b91ffa4e215a1d61aa2d171dacc8475e00ea8fa7c3`
  - cost `455bef2fed464755a1ce1e97ed1eb84537b482e3218a11eddd56d1d4d926040f`
  - impact `6c10015187eb9a6c1cd54cbee8f15faca0632811d9282547bb32e2b2f902489e`
  - joint `ff2b7aa0e29e5e6efd93ee84889782af4bbda02235f7c7651446e3b1d3db5277`
- `python -m py_compile` on runner and guard: OK. `git diff --check`: exit 0.
- `git status --short`: only the 4 new untracked paths (result dir + guard + this
  handoff); no tracked modifications.
- The gated top-2 held-out evaluation was re-run and its durable artifacts stayed
  byte-identical (no drift), so the top-2 family verdicts are unchanged.
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4,
  pandas 3.11.1, scipy 1.18.1).

**Interpretation:** The C3 failure is not a stopping-rule artifact at N = 2. Even
the conservative i.i.d.-normal fallback crosses 0.5 only at N = 1 and fails for
every N >= 2; the full 2026 count (31 runs / 28 unique configurations) is far above
the crossing (~1.0009/1.0010). This strengthens the multiplicity interpretation of
the 2026 verdict without changing it. It is not a profitability claim and not a
SUPPORTED verdict.

**Limitations:** the i.i.d. fallback is a different estimator from the engine's
cross-sectional DAR; N = 1 is not the pre-registered protocol (reported only to
locate the crossing); the 31 runs include 3 duplicate anchors and 20 distinct DAR
values, not 31 independent strategies; price returns exclude dividends; single
pair, single ~1-year window; no generalization to other symbols/periods/return
bases. The runner's `d5_determinism` is an assertion, not a self-test; the guard
proves the property independently.

## What remains unresolved

- Commit pending: the 4 new untracked paths are uncommitted; no commit was made per
  standing constraint (commit only if explicitly authorized).
- Standing blockers unchanged: carry data-blocked offline (no `annualized_carry`;
  momentum fallback invalid, not a task to re-run); held-out 2025 SMA completed and
  NOT SUPPORTED on C3 (2025 is inside the 2026 validation window, so it is not a
  fresh independent replication); resolution_floor October provenance recovery not
  runnable in the shallow clone (bisect already identified `4d09a205` as the first
  metric-moving commit; the original 233-trial October configuration is absent from
  shallow history); full 2781-test gate (~2h) deferred, not re-run; no V65/V66;
  falsification tally 64/64 NOT SUPPORTED.
- The runner's D5 is hardcoded rather than self-tested; the guard proves determinism
  externally. Changing this would require regenerating the record and re-pinning
  SHAs, so it was left alone.
- The multiplicity diagnostic used the i.i.d. fallback, not the engine's
  cross-sectional DAR at N = 3. That estimator-level/benchmark-set question is the
  main remaining methodological gap.
- Nothing in this session changes any committed verdict, threshold, pin, fixture,
  or CLI default.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed
  fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited (weakens
  validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited;
  nothing was tuned here.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker, not a
  session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Treating single-axis sweeps as joint evidence — resolved by the 20-cell joint grid
  in an earlier session.
- Editing the new multiplicity artifacts or re-running with a modified ladder/
  estimator — would invalidate the frozen pre-registration; not done.
- Assuming the i.i.d. fallback equals the engine's cross-sectional estimator — it
  does not; the diagnostic is explicitly a conservative sensitivity.

## One precise next task (next agent)

**Pre-register and run a cross-sectional N = 3 benchmark DAR sensitivity for the
fixed 2026 SMA-crossover rule**, filling the estimator-level gap left by the i.i.d.
multiplicity diagnostic.

Bounded work, reusing the committed 2026 runner/panel helpers:

1. Author `PREREGISTRATION_2026_OOS_N3_BENCHMARK_DAR.md` frozen before any run.
   Freeze: same AAPL/MSFT panel, 2020-01-02..2026-12-24 (1754 rows),
   train/val/test 1006/501/247, `sma_crossover` 10/30, long-only, initial capital
   100,000, `--run-split test`, `--validate-point-in-time`, 3 bp round trip
   (2:1 commission:slippage), impact 0.1, and the committed 2026 fixtures with
   SHA-256 pins. Keep the traded universe and strategy definition identical
   (AAPL/MSFT). Add GOOGL **only** as a third benchmark for the engine's
   multiple-benchmark alpha/DAR calculation; do not silently change the traded
   universe or the strategy return series. Define the exact multi-benchmark alpha
   estimator call and the N=3 DAR formula before running. Decision rules D1-D5
   (input integrity, estimator validation against the N=2 primary, C3 status at
   N=3 vs N=2, primary-record non-alteration, determinism), writing only
   `results/2026_oos_n3_benchmark_sensitivity/*`.
2. Implement `run_2026_oos_n3_benchmark_dar.py` (or extend the multiplicity runner
   with an explicit N=3 cross-sectional path), computing C1-C4 per configuration and
   asserting the N=2 anchors reproduce the committed primary within 1e-9. Exit 0
   whether C3 remains FAIL or flips; exit 1 on INVALID/estimator/input failure.
3. Add a guard mirroring `test_2026_oos_multiplicity_diagnostic.py`: pinned N=3
   DAR/crossing, anchor reproduction, decision consistency, input SHAs, tampering
   proofs, and a fresh-run byte reproduction. Run it, confirm determinism, and
   confirm `git diff --check` / `git status --short` show only new untracked paths.

Evidence/constraints: offline/committed fixtures only; no new data; no commit
unless explicitly authorized; no weakening of validation; a C3 flip is a result,
not an error — record it honestly. If the N=3 cross-sectional estimator cannot be
implemented without changing the primary's methodology, stop and report the exact
blocker rather than substituting the i.i.d. fallback for the engine's estimator.

Verification commands (for this session's work):
```
/tmp/quant_venv/bin/python run_2026_oos_multiplicity_diagnostic.py   # ROBUSTNESS_SUPPORTED, exit 0
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_multiplicity_diagnostic.py -q -p no:cacheprovider --tb=short   # 24 passed
QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py -q -p no:cacheprovider --tb=short   # 5 passed
git diff --check; git status --short   # exit 0; only new untracked paths
```