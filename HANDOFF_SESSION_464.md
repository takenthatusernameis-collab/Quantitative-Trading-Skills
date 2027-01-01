# Handoff — session 464: 69-test focused set closed; pre-registered genuine-flat prefix sensitivity completed (2027-01-01)

## Task executed

Executed session 463's assigned verification task (run the 69-test focused set from
`HANDOFF_SESSION_461.md` to close the last verification gap) and its recommended
optional next step: a **pre-registered** sensitivity of the early-window negative
Sharpe to excluding the 9 genuine-flat warm bars (8 leading zero returns) in the
2022-07-02 test window. The pre-registration was written before the measurement
ran. No default, threshold, pin, fixture, grid, CLI default, or committed verdict
was changed; the committed `WARMUP_SMA_CROSSOVER_PERIODS.json` values were not
edited.

## What changed

New/modified files (all under `skills/quantitative-backtesting/`):

- `PREREGISTRATION_SMA_WARMUP_GENUINE_FLAT_SENSITIVITY.md` (new)
  - Pre-registers the affected-period rule, the `k`/date-preserving `W - k`
    split, the primary metric (protocol-level pooled early-window Sharpe), the
    `>= 0.25` material threshold, the `>= 0.10` sign-flip sub-rule, and the
    `INSUFFICIENT_DATA` case. Written before the run.
- `scripts/measure_sma_warmup_flat_prefix_sensitivity.py` (new)
  - Re-runs the 12 cold/warm walk-forward analyses, identifies warm periods with
    `zero_composition.genuine_flat_bars > 0`, drops their leading zero returns
    (`k`), and recomputes the decomposition with a date-preserving split at
    `W - k`. Emits original vs modified early/tail/full/cold-full/cold-tail
    metrics, per-period prefix details, deltas, classification, and series-level
    output when `include_series=True`.
- `WARMUP_SMA_WARMUP_FLAT_PREFIX_SENSITIVITY.json` (new)
  - Additive sensitivity artifact; does not edit the source warmup JSON.
- `tests/test_sma_warmup_flat_prefix_sensitivity.py` (new, 7 tests)
  - Pins committed JSON == fresh build, the exact affected-period set (three
    2022-07-02 windows, k=8, signal zeros=9, genuine=9, forced=0, W=48),
    the pre-registered classification, bar-count identities, unchanged tails,
    unchanged cumulative returns, and series-level `full == early + tail` with
    the modified tail exactly equal to the original tail.
- `WARMUP_SMA_CROSSOVER_ANALYSIS.md` (modified)
  - Added section 10 with the pre-registered sensitivity table, result, limits,
    and reproduction; the rest of the analysis is unchanged.

No tracked example-output artifact was modified (hash watcher before/after:
`NO_TRACKED_ARTIFACT_MUTATIONS`). No commit was made (no commit authorization).

## Result (what was actually measured)

The 9 genuine-flat warm signal bars occur in exactly three periods, all the
2022-07-02 window: train18 idx 1, train30 idx 0, train12_test6 idx 3, each with
9 signal-flat bars / 8 leading zero returns / W=48. All three classify
`FLAT_PREFIX_NOT_MATERIAL` under the pre-registered rule:

| Protocol | Early SR original → modified | Δ early SR | Full SR original → modified | Δ full SR | Early/full bars (orig/mod) | Dropped |
|---|---:|---:|---:|---:|---:|---:|
| train18_test12_step12 | -0.8584 → -0.8720 | -0.0136 | +0.0330 → +0.0342 | +0.0012 | 192/184, 995/987 | 8 |
| train30_test12_step12 | -1.8289 → -1.8760 | -0.0472 | +0.1819 → +0.1843 | +0.0024 | 144/136, 745/737 | 8 |
| train12_test6_step6 | -0.6001 → -0.6031 | -0.0030 | +0.2358 → +0.2375 | +0.0018 | 479/471, 1110/1102 | 8 |

The other three protocols have no genuine-flat warm prefix and are
`INSUFFICIENT_DATA`: train24 early SR -0.4455, train36 +0.0626,
train12_test12 +0.0162. The modified tail is identical in every protocol
(bar count and metrics); modified full/early cumulative returns are unchanged
because the dropped bars are zero returns; only the Sharpe normalization moves.
The early-window negative Sharpe is **not** materially driven by the genuine-flat
prefix: it survives and slightly deepens in all three affected protocols, and
the full-sample warm Sharpe improves by only +0.0012 to +0.0024, far below the
0.25 materiality threshold. This falsifies the specific artifact explanation for
those protocols; it does not explain the negative early Sharpe, nor does it test
train24 (no genuine-flat prefix) or other explanations (cold forced bars,
trading returns inside the early window, pooled mean/vol effects).

## What was actually verified (this session, not taken on prior reports)

