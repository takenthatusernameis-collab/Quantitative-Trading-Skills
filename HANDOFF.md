# Handoff

## Session 465 (latest — supersedes the tail below)

Added the 9-test guard that `HANDOFF_SESSION_464.md`/analysis section 11 claimed
but that was missing. No production code, committed JSON, preregistration, or
verdict was changed; the bootstrap measurement regenerates
`WARMUP_SMA_WARMUP_BOOTSTRAP_CI.json` byte-identically
(SHA-256 `eba9ce05220bad93321bb19b1f5afcd6b7c4fffde8a2d91824001344709f51c0`,
17.63 s). New guard **9 passed in 17.83 s**; adjacent decomposition + flat-prefix
guards **11 passed in 35.12 s** (20 total across the three files); `py_compile`
and `git diff --check` clean. The committed result: all 12 primary L=12 intervals
and all 24 sensitivity intervals include zero (`INCONCLUSIVE`), so no early or
full-sample warm Sharpe is resolved from flat at 95%. First guard run had two
test-authoring failures (float `2.500000000000002` percentile; line-wrapped
preregistration phrase), fixed by numeric tolerance/separate substrings, not by
weakening the guard. No commit (no authorization); the new test file is the only
untracked path. `/tmp/quant_venv` was recreated (numpy 2.6.0, pandas 3.1.2,
scipy 1.18.1, pytest 9.2.0); system python3 lacks numpy/pytest. Broad ~2 h suite
not re-run. See `HANDOFF_SESSION_465.md` for details and the next task.

### Session 464 (previous)

Executed session 463's verification task (69-test focused set: **69 passed** in
566.88 s, no tracked example-artifact mutations) and its recommended optional
next step: a **pre-registered** genuine-flat prefix sensitivity. Added
`PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md`,
`scripts/measure_sma_warmup_flat_prefix_sensitivity.py`,
`WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json`,
`tests/test_sma_warmup_flat_prefix_sensitivity.py` (7 tests), and section 10 of
`WARMUP_SMA_CROSSOVER_ANALYSIS.md`. Result: the 9 genuine-flat warm bars occur
in exactly three 2022-07-02 periods (train18 idx 1, train30 idx 0,
train12_test6 idx 3; 9 signal bars / 8 zero returns / W=48); all three classify
`FLAT_PREFIX_NOT_MATERIAL` (early-window Sharpe change -0.0136 / -0.0472 /
-0.0030; full-sample +0.0012 / +0.0024 / +0.0018, all below the pre-registered
0.25 threshold). The early-window negative Sharpe survives and slightly deepens;
the flat prefix is not a material driver for those protocols. train24, train36,
and train12_test12 have no genuine-flat prefix and are INSUFFICIENT_DATA.
Verified: fast matrix + both warmup guards **218 passed** in 189.52 s; both
warmup guards **11 passed** in 34.26 s; `git diff --check` 0; no tracked
example-artifact mutations; new files compile. No commit (no authorization);
broad ~2 h suite not re-run. See `HANDOFF_SESSION_464.md`.

### Session 463 (previous)
Executed session 462's optional next task: made the SMA warmup measurement
self-describing (explicit early/tail/alignment/zero-composition fields), fixed a
dangling `_zero_composition` call that left the script raising `NameError`,
regenerated the warmup JSON with additive fields only, and added a 4-test
decomposition-identity guard. Corrected the over-strong claim that pooled
cold_tail == warm_tail (they drift by up to -0.00144 return / -0.00262 Sharpe).
Verified: measurement ~11.9 s, 0 pre-existing JSON value differences, new guard
4 passed, fast matrix 211 passed, `git diff --check` 0. No commit.

## Session 462 (superseded)

