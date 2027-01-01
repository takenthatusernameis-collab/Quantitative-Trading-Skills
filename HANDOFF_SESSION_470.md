# Handoff — session 470 (pinned tail-window primary bounds, 2027-01-01)

## Task executed

Completed the pending bounded task from `HANDOFF_SESSION_469.md` item 3: add guard coverage that pins the five exact-zero primary lower bounds and the single non-zero lower bound (so a future regeneration flipping a verdict fails loudly), and verify the companion cold-warm artifact is the full-sample measurement rather than early-window wording. Kept all numeric results frozen.

## What changed

- Modified only `skills/quantitative-backtesting/tests/test_sma_warmup_paired_tail_window.py`:
  - Added `test_primary_paired_bounds_are_pinned`: pins the exact primary 12-bar `lower` and `upper` for all six protocols, `block_length == 12`, `n_valid == 10000`, and recomputes classification from the pinned bounds. Expected: five lower bounds exactly `0.0`; the single non-zero lower bound is `0.0007430675343634456` for `train12_test6_step6`, with upper `0.005013213435220706`.
  - Added `test_companion_is_full_sample_cold_warm`: asserts the tail JSON's companion is `WARMUP_SMA_PAIRED_COLD_WARM_BOOTSTRAP.json`, its preregistration is `PREREGISTRATION_SMA_WARMUP_PAIRED_COLD_WARM.md`, it is measurement-only, and every protocol has `window == "full"`.
- No committed JSON, script, threshold, pin, fixture, grid, CLI default, or verdict changed. No commit made (not requested).

## Verified (this session)

- `test_sma_warmup_paired_tail_window.py`: 6 passed (including both new tests).
- Full warmup bootstrap guard suite (cold-warm, early-window, tail-window, bootstrap CI, decomposition identity, flat-prefix sensitivity): **43 passed in 129.86 s**.
- Quick baseline guard set (committed JSON nondeterminism, heldout training precondition, heldout durable verdicts, benchmark alpha sign consistency): **36 passed in 2.83 s**.
- Regression + 2026 OOS set (commodity fold3 pin sensitivity, capacity normalization, capacity sensitivity, normalized book TSMOM, 2026 OOS SMA crossover): **24 passed in 28.51 s**.
- `git diff --check`: exit 0.
- Working tree: exactly one modified tracked file, the test file above. Committed tail JSON and source artifacts untouched.

## Result / standing state

- The committed tail-window primary bounds are exactly as pinned: five intervals are `INCONCLUSIVE` with a structural zero lower bound, and `train12_test6_step6` is the single `DISTINGUISHABLE_FROM_ZERO` interval with lower `0.0007430675343634456`, upper `0.005013213435220706`. The point difference for that protocol is `0.002617789582566976`.
- The companion cold-warm JSON is the full-sample paired measurement, not the early-window artifact; no early-window wording is present. Its per-protocol `window` is `full`.
- Standing verdicts unchanged: isolation `ISOLATION_SENSITIVE` (`overall_first_failure = c3_no_class_arm_would_support`); base capacity `NOT SUPPORTED`; 2026 OOS SMA crossover `NOT SUPPORTED` (deflated alpha ratio 0.2597 < 0.5); falsification tally 64/64 NOT SUPPORTED (recorded, not re-opened).
- Environment: `/tmp/quant_venv` (Python 3.14.4, numpy 2.6.0, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0); `/tmp` is ephemeral.

## Remaining unresolved / open items

1. No pre-registered power/minimum-effect analysis exists for the tail effect. The handoff already records that the 0.0006–0.0026 Sharpe point differences are far below any economically meaningful threshold, so the honest conclusion is "not economically meaningful" regardless of statistical classification. This remains the main open methodological gap.
2. Carry data is still blocked offline (no `annualized_carry` in committed fixtures); momentum fallback is invalid and must not be substituted.
3. Held-out 2024-12-31..2025-12-31 remains gated (`QUANT_ALLOW_HELDOUT` unset).
4. No V65/V66 authorization. The `resolution_floor` bisect appears complete per `RESOLUTION_FLOOR_DISPOSITION.md`; do not retry without new evidence.
5. The early-window paired bootstrap is structurally `INSUFFICIENT_DATA`; do not "fix" it by proxy-substituting or dropping the structural zeros.

## Approaches already failed / not repeated

- Re-running backtests or re-measuring full-sample isolation grids to seek a different label (violates pre-registration; unnecessary).
- Editing committed JSON, thresholds, grids, fixtures, engine, CLI defaults, or verdicts; committing without authorization.
- Re-running the `resolution_floor` bisect (appears complete).
- Re-opening closed falsifications (64/64).
- The first early-window measurement run produced spurious `9.27e16` Sharpes from a constant-excess denormal-std issue; fixed with explicit constancy checks. Do not reintroduce a `std == 0`-only degeneracy test.
- Treating the companion cold-warm JSON as early-window: it is full-sample; the new guard pins that.

## One precise next task (next agent)

1. If commit authorization is granted, commit only `skills/quantitative-backtesting/tests/test_sma_warmup_paired_tail_window.py` with a message such as `Pin tail-window primary bounds and companion full-sample provenance`; otherwise leave it uncommitted and report `git status --short`.
2. Re-run on the final tree:
   ```
   /tmp/quant_venv/bin/python -m pytest \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_cold_warm.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_early_window.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_paired_tail_window.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_bootstrap_ci.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_decomposition_identity.py \
     skills/quantitative-backtesting/tests/test_sma_warmup_flat_prefix_sensitivity.py \
     -q -p no:cacheprovider --tb=short   # expect 43 passed
   git diff --check   # exit 0
   ```
3. Next high-value bounded task (pre-register before running, change no numeric artifact/default/pin/verdict): add a **descriptive minimum-effect / power analysis** for the committed tail-window paired bootstrap, using the existing two-level within-period circular block scheme and the committed standard errors. State the smallest warm-minus-cold difference the 12-bar intervals could distinguish at 95% per protocol, note that the six protocols overlap/share data so these are not family-wise, and explicitly compare against a stated economically meaningful threshold (e.g. 0.005 Sharpe). Expected finding: the single non-zero interval is statistically distinguishable from zero but its CI still spans economically trivial differences; the five zero-lower-bound intervals are inconclusive. Report that as a finding, not a failure, and do not convert statistical distinguishability into profitability or robustness. Add a guard that pins the resulting analysis to a fresh computation if it becomes a committed artifact.
4. If none of the standing blockers lifts and no new pre-registered task is authorized, record the green baseline and standing constraints unchanged and stop; do not weaken validation or tune thresholds/pins/fixtures to force SUPPORTED.