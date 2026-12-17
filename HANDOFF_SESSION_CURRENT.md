# Handoff — session complete (capacity_book now reflects the capped execution book)

## What changed

Resolved session 291 step 4 for `capacity_book`, option (b) (make `capacity_book` reflect the capped book):

`skills/quantitative-backtesting/scripts/walk_forward.py`:
- `_window_book_capacity` (walk_forward.py:4939) now accepts `max_impact: Optional[float] = None`; an unset cap resolves to the structural 0.0005 (5 bps) reference so default/unset runs are byte-identical to before (no published-number movement without a binding cap). A set cap scales capacity linearly (`max_impact * ADV_i / (|dw_i| * impact_coefficient)`, linear model), so a binding cap shrinks `capacity_book`.
- Threaded `max_impact`/`impact_model` through all 6 `_window_book_capacity` call sites: walk-forward period (1345), CPCV fold (5969), out-of-sample validation window (8552) and test window (8671), and the two Monte Carlo CLI paths (12829, 13491).

`skills/quantitative-backtesting/tests/test_walk_forward_book_diagnostic_max_impact.py`:
- Replaced `test_capacity_book_structural_identical_across_caps` (option (a)) with `test_capacity_book_reflects_run_max_impact` (option (b)): `capacity_book(None)` unchanged/deterministic (structural reference); `capacity_book(1e-6)` positive, smaller than, and different from `capacity_book(None)`, deterministic across runs.

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). Run via `env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python` from repo root.

Probe on `assets/example_data/sample_panel_ohlcv.csv` (cross_sectional_momentum, book pricing, impact_coefficient=1.0):
- max_impact=None: capacity_book=1,125,607.9835417233 (structural, UNCHANGED); gross_book=0.419048
- max_impact=1e-6: capacity_book=2,251.2159670834467 (binding cap SHRANK it); gross_book=0.022193 (differs)
→ capacity_book now DIFFERS across caps; unset stays at the structural reference; binding cap shrinks it.

Checks:
- `py_compile skills/quantitative-backtesting/scripts/walk_forward.py` → OK
- `test_walk_forward_book_diagnostic_max_impact.py` + `test_walk_forward_benchmark_common_window.py` + `test_panel_reference_pinned.py`: **35 passed** in 23.23s
- `test_walk_forward.py -k "book or capacity or max_impact or impact or walk_forward_book"`: **92 passed, 0 failed** (pre-existing CrossSectionalMomentum quantile warnings only)
- `git diff --check` clean; 2 files, 42 insertions / 11 deletions; working tree has edits only, **no commits**

## What remains unresolved

- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Falsification chain closed: 64/64 NOT SUPPORTED (V1–V64); `QUANT_ALLOW_HELDOUT` unset; no V65; tally stays 64/64.

## Approaches already failed / avoided (do not repeat)

- Option (a): leave `capacity_book` structural (fixed internal cap) and document book_diagnostic carries the capped reading. Rejected — HANDOFF_SESSION_NEXT.md requires capacity_book to DIFFER across caps to validate the cost-cap fix end-to-end; option (a) leaves the defect (capacity_book blind to the run's cap).
- Computing capacity from the capped held book (duplicating `_window_book_diagnostic` capping logic): rejected as non-minimal; the proportional `max_impact` scaling in `book_capacity_estimate` already makes capacity_book responsive to a binding cap while keeping unset runs unchanged.
- Regeneration of the 50 stale `Infinity` artifacts: rejected (no invalid tokens present; risks value drift).
- Re-opening §8.5 funding-rate lines / authoring V65: rejected (chronology/chain protocol).

## One precise next task

Re-run the pre-registered controlled cost-cap sweep (HANDOFF_SESSION_NEXT.md) to validate the diagnostic fix end-to-end and record the true capped capacity book / binding threshold:

From `skills/quantitative-backtesting/scripts`, with `QUANT_ALLOW_HELDOUT` unset and the pinned venv, repeat for `--max-impact 0.0005` (5 bps) and `--max-impact 0.000005` (0.05 bps) (outputs under /tmp):

```
env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python walk_forward.py walk-forward \
  --data ../assets/example_data/real_market_data/triple_panel.csv \
  --strategy time_series_momentum --multi-symbol --panel-pricing book \
  --train-months 12 --test-months 6 --step-months 6 \
  --commission 0.0002 --slippage 0.0001 \
  --impact-coefficient 1.0 --max-impact <LEVEL> \
  --adv-window 20 --deflate \
  --param-grid '{"lookback":[120],"allow_short":[true]}' \
  --end 2025-07-02 --output /tmp/fixedtrue_<LEVEL>
```

Then compare the two runs:
- Assert per-period `book_diagnostic.gross_book`, `net_exposure`, `gross_turnover`, `capacity_book` now DIFFER between 5 bps and 0.05 bps (previously identical — the defect).
- Confirm summary `capacity_book` under 0.05 bps is the capped-execution value (≤ uncapped $11,200,064.75), and record it.
- Confirm total OOS return difference stays monotonic and small (≤ ~0.30 pp at 0.05 bps), matching COST_CAP_BINDINESS_EXPERIMENT.md.
- Do not commit; outputs are /tmp scratch only.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only (triple_panel.csv); no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, change CLI defaults, or change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked; real data only for evaluations.
