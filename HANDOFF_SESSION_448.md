# Handoff — session 448: walk-forward cap-sweep help text aligned with fail-fast contract; new guard added

## What changed

- `skills/quantitative-backtesting/scripts/walk_forward.py`: the `--max-borrow-costs` /
  `--max-funding-costs` help strings on all five subparsers (walk-forward, optimize,
  monte-carlo, cpcv, out-of-sample) no longer advertise a working sweep
  ("overrides --max-borrow-cost when given ..."). They now match `run_backtest.py` and
  `SKILL.md`: "not implemented on this entry point. Use --max-borrow-cost for a single
  cap, or --borrow-costs to sweep the underlying cost." (10 lines: 5 subcommands × 2
  flags). Runtime behavior unchanged; the shared fail-fast in `main()` was already correct.
- New `skills/quantitative-backtesting/tests/test_walk_forward_cap_sweep_help_contract.py`
  (10 tests, parametrized over the five subcommands): asserts (a) `--help` says
  "not implemented" at least twice and no longer contains the old "overrides ... when given"
  phrasing, and (b) invoking with both plural flags exits 1 with "not implemented" and names
  both plural and singular alternatives.
- No results JSON, metric, threshold, grid, fixture, pin, or CLI default changed. No commit.
  HEAD is still `54a3d18` (`aacdee0` was the last real commit).

## What was actually verified

- New guard: **10 passed** in 0.55s (5 help + 5 runtime fail-fast).
- Existing plural-flag guard `test_cli_max_cost_sweep_flags_rejected_not_silent`: **1 passed**.
- Four-guard set: **36 passed** (2.89s).
- Regression guards + `test_2026_oos_sma_crossover`: **24 passed** (22.27s).
- Carry regression file `test_carry_strategy_requires_explicit_carry.py`: **12 passed** (0.53s).
- `compileall` on the changed script and the new test: ok. `git diff --check`: exit 0.
- Runtime fail-fast re-confirmed on all five subcommands via subprocess before/after the edit
  (all rc=1, "not implemented"); the edit is help text only, so runtime behavior is unchanged.
- `git diff` for `walk_forward.py` is exactly the 10 help-string lines; the new test is the
  only other working-tree addition.

## Why this task

`walk_forward.py --help` on every subcommand advertised the plural cap flags as working
("overrides --max-borrow-cost when given (e.g. ...)"), while the shared fail-fast rejects
them (rc=1). A researcher reading `--help` could believe a cap sweep would run. `run_backtest.py
--help` and `SKILL.md` already stated the correct contract, so the walk-forward help was stale.
Fixed to the same wording and added a guard so the help cannot drift back.

## What remains unresolved (standing constraints)

- Real-market carry data still absent offline (`real_carry_paths: []`); the ETF carry test stays
  DATA-BLOCKED. Do not fabricate.
- V70 execution not authorized (§4 ambiguity); V69 frozen.
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset).
- `resolution_floor` bisect terminal in this shallow clone.
- Falsification chain 64/64 NOT SUPPORTED; 2026 OOS SMA NOT SUPPORTED (DAR 0.2597 < 0.5).
- The new test file is NOT in the `results/gate_serial_384|443|445` manifests; it needs a fresh
  gate row (it is fast, 0.55s) before the next full-ledger claim.
- Known doc nit (not changed, unrelated): `test_walk_forward.py::test_cli_out_of_sample_max_borrow_and_funding_caps_both_apply`
  docstring says `estimate_capacity()` uses `if/elif`, but `walk_forward.py:4729-4732` uses two
  independent `if` blocks and the test passes with `cost_drag == 0.02`. Do not "fix" the code;
  optionally correct the docstring.

## Approaches already failed / avoided (do not repeat)

- Re-opening carry sourcing offline — blocked.
- Editing locked V69/V70 pre-registrations, runners, results JSONs, or guards — prohibited.
- Re-running V66–V69 with different seeds/estimators; re-opening the 64/64 falsification —
  prohibited/closed.
- Tuning thresholds/pins/fixtures/CLI defaults to force SUPPORT/nominal — prohibited.
- Changing the `panel_warmup` default or re-pinning without a separate pre-registration, full
  regression, and approval — prohibited.
- Re-running the full ~2781-test gate as a session task — ~2h deterministic blocker, not a
  session task.
- Treating handoff/doc-only commits as project progress — not done.

## One precise next task (next agent)

1. Review the uncommitted diff (10 help lines + new test file). If commit is authorized, commit
   with a message such as "Align walk-forward cap-sweep help text with fail-fast contract; add
   help/fail-fast guard". If not authorized, leave it uncommitted and preserve it.
2. Run the new guard and the two baseline sets, and record the new test in a fresh gate manifest
   row (e.g. `results/gate_serial_448/`) since it is not in 384/443/445:
   - `/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_walk_forward_cap_sweep_help_contract.py -q` → 10 passed.
   - four-guard set → 36 passed; regression set + `test_2026_oos_sma_crossover` → 24 passed.
3. Re-confirm `git diff --check` exit 0 and that the only changes are the 10 help lines + the new
   test (no results JSON/threshold/pin/grid edits).
4. Report: help-text contract fixed and guarded; baseline green; new test needs a ledger row.
   Unresolved constraints unchanged. Do not weaken validation, re-open closed falsifications, or
   tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.

Verification commands:
```
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_walk_forward_cap_sweep_help_contract.py \
  -q -p no:cacheprovider --tb=short                                   # 10 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_committed_json_artifacts_nondeterminism_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_training_precondition_guard.py \
  skills/quantitative-backtesting/tests/test_heldout_durable_verdicts_guard.py \
  skills/quantitative-backtesting/tests/test_benchmark_alpha_sign_consistency_guard.py \
  -q -p no:cacheprovider --tb=short                                   # 36 passed
/tmp/quant_venv/bin/python -m pytest \
  skills/quantitative-backtesting/tests/test_commodity_fold3_pin_sensitivity_strict_monotonic_guard.py \
  skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_capacity_sensitivity_normalized_regression.py \
  skills/quantitative-backtesting/tests/test_normalized_book_tsmom_artifacts_regression.py \
  skills/quantitative-backtesting/tests/test_2026_oos_sma_crossover.py \
  -q -p no:cacheprovider --tb=short                                   # 24 passed
git diff --check                      # exit 0
git status --short                    # 1 modified source + 1 untracked test
```

Do not commit unless explicitly authorized. Do not weaken validation, re-open closed
falsifications, or tune thresholds/pins/fixtures/CLI defaults to force SUPPORT.