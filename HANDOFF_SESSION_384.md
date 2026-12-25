# Handoff — session 384 (2026-12-25): reconciled stale gate summary; consolidated 568/568 manifest

## What changed

- No source/test/threshold/pin/fixture/CLI-default changes and no commits.
- New evidence: `results/gate_serial_384/` (`manifest.tsv`, `SUMMARY.md`, 543 junits, 567 logs).
- New handoff: this file. Updated `HANDOFF_SESSION_CURRENT.md`.
- Appended a dated correction to `results/gate_serial_354/SESSION_354_SUMMARY.md` (original text preserved).
- No rerun of the 41 slow files. They were already present and fresh in the 354 manifest; rerunning would have taken ~2h for no new information.

## What was actually verified

- **354 manifest:** 537 unique rows = 515 pytest + 22 script-style; all `rc=0`; 2724 pytest tests, 13 skipped, 0 failures/errors; 0 manifest/JUnit inconsistencies. It covers 537 of the 556 files in `skills/quantitative-backtesting/tests` (the other 19 are the 383 batch).
- **The 41 slow files:** all 41 are present in the 354 manifest with `rc=0`, valid junits, and matching counts. 38 of their junits differ from the 349 junits; 3 never existed in 349. `SESSION_354_SUMMARY.md`'s "495/536 fresh, 41 remain" was stale; `HANDOFF_SESSION_383.md` repeated it. The 354 `files.txt` has 536 entries and omits `test_carry_strategy_requires_explicit_carry.py`, which the manifest does include (537 total).
- **383 manifest:** 31 unique rows = 19 skill + 12 root; 28 pytest + 3 script-style; all `rc=0`; 78 pytest tests, 0 failures/errors; 0 inconsistencies.
- **384 consolidated manifest:** 568 unique rows = 556 skill + 12 root; 543 pytest + 25 script-style; all `rc=0`; 2800 pytest tests, 13 skipped, 0 failures/errors; 0 manifest/JUnit inconsistencies; 0 duplicate files; 41/41 slow files present; 567/568 non-empty logs (the one gap is `test_carry_strategy_requires_explicit_carry.py`, which has a valid JUnit but no source log).
- **Stale-row refresh:** commit `14e6af4` (21:31) rewrote `test_etf_provenance_regression.py` after the 354 run (21:25). The 354 row reports 6 old tests; the current file has 4 and passes. 384 uses the fresh 4-test JUnit, so its total is 2800 = 2724 - 6 + 4 + 78.

Verification is a read-only parse of every JUnit XML named in the manifest against its row counts, plus log existence/size checks. Reproduce with the snippet in `results/gate_serial_384/SUMMARY.md`.

## What remains unresolved

- No single fresh continuous 568-file run was performed. The consolidated manifest establishes per-file green status and provenance from the 354/383 batches; it is not evidence of one uninterrupted run.
- The only `§8.4` in the repository is `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 ("Regime-Conditioned Falsification (Medium Priority)"), unrelated to the gate manifest and already complete. The handoffs' "append the dated §8.4 line" appears to be a stale conflation; no gate-specific `§8.4` exists. No line was appended.
- `/tmp/quant_venv` is absent; system `python3` lacks matplotlib. A fresh run would need the venv recreated with the documented 354 versions (Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, matplotlib 3.11.2). The harness hardcodes `/tmp/quant_venv/bin/python`.

## Approaches already tried / rejected

- Rerunning the 41 slow files into `results/gate_serial_384`: rejected after inspection showed they are already green and fresh in the 354 manifest. The 354 summary/handoff were stale, not the manifest. A ~2h rerun would not have produced new evidence.
- Treating the stale `495/536` summary as authoritative: rejected; the manifest (537 rows, 0 inconsistencies) and the junits contradict it.
- Appending a line to falsification `§8.4`: rejected; that section is about regime-conditioned falsification, not the gate manifest, and is already complete.

## One precise next task

The dated correction has been appended to `results/gate_serial_354/SESSION_354_SUMMARY.md` (original preserved), including the `14e6af4` stale-row caveat. Verify the freshness audit in `results/gate_serial_384/SUMMARY.md` and accept 384 as the current consolidated record: 568/568 rows green, the 41 slow fresh in 354, the etf row refreshed to the current 4-test run, and the warmup file supplied by 383. Do not rerun the 41 or the etf file.

Only if a governing document explicitly requires a single fresh continuous run, identify that document first (the only `§8.4` is the unrelated falsification report), then run the 568-file suite with `results/gate_serial_354/run_gate.py` into a new `results/` directory using a recreated `/tmp/quant_venv`, budget-aware and resumable, and update the manifest/handoff. Otherwise accept 384 and proceed to the next pre-registered quant experiment.

## Constraints

`QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live network; do not flip `panel_warmup=True`; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only (no `-n 4`, no pytest-timeout); commit only if explicitly authorized. Do not re-open carry sourcing, resolution-floor/held-out/§8.5/V65, or falsification-chain evaluations (64/64 complete).