# Handoff — book-diagnostic / max_impact execution mismatch fix (session complete)

Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists). No V65 authored. No commits this session (per constraints; working tree has 4 uncommitted insertions below).

## What changed (this session)

Completed the book-diagnostic / execution mismatch under `max_impact` in `skills/quantitative-backtesting/scripts/walk_forward.py`:

- The `_window_book_diagnostic` max_impact scaling block (holds book scaled by the same cap the execution path applies) and the `walk_forward_analysis` / `cpcv_analysis` call-site wiring were already committed in `b1e4e8c` + regression test `test_window_book_diagnostic_applies_max_impact_cap` in `ef50010` (HEAD).
- This session forwarded `max_impact`/`impact_model` at the two remaining call sites inside `out_of_sample_validation` (validation-window diagnostic at `walk_forward.py:8596` and held-out-test-window diagnostic at `walk_forward.py:8706`) so the capped book is reported there too. Diff: 4 insertions, uncommitted:
```
+            max_impact=max_impact,
+            impact_model=impact_model,
```
(×2). Uncapped/default path (`max_impact=None`) passes weights through unchanged → byte-identical.

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (numpy 2.5.5, pandas 3.1.2, pytest 9.2.0). Run via `env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python` from repo root.

- `py_compile skills/quantitative-backtesting/scripts/walk_forward.py` → OK.
- `test_window_book_diagnostic_applies_max_impact_cap` → **1 passed** (binding cap shrinks gross_book/gross_turnover/net_exposure vs uncapped; `max_impact=None == default` byte-identical).
- Centerpiece regression `test_walk_forward_benchmark_common_window.py` + `test_committed_json_artifacts_strict.py` + new test → **33 passed** in 12.00s (29 + 3 + 1).
- Book/capacity/impact subset of `test_walk_forward.py` (`-k "book or capacity or max_impact or impact or walk_forward_book"`) → **92 passed, 0 failed** (warnings are pre-existing CrossSectionalMomentum quantile notices, unrelated).
- Git diff --check clean; only the 4 uncommitted insertions above.

## What remains unresolved

- The cost-cap experiment (`COST_CAP_BINDINESS_EXPERIMENT.md`) demonstrated the defect and ran a controlled fixed-parameter sweep (lookback=120, allow_short=true) showing return effect ≤ 0.30 pp at 0.05 bps, but the per-period book diagnostics were previously uncapped/identical across caps. With the fix now in, the controlled sweep should be re-run (5 bps vs 0.05 bps) to confirm `book_diagnostic.gross_book`/`net_exposure`/`gross_turnover`/`capacity_book` now DIFFER across caps (reflecting the capped execution book), and to record the actual capped capacity book and the binding threshold (likely ≤ 0.05 bps for this combo).
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; tally stays 64/64; no commits unless explicitly asked.

## Approaches already failed / avoided (do not repeat unchanged)

- Multi-grid cap sweep (full param grid): confounded by per-period parameter selection (`max_impact` fed into train+test return calcs); 0.1 bps +25.14 pp was selection drift, not a cap effect. Use the fixed single-combo (`lookback=120, allow_short=true`) controlled sweep only.
- Fixed `lookback=120, allow_short=false`: not representative (gross book ~0.048), cap inert by construction.
- Citing confounded multi-grid 0.05 bps −5.77 pp as a cap cost: same selection drift.
- Regeneration of the 50 stale `Infinity` artifacts: rejected (session 282); already strict JSON.
- Re-opening §8.5 funding-rate lines: rejected (chronology-locked).

## One precise next task

Re-run the pre-registered controlled cost-cap sweep to validate the diagnostic fix end-to-end and record the true capped capacity book / binding threshold:

From `skills/quantitative-backtesting/scripts`, with `QUANT_ALLOW_HELDOUT` unset and the pinned venv, repeat for `--max-impact 0.0005` (5 bps) and `--max-impact 0.000005` (0.05 bps) (outputs under /tmp, e.g. `/tmp/fixedtrue_5bps`, `/tmp/fixedtrue_0p05bps`):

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
- Confirm total OOS return difference stays monotonic and small (≤ ~0.30 pp at 0.05 bps), matching the experiment table.
- Do not commit; outputs are /tmp scratch only.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only (triple_panel.csv); no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, change CLI defaults, or change the cap scaling formula without a separate pre-registered experiment; tally 64/64; no commits unless explicitly asked; real data only for evaluations.
