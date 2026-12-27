# Handoff — session (current)

## What changed

Nothing in the repository. Working tree clean (`git diff --check` exit 0, `git status --short` empty). No code/metric/threshold/grid/fixture/CLI-default/JSON artifact change.

Environment provisioned outside the repo: `/tmp/quant_venv` (Python 3.14.4) with the scientific stack installed from `skills/quantitative-backtesting/requirements.txt` (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, pytest-xdist 3.8.0, pytest-timeout 2.4.0). A stray `numpy-*.whl` downloaded to the repo root during setup was removed; tree restored to clean.

## What was actually verified

- Four-guard set:
  `test_committed_json_artifacts_nondeterminism_guard.py`,
  `test_heldout_training_precondition_guard.py`,
  `test_heldout_durable_verdicts_guard.py`,
  `test_benchmark_alpha_sign_consistency_guard.py`
  → **36 passed in 3.43s** (`/tmp/quant_venv/bin/python -m pytest ... -q -p no:cacheprovider --tb=short`).
- Regression guards:
  `test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py`,
  `test_capacity_normalization_all_artifacts_regression.py`,
  `test_capacity_sensitivity_normalized_regression.py`,
  `test_normalized_book_tsmom_artifacts_regression.py`
  → **19 passed in 32.74s**.
- `git diff --check`: exit 0. `git status --short`: empty.
- Carry prerequisite re-confirmed via `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (real-market files with carry: 0; synthetic with carry: 27). Manifest left unmodified after probe run.

Interpreter: `/tmp/quant_venv/bin/python`.

## What remains unresolved

- No bounded research task available under current constraints. Every pre-registered direction (commodity TSMOM regime, sector-ETF CSMOM capacity, cross-asset borrow cost realism) is executed and pinned; falsification chain 64/64 NOT SUPPORTED; no V65/V66.
- Carry is data-blocked offline (`load_data` does not add `annualized_carry`; `CarryStrategy` falls back to a 12-month momentum proxy — methodologically invalid, documented as not a task to re-run).
- Held-out 2024-12-31..2025-12-31 never evaluated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists to trigger it).
- resolution_floor bisect not runnable in the shallow clone; full 2781-test gate (~2h) not re-run (deferred, not evidence of failure).

## Approaches already tried / failed (do not repeat)

- Re-opening carry sourcing: blocked (no `annualized_carry` in committed fixtures; momentum fallback invalid).
- Re-running the full gate unchanged: deferred ~2h deterministic blocker, not a session task.
- Editing held-out metrics/thresholds/grids/JSON artifacts: prohibited (weakens validation).

## One precise next task (next agent)

Re-confirm the green baseline and document standing state:

1. Run the four-guard set (expect 36 passed) and the four regression guards (expect 19 passed) using `/tmp/quant_venv/bin/python -m pytest` (commands above).
2. Confirm `git diff --check` exit 0 and `git status --short` empty.
3. Re-confirm carry prerequisite absent via `python3 results/carry_data_gap_356/probe.py` (expect `gap_confirmed: true`, `real_carry_paths: []`).
4. Report: baseline green, all pre-registered research complete, **no bounded research task available under current constraints** (offline/committed fixtures only; no carry sourcing; no held-out trigger; no V65/V66; resolution_floor bisect not runnable in shallow clone).

A new bounded research task becomes available only if one of these constraints lifts: carry sourcing resolved, `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, V65/V66 authorized, or a full clone for the resolution_floor bisect. Until then, do not invent a measurement, do not weaken validation, do not move thresholds/pins/fixtures/CLI defaults, and do not commit unless explicitly authorized.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short
# 36 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  -q -p no:cacheprovider --tb=short
# 19 passed

