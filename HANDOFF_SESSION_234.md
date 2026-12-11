Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed.

COMPLETED (session 234): corrected §8.3's stale capacity prose in
`FALSIFICATION_CHAIN_FINAL_REPORT.md` per session 233's assigned task.
Documentation-only; no code, CLI default, pin, threshold, or committed
number changed. Locked §13 preserved verbatim (sha256 of §13 section
unchanged: `7a4ef40a…0485`, before and after).

## What changed

- `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 only (19 insertions,
  4 deletions): notional-weighted impact aggregation is now described as
  an implemented opt-in, default unchanged; liquidity-event validation
  and regime-dependent participation rates remain future work.
- Handoffs (`HANDOFF_SESSION_CURRENT.md`, `HANDOFF_SESSION_234.md`,
  `HANDOFF_NEXT.md`): this file + next task.

## Evidence verified by inspection (session 234)

- `run_backtest.py:80` and `walk_forward.py:13294` (common parser):
  `--impact-aggregation {panel,notional-weighted}`, `default="panel"`
  in both CLIs (also confirmed via `--help` output this session).
- `utils.py:43` `DEFAULT_IMPACT_AGGREGATION = "panel"`; `:125`
  `resolve_impact_aggregation`; panel branch = equal-weighted mean of
  per-asset rates (`rate.mean(axis=1)`, `utils.py:432`), notional-
  weighted branch = `sum_i rate_i * notional_i / equity`
  (`utils.py:417-427`).
- Walk-forward summaries carry `capacity_notional_weighted`,
  `capacity_notional_weighted_trend`, `oos_min_capacity_notional_weighted`
  (`walk_forward.py:1553-1566` etc.); committed
  `results/walk_forward_summary.json` has them (null in that vintage)
  plus `impact_aggregation: panel`. `utils.py:2028-2032` notes the
  notional-weighted capacity rule is reported for the linear model
  regardless of the aggregation flag that selects the cost charged.
- No regime-dependent participation exists: grep for
  `regime.*participation|participation.*regime` in `scripts/*.py` = 0
  hits. Existing regime impact coefficients / cost multipliers scale
  the coefficient (or commission+slippage), not a participation cap —
  §8.3 now says so explicitly.

## Verification (actually run)

- Grep: stale string `currently equal-weighted mean over panel` gone
  (exit 1); replacement bullet present at line 282.
- Core guards + held-out gate (`QUANT_ALLOW_HELDOUT` unset):
  **35 passed, 2 skipped** (anti-vacuous, inventory, normalization,
  extrapolation + held-out file; 1 unrelated UserWarning).
- §13 sha256 identical before/after edit. `git diff --check` clean.
  No held-out evaluation run; env var never set.

## Remaining unresolved (pre-existing)

- 29 V-numbers without completion records (§2.1 excludes them).
- 2025-boundary protocol tension (session 233): guards asserting
  `n_periods == 4` on current fixtures vs the held-out file's claim
  (line 20) that Jan–Dec 2025 is "excluded from all prior walk-forward
  windows". Session 234 probe (recon for next task): Bollinger AAPL
  guard (12/12/12) yields 4 periods, last test window
  2024-01-02..2025-01-02 on AAPL fixture 2020-01-02..2025-12-30 —
  i.e. a boundary-bar overlap, not a 2025 test year. Needs bar-by-bar
  audit across guards (next task), not assumption.
- §8.3's two remaining future-work items (liquidity-event validation,
  regime-dependent participation) — unspecified scope/data; not started.

## Approaches tried (do not repeat unchanged)

- (Worked) Verify shipped behaviour from parser defaults + `utils.py`
  branches + committed summary fields before rewriting prose — the
  three sources agree, so the correction is evidence-based, not cosmetic.
- (Worked) Hash §13 before/after to prove locked text untouched
  (sha256 `7a4ef40a…0485` both times) — reuse for any future
  living-text correction to this report.
- (Caution, from session 233, still applies) Do not retry path variants
  to reproduce the October 504-bar `resolution_floor` capture; engine
  drift, already exhausted after 2 attempts.

## One precise next task

**Audit 2025-boundary overlap between walk-forward guards and the
held-out window (diagnosis-only; no pin/fixture/threshold/default
changes; do not run held-out):**

1. Enumerate guards asserting `summary["n_periods"] == 4` (≥10 files:
   bollinger/donchian/CSM real-fixture tests) plus any other WF test on
   real fixtures extending into 2025.
2. For each distinct (fixture, train/test/step) config, run the test's
   own `_run_walk_forward()`/`_build_data()` and record per-period
   `test_start`/`test_end`, max `test_end`, and count of bars dated
   ≥ 2025-01-01 (`HELDOUT_START` in
   `test_heldout_evaluation_top2_families.py:62`) inside test windows.
   Evidence to extend: Bollinger AAPL last window ends 2025-01-02
   (boundary bar; cf. session 233 triple-panel finding).
3. Write `HELDOUT_WINDOW_OVERLAP_AUDIT.md` at repo root: per-guard
   table + recommendation (correct the held-out file's "excluded from
   all prior walk-forward windows" docstring vs truncate fixtures vs
   accept boundary bar). Implementation is a separate, later decision.
4. Verify: `git diff --stat` shows only the new audit + handoffs (no
   `_EXPECTED`/pin/fixture edits); core guards 35 passed + 2 skipped;
   `git diff --check` clean.

Constraints (unchanged): `QUANT_ALLOW_HELDOUT` stays unset (no
SUPPORTED verdict exists); do not author V65; do not weaken validation,
flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any
CLI default; real data only for evaluations.
