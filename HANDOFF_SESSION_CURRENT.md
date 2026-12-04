# Handoff — Session (current): read-only panel-warmup protocol sweep across base families

## Prior assignment executed
`HANDOFF_SESSION_CURRENT.md` (commit 93b90d0; the later 028d281 was a handoff-doc-only /
control-marker commit, no project progress) left one precise next task: a **read-only
panel-warmup protocol sweep** across the remaining base families on the committed triple
(AAPL/MSFT/GOOGL), per `HANDOFF_SESSION_WARMUP_IMPACT.md:37-38`. Done. No repo files
changed; nothing committed (per the task's "do NOT commit" constraint).

## What changed
- **No repo files modified.** `git status --short` empty before and after.
- All outputs written outside the repo, in `/tmp/warmup_sweep/` (deletable):
  - `run_sweep.py` — the sweep driver (mirrors each family's pinned protocol-sensitivity runner).
  - `warmup_sweep_results.json` — full per-cell metrics, warmup OFF vs ON.
  - `REPORT.md` — human-readable synthesis with delta / sign-flip tables.

## What was actually verified (evidence)
- Environment: pandas 3.1.2, numpy 2.5.5; committed fixtures AAPL/MSFT/GOOGL.csv (1507 rows each).
- Every **OFF** baseline reproduces the committed pinned protocol-sensitivity values exactly:
  SMA 24/12/12 = 0.0363 / 0.0463; TSMOM MSFT 30/12/12 = 1.2195; dual 12/12/12 =
  0.9481 / 0.3914 / DSRp 0.1002; zscore 24/12/12 = 0.4534 / 0.2507 / DSRp 0.6691.
  => the sweep is consistent with the regression guards (no engine change, no drift).
- Full sweep ran foreground to completion (all 4 families x informative protocols x {OFF,ON}).

## The honest findings
1. **Per-asset families (SMA crossover, TSMOM): panel_warmup is a NO-OP.** Every numeric
   metric is byte-identical OFF vs ON; only `summary["panel_warmup"]` differs (False vs True).
   Confirms `walk_forward.py:808-822,1037` (ignored for single-asset / non-book). The default
   decision cannot affect these families.
2. **Dual momentum (panel book): warmup LOWERS Sharpe in 3/4 protocols, RAISES total return
   in 4/4, no sign flip.** Most warmup-sensitive family. At 12/12/12 warmup adds a 4th
   positioned period (3->4), total return +0.4812, Sharpe -0.2004, DSR p 0.1002->0.7423,
   n_trials 3->7 (cold-start dilution had suppressed the first OOS period; warmup recovers it
   but adds trials). dSharpe: 12/12/12 -0.2004, 24/12/12 -0.5905, 36/12/12 +0.1275, 30/12/12 -0.3077.
3. **Multi-pair z-score (panel book): MIXED direction; no sign flip; DSR p stays > 0.10.**
   dSharpe: +0.1139, +0.1506, -0.2068, -0.2725, +0.0954, -0.0778 across the 6 protocols (3 up, 3 down).
4. **NO sign flip in ANY cell of ANY family** on this triple panel (OOS Sharpe keeps its sign
   OFF vs ON everywhere). Flipping the default would not reverse a verdict sign here.
5. **Direction is NOT universal** across families: cross-sectional (prior session) warmup
   RAISES Sharpe; dual momentum LOWERS it (3/4); z-score MIXED. Confirms the prior warning
   "do NOT infer a universal rule from a few cells."

## Recommendation (methodological, not a code change)
Do **NOT** flip `panel_warmup` default to True on the strength of this sweep: (a) no-op for
half the base families; (b) inconsistent direction across panel-book families; (c) it changes
the multiple-testing trial count (periods_with_position) for dual momentum, which would force
re-pinning every dual-momentum DSR number; (d) no sign flips => no verdict is rescued here.
Any future flip needs a dedicated regression-repin session with explicit user approval.

## Approaches already failed / cautions (do not repeat)
- Do NOT read the per-asset "identical" result as a bug: it is the documented no-op; the two
  runs differ only in the recorded `panel_warmup` flag.
- Do NOT copy the TSMOM 6-month short-window protocols for warmup sign-flip claims (degenerate:
  periods_with_position <= 1); the z-score 6-month cells ARE informative (20-day lookback).
- Do NOT change defaults or pinned tests; do NOT commit (this session honored both).
- `background_process` uses a separate FS namespace where the repo is NOT visible — run
  foreground `python3`. Default bash timeout 120 s is too short for the full sweep; use a
  large timeout (the sweep is ~1-2 min but the per-family `-k` pytest sweeps are 100-250 s).

## What remains unresolved (background, not this task)
- `panel_warmup` default flip: still deferred pending user-approved regression-repin (now with
  evidence that direction is inconsistent and it is a no-op for per-asset families).
- `results/` stale omega regeneration (blocked offline — needs never-committed 2515-row
  AAPL.csv + matplotlib). Do NOT retry offline.
- Pre-existing `test_reporting.py` skips/failures (matplotlib/backend env issue).
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests; retirement cosmetic/deferred.

## One precise next task for the next agent
**Add a benchmark-aware WALK-FORWARD falsification test for SMA crossover on the committed
triple (AAPL/MSFT/GOOGL) vs the MSFT buy-and-hold benchmark** — the last base family lacking a
benchmark-aware triple walk-forward guard (cross-sectional was done in 93b90d0; dual/simple/rsi/
tsmom already done). Evidence:
- `test_walk_forward_sma_crossover_real_triple_aapl_msft_googl.py` exists (walk-forward triple,
  **NO benchmark**); `test_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py` exists
  (benchmark-aware, **NOT walk-forward**). No file combines both for SMA.
- SMA is per-asset long-only: mirror the per-asset-then-equal-weight pool construction in
  `test_walk_forward_sma_crossover_protocol_sensitivity_real_triple_aapl_msft_googl.py:156-219`
  (build per-asset `walk_forward_analysis`, pool per-period OOS returns equal-weight), with
  `PARAM_GRID={"fast_period":[20],"slow_period":[50]}`, train/test/step = 24/12/12, commission
  2 bps + slippage 1 bps, `benchmark=` MSFT buy-and-hold, `apply_deflation=True`,
  `validate_pit=True`; honest NOT SUPPORTED verdict; pin metrics captured by running first,
  never tuned to force SUPPORT.
- Verify: `python3 -m pytest <new test> -q` passes; `-k sma_crossover` and `-k cross_sectional`
  stay green. Revert any `results/` timestamp churn. Do NOT commit unless the user explicitly asks.
- (Equally-valid alternative: none — SMA is the last base family without the combined guard.)

(End of file)