git diff --check   # exit 0
git status --short # empty
/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py  # gap_confirmed: true, real_carry_paths: []
```

---

## Session 417 update (2026-12-27)

Network is reachable (Yahoo responds), unlocking the conditional higher-value path.
A pre-registered 2026 out-of-sample test was run: fixed SMA 10/30 rule on AAPL vs
MSFT, train 2020-2023 / val 2024-2025 / test 2026, 2bp+1bp costs. Primary 2026
verdict: **NOT SUPPORTED** (criteria 1,2,4 PASS; criterion 3 FAIL — deflated
alpha ratio 0.2597 < 0.5, p=0.7403, 247 test obs, min detectable alpha 0.4070).
Secondary walk-forward: OOS Sharpe -0.2506 (whole sample, in-window selection).

Deliverables (all uncommitted): PREREGISTRATION_2026_OOS_SMA_CROSSOVER.md,
run_2026_oos.py, 2026 snapshot + provenance under .../real_market_data/2026_oos/,
backward-compatible date-split options in simple_momentum_hypothesis.py, guard
test_2026_oos_sma_crossover.py (5 passed), results/2026_oos/ record + summary.

Baseline: four-guard 36 passed, capacity 19 passed, 2026 guard 5 passed, real-data
root guards 12 passed, git diff --check exit 0. Carry still data-blocked; held-out
still gated; V65/V66 not authored; full 2781 gate deferred.

Next task: commit the uncommitted changes if explicitly authorized; otherwise
leave as-is and re-run the guards. Follow-ups (separate pre-registrations):
total-return 2026 variant, real carry provenance, longer OOS window to resolve
deflated-alpha underpowering. Do not tune to force SUPPORT.

---

## Session 418 update (2026-12-27)

Commit `5ce325f` had removed the date-split/walk-forward API and the record
builder from `simple_momentum_hypothesis.py`, breaking `run_2026_oos.py` and
3/5 2026 guard tests, and pointed `main()` at a nonexistent data path. Restored
the API (split fractions, `include_walk_forward`, CRITERIA #5,
`run_walk_forward_robustness`, `train_val_test_split`), fixed engine/benchmark
resolution, and restored `_build_record`/`main` with `--output-json`. Pinned the
2026 primary criterion names in its guard. Verified: 2026 guard 5 passed,
four-guard 36, benchmark-aware 6, capacity 19, root PIT/real-data 16; full
regeneration to /tmp matches the committed JSON except `generated_at` and one
additive `metrics.train_val_test_split` field. Fix is committed as `232aa04`
(blank message; cosmetic). 2026 remains NOT SUPPORTED. See HANDOFF_SESSION_418.md.

## Session 419 update (2026-12-27)

No source/artifact changes. Verified `232aa04` contains the 2026 OOS API/record
restoration and the fixed-criteria pin. Focused suite: 5 + 36 + 6 + 19 + 16 =
82 passed. Regeneration exits 0 and equals the committed default JSON
semantically excluding `generated_at` and the additive `train_val_test_split`
field (default/example data, NOT the 2026 OOS record). `git diff --check` exit
0; tree clean before this handoff. 2026 remains NOT SUPPORTED (pre-registered:
criteria 1/2/4 PASS, criterion 3 FAIL — underpowered, min detectable alpha
0.4070 vs observed alpha 0.0086). Carry still data-blocked; held-out still
gated; V65/V66 not authored; full gate deferred. Next: bounded total-return
variant only if real dividend provenance exists offline, else document and
stop; never tune thresholds/grids/pins to force SUPPORT. See
HANDOFF_SESSION_419.md.

## Session 420 update (2026-12-27)

Baseline re-confirmed, no changes made. Four-guard set: 36 passed (3.49s).
Four regression guards: 19 passed (32.72s). Carry probe `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (0 real files with carry; 27 synthetic). `git status --short` empty; `git diff --check` exit 0. Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4). Standing state unchanged: no bounded research task available under current constraints (offline/committed fixtures only; carry data-blocked; held-out gated; V65/V66 not authored; full 2781-test gate deferred). Do not invent a measurement, do not weaken validation, do not move thresholds/pins/fixtures/CLI defaults, do not commit unless explicitly authorized.

## Session 421 update (2026-12-27)

