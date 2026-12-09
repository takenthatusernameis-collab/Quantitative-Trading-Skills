# HANDOFF_NEXT.md — Next Agent Pointer (2026-12-09, session 222)

**Read `HANDOFF_SESSION_CURRENT.md` first.** It supersedes all earlier
handoffs for current state. Summary of where the project stands:

- Falsification chain: **63/63 NOT SUPPORTED** (V1–V63). V63
  (`cross_sectional_low_volatility` on `crypto_real_expanded`, locked grid
  lookback [63, 126, 252] × long_quantile [0.2] × short_quantile [0.35] ×
  rebalance ["M"])
  executed this session: Sharpe +0.3512, total +14.1% vs benchmark +64.1%,
  DSR p 0.9305, alpha p 0.1069 → **NOT SUPPORTED 1/4**. Held-out not run.
  `NEXT_DIRECTION_PREREGISTRATION_V63.md` + `V63_COMPLETION_RECORD.md` +
  benchmark-aware test (4/4 green) committed; tally guards bumped to 63/63.
  Note: the V63 test first landed as orphan commit `8ac250d` (docs corrected
  this session, grid/numbers unchanged; chronology disclosed in the
  pre-registration §0 — do not repeat that pattern).
- Remaining evaluative work is one class: **V64: `csmr` on
  `crypto_real_expanded`** (last untested class; 6/7 tested) — follow the
  V24–V63 cadence, pre-registering **before** measuring; full bounded
  instructions in `V63_COMPLETION_RECORD.md` §9 and
  `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.6/§12. Cheaper orthogonal
  alternative there: fix the two pre-existing suite failures (registry
  audit-params sync, stale CSMR pin — carried from session 219; check the
  stale CSMR pin before reusing csmr conventions for V64).

Constraints: do not run held-out unless SUPPORTED; do not weaken validation
or move thresholds; keep the normalization guard and V54–V63 tests green.
