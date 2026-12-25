# Handoff — session 392 (2026-12-25T14:40Z): durability gate complete (380 passed); full gate still running at ~80%

## What changed
- No repo source/test/threshold/pin/fixture/CLI-default changes. Working tree was clean at HEAD `2b7deff` and remains clean (`git status --short` empty, `git diff --check` exit 0). Only this new `HANDOFF_SESSION_392.md` is added; `HANDOFF_SESSION_CURRENT.md` gets a dated addendum.
- Completed the session-391 fallback assignment: ran the bounded durability gate (`test_walk_forward.py`, `test_cpcv.py`, `test_resolution_vs_sample_size.py`) as the current-HEAD substitute for the still-running full 2781-test gate.

## Durability gate — exact results (current HEAD `2b7deff`, `/tmp/quant_venv/bin/python` 3.14.4, serial, `-p no:cacheprovider --tb=short`)

| File | Result | Time |
|---|---|---|
| `skills/quantitative-backtesting/tests/test_walk_forward.py` | **271 passed**, 0 failed, 0 skipped | 727.37s (12:07) |
| `skills/quantitative-backtesting/tests/test_cpcv.py` | **30 passed**, 0 failed, 0 skipped | 141.71s (2:21) |
| `skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py` | **79 passed**, 0 failed, 0 skipped | 1440.10s (24:00) |
| **Combined** | **380 passed, 0 failed, 0 skipped** | ~38:30 pure test time |

Prior expectations (session 27) were walk-forward 195 / CPCV 29 / resolution 79. The walk-forward and CPCV counts are higher than those stale figures — use the numbers above, not 195/29.

This is stronger evidence than the 116-test focused slice from session 391: it covers the determinism/reproducibility pins (walk-forward, CPCV, resolution-vs-sample-size) at current HEAD.

## Two operational findings (important for the next agent)
1. **Run these files separately, not combined.** A combined `test_cpcv.py test_resolution_vs_sample_size.py` invocation exceeded a 900s tool timeout and was killed mid-run with only progress dots in the log (resolution alone takes ~24 min). The durability gate is ~39 min of pure test time; budget ≥2400s per file or run one file per background task.
2. `test_resolution_vs_sample_size.py` alone takes ~24 min under the current load (4 CPUs, two full-gate instances at ~75% CPU each). Counts are the evidence; wall time is inflated by contention and does not invalidate pass/fail.

## What this verifies
- Walk-forward determinism/reproducibility pins are green (271 tests).
- CPCV record/regime/crossover paths are green (30 tests).
- Resolution-vs-sample-size behavior is green (79 tests).
- Nothing in these three files regressed at HEAD `2b7deff`.

## Background full quant gate — still NOT complete
- PID 31392 (cwd repo root, `pytest skills/quantitative-backtesting ...`): elapsed **03:16:46**, ~76% CPU, still running.
- PID 33762 (cwd `skills/quantitative-backtesting`, `pytest . ...`): elapsed **03:13:47**, ~76% CPU, still running.
- `/tmp/quant_gate.log` tail advanced to **~80%** (log is truncating/interleaved because both instances `tee` the same file; size ~2.5KB, so only recent lines survive).
- At ~80% after ~3h17m, the remaining ~20% is ~1.5h at the current rate. It will NOT finish in this session. Do NOT kill either instance; do NOT re-run unchanged (deterministic runtime blocker); do NOT switch to `-n` parallel.

## What remains unresolved
- Full quant gate (2781 tests, warmup deselected) final pass/fail/skip counts **NOT available**.
- Carry remains data-blocked (no offline real `annualized_carry` source; synthetic carry inadmissible).
- All real evaluative space exhausted: 64/64 NOT SUPPORTED, `crypto_real_expanded` 7/7; synthetic ETF line concluded. No V65, no fresh real-market data.
- No commit made (commit only if explicitly authorized).

## Next precise task (next agent)
1. Poll PIDs 31392/33762 (`ps -o pid,etime,pcpu,stat -p 31392,33762`). If either exits, capture its own final summary/exit status — do **not** rely on `/tmp/quant_gate.log` alone, since two instances truncate/interleave the same file.
2. If the gate has not finished, do NOT re-run it unchanged. Treat this session's durability gate (380 passed across walk-forward/CPCV/resolution) as the current-HEAD substitute and report both.
3. If another test hangs beyond the deselected `panel_warmup_eliminates_cold_start_flat.py`, deselect it too and report; do NOT flip `panel_warmup=True`, do not weaken validation, do not move thresholds/pins/fixtures/CLI defaults.
4. Do NOT re-open resolution_floor / held-out / §8.5 / V65 or re-run closed falsifications; do NOT re-open carry sourcing offline (probe confirms 0 real carry fields); do NOT treat synthetic ETF fixtures as real-market evidence.
5. Update `HANDOFF_SESSION_CURRENT.md` with the reconciled durability-gate results (or append a dated addendum) and leave this file as the detailed handoff. Do not commit unless explicitly authorized.

## Constraints
- `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no threshold/pin/fixture/CLI-default moves; no weakened validation; serial pytest only; commit only if explicitly authorized.
- Working tree clean at `2b7deff` before this session; only this handoff file is new/uncommitted.

## Approaches already failed / avoided (do not repeat)
- Full 2781-test quant gate unchanged in this environment (~25% per ~1h; ~3+ h total — deterministic blocker; will not finish this session).
- Combined CPCV+resolution in one invocation under a 900s tool timeout (killed; run files separately).
- Re-running closed falsifications (64/64 NOT SUPPORTED, exhausted fixtures).
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults, weakening validation.
- Re-opening carry sourcing offline (0 real carry fields; synthetic inadmissible).
- Treating synthetic ETF fixtures as real-market evidence (explicitly inadmissible).
- Adding another falsification test or V65 (evaluative space exhausted).
- Killing the background gate instances (explicitly prohibited; dual-instance log contention documented).
- Appending a duplicate correction to `FALSIFICATION_CHAIN_FINAL_REPORT.md` (§19 already present from session 389).
- Using stale walk-forward/CPCV figures (195/29) instead of the measured 271/30.

## Verification commands
```
ps -o pid,etime,pcpu,stat -p 31392,33762
tail -c 300 /tmp/quant_gate.log
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_walk_forward.py -q -p no:cacheprovider --tb=short
  # observed: 271 passed in 727.37s
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_cpcv.py -q -p no:cacheprovider --tb=short
  # observed: 30 passed in 141.71s
/tmp/quant_venv/bin/python -m pytest skills/quantitative-backtesting/tests/test_resolution_vs_sample_size.py -q -p no:cacheprovider --tb=short
  # observed: 79 passed in 1440.10s
```

(End of file)