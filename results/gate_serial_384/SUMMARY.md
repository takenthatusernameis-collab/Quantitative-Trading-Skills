# Consolidated gate evidence — session 384 (2026-12-25)

## What this is

`results/gate_serial_384/manifest.tsv` is a **consolidated evidence manifest, not a fresh continuous run**. It merges the completed 354 batch (537 rows, all in `skills/quantitative-backtesting/tests`) with the 383 batch (31 rows: 19 skill files + 12 root files). No test was rerun to produce it.

The prior handoff (`HANDOFF_SESSION_383.md`) and `results/gate_serial_354/SESSION_354_SUMMARY.md` said the 41 slow files in `REMAINING_SLOW_FIRST.txt` were still outstanding. That was stale: the 354 manifest already contains all 41 with `rc=0`, valid junits, and matching counts.

## Reconciliation

- **354 manifest:** 537 unique rows = 515 pytest + 22 script-style; all `rc=0`; 2724 pytest tests, 13 skipped, 0 failures/errors; 0 manifest/JUnit inconsistencies. It covers 537 of the 556 files in `skills/quantitative-backtesting/tests` (the remaining 19 are the 383 batch).
  - The 41 slow files are present in the 354 manifest. 38 of their junits differ from the 349 junits; 3 never existed in 349. All 41 have `rc=0`, valid junits, and counts that match the manifest. `SESSION_354_SUMMARY.md`'s "495/536 fresh, 41 remain" was written before the manifest was completed; `HANDOFF_SESSION_383.md` repeated that stale summary. The 354 `files.txt` has 536 entries and omits `test_carry_strategy_requires_explicit_carry.py`, which the manifest does include (537 total).
- **383 manifest:** 31 unique rows = 19 skill + 12 root; 28 pytest + 3 script-style; all `rc=0`; 78 pytest tests, 0 failures/errors; 0 manifest/JUnit inconsistencies.
- **Union (384):** 568 unique rows = 556 skill + 12 root; 543 pytest + 25 script-style; 2800 pytest tests, 13 skipped, 0 failures/errors; 0 manifest/JUnit inconsistencies; 0 duplicate files; 41/41 slow files present with `rc=0`.
  - One 354 row was refreshed in 384: commit `14e6af4` (21:31) rewrote `test_etf_provenance_regression.py` after the 354 run (21:25). The 354 row reports 6 old tests; the current file has 4, and 384 uses the fresh 4-test JUnit. 384 total = 2724 (354 historical) - 6 + 4 + 78 (383) = 2800.

## Verification

```text
354: rows=537 unique=537 rc={0} modes={pytest:515, script:22} inconsistencies=0
     pytest totals: tests=2724 failed=0 errors=0 skipped=13
383: rows=31  unique=31  rc={0} modes={pytest:28,  script:3}   inconsistencies=0
     pytest totals: tests=78 failed=0 errors=0 skipped=0
384: rows=568 unique=568 rc={0} modes={pytest:543, script:25} inconsistencies=0
     pytest totals: tests=2800 failed=0 errors=0 skipped=13
     slow-41 present=41/41, slow-41 nonzero_rc=0
```

The check parses every pytest JUnit XML named in the manifest and compares `tests/failures/errors/skipped` to the manifest row. Script rows have no JUnit by design and carry `-1` counts.

Logs: 567/568 rows have a non-empty log; 0 logs are empty. The one exception is `test_carry_strategy_requires_explicit_carry.py` (the 354 manifest's extra row beyond `files.txt`), which has a valid JUnit (5 tests, `rc=0`) but no source log.

## Freshness audit (why 384 is current)

- 354 evidence: 2026-12-24 ~21:25. Commits after that:
  - `14e6af4` 21:31:08 — modified `test_etf_provenance_regression.py`; the 354 row has 6 old tests. Refreshed in 384 to the current 4-test run.
  - `c535f38` 21:53:54 — added `test_panel_warmup_eliminates_cold_start_flat.py`; it is one of the 19 new skill files in 383.
  - `e9f1868` 2026-12-25 02:06:31 — evidence commit (HANDOFF_383, 383 junits/logs); no test-source changes.
- The 41 slow files' last commits are ≤ 2026-12-24 20:00:32, before the 354 run; their 354 junits are current for their sources.
- 383 ran 2026-12-25 ~02:06; `e9f1868` is evidence-only; the 31 files' sources are unchanged since their 383 runs.
- Conclusion: 384 is current for all 568 rows, with the etf row refreshed and the warmup file supplied by 383. The 354 manifest remains historical (including its 6-test etf row).

## What was not done / limitations

- No single fresh continuous 568-file run was performed. The consolidated manifest establishes per-file green status and provenance from the 354/383 batches; it is not evidence of one uninterrupted run. If a governing document requires a single fresh continuous pass, that is a separate expensive run (the 41 slow files alone are ~2h by prior timings; the full 568 is longer).
- The only `§8.4` in the repository is `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 ("Regime-Conditioned Falsification (Medium Priority)"), which is unrelated to the gate manifest and already complete. The handoffs' instruction to "append the dated §8.4 line" appears to be a stale conflation; no gate-specific `§8.4` was found. No line was appended.
- No source/test/threshold/pin/fixture/CLI-default changes; no validation weakened; no commit/push (not authorized).

## Next agent

See `HANDOFF_SESSION_384.md` for the precise next task, evidence, and constraints.