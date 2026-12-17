# Handoff — session complete (book-diagnostic/max_impact fix verified end-to-end)

## What changed

The book-diagnostic / max_impact fix (session 291 step 4, option b; also `_window_book_diagnostic`
and `out_of_sample_validation` wiring) is implemented and committed in
`skills/quantitative-backtesting/scripts/walk_forward.py`:

- `_window_book_capacity` (walk_forward.py:4939): `capacity_book` reflects the run's `max_impact` cap;
  unset (`None`) resolves to the structural 5 bps reference, so the default/unset path is byte-identical.
- `_window_book_diagnostic` (walk_forward.py:5042): scales the held book by the same cap before
  `compute_book_diagnostic`, so `gross_book`/`net_exposure`/`gross_turnover` reflect the capped book.
- `out_of_sample_validation` threads `max_impact`/`impact_model` at both call sites
  (walk_forward.py:8552 validation window, 8671 held-out test window).

No uncommitted code changes; working tree clean except this handoff document and an additive
post-fix note appended to `COST_CAP_BINDINESS_EXPERIMENT.md`. No commits made.

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0).
Run via `env -u QUANT_ALLOW_HELDOUT ...` from repo root.

Controlled cost-cap sweep on `assets/example_data/real_market_data/triple_panel.csv`
(time_series_momentum, book pricing, impact_coefficient=1.0, lookback=120, allow_short=true,
train12/test6/step6, end 2025-07-02, QUANT_ALLOW_HELDOUT unset):

| max_impact | gross_book | net_exposure | gross_turnover | capacity_book | OOS return |
|---|---|---|---|---|---|
| 0.0005 (5 bps) | 1.0000 | 0.3675 | 0.2308 | 11,200,064.75 | 8.04% |
| 0.000005 (0.05 bps) | 0.8685 | 0.2940 | 0.2007 | 112,000.65 | 7.74% |

-> All four book_diagnostic fields and `capacity_book` DIFFER across caps (previously identical — the
defect is fixed). Capped capacity (112,000.65) <= uncapped (11,200,064.75). OOS return difference =
0.30 pp, monotonic (lower cap -> lower return). Binding threshold <= 0.05 bps (0.1 bps was inert per
the session-291 table). Matches COST_CAP_BINDINESS_EXPERIMENT.md post-fix verification note.

Regression:
- `test_walk_forward_book_diagnostic_max_impact.py` + `test_walk_forward_benchmark_common_window.py`
  + `test_panel_reference_pinned.py`: 35 passed.
- `test_walk_forward.py -k "book or capacity or max_impact or impact or walk_forward_book"`: 92 passed,
  0 failed (pre-existing CrossSectionalMomentum quantile warnings only).
- `git diff --check` clean.

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but
  chronology-locked — do not re-open final-report lines.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65;
  tally stays 64/64.

## Approaches already failed / avoided (do not repeat)

- Multi-grid cap sweep: confounded by per-period parameter selection (selection drift, not a cap
  effect); use the fixed single-combo controlled sweep only.
- Regeneration of the 50 stale `Infinity` artifacts: rejected.
- Re-opening §8.5 funding-rate lines / authoring V65: rejected (chronology/chain protocol).

## One precise next task

Confirm no committed capped artifact needs regeneration and lock the regression baseline:

Re-run the committed cap-inert baseline (`time_series_momentum`, `max_impact=0.0005`,
the `time_series_momentum_max_impact` / `time_series_momentum_maximpact_0005` config, cap inert by
construction) and confirm its published numbers (OOS total return +22.5385%, Sharpe 0.8989,
capacity book $9,547,472 per COST_CAP_BINDINESS_EXPERIMENT.md) are byte-identical under the fixed
code — the default/unset path is unchanged, so no capped committed artifact should move. If any
committed capped artifact moved, investigate before proceeding; otherwise the cost-cap diagnostic
experiment is closed.

Then select the next bounded methodological gap per the high-value task filter
(will-it-improve-form/test/falsify/reproduce/compare?). The remaining open items (§8.5 funding,
V65) are chronology-locked.

Constraints (unchanged): `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not
weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; tally
64/64; no commits unless explicitly asked; do not change the cap scaling formula without a separate
pre-registered experiment.