Added and verified a separate pre-registered 2026 total-return OOS study (additive only; no tracked file modified). New: total-return dataset (AAPL/MSFT, 1754 rows each, Yahoo `adj_close` applied to the price-only panel + `raw_close` audit column, provenance), non-destructive build/audit script, `PREREGISTRATION_2026_OOS_TOTAL_RETURN.md`, `run_2026_oos_total_return.py`, record/summary under `results/2026_oos_total_return/`, and a 7-test guard. Verified: 89 focused tests passed (7 new + 36 four-guard + 24 regressions/2026 + 6 benchmark-aware + 16 root PIT/real-data); runner deterministic (record semantically identical on rerun); build audit exits 2 on a Yahoo `adj_close` revision (~6e-7 max relative close difference) and leaves the committed snapshot byte-identical; `git diff --check` exit 0; worktree has only the new untracked artifacts. Total-return primary verdict: **NOT SUPPORTED** — criteria 1/2/4 PASS, criterion 3 FAIL (deflated alpha ratio 0.25830879501770343 < 0.5; p=0.7416912049822966; 246 obs; min detectable annualized alpha 0.4082 vs observed 0.00902; engine states the threshold exceeds the plausibility bound at this sample size). The raw-price cross-check run reproduces the price-only record exactly (Sharpe 0.7959094130553022, total return 0.1675257727571, DA ratio 0.2597434247268515, capacity 74,609,839.14400864, NOT SUPPORTED); total-return and raw capacities are identical (final 20-day ADV window is post-dividend, factor 1.0). Price-only record unchanged. Carry still data-blocked; held-out still gated; V65/V66 not authored; full 2781 gate deferred; no commit (not authorized). Next: if commit authorization is available, make one normal commit of the six new artifacts (no amend/rebase) and re-run the 89-test focused set; otherwise leave uncommitted, re-run the 7-test guard, and report the uncommitted state. Do not start a new study until that is resolved; any next research option needs its own pre-registration, real data, and authorization, with no threshold/grid/pin tuning and no reopening of closed falsifications. See HANDOFF_SESSION_421.md.

---

## Session 422 update (2026-12-27): baseline re-confirmation (this session)

Task: re-confirm the green baseline and document standing state (assigned via HANDOFF_SESSION_NEXT.md). No source/artifact/config changes made; working tree clean.

Verified:
- Four-guard set → **36 passed in 3.18s** (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`).
- Regression guards + 2026 OOS guard → **24 passed in 43.95s** (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`).
- `git diff --check`: exit 0. `git status --short`: empty. Commit `681a56e` is an ancestor of HEAD (`git merge-base --is-ancestor 681a56e HEAD` true). Branch `main` up to date with `origin/main`; `681a56e` local only, not pushed.
- Carry probe `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (0 real files with carry; 27 synthetic with carry).
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4, numpy 2.5.4, pandas 3.11.1, scipy 1.18.1).

## Session 423 update (2026-12-27): baseline re-confirmed; network now reachable

Task: re-confirm the green baseline and document standing state (assigned via HANDOFF_SESSION_NEXT.md / HANDOFF_SESSION_CURRENT.md). No source/artifact/config changes made; working tree clean.

Verified:
- Recreated `/tmp/quant_venv` (Python 3.14.4) from `skills/quantitative-backtesting/requirements.txt` (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1, matplotlib 3.11.2, pytest-xdist 3.8.0, pytest-timeout 2.4.0). Prior venv had been lost between sessions.
- Four-guard set → **36 passed in 3.28s** (`test_committed_json_artifacts_nondeterminism_guard`, `test_heldout_training_precondition_guard`, `test_heldout_durable_verdicts_guard`, `test_benchmark_alpha_sign_consistency_guard`).
- Regression guards + 2026 OOS guards → **31 passed in 55.48s** (`test_commodity_fold3_pin_sensitivity_strict_monotonic_guard`, `test_capacity_normalization_all_artifacts_regression`, `test_capacity_sensitivity_normalized_regression`, `test_normalized_book_tsmom_artifacts_regression`, `test_2026_oos_sma_crossover`, `test_2026_oos_total_return`).
- `git diff --check`: exit 0. `git status --short`: empty. Branch `main` up to date with `origin/main` at `f4b6d54`.
- Network reachability re-checked: `https://query1.finance.yahoo.com` responds (HTTP/2 429 rate-limited, i.e. reachable). This lifts the strict "offline/committed fixtures only" assumption carried in earlier sessions.

Standing state unchanged otherwise: baseline green, all pre-registered research complete, **no bounded research task available under current constraints** (carry still needs real provenance + pre-registration + authorization before any code change; held-out gated; V65/V66 not authored; full 2781-test gate deferred; resolution_floor bisect not runnable in shallow clone). Do not invent a measurement, do not weaken validation, do not move thresholds/pins/fixtures/CLI defaults, do not commit unless explicitly authorized. Do not start a new study until authorized; any next research option needs its own pre-registration, real data, and explicit commit authorization.

Interpreter: `/tmp/quant_venv/bin/python`.
