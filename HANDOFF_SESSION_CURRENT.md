Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed.

COMPLETED (session 235): audited 2025-boundary overlap between walk-forward
guards and the held-out window. The held-out file's claim is ACCURATE —
no walk-forward test window contains bars ≥ 2025-01-01. The "boundary bar"
concern was a misreading of the exclusive `test_end` bound.

## What changed

- `HELDOUT_WINDOW_OVERLAP_AUDIT.md` created at repo root: per-guard tables
  for 15 distinct (fixture, train/test/step) configurations + CSM futures
  (7 periods, held-out excluded in code at 2024-12-30). All show 0 held-out
  bars in test windows.
- Handoffs (`HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_235.md`,
  `HANDOFF_NEXT.md`): this file + next task.

## Evidence verified by inspection (session 235)

- Walk-forward window logic (`walk_forward.py:987-991`): test window is
  `[test_start, test_end)` with `test_end = test_start + test_months`
  (exclusive upper bound). Data slice: `data[(data.index >= test_start) &
  (data.index < test_end)]`.
- All 12/12/12 guards on equity fixtures (AAPL/MSFT/GOOGL, 2020-01-02 to
  2025-12-30): final period `test_start=2024-01-02`, `test_end=2025-01-02`
  → last included bar = **2024-12-31**. Zero bars ≥ 2025-01-01.
- 24/12/12 guards (Donchian param selection, SMA crossover): same final
  test window, zero held-out bars.
- CSM futures benchmark-aware test: held-out enforced in code at
  `HELD_OUT_START = 2024-12-30` (`_build_panel` filters `df.index <
  HELD_OUT_START`); last test window ends 2024-01-02, no overlap.
- Held-out evaluation file (`test_heldout_evaluation_top2_families.py:20`):
  "Held-out period: Jan 2025 - Dec 2025 (excluded from all prior
  walk-forward windows)." **This statement is correct.**

## Verification (actually run)

- Audit script (`audit_heldout_overlap.py`) executed; produced
  `HELDOUT_WINDOW_OVERLAP_AUDIT.md` with per-guard tables.
- Core guards (anti-vacuous, inventory, normalization, extrapolation + 12
  walk-forward tests): **35 passed, 2 skipped** (held-out gate).
- `git diff --stat` shows only `HELDOUT_WINDOW_OVERLAP_AUDIT.md` +
  `audit_heldout_overlap.py` + handoffs (no `_EXPECTED`/pin/fixture edits).
- `git diff --check` clean.
- `QUANT_ALLOW_HELDOUT` stays unset; no held-out evaluation run.

## Remaining unresolved (pre-existing)

- 29 V-numbers without completion records (§2.1 excludes them).
- §8.3's two remaining future-work items (liquidity-event validation,
  regime-dependent participation) — unspecified scope/data; not started.

## Approaches tried (do not repeat unchanged)

- (Worked) Verify walk-forward window logic from source code
  (`walk_forward.py:987-991`) before auditing — exclusive `test_end`
  bound is the key.
- (Worked) Run actual `_run_walk_forward()` for each guard to record
  per-period `test_start`/`test_end` and held-out bar counts — not
  assumptions.
- (Worked) Cross-checked CSM futures test's code-enforced held-out
  exclusion (different mechanism, also correct).
- (Caution) Prior handoffs described "boundary bar overlap" — this was
  a misreading of the exclusive bound; do not repeat that framing.

## One precise next task

**No further audit needed on this issue.** The held-out window claim is
verified correct. Next session should address one of the pre-existing
unresolved items or advance the quantitative research methodology
independently (e.g., V-numbers, future-work items, or new hypotheses).

Constraints (unchanged): `QUANT_ALLOW_HELDOUT` stays unset (no SUPPORTED
verdict exists); do not author V65; do not weaken validation, flip
`panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI
default; real data only for evaluations.
