# Handoff — Session 291 (2026-12-17): cost-cap bindiness + diagnostic defect

Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run
(`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists). No V65 authored.

## What changed

- Added `COST_CAP_BINDINESS_EXPERIMENT.md` (repo root): pre-registration, controlled
  fixed-parameter cap sweep, results, and a demonstrated diagnostic defect.
- No production code changes, no committed artifacts overwritten, no commits.
- Scratch outputs in `/tmp/fixedtrue_{5bps,0p1bps,0p05bps}` and the earlier confounded
  `/tmp/costcap_*` runs.

## What was actually verified (evidence)

1. Previous assigned regression, re-run from repo root with the pinned venv:
   `test_walk_forward_benchmark_common_window.py` + `test_committed_json_artifacts_strict.py`
   → **32 passed in 11.90s** (29 + 3). Focused rerun of the 29-test file → **29 passed in 10.71s**.
2. Controlled fixed-parameter runs (single combo `lookback=120`, `allow_short=true`,
   train12/test6/step6, book pricing, deflate, end 2025-07-02, impact coefficient 1.0):

   | max_impact | Total OOS return | OOS Sharpe | OOS vol | Capacity book | Max per-period gross book |
   |---|---|---|---|---|---|
   | 0.0005 (5 bps) | 0.0803614498 | 2.9046736061 | 0.1700677823 | 11,200,064.75 | 1.0 |
   | 0.00001 (0.1 bps) | 0.0798853403 | 2.9187142966 | 0.1681636129 | 11,200,064.75 | 1.0 |
   | 0.000005 (0.05 bps) | 0.0773770619 | 3.1353034890 | 0.1508878914 | 11,200,064.75 | 1.0 |

   All three exited 0. Return effect vs 5 bps: −0.0476 pp at 0.1 bps, −0.2984 pp at
   0.05 bps (monotonic, ≤ 0.30 pp). Sharpe is non-monotonic (vol falls faster than return).
3. Confound found and documented: `max_impact` is passed into **both** train and test return
   calculations used for per-period parameter selection (`walk_forward.py` loop,
   `_calculate_strategy_returns(..., max_impact=max_impact, ...)` for both). The first
   multi-grid 0.1 bps run produced +25.14 pp vs 5 bps, but `best_params_per_period` changed
   in periods 5–6 (lookback 60 / allow_short false; periods 7–8 were already 60/false); that is selection drift,
   not a cap benefit. The multi-grid sweep is therefore not a clean cap sensitivity.
4. Demonstrated defect: per-period `book_diagnostic.gross_book`, `net_exposure`,
   `gross_turnover`, and `capacity_book` are **identical across all three fixed caps**, while
   `reported_total_return` differs in several periods. Cause:
   `skills/quantitative-backtesting/scripts/walk_forward.py:5023` (`_window_book_diagnostic`)
   regenerates the **uncapped target book** via `strategy_target_weights(strategy, window_data)`
   and passes it to `compute_book_diagnostic`; it does not receive/apply `max_impact`. The
   execution path (`walk_forward.py:4058-4120`) scales `held_book` and uses the scaled book for
   returns/costs. Consequence: the committed `capacity_book` under a binding cap is the
   uncapped-target value and is not comparable across caps; the actual capped trade sizes/
   capacity are not exposed by the summary. This is a measurement/diagnostic inconsistency,
   not a change to returns or costs.
5. `git diff --check` clean; working tree contains only the new untracked
   `COST_CAP_BINDINESS_EXPERIMENT.md`. No code/test regressions introduced.

## What remains unresolved

- The true binding threshold and the actual capped capacity book are unknown because the
  summary reports the uncapped target book. The controlled return/Sharpe effects are real but
  small; the capacity effect cannot be measured from the current summary.
- The fix to `_window_book_diagnostic` (or passing the capped `held_book` from the execution
  path) has not been implemented or tested. No capped committed artifact needs regeneration
  if the cap is inert, but this must be confirmed after the fix.
- The earlier `/tmp/costcap_*` multi-grid runs are confounded; do not cite their 0.1/0.05 bps
  results as cap sensitivity.
- §8.5 crypto funding-rate limitation remains open but chronology-locked; do not re-open.
- Keep `QUANT_ALLOW_HELDOUT` unset; tally 64/64; no commits unless explicitly authorized.

## Approaches already failed / avoided (do not repeat unchanged)

- Multi-grid cap sweep (full param grid): confounded by per-period selection; 0.1 bps +25.14 pp
  was selection drift, not a cap effect.
- Fixed `lookback=120, allow_short=false`: not representative (gross book ~0.048, tiny book),
  so the cap is inert by construction even at 0.05 bps.
- Citing the multi-grid 0.05 bps −5.77 pp as a cap cost: confounded by the same selection drift.
- Re-opening §8.5 funding-rate lines or authoring V65: rejected by chronology/chain protocol.

## One precise next task

Fix the book-diagnostic/execution mismatch under `max_impact`:

1. In `skills/quantitative-backtesting/scripts/walk_forward.py`, make `_window_book_diagnostic`
   (line ~5023) apply the same book-mode `max_impact` scaling before `compute_book_diagnostic`,
   or pass the already-capped `held_book` from `_calculate_strategy_returns` into the per-period
   diagnostic. Optional parameters with defaults must keep uncapped/default behavior byte-identical.
2. Add a fast regression test (synthetic panel/book) asserting:
   (a) when the cap binds, per-period gross book/net exposure/turnover/capacity book change and
   match the capped execution book; (b) when the cap is inert or unset, diagnostics are
   unchanged; (c) uncapped/default walk-forward outputs are byte-identical to the current
   baseline (no behavior change without a cap).
3. Run the focused cost/book/walk-forward tests, then the broader quant suite if time permits.
   Confirm no committed capped artifact needs regeneration; if one does, regenerate it with the
   same pinned config and document the delta.
4. Record the actual capped capacity book and the binding threshold (likely ≤ 0.05 bps for this
   combo; refine only if the fixed diagnostics justify it).

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken
validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; do not
change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no
commits unless explicitly asked.