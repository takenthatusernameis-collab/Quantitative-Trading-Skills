Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset; no SUPPORTED verdict exists). No V65 authored.

## What changed (this session)

- Added `skills/quantitative-backtesting/tests/test_walk_forward_book_diagnostic_max_impact.py` — a regression guard for `_window_book_diagnostic` (walk_forward.py:5025), covering session 291's previously-unimplemented step 2.
- No production code changed; no commits. Working tree contains only the new untracked test file.

## What was actually verified (evidence)

Environment: venv at /home/runner/work/_temp/kilo-tmp/kilo/venv (system python lacks numpy/pandas). Runs via `env -u QUANT_ALLOW_HELDOUT /home/runner/work/_temp/kilo-tmp/kilo/venv/bin/python` from repo root.

- The session-291 "fix" (make `_window_book_diagnostic` apply the same book-mode `max_impact` scaling as the execution path) is ALREADY implemented and threaded through all four call sites (walk_forward.py:1385, :5985, :8584, :8694 all pass `max_impact=max_impact`; the body applies linear/sqrt cap scaling at walk_forward.py:5115-5156).
- Empirical probe on `assets/example_data/sample_panel_ohlcv.csv` (cross_sectional_momentum, book pricing, impact_coefficient=1.0):
  - max_impact=None  -> book_diagnostic gross_book = 0.419048
  - max_impact=1.0   -> gross_book = 0.419048 (inert/loose cap: unchanged, byte-identical)
  - max_impact=1e-6  -> gross_book = 0.022193 (binding cap: changed, reduced; less exposure)
  So the committed book diagnostic now reflects the capped execution book under a binding cap and is unchanged when the cap is unset/inert. (The summary-level `capacity_book` is a structural estimate identical across caps by design — not the realized book.)
- New test: `test_walk_forward_book_diagnostic_max_impact.py` → **3 passed** (direct + pytest).
- Regression slice: new test + `test_walk_forward_benchmark_common_window.py` (29) + `test_panel_reference_pinned.py` (2) → **34 passed**, 0 failed. `git diff --check` clean.

## What remains unresolved

- Session 291 step 4 (record the actual capped capacity book / binding threshold): not done. `capacity_book` in the summary is a structural estimate identical across caps; the capped reading lives in `book_diagnostic`. Decide whether `capacity_book` should reflect the capped book (implement + test) or document that `book_diagnostic` carries the capped reading and `capacity_book` is structural.
- §8.5 crypto funding-rate limitation (Yahoo spot lacks funding rates) remains open but chronology-locked — do not re-open final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; tally stays 64/64; no commits unless asked.

## Approaches already failed / avoided (do not repeat)

- Asserting `max_impact` set + `impact_coefficient=0` leaves the diagnostic unchanged: that config returns `None` (a quirk); the true invariant is max_impact=None == loose max_impact (both 0.419048), which the new test locks.
- Re-opening §8.5 funding-rate lines or authoring V65: rejected (chronology/chain protocol).

## One precise next task

Resolve session 291 step 4 for `capacity_book`:

1. Re-run the probe (max_impact None / 1e-6) and confirm `summary["capacity_book"]` is identical across caps (structural estimate) while `summary["book_diagnostic"]["gross_book"]` differs (capped reading).
2. Decide: (a) leave `capacity_book` as structural and document that `book_diagnostic` carries the capped book, or (b) make `capacity_book` reflect the capped book and add a regression test asserting it changes under a binding cap and is unchanged when unset/inert.
3. If (b), implement the smallest change in walk_forward.py and add assertions to `test_walk_forward_book_diagnostic_max_impact.py`; run the 34-test regression slice to confirm green.
4. Record the binding threshold / actual capped capacity book if (b) is justified.

Constraints: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; tally stays 64/64; no commits unless explicitly asked.
