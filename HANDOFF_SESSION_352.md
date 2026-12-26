# Handoff — session 352: gate evidence refresh complete (65 non-junit rows re-run)

## What changed
- Re-ran all 65 non-junit rows from `results/gate_serial_350/FULL_MANIFEST.tsv` with `results/gate_serial_350/run_gate.py` (serial, per-file 660s, budget 3600s): 40 pytest-style + 25 script-style.
- Updated `results/gate_serial_350/FULL_MANIFEST.tsv` in place (65 rows changed; 474 untouched): 40 rows now `evidence=junit` with real counts (307 tests); 25 script rows rc=0 with rc/log evidence (counts remain -1, script-mode).
- Evidence: `results/gate_serial_350/rerun_351/manifest.tsv` + `rerun_351/junit/*.xml` + per-file logs.
- No source/test/threshold/pin/fixture/CLI-default changes.

## Verified
- 65/65 rows rc=0 (0 failures, 0 errors).
- Baseline guards: 34 passed, 1 documented warning.
- Full manifest: 539 rows, 0 nonzero rc; 514 junit rows (2721 tests); 25 script rows (rc=0).
- `git diff --check` clean.

## What remains unresolved
- Full continuous 2781-test gate still not re-run (deterministic ~2h blocker); do not re-run unchanged.
- Carry remains data-blocked offline (64/64 NOT SUPPORTED); committed-fixture space unchanged.
- `config.panel_pricing` metadata omission for CSMOM/dual_momentum documented-only (option a).
- Optional: append one dated line to `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 recording the gate green (539 files, 2721 tests, 0 failures, 0 errors, 13 skipped) — documentation only, no code change.

## Next precise task
1. Maintain the verified baseline; re-run the consolidated capacity guards after any change.
2. If a single authoritative gate summary is wanted, append the dated gate-green line to `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.4 using the refreshed manifest (do not re-run tests).
3. If network/data access arrives: acquire real carry/ETF provenance and author a V66+ pre-registration with explicit falsification criteria before any code change.
4. Do not fabricate a bounded code task; do not re-run the full continuous gate unchanged; do not re-open carry sourcing offline, closed falsifications (64/64), V65/V66, held-out, or regenerate committed artifacts; do not flip `panel_warmup`, move thresholds/pins/fixtures/CLI defaults, or weaken validation.
