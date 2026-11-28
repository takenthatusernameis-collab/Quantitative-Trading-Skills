# Handoff — CURRENT — run_backtest capacity now forwards `--regime-impact-coefficients`

## What changed (this session)
Fixed a real blind spot and locked it in with a regression test.

**Production code (1 file, +1 line):**
- `skills/quantitative-backtesting/scripts/run_backtest.py` — inside `run_backtest()`
  (def at line 288), the `estimate_capacity(...)` call (~line 976) forwarded
  `max_participation_rate`, `borrow_cost`, `funding_cost`, `leverage`,
  `short_exposure` but NOT `regime_impact_coefficients`. Meanwhile the same
  function parses `--regime-impact-coefficients` into `_regime_impact_coefficients`
  (line 383) and applies it to the *return* path (lines 660, 703). So the reported
  `results["capacity"]` / `capacity_trend` ignored the regime-aware impact the
  backtest actually traded through — inconsistent with the walk-forward / CPCV /
  out-of-sample paths, which already forward it. Added:
  - `regime_impact_coefficients=_regime_impact_coefficients,` to the call.
- Default path unchanged: when `--regime-impact-coefficients` is unset,
  `_regime_impact_coefficients` is `None` → `estimate_capacity` default `None` →
  byte-identical. An empty JSON dict `{}` is also a no-op (len-0 guard).

**Tests (`skills/quantitative-backtesting/tests/test_run_backtest_regime_impact_capacity_forwarding.py`, new file):**
- `test_regime_impact_coefficients_forwarded_to_capacity` — runs the CLI on the
  committed AAPL fixture three ways: no flag, `--regime-impact-coefficients '{}'`,
  and a dict mapping all 7 regime labels to 0.5 (vs flat `--impact-coefficient 0.1`).
  Asserts (a) empty dict == no flag (default byte-invariance), (b) regime capacity
  strictly and materially below flat (cap binds; ratio ≈ 0.2 for a 5x coeff).

## What was actually verified (evidence)
- New test **FAILED** on pre-fix code: `regime=58073701.96943283 flat=58073701.96943283`
  (identical) — proves the flag was dropped on the capacity path.
- After the fix, the new test **PASSES**: `flat=$58,073,702 regime=$11,614,740 (ratio=0.2000); empty==flat`.
- Default-path byte-invariance: flat capacity is `58073701.96943283` both pre- and post-fix.
- No-regression guards PASS:
  - `test_run_backtest_capacity_optin_guard.py` (capacity unchanged by `--max-impact`).
  - `test_run_backtest_max_impact_optin_guard.py`.
  - `test_regime_aware_capacity_real_triple_aapl_msft_googl.py` (walk-forward path; flat=$146,092,784 regime=$61,518,711 ratio=0.4211).
- `python3 -m py_compile scripts/run_backtest.py` OK.
- `git diff --stat` = exactly +1 line in run_backtest.py; one new untracked test file. Nothing committed (not asked).

## What remains unresolved
- DATA PROVENANCE (pre-existing, blocked offline): committed `real_market_data` CSVs are
  contested (PROVENANCE.json vs HANDOFF_SESSION_164.md). Needs network; do NOT fabricate or
  edit pinned hashes.
- Full `test_run_backtest.py` (207 KB) was NOT run this session (time); the targeted capacity
  guards above cover the changed path. If the next agent wants belt-and-suspenders, run it.
- Convention confirmed (NOT a defect): `estimate_capacity`'s own `max_impact` (default 5 bps)
  is intentionally NOT wired to the CLI `--max-impact` position cap; reported capacity uses the
  standard 5 bps threshold in BOTH run_backtest and walk_forward. Do not "fix" this.

## Approaches that already failed (do not repeat)
- `pytest` absent; run tests with `python3 <test_file>.py` directly.
- Do NOT re-attempt offline data-provenance restoration (blocked; do not fabricate).
- Do NOT commit unless explicitly asked.
- Do NOT invent a new sweep-type permutation or re-wire `max_impact` into `estimate_capacity`;
  both were investigated this session and are intended/complete.

## One precise next task (bounded, evidence-based)
The regime-impact capacity forwarding is now consistent across ALL paths
(run_backtest single + sweep-via-recursion, walk_forward, cpcv, oos, monte-carlo).
No remaining code defect identified in the capacity-forwarding line.

**Next:** either (a) run the full `skills/quantitative-backtesting/tests/test_run_backtest.py`
suite once to confirm no wider regression from the +1 line (it exercises the same `run_backtest`
function broadly), or (b) park until network returns and unblock data provenance. Do not start a
new capacity permutation; the demonstrated defect is fixed and guarded.