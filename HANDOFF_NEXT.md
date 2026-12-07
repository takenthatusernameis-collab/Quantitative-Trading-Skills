# Handoff — Next Session: Author V21 Pre-Registration

## One precise next task

**Author V21 pre-registration (`NEXT_DIRECTION_PREREGISTRATION_V21.md`)** for a genuinely distinct direction per the decision rule (fresh universe, fresh hypothesis class, or both).

## Requirements for V21 pre-registration

1. **Genuinely distinct** from all 20 prior directions (V1–V20):
   - V1–V6: synthetic universes (all closed)
   - V7: real FX spot + Carry+MR (closed)
   - V8: synthetic equity + volatility targeting (closed)
   - V9: real commodity ETFs + TSMOM (closed)
   - V10: real futures fixtures committed but never evaluated (now V20 evaluated)
   - V11–V12: synthetic equity variations (closed)
   - V13–V18: real large-cap single-name + 6 hypothesis classes (all closed)
   - V19: real FX spot + TSMOM (closed)
   - V20: real futures + TSMOM (closed, just executed)

2. **Must specify** (template Sections 0–10):
   - Section 0: Why distinct (universe axis, hypothesis axis, or both)
   - Section 1: Chosen direction (universe, hypothesis, benchmark)
   - Section 2: Four falsification criteria (OOS Sharpe > 0, OOS Return > Benchmark, DSR p < 0.10, Alpha p < 0.05)
   - Section 3: Exact held-out period (clean, never used)
   - Section 4: Universe specification (committed fixtures or new fetch with provenance)
   - Section 5: Hypothesis & falsification
   - Section 6: Methodological controls (PIT, deflation, book pricing, panel_warmup=False, held-out exclusion in code)
   - Section 7: Implementation notes (builder, test file name, factory pattern)
   - Section 8: Locked parameter grid (pre-registered, not tuned)
   - Section 9: Data provenance
   - Section 10: Sign-off

3. **Must use real-market fixtures** (committed or newly fetched with sha256 provenance).

4. **Must not run evaluation** until pre-registration reviewed and all regression guards pass.

## Context from current session

- V20 executed (git HEAD): real futures TSMOM → NOT SUPPORTED (DSR p=0.8911, Alpha p=0.2652; 2/4 passed).
- Program total: 20 universes, 64 evaluations, 64/64 NOT SUPPORTED.
- `futures_real` fixtures (17 contracts) evaluated in V20; held-out 2024-12-30..2025-12-30 clean.
- All 20+ regression guards pass (baseline green for V21).
- V20 test file: `skills/quantitative-backtesting/tests/test_walk_forward_tsmom_benchmark_aware_futures_real.py` with pinned `_EXPECTED` metrics.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024-12-30..2025-12-30 (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V20 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).

(End of file - total 34 lines)