# Handoff — session 421 (2026-12-27): add and verify the pre-registered 2026 total-return OOS study

## What changed

Additive only; no tracked file was modified. New artifacts:

- `skills/quantitative-backtesting/assets/example_data/real_market_data/2026_oos_total_return/AAPL.csv`
  and `MSFT.csv` — 1754 rows each, 2020-01-02..2026-12-24, total-return
  adjusted OHLCV (Yahoo `adj_close` applied to the committed price-only panel)
  plus a `raw_close` audit column. The date index is identical to the
  price-only 2026 OOS panel; Yahoo's extra 2025-12-31 bar is excluded.
- `.../2026_oos_total_return/PROVENANCE_2026_OOS_TOTAL_RETURN.json` — source,
  fetch time/parameters, construction, consistency checks, limitations,
  per-file rows/columns/date range/dividend-adjusted row counts/source hashes.
- `build_2026_oos_total_return.py` — non-destructive auditor/regenerator.
  Default: refetch from Yahoo, build in memory, compare to the committed CSVs,
  write nothing; exit 0 if all CSV hashes match, exit 2 with the max relative
  close difference if Yahoo revised `adj_close` (observed ~6e-7). `--write` is
  an explicit regeneration requiring re-pinning/review.
- `PREREGISTRATION_2026_OOS_TOTAL_RETURN.md` — separate pre-registration for
  the total-return basis (same fixed rule/split/costs/four criteria), explicitly
  not a modification or re-pooling of the price-only record.
- `run_2026_oos_total_return.py` — builds/validates both panels, verifies the
  date split, runs the fixed-rule primary test on the total-return panel, runs
  the same test on the raw panel for the raw-dollar capacity cross-check,
  asserts the two capacities are identical, runs the secondary walk-forward on
  the total-return series, and writes the record/summary. It also verifies the
  raw-price run reproduces the committed price-only record's non-capacity
  metrics/verdict exactly, proving the price-only path is unchanged.
- `results/2026_oos_total_return/2026_oos_total_return_record.json` and
  `..._summary.md` — the completed total-return record.
- `skills/quantitative-backtesting/tests/test_2026_oos_total_return.py` — 7-test
  guard (split boundaries, pinned metrics/verdict/criteria, raw-capacity
  cross-check, record/price-only immutability, dataset/raw-panel consistency,
  tamper detection, provenance hashes).

## What was actually verified

- Total-return guard: **7 passed** (13.19s).
- Four-guard set: **36 passed** (3.41s).
- Four regression guards + 2026 price-only guard: **24 passed** (44.33s).
- Benchmark-aware real-data tests: **6 passed** (9.76s).
- Root PIT/real-data tests: **16 passed** (72.30s).
- Focused total: **89 passed**.
- Runner determinism: rerunning `run_2026_oos_total_return.py` produced a
  semantically identical JSON record (all fields equal; no `generated_at` in the
  JSON).
- Build audit: `build_2026_oos_total_return.py` exits 2, reports AAPL/MSFT max
  relative close differences ~6.2e-7/~5.3e-7, and leaves the committed CSVs
  byte-identical (hashes re-verified `b83034f5...` / `5aef0c01...`).
- `python -m py_compile` on the new runner/build/guard: OK.
- `git diff --check`: exit 0. `git status --short`: only the six new untracked
  artifact paths above (no modifications to tracked files).
- Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4).

### Total-return result (pre-registered, NOT a tuning target)

Primary total-return 2026 OOS verdict: **NOT SUPPORTED**.

| Criterion | Result | Observed |
|---|---|---|
| `oos_sharpe_gt_zero` | PASS | 0.8092810294836369 |
| `oos_total_return_positive` | PASS | 0.1704979482024811 |
| `deflated_alpha_ratio_gt_threshold` | FAIL | 0.25830879501770343 (< 0.5) |
| `capacity_gt_initial_capital` | PASS | 74,609,839.14400864 (> 100,000) |

Deflated alpha: p=0.7416912049822966, alpha=0.00902185991605765,
n_observations=246, 2 benchmarks. Test resolution: min detectable annualized
alpha 0.40822826444004257 (40.82%) vs observed 0.90%; the engine's message
states the threshold exceeds the plausibility bound at this sample size, so the
outcome measures the sample, not the strategy. Secondary whole-sample
walk-forward (total return, in-window selection, secondary only): OOS Sharpe
-0.2589186194900959, total OOS return -0.10808783137720068, 37 periods.

