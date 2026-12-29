# Handoff — 2025 held-out evaluation of the fixed SMA rule executed (QUANT_ALLOW_HELDOUT=1)

## What changed

Additive only; no tracked file was modified. Five new untracked paths:

- `PREREGISTRATION_2025_HELDOUT_SMA_CROSSOVER.md` — pre-registration frozen before any run: fixed SMA-crossover rule (10/30, long-only, price returns), 2 bps commission + 1 bp slippage, impact 0.1, initial capital 100,000, benchmarks AAPL + MSFT, committed 2020-2025 fixtures only (SHA-256 pinned), date-defined split train 2020-01-02..2023-12-29 (1006) / validation 2024-01-02..2024-12-31 (252) / test 2025-01-02..2025-12-30 (249), criteria C1-C4 (conjunction), no parameter search, gated by `QUANT_ALLOW_HELDOUT=1`.
- `run_2025_heldout_sma.py` — non-destructive auditor/regenerator. Verifies committed fixture hashes and the pinned SHA-256 of the 2026 primary record plus both top-2 held-out artifacts (fail closed), builds the 2020-2025 panel, realizes the exact date boundaries, runs `run_hypothesis_test` with `include_walk_forward=False`, recomputes C1-C4 independently and asserts engine flags agree, writes only `results/2025_heldout_sma/{record,summary}.md` (deterministic, no wall-clock fields), exits 0 on any verdict and 1 on invalid setup/P1 failure. Without `QUANT_ALLOW_HELDOUT=1` it prints a GATED message and exits 0.
- `results/2025_heldout_sma/2025_heldout_sma_record.json` — completed record (byte-deterministic across reruns).
- `results/2025_heldout_sma/2025_heldout_sma_summary.md` — human-readable table + integrity pins.
- `skills/quantitative-backtesting/tests/test_2025_heldout_sma_guard.py` — 26-test ungated guard (record shape, method/split/fixtures pinned, verdict = conjunction of C1-C4, C3 is the binding failure, recompute-vs-engine consistency, mutation proofs, baseline pins match actual files, no nondeterministic keys, summary is deterministic render of record, CLI gated).
- `skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py` — gated reproduction test (skip without the override): fresh run matches committed artifacts byte-for-byte, two fresh runs byte-identical, engine received only 2020-2025 panels (1507 rows, no 2026 dates), committed record remains NOT SUPPORTED with C3 binding, baseline pins hold.

Working tree: 5 new untracked paths, 0 modifications to tracked files. Nothing committed (no commit authorization given).

## What was actually verified (evidence)

**Result (single pair, 2025 OOS test slice, 2 benchmarks, fixed rule):**
- C1 oos_sharpe_gt_zero: PASS (Sharpe 0.2026190391091518)
- C2 oos_total_return_positive: PASS (total return 0.04064942019758555 vs benchmark 0.11953272808369286)
- C3 deflated_alpha_ratio_gt_threshold: FAIL (DAR 0.453974025901309 < 0.5; p=0.546025974098691; 2 benchmarks, 248 obs; min detectable alpha 0.2558 vs observed annualized alpha 0.0043)
- C4 capacity_gt_initial_capital: PASS (capacity 58,073,701.97 > 100,000)
- Verdict: **NOT SUPPORTED** (criterion 3 remains binding; not a profitability claim).

**Verification:**
- Ungated guard `test_2025_heldout_sma_guard.py`: **26 passed**.
- Gated reproduction `test_2025_heldout_sma_reproduction.py` with `QUANT_ALLOW_HELDOUT=1`: **5 passed**.
- Combined run of new guards plus `test_2026_oos_sma_crossover.py`, `test_heldout_durable_verdicts_guard.py`, `test_2026_oos_joint_cost_impact.py`: **58 passed** in 46.22s.
- Determinism: two consecutive fresh runs produced byte-identical record (SHA `8148f11a2bd5b040df67ce23a4e5a03133329d4e3a318e89436af642d003672d`) and summary (SHA `491e53bc1af03d41c72865185bdd0456abd73693ecf715dff348c29ea6e763c3`), equal to the committed artifacts.
- Prior baselines unchanged (SHA-256):
  - primary `results/2026_oos/2026_oos_record.json`: `bed6484c8ae4546dc36f63648d46c119c2b463117250a598d16f5ef21d34475b`
  - top-2 held-out dual momentum: `f351f019dfd31b6efbf421bed04dbf713b415a1d0aabaeb429383f40d22958c0`
  - top-2 held-out z-score mean reversion: `4eb07703dc6ae01fece6441444eabea3b8ee9804f1d8cfed61a5f46c17419acf`
- `python -m py_compile run_2025_heldout_sma.py`: OK. `git diff --check`: exit 0. `git status --short`: only the 5 new untracked paths.
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1).

**Conclusion:** The fixed SMA rule is NOT SUPPORTED out-of-sample on 2025; criterion 3 (DAR > 0.5) is the binding constraint and remains underpowered at n=248 (min detectable alpha 25.6% vs observed 0.43%). No committed verdict, threshold, pin, fixture, or CLI default was changed.

## What remains unresolved

- Commit pending: the 5 new paths are untracked; no commit was made per standing constraint (commit only if explicitly authorized).
- Standing blockers unchanged: carry data-blocked offline (no `annualized_carry`; momentum fallback invalid); full 2781-test gate (~2h) deferred, not re-run; resolution_floor bisect not runnable in the shallow clone; falsification tally 64/64 NOT SUPPORTED.
- No further held-out work is warranted without a training-window SUPPORTED verdict (the fixed-SMA training window remains NOT SUPPORTED on C3, mirroring the 2026 primary).

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked (no `annualized_carry` in committed fixtures).
- Editing held-out metrics/thresholds/grids/JSON artifacts — prohibited (weakens validation).
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT — prohibited; nothing was tuned here.
- Re-running the full 2781-test gate unchanged — ~2h deterministic blocker, not a session task.
- Re-opening closed falsifications (64/64) — closed; not reopened.
- Treating the 2025 fixed-SMA result as independent of the 2026 protocol — 2025 lies inside the 2026 validation window; no parameters were selected there, but the windows share study history; stated as a limitation, not treated as a fresh independent replication.

## One precise next task (next agent)

**Close out this line of held-out work:** commit the 5 new untracked paths only if explicitly authorized (message such as "Add pre-registered 2025 held-out evaluation of fixed SMA rule"), then re-run the ungated guard `test_2025_heldout_sma_guard.py` (expect 26 passed) plus the gated reproduction under `QUANT_ALLOW_HELDOUT=1` (expect 5 passed), confirm `git diff --check` exit 0 and that the prior records (`results/2026_oos/*`, cost/impact/joint sensitivity records, top-2 held-out artifacts) are byte-identical to their committed SHAs listed above. If not authorized, leave the working tree as-is. No further held-out evaluation should be started unless a training-window SUPPORTED verdict first appears.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2025_heldout_sma_guard.py -q -p no:cacheprovider --tb=short   # 26 passed
QUANT_ALLOW_HELDOUT=1 /tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_2025_heldout_sma_reproduction.py -q -p no:cacheprovider --tb=short   # 5 passed
git diff --check; git status --short   # exit 0; only the 5 new untracked paths
```