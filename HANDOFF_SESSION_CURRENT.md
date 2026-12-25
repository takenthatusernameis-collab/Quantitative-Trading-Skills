# Handoff — session 384: stale 354 summary corrected; consolidated 568/568 manifest green

## What changed

- No code/test changes. New evidence: `results/gate_serial_384/` (`manifest.tsv`, `SUMMARY.md`, 543 junits, 567 logs), `HANDOFF_SESSION_384.md`, and a dated correction appended to `results/gate_serial_354/SESSION_354_SUMMARY.md` (original text preserved).
- The prior 41-file rerun was not performed: all 41 slow files were already present and fresh in the 354 manifest.

## What was verified

- **354 manifest:** 537 unique rows (515 pytest + 22 script), all `rc=0`, 2724 tests, 13 skipped, 0 failures/errors, 0 manifest/JUnit inconsistencies. All 41 slow files are present and fresh in 354: 38 junits differ from 349, 3 never existed there; all counts match. The summary's "495/536 fresh, 41 remain" was stale. The 354 `files.txt` has 536 entries and omits `test_carry_strategy_requires_explicit_carry.py`, which the manifest includes (537 total).
- **383 manifest:** 31 unique rows (19 skill + 12 root), all `rc=0`, 78 tests, 0 failures/errors, 0 inconsistencies.
- **384 consolidated manifest:** 568 unique rows (556 skill + 12 root), 543 pytest + 25 script, all `rc=0`, 2800 tests, 13 skipped, 0 failures/errors, 0 inconsistencies, 41/41 slow present, 567/568 non-empty logs (the gap is `test_carry_strategy_requires_explicit_carry.py`: valid JUnit, no source log). One 354 row was refreshed: commit `14e6af4` (21:31) rewrote `test_etf_provenance_regression.py` after the 354 run (21:25); the 354 row has 6 old tests, the current file has 4, and 384 uses the fresh 4-test JUnit (2800 = 2724 - 6 + 4 + 78).

## What remains unresolved

- No single fresh continuous 568-file run; 384 is consolidated evidence, not one uninterrupted run.
- The only `§8.4` is `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 (Regime-Conditioned Falsification, Medium Priority), unrelated to the gate and already complete. The handoffs' "append the dated §8.4 line" appears to be a stale conflation; no gate-specific `§8.4` was found, so no line was appended.
- `/tmp/quant_venv` is absent; system `python3` lacks matplotlib. A fresh run needs the venv recreated with the 354 versions (Python 3.14.4, numpy 2.5.5, pandas 3.1.2, scipy 1.18.1, pytest 9.2.0, matplotlib 3.11.2).

## Next precise task

The dated correction has been appended to `results/gate_serial_354/SESSION_354_SUMMARY.md` (original preserved), including the `14e6af4` stale-row caveat. Verify the freshness audit in `results/gate_serial_384/SUMMARY.md` and accept 384 as the current consolidated record: 568/568 rows green, the 41 slow fresh in 354, the etf row refreshed to the current 4-test run, and the warmup file supplied by 383. Do not rerun the 41 or the etf file.

Only if a governing document explicitly requires a single fresh continuous run, identify that document first (the only `§8.4` is the unrelated falsification report), then run the 568-file suite with `results/gate_serial_354/run_gate.py` into a new `results/` directory using a recreated `/tmp/quant_venv`, budget-aware and resumable, and update the manifest/handoff. Otherwise accept 384 and proceed to the next pre-registered quant experiment.

Constraints: `QUANT_ALLOW_HELDOUT` stays unset; offline/committed fixtures only; no live network; do not flip `panel_warmup=True`; no threshold/pin/fixture/CLI-default moves; serial pytest only (no `-n 4`, no pytest-timeout); commit only if explicitly authorized. Do not re-open carry sourcing, resolution-floor/held-out/§8.5/V65, or falsification-chain evaluations (64/64 complete).