# Handoff — session 424 (latest): verify impact sensitivity, fix cost-summary determinism, hand off joint grid

- The session 423 task (pre-registered 2026 impact-coefficient sensitivity) had already been executed and committed by an intervening agent (`5cd3ec9`, `9462a61`). This session verified it: re-ran the runner twice (exit 0, record/summary byte-identical; record SHA `6c100151...`, summary SHA `9847f790...`), and ran the cost+impact guards (21 passed; broader 2026 set 33 passed before the whitespace fix).
- Fixed a real determinism defect in `run_2026_oos_cost_sensitivity.py` lines 417-418: the runner emitted trailing spaces in the summary header, so rerunning rewrote a tracked summary and failed `sha256sum -c` vs the committed copy. Removed the spaces, regenerated, and confirmed the summary now matches HEAD (`acddaa96...`); two consecutive reruns are byte-identical. This 2-line runner edit is uncommitted (no commit authorization). No verdicts, thresholds, pins, fixtures, or results were changed.
- Full detail and the precise next task: `HANDOFF_SESSION_424.md`.
- Status: 2026 primary still `NOT SUPPORTED` on criterion 3 (DAR 0.2597 < 0.5); cost and impact sweeps both show C3 failing at every level; the joint (50x cost, 0.5 impact) corner has never been run. Standing blockers unchanged (carry offline, held-out gated, resolution_floor bisect not runnable in shallow clone, full 2781 gate ~2h deferred, 64/64 falsifications closed).

# Handoff — session 423: pre-registered 2026 OOS cost-sensitivity of the fixed SMA-crossover rule

## What changed

Additive only; no tracked file was modified. New untracked deliverables:

- `PREREGISTRATION_2026_OOS_COST_SENSITIVITY.md` — pre-registration frozen before any analysis: one cost-sensitivity study on the committed 2026 OOS panel, fixed ladder (1x..50x the advertised 3 bps round trip, commission:slippage 2:1), fixed rule/split/impact/benchmarks, four pre-registered decision rules (P1 reproduction, P2 cost-robustness through 25x, P3 first C1/C2 flip, P4 primary-record non-alteration).
- `run_2026_oos_cost_sensitivity.py` — non-destructive auditor/regenerator. Rebuilds the frozen panel/split once, runs `run_backtest.py` at each cost level, computes criteria 1-4 per level, asserts P1-P4 internally, writes nothing to `results/2026_oos/*`, and exits 0 whether P2 is SUPPORTED or FALSIFIED (exits 1 on invalid setup or P1 failure).
- `results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_record.json` — completed record (byte-deterministic across reruns).
- `results/2026_oos_cost_sensitivity/2026_oos_cost_sensitivity_summary.md` — human-readable table + P1-P4 statuses.
- `skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py` — 10-test guard (ladder matches preregistration, L1 reproduces committed primary within 1e-9, criterion/status consistency, P2/P3 flags recomputed from ladder, P4 SHA-256 of primary record, mutation proof, P1 drift detection, full `analyze()` re-run reproduces the committed record byte-for-byte).

Working tree: 4 new untracked paths, 0 modifications to tracked files. Nothing committed (no commit authorization given).

## What was actually verified (evidence)

**Result (single pair, 2026 OOS test slice, impact 0.1, 2 benchmarks):**

| Level | Round trip | Sharpe | Total return | DAR | Capacity | Primary rule |
|---|---|---|---|---|---|---|
| L1 | 3 bp | 0.7959 | +16.75% | 0.2597 | $74,609,839 | NOT SUPPORTED |
| L5 | 15 bp | 0.7465 | +15.64% | 0.2437 | $74,609,839 | NOT SUPPORTED |
| L10 | 30 bp | 0.6845 | +14.26% | 0.2245 | $74,609,839 | NOT SUPPORTED |
| L25 | 75 bp | 0.4974 | +10.20% | 0.1730 | $74,609,839 | NOT SUPPORTED |
| L50 | 150 bp | 0.1873 | +3.72% | 0.1078 | $74,609,839 | NOT SUPPORTED |