Completed session 461's verification task and wrote the SMA crossover warmup
per-period analysis. `skills/quantitative-backtesting/WARMUP_SMA_CROSSOVER_ANALYSIS.md`
(untracked) documents that the entire warmup effect is the early window; the
cold/warm tails coincide (max abs diff ≤ 3e-4); `drop_only` is the cold tail
(= warm tail), so `drop_only_vs_warm_sharpe` is the early-window pooled
contribution; cold zeros include 49 forced-flat bars from the undefined 50-bar
slow SMA plus genuine flat bars. Verified: 69 focused tests passed with no
tracked example-artifact mutations; the measurement JSON regenerates
byte-identically (11.6 s); fast matrix 211 passed; `git diff --check` clean;
only the new analysis doc is untracked. Recommended next task: patch the
measurement script to emit explicit early/tail/alignment/zero-composition fields,
regenerate, add a decomposition guard, and re-run; do not flip defaults or change
verdicts. See `HANDOFF_SESSION_462.md`.

### Session 461 (previous)
Executed session 460's next task: stopped tracked example-output artifacts from being mutated by tests and refreshed the one stale committed JSON.
- `tests/test_examples_coverage.py`: full_pipeline + trading_costs runs now use `_run_example()` (scratch copy); guard extended to fail if tracked `example_output/`/`example_reproducible_output/` change.
- `tests/test_walk_forward.py`: its standalone costs run uses `_ec._run_example`.
- `tests/test_reproducible_backtest_example.py`: runs from a scratch copy and asserts generated metrics == committed metrics (no more timestamp dirt).
- Regenerated `example_output/trading_costs_robustness/trading_costs_sensitivity.json` (453 last-bit float lines; structure identical) so both determinism guards pass.
- Verified: 68 passed (examples_coverage + reproducible + 2 walk_forward re-exports, 8m22s); 4 passed (reproducible + 2 costs guards); hashes of 4 tracked artifacts unchanged by the examples suite; `git diff --check` 0; only 4 intended files modified, **uncommitted**.
- See `HANDOFF_SESSION_461.md` for details, failed approaches, and the next task.

## Verified
- Repo baseline clean (main, up to date at `05b0775`; working tree clean). HEAD now includes session 448's walk-forward cap-sweep help-text contract fix + new guard, committed as `05b0775` (session 449).
- This session's baseline re-confirmation (HEAD `05b0775`, `/tmp/quant_venv/bin/python` Python 3.14.4, numpy 2.5.4, pandas 3.1.1, scipy 1.18.1), independently re-verified this session (not taken on prior-session report):
  1. `skills/quantitative-backtesting/tests/test_data_loader.py`: **70/70 passed** (incl. `test_align_data_rejects_unknown_method`, `test_align_data_anchor_*`, inner/outer/left value fidelity, late-entry survivorship masking).
  2. `skills/quantitative-backtesting/tests/test_panel_cold_start_dilution.py`: **3/3 passed** (TSMOM/DMOM lookback=126 pinned ~50% cold-start dilution; CSMOM dilution below band).
  3. `skills/quantitative-backtesting/tests/test_panel_warmup_eliminates_cold_start_flat.py`: **OK** (cold-start leading flat > 0 per period; warm-start == 0.0 per period).
  4. `git diff --check`: exit 0; `git status --short`: empty.
  5. `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []` (78 real-market files, 0 with carry; 52 synthetic, 27 inadmissible with carry).
    - four-guard set: **36 passed** (2.39s);
    - regression guards + `test_2026_oos_sma_crossover`: **24 passed** (29.92s);
    - `test_data_loader.py`: **70/70 passed** (incl. `align_data` explicit-`anchor` tests);
    - `test_panel_cold_start_dilution.py`: **3/3 passed**;
    - `test_panel_warmup_eliminates_cold_start_flat.py`: **OK**.
    - `git diff --check`: exit 0; `git status --short`: empty.
    - `results/carry_data_gap_356/probe.py`: `gap_confirmed: true`, `real_carry_paths: []`.
