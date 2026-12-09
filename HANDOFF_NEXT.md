# HANDOFF_NEXT.md — Next Agent Pointer (2026-12-09, session 219)

**Read `HANDOFF_SESSION_CURRENT.md` first.** It supersedes all earlier
handoffs for current state. Summary of where the project stands:

- Falsification chain: **60/60 NOT SUPPORTED** (V1–V60). V60
  (`sma_crossover` on `crypto_real_expanded`) was executed and its anomalous
  −100% total return traced to a panel-book leverage defect, now fixed and
  guarded (`tests/test_panel_book_normalization_regression.py`).
  `FALSIFICATION_CHAIN_FINAL_REPORT.md` §13 documents the correction;
  verdicts unchanged.
- Remaining work is methodological (final report §8) or, if the next agent
  judges the search space not exhausted, **V61: `ema_crossover` on
  `crypto_real_expanded`** — full bounded instructions are in
  `HANDOFF_SESSION_CURRENT.md` ("One precise next task").

Constraints: do not run held-out unless SUPPORTED; do not weaken validation
or move thresholds; keep the normalization guard and V54–V60 tests green.