- P1 Reproduction: **SUPPORTED** — L1 matches the committed primary record exactly (`sha256 bed6484c...`), verdict `NOT SUPPORTED`, criterion names match.
- P2 Cost-robustness through 25x: **SUPPORTED** — criteria statuses identical at L1/L5/L10/L25 (C1 PASS, C2 PASS, C3 FAIL, C4 PASS at every level).
- P3 First C1/C2 flip: **not reached within 50x** (150 bp round trip still net positive: Sharpe 0.1873, return +3.72%).
- P4 Primary record unmodified: **SUPPORTED** (SHA-256 verified before and after the run).
- Capacity is invariant to commission/slippage at every level (ADV/impact model), as pre-registered.
- **Conclusion recorded:** costs up to 50x are not the binding constraint on the 2026 verdict; the binding constraint is criterion 3 (multiple-benchmark deflated-alpha underpowering: DAR 0.2597 < 0.5, p=0.7403, min detectable alpha 0.4070 vs observed 0.0086), already documented for the primary. Not a profitability claim.

**Verification:**
- New guard: **10 passed** (`test_2026_oos_cost_sensitivity.py`, incl. full `analyze()` re-run reproduces the committed record).
- Four-guard set + regression guards + 2026 OOS guard + new guard: **70 passed** in 46.10s (36 + 24 + 10).
- `python -m py_compile` on runner and guard: OK.
- `git diff --check`: exit 0. `git status --short`: only the 4 new untracked paths.
- Determinism: rerunning `run_2026_oos_cost_sensitivity.py` produced byte-identical record and summary (SHA-256 `455bef2f...`).
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1).

## What remains unresolved

- Commit pending: the 4 new paths are untracked; no commit was made per standing constraint (commit only if explicitly authorized).
- Standing blockers unchanged: carry data-blocked offline (no `annualized_carry`; momentum fallback invalid, not a task to re-run); held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED verdict); resolution_floor bisect not runnable in the shallow clone; full 2781-test gate (~2h) deferred, not re-run; no V65/V66; falsification tally 64/64 NOT SUPPORTED.
- 2026 primary remains `NOT SUPPORTED` on criterion 3; total-return variant already completed (session 421) and also NOT SUPPORTED on criterion 3.
- Nothing in this session changes any committed verdict, threshold, pin, fixture, or CLI default.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited (weakens validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited; nothing was tuned here.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker, not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.

## One precise next task (next agent)

**Pre-register and run an impact-coefficient (liquidity/market-impact) sensitivity for the same 2026 SMA rule.** This session showed costs (commission/slippage up to 150 bp round trip) are not the binding constraint; the other side of trading-cost realism is market impact, which moves both net returns and the capacity estimate (C4). Bounded work:

1. Author `PREREGISTRATION_2026_OOS_IMPACT_SENSITIVITY.md` frozen before any run: fixed panel/split/rule/costs (advertised 3 bp round trip), impact ladder (e.g. 0.05 / 0.1 / 0.2 / 0.5), criteria 1-4 computed per level, decision rules analogous to P1-P4 (reproduction at 0.1 equals primary; status C1-C4 unchanged at each level vs. 0.1; first C1/C2 flip level; primary record unmodified; capacity scales as expected with impact).
2. Extend `run_2026_oos_cost_sensitivity.py` (new flag or new script `run_2026_oos_impact_sensitivity.py`) reusing the same panel/split helper and `_run_level`, writing only to `results/2026_oos_impact_sensitivity/*`, never touching `results/2026_oos/*`.
3. Add a 10-test guard mirroring `test_2026_oos_cost_sensitivity.py`, run it, confirm byte-determinism, confirm `git diff --check` exit 0 and tracked files unmodified.

Evidence/constraints: reuse this session's panel/split code (`run_2026_oos._build_panels`, `_fractions_for_boundaries`, `_verify_snapshot_hashes`, `_verify_committed_fixtures`) and the pinned primary metrics. Offline/committed fixtures only; no new data; no commit unless explicitly authorized; no weakening of validation; P2/P3 outcomes are results, not errors — a falsified robustness claim is recorded as FALSIFIED, not suppressed.

Verification commands (for this session's work):
```
/tmp/quant_venv/bin/python run_2026_oos_cost_sensitivity.py          # P1 SUPPORTED, P2 SUPPORTED, P3 none, P4 True
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2026_oos_cost_sensitivity.py -q -p no:cacheprovider --tb=short   # 10 passed
git diff --check; git status --short                                  # exit 0; only 4 new untracked paths
```