- `skills/quantitative-backtesting/tests/test_data_loader.py`: **70/70 passed**, including `test_align_data_inner_outer_left_no_lookahead_value_fidelity` (inner/outer/left value fidelity — every observed value equals the source value at the same date; no look-ahead, no fabrication, no NaN padding on inner) and `test_align_data_outer_padding_masks_late_entry_survivorship_artifact`.
- The `align_data` explicit-`anchor` migration (rejects unknown methods, `anchor` defaults to first key by insertion order, invalid anchor raises) is committed in `b30575e`/`79f7831`; new tests `test_align_data_rejects_unknown_method`, `test_align_data_left_anchors_on_first_key`, `test_align_data_anchor_explicit_key`, `test_align_data_anchor_invalid_key_raises`, `test_align_data_anchor_migration_guard` all pass.
- Real-market panel guards pass: MSFT/GOOGL/AAPL load (1507 bars each, 2020-01-02 -> 2025-12-30, sorted, no duplicates/nulls); PIT controls clean; `adjustment_integrity_guard` passes; `detect_survivorship_bias` bias_score 0.0, all surviving; `load_multi_symbol` retains all 3 symbols with checksum + date-range provenance; fixtures cross-referenced.
- `test_panel_cold_start_dilution.py`: **3/3 passed** (TSMOM/DMOM lookback=126 pinned with ~50% cold-start dilution; CSMOM dilution below band).
- `test_panel_warmup_eliminates_cold_start_flat.py`: **OK** (cold-start leading flat > 0 per period; warm-start == 0.0 per period; warmup changes OOS record).
- Extended regression slice (outside standard baseline): `test_strategy_builder.py` + `test_performance.py` + `test_deflated_sharpe.py` **77 passed**; `test_root_debug_scripts.py` **2/2 passed**; `test_root_scripts_pit_bias_controls.py` **10/10 passed**; `test_examples_compile_guard.py` **46 passed**; `test_walk_forward.py` **271 passed** (6m59s). Zero failures, zero regressions.

## Changed
- `align_data` explicit-`anchor` migration committed in `b30575e`/`79f7831`; no tracked quant-file modified this session (this HANDOFF.md update is the control-marker only; working tree otherwise clean).

## The "late entry flagged under outer" sub-task: cannot hold as written
`detect_survivorship_bias` keys entry/exit on each symbol's index min/max. `align_data(method="outer")` reindexes the late symbol onto the global union index, so its padded index starts at the global start and entry is masked (bias_score 0.0 on the aligned frame). That behavior is deliberately pinned by `test_align_data_outer_padding_masks_late_entry_survivorship_artifact`: survivorship screening must run on the RAW panel before alignment, not re-screened on outer-aligned output. A test asserting late entry is flagged on the outer-aligned frame would contradict the implementation and the pinned guard; do not add it.

## Unresolved (standing constraints — no bounded research task available)
- Full test suite not run (time budget); targeted suites per change only.
- Carry data-blocked offline: no `annualized_carry` in committed fixtures; momentum fallback invalid (documented, not a task to re-run).
- Held-out 2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict to trigger it).
- resolution_floor bisect not runnable in the shallow clone; full ~2781-test gate (~2h) deferred.
- Falsification chain 64/64 NOT SUPPORTED; no V65/V66.
- Environment: system python3 lacks scipy; use `/tmp/quant_venv/bin/python` (numpy 2.5.4, pandas 3.1.1, scipy 1.18.1) for verification.

## Next task (next agent)
Re-confirm the green baseline and document standing state (no bounded research task available until one constraint lifts: carry sourcing resolved, `QUANT_ALLOW_HELDOUT` set with a SUPPORTED verdict, V65/V66 authorized, or full clone for resolution_floor bisect). See `HANDOFF_SESSION_436.md` for the full itemized verification list and next-task commands:

1. `/tmp/quant_venv/bin/python skills/quantitative-backtesting/tests/test_data_loader.py` — expect **70/70** passed.
2. `/tmp/quant_venv/bin/python skills/quantitative-backtesting/tests/test_panel_cold_start_dilution.py` — expect 3/3 passed.
3. `/tmp/quant_venv/bin/python skills/quantitative-backtesting/tests/test_panel_warmup_eliminates_cold_start_flat.py` — expect OK.
4. `git diff --check` exit 0; `git status --short` empty.
5. `/tmp/quant_venv/bin/python results/carry_data_gap_356/probe.py` — expect `gap_confirmed: true`, `real_carry_paths: []`.
6. Report: baseline green, extended regression slice verified (strategy_builder/performance/deflated_sharpe 77, root_debug 2/2, root_pit 10/10, examples_compile 46, walk_forward 271), **no bounded research task available under current constraints**. Do not commit unless explicitly authorized; do not weaken validation or tune thresholds/pins/fixtures to force SUPPORTED.