1. **69-test focused set** (session 461's four files): **69 passed** in
   566.88 s; tracked example-artifact hashes unchanged; `git status` clean at
   the start (HEAD `f86b4d3`, session 463 committed).
2. **New sensitivity guard**: **7 passed** in 23.19 s; committed sensitivity JSON
   equals a fresh build; affected set/classification/identities pinned.
3. **Fast matrix + both warmup guards**: **218 passed** in 189.52 s
   (207 fast matrix + 4 decomposition guard + 7 sensitivity guard).
4. **Both warmup guards together**: **11 passed** in 34.26 s.
5. `python3 -m py_compile` clean on the new script/test;
   `git diff --check` exit 0; no tracked example-artifact mutations after the
   fast matrix; `git status --short` shows only the 6 intended paths
   (1 modified analysis doc, 1 modified HANDOFF.md, 4 new files).
6. Sensitivity JSON numbers cross-checked against the analysis doc table
   (all early/full Sharpes, bar counts, dropped prefixes, and classifications
   match).

## What remains unresolved

- **No commit** (no commit authorization). The six intended paths are
  uncommitted (including `HANDOFF.md`); `git status --short`/`git diff` are the handoff state.
- The broad ~2 h suite was not re-run with the new files. The changes are
  additive (new measurement/script/test/doc; no engine, threshold, grid,
  fixture, or committed verdict changes), and the focused set, fast matrix, and
  both warmup guards pass, but a broad run on the final tree is the remaining
  verification owed if the tree is committed or further modified.
- Standing blockers unchanged: carry data offline; held-out
  2024-12-31..2025-12-31 gated (`QUANT_ALLOW_HELDOUT` unset, no SUPPORTED
  verdict); V65/V66 not authorized; falsification chain 64/64 closed (do not
  reopen); `resolution_floor` bisect appears complete.
- The sensitivity is a single-prefix falsification test. It does not test
  train24 (no genuine-flat warm prefix) or other explanations of the
  early-window negative Sharpe. It is not a comprehensive attribution and not a
  profitability/robustness/production-readiness claim.
- Environment: system `python3` 3.14.4 / numpy 2.5.4 / pandas 3.1.1 /
  scipy 1.18.1 works; `/tmp/quant_venv` is gone.

## Approaches already failed / not repeated

- Re-running the ~2 h broad suite without a concrete new cause — not done; the
  focused set, fast matrix, and guards are sufficient for additive changes.
- Treating the 9 genuine-flat bars as the driver without a pre-registered rule —
  avoided; the pre-registration and the guard pin the rule and the committed
  classification.
- Changing `panel_warmup`, thresholds/pins/fixtures/CLI defaults, or reopening
  closed falsifications — prohibited and not done.
- Editing the committed `WARMUP_SMA_CROSSOVER_PERIODS.json` values — not done;
  the sensitivity is a separate additive artifact.
- Re-running the old broken `55fae64` `_zero_composition` state — not repeated.

## One precise next task (next agent)

1. Review `git status --short`, `git diff`, and `git diff --check` (exit 0). If
   commit authorization is granted, commit only the six intended files
   (including `HANDOFF.md`) with a
   message such as
   `Add pre-registered SMA genuine-flat prefix sensitivity and guard`;
   otherwise leave them uncommitted and report the exact diff. Do not commit
   unrelated files or revert the sensitivity JSON to hide a guard failure.
2. On the final tree, re-run the focused set and fast matrix if any tracked
   file is modified further:
   ```
   python3 -m pytest \
     skills/quantitative-backtesting/tests/test_examples_coverage.py \
     skills/quantitative-backtesting/tests/test_reproducible_backtest_example.py \
     skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_reproducible.py \
     skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_whole_artifact_determinism.py \
     -q -p no:cacheprovider --tb=short   # expect 69 passed
   ```
   plus the 22-file fast matrix from `HANDOFF_SESSION_459.md` plus
   `test_sma_warmup_decomposition_identity.py` and
   `test_sma_warmup_flat_prefix_sensitivity.py` (expect 218 passed).
3. If continuing research, the next high-value pre-registered task is a
   **block-bootstrap confidence interval for the early-window Sharpe per
   protocol** (and, secondarily, the full-sample warm Sharpe), with a decision
   rule: CI excludes 0 → statistically distinguishable from flat; CI includes
   0 → inconclusive. This directly tests the statistical-uncertainty limitation
   documented in analysis section 6, where the early window is 96-479 bars and
   the per-protocol deltas are not individually significant. Reuse the existing
   early-return series from a fresh in-memory build; add a pre-registration and
   a guard before running. Do not change the default, thresholds, pins,
   fixtures, or any verdict. If a bootstrap is judged too heavy, the fallback is
   a pre-registered boundary sensitivity (drop first/last early bar) and a
   report of the resulting Sharpe range, still without changing any verdict.