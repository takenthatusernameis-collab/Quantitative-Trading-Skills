# Handoff — V20 EXECUTED (Real Futures Time-Series Momentum); NOT SUPPORTED

## What changed
- **V20 executed**: `test_walk_forward_tsmom_benchmark_aware_futures_real.py` implemented and run per `NEXT_DIRECTION_PREREGISTRATION_V20.md`.
- **Verdict: NOT SUPPORTED** — 2/4 criteria passed:
  - OOS Sharpe > 0: **PASS** (0.5498)
  - Total OOS Return > Benchmark: **PASS** (0.4972 vs 0.1512)
  - Deflated Sharpe Ratio p-value < 0.10: **FAIL** (0.8911)
  - Benchmark Alpha p-value < 0.05: **FAIL** (0.2652)
- **Program total**: 20 universes, 64 evaluations, all NOT SUPPORTED.
- **Test file fixed**: Corrected copy-paste artifacts from V19 FX test (FX pair references → futures contracts; "10" → "17" contracts; held-out period comments; cost convention comments).
- **Metrics pinned**: `_EXPECTED` populated from first locked-grid run as regression guard.
- **All 20+ regression guards pass**: cold-start dilution (4), panel_warmup default (3), Protocol C warmup true (5), CPCV cross-family (8), CPCV reality check (6).

## What was verified
- V20 test mirrors V19 FX structure: `_build_panel` with held-out filter `< 2024-12-30`, equal-weight benchmark, `walk_forward_analysis` with Protocol C 24/12/12, 3 bps round-trip (0.0002 commission + 0.0001 slippage), book pricing, `apply_deflation=True`, `validate_pit=True`, `panel_warmup=False`.
- Locked grid executed: `lookback ∈ {63, 126, 252}`, `allow_short=False`, monthly rebalance (3 trials for DSR).
- Held-out exclusion enforced in code and verified non-vacuous (raw fixtures contain held-out rows).
- Four tests pass: basic run, held-out exclusion, falsification criteria, metrics-pinned regression guard.
- Point-in-time validation passes; bias controls engaged.

## What remains unresolved
- **V21 not yet pre-registered** — next agent must author a fresh pre-registration for a genuinely distinct direction (new universe, new hypothesis class, or both).
- Held-out (2024-12-30..2025-12-30) not run for any class (none achieved SUPPORTED); remains clean.

## Approaches already failed (do not repeat)
- 20 universes/classes falsified (V1–V20), 64 evaluations, all honest NOT SUPPORTED.
- **Do NOT re-test:** any V1–V20 universe/class pair; in particular (real futures, TSMOM) closed in V20, (real FX spot, TSMOM) closed in V19, (real large-cap, any of 6 classes) closed in V13–V18, (real commodity ETFs, TSMOM) closed in V9.
- **Do NOT use:** synthetic fixtures for real-universe tests; parameter tuning after seeing results; `panel_warmup=True` without justification; net-exposure pricing for long/short books.

## One precise next task (for next agent)
**Author V21 pre-registration** (`NEXT_DIRECTION_PREREGISTRATION_V21.md`) for a genuinely distinct direction per the decision rule:
- Must be new universe, new hypothesis class, or both (not re-testing any closed pair).
- Must use real-market fixtures (committed or newly fetched with provenance).
- Must specify: universe, hypothesis class, benchmark, exact 4 falsification criteria, Protocol C 24/12/12, costs, book pricing, `panel_warmup=False`, `apply_deflation=True`, `validate_pit=True`, clean held-out period, locked parameter grid.
- Must not run evaluation until pre-registration reviewed and all regression guards pass.

## Constraints for next session
- Do not commit unless explicitly asked.
- Do not run held-out evaluation on 2024-12-30..2025-12-30 (no class has achieved SUPPORTED).
- Do not weaken existing validation or flip `panel_warmup=True`.
- Do not re-test any closed V1–V20 universe/class pair.
- Foreground `python3` only; working tree clean unless committing is explicitly requested.
- Regression guard suites take 1–3 minutes each; use generous timeout (>300s).

(End of file - total 51 lines)