# HANDOFF_NEXT.md — Next Agent Pointer (2026-12-10, session 225)

**Read `HANDOFF_SESSION_CURRENT.md` first.** It supersedes all earlier
hand offs for current state. Summary of where the project stands:

- Falsification chain: **64/64 NOT SUPPORTED** (V1–V64). V63
  (`cross_sectional_low_volatility` on `crypto_real_expanded`, locked grid
  lookback [63, 126, 252] × long_quantile [0.2] × short_quantile [0.35] ×
  rebalance ["M"]) executed session 222: Sharpe +0.3512, total +14.1% vs
  benchmark +64.1%, DSR p 0.9305, alpha p 0.1069 → **NOT SUPPORTED 1/4**.
  V64 (`cross_sectional_mean_reversion` on `crypto_real_expanded`) executed
  and verified session 222: 4/4 tests green, honest NOT SUPPORTED 0/4
  (OOS Sharpe −0.0605, total +4.08% vs benchmark +64.08%, DSR p 0.9777,
  alpha p 0.3936), pre-registered before measurement, pinned `_EXPECTED`
  reproduces, `V64_COMPLETION_RECORD.md` written. Tally guards bumped to
  64/64.
  Note: the V63 test first landed as orphan commit `8ac250d` (docs corrected
  session 222, grid/numbers unchanged; chronology disclosed in the
  pre-registration §0 — do not repeat that pattern).
- **Audit-params sync fixed** (session 223): `test_run_backtest.py` now has
  all 17 registered strategies in `_AUDIT_PARAMS` with appropriate parameters;
  test data window increased to 500 periods for CarryStrategy fallback.
  **132/132 tests pass**.
- **Stale CSMR commodity pin fixed** (session 224): root cause was template
  copy, not drift — the pin duplicated V45 sma_crossover metrics verbatim and
  no V-record owns commodity_real + CSMR. Re-pinned from measured `_run()`
  (Sharpe −1.0789, total −41.8% vs benchmark +17.3%, DSR p 0.99997, alpha p
  0.0403 → NOT SUPPORTED 1/4, n_trials 12); file provenance corrected.
  Commodity CSMR guard 4/4, guards + `test_run_backtest.py` green.
- **Evaluative work on current fixtures is EXHAUSTED.** `crypto_real_expanded`
  is 7/7 (csm V58, tsmom V59, sma_crossover V60, ema_crossover V61,
  dual_momentum V62, cslv V63, csmr V64). No remaining untested
  universe/class pair. Do not author V65.

Constraints: do not run held-out unless SUPPORTED (no SUPPORTED verdict
exists, so held-out stays unevaluated); do not weaken validation or move
thresholds; keep the normalization guard and V54–V64 tests green, warmup
guards, inventory guard, and `test_run_backtest.py` (132/132). Next
agent should execute the one precise task in `HANDOFF_SESSION_CURRENT.md`:
sweep the remaining "V45 commodity_real CSMR" mislabels (V64 test/prereg,
final report §2.3/§8.6 addendum) — documentation only, tally unchanged —
then, separately, a methodological pre-registration from final-report
§8.1–§8.5. Do not author V65.