The raw-price cross-check run reproduces the price-only record exactly:
Sharpe 0.7959094130553022, total return 0.1675257727571, deflated alpha ratio
0.2597434247268515, capacity 74,609,839.14400864, verdict NOT SUPPORTED. The
total-return and raw-price capacities are identical (74,609,839.14400864); the
point-in-time capacity reads the final 20-day ADV window, which is post-dividend
with adjustment factor 1.0.

## What remains unresolved

- The total-return primary is still **NOT SUPPORTED**, solely on criterion 3
  (deflated alpha ratio / underpowering), not on returns or Sharpe. This is a
  pre-registered falsification/result, not a regression.
- The price-only 2026 record remains NOT SUPPORTED and was not modified.
- Carry remains data-blocked offline (`annualized_carry` absent; momentum
  fallback invalid; documented as not re-runnable).
- Held-out 2024-12-31..2025-12-31 remains gated (`QUANT_ALLOW_HELDOUT` unset;
  no SUPPORTED verdict triggers it).
- V65/V66 not authored. Full 2781-test gate (~2h) not re-run (deferred, not
  evidence of failure). `resolution_floor` bisect still not runnable in the
  shallow clone.
- The build/audit script is network-dependent and intentionally exits 2 when
  Yahoo revises `adj_close` (~6e-7 observed); the committed hash-pinned snapshot
  is authoritative. Do not use `--write` without re-pinning hashes/record and
  review.
- No commit was made (not authorized). The worktree contains only the new
  untracked artifacts.

## Approaches already tried / failed (do not repeat)

- Assuming `build_2026_oos_total_return.py` is byte-reproducible across Yahoo
  fetches: it is not (adj_close revisions ~6e-7 relative on ~1160 rows). The
  script is now a non-destructive auditor; the committed snapshot wins.
- Using the adjusted close series for capacity without a raw-price
  cross-check: the values happened to match because the final ADV window is
  post-dividend, but the runner/guard now make the raw-basis cross-check
  explicit and assert equality rather than relying on that coincidence.
- Treating the total-return study as a modification/re-pool of the price-only
  record: rejected; it is a separate pre-registered specification, and the
  price-only record is read-only reference.
- Including Yahoo's extra 2025-12-31 bar: rejected for this study to keep the
  same 1754-date index/split as the price-only study; the build script documents
  the exclusion.
- Tuning thresholds/grids/pins or re-opening closed falsifications (64/64) to
  force SUPPORT: prohibited and not done.

## One precise next task (next agent)

If commit authorization is available: make **one normal commit** (descriptive
message, no amend/rebase, leave `232aa04`/`681a56e` history intact) containing
the six new artifacts, then re-run the 89-test focused set and
`git diff --check`. If commit is not authorized: leave the worktree uncommitted,
re-run the 7-test total-return guard, and report the uncommitted state.

Do not start a new study until the commit/state question is resolved. The next
bounded research option — a new pre-registration for a total-return test on a
second pair/period or a longer OOS window — requires its own pre-registration,
real data, and authorization; it must not tune thresholds/grids/pins, reopen
closed falsifications, or fold into either existing primary verdict.

## Verification commands

```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_2026_oos_total_return.py \
  -q -p no:cacheprovider --tb=short
# 7 passed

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
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short
# 24 passed

/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_aapl.py \
  skills/quantitative-backtesting/tests/test_simple_momentum_benchmark_aware_real_triple_aapl_msft_googl.py \
  -q -p no:cacheprovider --tb=short
# 6 passed

/tmp/quant_venv/bin/python -m pytest \
  test_root_scripts_pit_bias_controls.py \
  test_root_simple_momentum_real_aapl.py \
  test_root_simple_momentum_real_googl.py \
  test_root_simple_momentum_real_msft.py \
  -q -p no:cacheprovider --tb=short
# 16 passed

/tmp/quant_venv/bin/python run_2026_oos_total_return.py   # deterministic; NOT SUPPORTED
/tmp/quant_venv/bin/python build_2026_oos_total_return.py # exit 2 on Yahoo revision; no writes
git diff --check                                          # exit 0
git status --short                                       # only new untracked artifacts
```