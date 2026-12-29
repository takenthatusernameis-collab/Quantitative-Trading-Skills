# Handoff — session 424: verify the 2026 impact sensitivity, fix cost-summary determinism, and hand off the joint cost × impact gap

## What changed

- **No new analysis run.** The task assigned by session 423 (the pre-registered
  2026 OOS impact-coefficient sensitivity) had already been executed and
  committed by an intervening agent: `5cd3ec9` added the preregistration,
  runner, record, summary, and guard; `9462a61` removed trailing spaces from
  the impact-summary template. This session verified that work and did not
  re-open or alter any committed verdict.
- **Fixed a real determinism defect** in `run_2026_oos_cost_sensitivity.py`
  (lines 417-418): the runner emitted two trailing spaces in the summary
  header, so re-running it rewrote a tracked summary file and failed
  `sha256sum -c` against the committed copy. Removed the trailing spaces,
  regenerated the summary, and confirmed the regenerated summary now matches
  the committed content byte-for-byte. This is a 2-line, reversible change to
  a tracked file; it is **uncommitted**.
- **New handoff:** this file. No results, verdicts, thresholds, pins, fixtures,
  or CLI defaults were changed.

## What was actually verified (evidence)

**Impact sensitivity (committed, `5cd3ec9` + `9462a61`)** — re-ran
`run_2026_oos_impact_sensitivity.py` twice; exit 0 both times; record and
summary byte-identical across reruns (record SHA `6c10015187eb9a6c1cd54cbee8f15faca0632811d9282547bb32e2b2f902489e`,
summary SHA `9847f79066f46a1f24e33c790fb8a0c28825e1bfdce90806dbe2b3f75e3b2228`).

| Level | Impact | Sharpe | Total return | DAR | Capacity | C1 | C2 | C3 | C4 | Rule |
|---|---|---|---|---|---|---|---|---|---|---|
| I05 | 0.05 | 0.795925 | 16.7529% | 0.259749 | 149,219,678 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I10 | 0.10 | 0.795909 | 16.7526% | 0.259743 | 74,609,839 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I20 | 0.20 | 0.795878 | 16.7519% | 0.259733 | 37,304,920 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |
| I50 | 0.50 | 0.795783 | 16.7497% | 0.259702 | 14,921,968 | PASS | PASS | FAIL | PASS | NOT SUPPORTED |

- P1 reproduction at I10: SUPPORTED — all four pinned metrics equal the
  primary exactly (relative tolerance 1e-9), criterion names match, verdict
  `NOT SUPPORTED`.
- P2 impact-robustness across 0.05..0.5: SUPPORTED — no C1-C4 status changes
  at I05/I20/I50 vs I10.
- P3 first C1/C2 flip: not reached within 0.5.
- P4 primary record unmodified: SUPPORTED (SHA `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`).
- Capacity is exactly non-increasing and scales as K/impact
  (149.22M → 74.61M → 37.30M → 14.92M); C3 (DAR > 0.5) fails at every level,
  so the binding constraint remains criterion 3, not impact.

**Cost sensitivity (committed earlier, re-verified)** — re-ran
`run_2026_oos_cost_sensitivity.py`; record SHA
`455bef2fed464755a1ce1e97ed1eb84537b482e3218a11eddd56d1d4d926040f`.
Ladder: L1 3bp Sharpe 0.795909 / +16.7526% / DAR 0.259743 / cap 74.61M;
L5 15bp 0.746503 / 15.6375% / 0.243706; L10 30bp 0.684471 / 14.2567% /
0.224512; L25 75bp 0.497376 / 10.2006% / 0.173011; L50 150bp 0.187255 /
3.7199% / 0.107781. C1 PASS, C2 PASS, C3 FAIL, C4 PASS at every level.
P1 SUPPORTED, P2 through 25x SUPPORTED, P3 none within 50x, P4 supported.

**Determinism after the fix** — two consecutive full reruns of the cost runner
produced identical record and summary hashes (`455bef2f...` and
`acddaa965b0452473f15e5b8a2b5a7675a78dad55fd97f04073b784be88762a0` before
and after), and the regenerated summary now matches HEAD (working tree shows
only the runner edit). `git diff --check` exit 0.

**Guards** — `test_2026_oos_cost_sensitivity.py` + `test_2026_oos_impact_sensitivity.py`:
21 passed after the fix. The broader 2026 set (adding
`test_2026_oos_sma_crossover.py` and `test_2026_oos_total_return.py`) was
33 passed before the fix; the fix is whitespace-only in the runner's summary
header, so it cannot affect those assertions.

## What remains unresolved

- **Joint cost × impact sensitivity has not been run.** Each prior sweep held
  the other factor at its advertised value: cost L50 used impact 0.1; impact
  I50 used 3 bp cost. The untested corner (150 bp round trip, impact 0.5) and
  any cost × impact interaction are gaps, not results.
