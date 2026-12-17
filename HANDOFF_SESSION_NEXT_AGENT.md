# Handoff — next agent task: resolve session 291 step 4 (`capacity_book`)

## One precise next task

Resolve session 291 step 4 for `capacity_book` in walk_forward.py:

1. Re-run the probe (max_impact None / 1e-6) on `assets/example_data/sample_panel_ohlcv.csv` (cross_sectional_momentum, book pricing, impact_coefficient=1.0) and confirm `summary["capacity_book"]` is identical across caps (structural estimate) while `summary["book_diagnostic"]["gross_book"]` differs (capped reading).
2. Decide: (a) leave `capacity_book` as structural and document that `book_diagnostic` carries the capped book, or (b) make `capacity_book` reflect the capped book and add a regression test asserting it changes under a binding cap and is unchanged when unset/inert.
3. If (b), implement the smallest change in walk_forward.py and add assertions to `test_walk_forward_book_diagnostic_max_impact.py`; run the 34-test regression slice (new test + test_walk_forward_benchmark_common_window.py (29) + test_panel_reference_pinned.py (2)) to confirm green.
4. Record the binding threshold / actual capped capacity book if (b) is justified.

## Context / evidence from this session

- Crypto parity strand just verified and closed: `verify_crypto_common_window_benchmark_parity.py` exit 0 — PARITY CHECK PASSED; common OOS window 2022-04-01 to 2022-12-30 (196 bars); benchmark return 0.802172; spread 0.000e+00; all 5 classes NOT SUPPORTED. Synthetic logic tests `test_verify_crypto_common_window_parity_logic.py`: 9 passed. Working tree clean; no commits.
- Session 291 step 2 regression guard `test_walk_forward_book_diagnostic_max_impact.py` already added and passing (3 direct + pytest); book diagnostic already threads `max_impact` through all four call sites and applies linear/sqrt cap scaling at walk_forward.py:5115-5156. Empirical probe: max_impact=None -> gross_book 0.419048; max_impact=1.0 -> 0.419048 (inert); max_impact=1e-6 -> 0.022193 (binding).
- `summary["capacity_book"]` is a structural estimate identical across caps by design — the capped reading lives in `book_diagnostic`, not `capacity_book`.

## Constraints

- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no V65; do not weaken validation, flip `panel_warmup`, move thresholds/pins/fixtures, or change CLI defaults; falsification tally stays 64/64; no commits unless explicitly asked.
- §8.5 crypto funding-rate limitation remains open but chronology-locked — do not re-open final-report lines.
- Do not regenerate the 50 stale `Infinity` artifacts (rejected: no invalid tokens present; risks value drift).