- Commit pending: the 2-line cost-runner whitespace fix is uncommitted (no
  commit authorization given). The impact/cost analysis artifacts are already
  committed.
- Standing blockers unchanged: carry data-blocked offline (no
  `annualized_carry`; momentum fallback invalid, not a task to re-run);
  held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no
  SUPPORTED verdict); resolution_floor bisect not runnable in the shallow
  clone; full 2781-test gate (~2h) deferred, not re-run; no V65/V66;
  falsification tally 64/64 NOT SUPPORTED.
- The 2026 primary remains `NOT SUPPORTED` on criterion 3; the total-return
  variant is also NOT SUPPORTED on criterion 3 (DAR 0.258309).
- Nothing in this session changes any committed verdict, threshold, pin,
  fixture, or CLI default.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in
  committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited
  (weakens validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited;
  nothing was tuned here.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker,
  not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Treating the cost/impact sweeps as joint evidence — they were single-axis;
  the corner was never run, so that inference would be unsupported.

## One precise next task (next agent)

**Pre-register and run a joint cost × market-impact sensitivity on the
price-only 2026 OOS SMA-crossover test, filling the (50x cost, 0.5 impact)
corner and testing for interaction.**

Bounded work:

1. Author `PREREGISTRATION_2026_OOS_JOINT_COST_IMPACT.md` frozen before any
   run. Freeze: same panel/split/rule/benchmarks as the primary (AAPL vs MSFT,
   2020-01-02..2026-12-24, train/val/test 1006/501/247, `sma_crossover`
   10/30, long-only, initial capital 100,000, `--run-split test`,
   `--validate-point-in-time`, symbol label `SPY`); 5 cost levels
   (3/15/30/75/150 bp round trip, commission:slippage 2:1) × 4 impact
   coefficients (0.05/0.1/0.2/0.5) = 20 runs, fixed order, writing only to
   `results/2026_oos_joint_cost_impact/*`.
2. Implement `run_2026_oos_joint_cost_impact.py` reusing
   `run_2026_oos._build_panels`, `_fractions_for_boundaries`,
   `_verify_snapshot_hashes`, `_verify_committed_fixtures`, and
   `simple_momentum_hypothesis._scripts_dir()/run_backtest.py` (copy the
   `--benchmark` list-passing pattern from the cost runner; never pass
   `--benchmark` repeatedly). Compute C1-C4 per cell exactly as the existing
   scripts do. Write only `results/2026_oos_joint_cost_impact/`, never
   `results/2026_oos/*` or the cost/impact sensitivity dirs.
3. Pre-registered decision rules:
   - **P1 Reproduction:** cell (L1, I10) equals the committed primary within
     1e-9 on Sharpe/total return/DAR/capacity and has verdict `NOT SUPPORTED`;
     otherwise the run is invalid and no robustness claim is made.
   - **P2 C3 remains binding:** C3 (DAR > 0.5) FAIL at all 20 cells. If true,
     the claim "joint cost/impact extremes do not resolve the deflated-alpha
     underpowering" is SUPPORTED; if any cell flips C3, report the cell and
     call the claim FALSIFIED. The primary verdict stays `NOT SUPPORTED`
     either way.
   - **P3 Descriptive first C1/C2 flip:** smallest (cost multiple, impact)
     cell where C1 or C2 status changes vs (L1, I10), if any; otherwise
     `not reached within the grid`. This is a result, not a gate.
   - **P4 Cost-independence of capacity:** for each fixed impact level, the
     capacity value is identical across all 5 cost levels (within 1e-9), and
     capacity is non-increasing as impact rises. Report supported/contradicted
     descriptively; do not gate P1-P3 on it.
   - **P5 Non-alteration:** primary record SHA-256 unchanged at exit.
4. Add a guard mirroring
   `skills/quantitative-backtesting/tests/test_2026_oos_impact_sensitivity.py`
   (ladder shape/order, P1 reproduction, C3-consistency across all cells, P2
   recomputed from the grid, P3 first-flip recomputed, P4 capacity
   cost-independence, P5 hash, mutation proofs, full `analyze()` re-run
   reproduces the committed record byte-for-byte).
5. Run the guard, confirm byte-determinism over two reruns, confirm
   `git diff --check` exit 0 and that `results/2026_oos/*` and both prior
   sensitivity records are unmodified (compare SHA-256), then write the next
   handoff. Do not commit unless explicitly authorized.

Evidence/constraints: offline/committed fixtures only; no new data; no
weakening of validation; P2/P3 outcomes are results, not errors — a falsified
robustness claim is recorded as FALSIFIED, not suppressed. Runtime is roughly
20 engine invocations (the impact run did 4; cost did 5), so budget a few
minutes and reuse the existing helpers rather than adding dependencies.