Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 262 — §12 MSFT+GOOGL liquidity-event validation)

Executed session 261's "One precise next task" (§8.3 extension to
MSFT + GOOGL), pre-register addendum §12 first, probe, then pin
arithmetic only. Probe (re-derived independently from raw bars before
any edit, not hardcoded from session 261's scoping numbers): both
fixtures 1507 bars 2020-01-02..2025-12-30; all 24 stress-window bars
(2020-02-19..2020-03-23) `unknown` on both; loop-vs-rolling capacity
max abs difference 0.0 on both (AAPL re-probed as control, §11 numbers
exact); flat and regime-capped readings bit-identical on both names
(last label `bull_low` unmapped → effective rate `None`; equality via
impact binding 0.001 < every mapped cap).

- `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`: §12
  addendum appended before tests were written (locked window/params
  identical to §11, file decision, pin forms) + §12 verification record.
- New `skills/quantitative-backtesting/tests/test_liquidity_event_capacity_validation_real_msft_googl.py`:
  dedicated file per §12's explicit decision (AAPL file unchanged),
  the 5 §11-form tests parametrized over MSFT/GOOGL = **10 tests**:
  span/labels, trend aggregates vs raw-bar recomputation, last-bar
  equality, flat == regime-capped, per-period impact-limited stress
  capacity, and the session-261 loop-recomputation median pins
  (pre n=32, stress n=24). Direction recorded in docstrings, never
  asserted as an inequality.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3: session-262 bullet
  appended (history untouched).
- No script, fixture, detector, threshold, or CLI changes. Changes
  are **uncommitted** in the working tree; commit only per repo
  convention/instruction.
- Environment: shared venv
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`), Python 3.14.4 /
  numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0 — same as sessions 254–261.

## Verified (actually run this session)

- Probe: MSFT volume medians 71,353,900 (in-window) vs 27,748,950
  (pre); GOOGL 59,446,000 vs 30,258,000 — session-261 scoping numbers
  reproduce exactly. Trend aggregates: MSFT min 3395301.45 / median
  8183169.59 / max 15102163.85 / last 11138745.20; GOOGL min
  1725249.98 / median 4015677.22 / max 15130693.12 / last 9739518.93
  (n_periods 1507 each).
- **Hypothesis outcome (per name):** falsified on MSFT and GOOGL
  alike — median recomputed capacity rises in-window on both
  (stress/pre ratios ≈2.1193 / ≈1.2047), so ADV-based capacity does
  not contract in the stress window on any of the three committed
  single-name fixtures. Recorded in the test docstrings, §12 record,
  and final report; asserted nowhere as an inequality.
- Pre-edit baseline: AAPL liquidity (5) + caps (47) = 52 passed.
- Post-edit: new file **10 passed**; combined AAPL (5) + new (10) +
  three guard suites + two run_backtest opt-in guards = **27 passed**;
  caps file **47 passed**; `test_walk_forward.py -k "estimate_capacity
  or participation"` **42 passed**, `-k "monte_carlo or monte-carlo"`
  **16 passed**, `-k optimize` **15 passed** — all at prior counts, so
  no published number moved. `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–261, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not combine
  CPCV-heavy suites in one 120s call; do not surface summary-only keys
  in sweep rows; do not put a partially-consumed flag on the common
  CLI parser; probe actual artifacts (rc, keys, scalar-vs-dict) before
  asserting against them; do not assume CLI `"null"` spells unset;
  recreate/verify the venv before comparing numbers; do not let a
  falsification rest on a proxy asserted only for positivity.
- (Session 262) Do not parametrize the frozen AAPL liquidity file to
  add names: §12 recorded the dedicated-file decision explicitly
  (history/docstring stay byte-identical; per-name verdicts explicit;
  bounded helper duplication). Same reasoning applies to the next
  slice — decide file placement in the pre-registration, not ad hoc.
- Do not treat probe ratios (≈2.12 / ≈1.20) as results to pin: they
  are scoping evidence; tests pin recomputed medians and record the
  direction only.

## What remains unresolved

- §8.3 liquidity-event validation is now complete on all three
  committed single-name fixtures (AAPL §11 + MSFT/GOOGL §12, each
  falsified). Remaining §8.3-adjacent gap, carried since session 253:
  backtest-loop participation scaling (`_calculate_strategy_returns`)
  still uses only the flat `max_participation_rate`; regime caps
  affect the reported capacity estimate only, on every path.
- §8.5: borrow-cost audit detail (`AUDIT_BORROW_COST_REALISM.md` is
  RESOLVED & VERIFIED for the short-capable TSMOM triple) and the
  crypto funding-rate limitation (Yahoo spot lacks funding rates;
  `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remain open.
  The §8.5 real-split pin series is complete in the tree on all three
  aggregate paths; the final report's session-247 "remains the
  follow-on" line is chronology-locked history — do not re-open.

## One precise next task

**§13 (new addendum) — function-level regime-aware participation
scaling in `_calculate_strategy_returns`: pre-register first, probe,
then implement the smallest opt-in slice (no caller threading yet).**
Evidence this session (re-verify before editing): the scaling block is
a single site, `scripts/walk_forward.py:3887-3908` in
`_calculate_strategy_returns` (signature `:3616` has
`max_participation_rate`; `:3617` already accepts a causal
`regime_series`), computing `max_change = rate * adv_notional / equity`
with the scalar flat rate (panel branch averages via
`max_change.mean(axis=1)` at `:3893-3894`); the pure helper
`regime_participation_rate_series` already exists in `scripts/utils.py`
(sessions 253+) and backs every `estimate_capacity` reading. Sessions
254–258 explicitly did **not** forward regime caps into any
`_calculate_strategy_returns` call — that non-forwarding is the gap
this slice probes (verify each call site by grep/probe, do not assume).

- §13 locks, before code: parameter placement next to
  `max_participation_rate` (default `None`); regime source (passed
  `regime_series` when given, else causal `detect_combined_regime` on
  the first-asset close, mirroring `estimate_capacity`); fallback
  (flat rate for unmapped/NaN periods; no cap when neither applies);
  whether a regime-only mapping (no flat rate) activates scaling under
  the current `impact_coefficient > 0 and volume is not None` gate —
  decide explicitly from probe evidence and record it; fail-fast
  validation (finite, > 0, non-bool) mirroring the entry checks;
  panel-branch interaction with the `mean(axis=1)` averaging.
- Implementation scope for this slice: the function-level slice only
  (mirroring §2's staging for `estimate_capacity`). Threading through
  `walk_forward_analysis` / CPCV / OOS / optimize / Monte-Carlo /
  `run_backtest.py` is the following slice, not this one. With the
  parameter unset, every return/position number must be byte-identical.
- Pins (synthetic data, in `tests/test_regime_participation_caps.py`
  with a session-263 docstring paragraph, or a dedicated file if §13
  so decides): (a) with a binding per-period rate, scaled positions
  recompute independently by per-bar loop from raw bars; (b) unset
  parity (returns byte-identical); (c) invalid rates rejected
  fail-fast; (d) monotonicity — a stricter rate weakly lowers every
  |position change|. Reporting-only precedent does **not** apply here:
  this slice intentionally changes positions/returns when opted in,
  so §13 must state that explicitly (it is the first §8.3 slice that
  is not measurement-only).
- Constraints: do not author V65; keep `QUANT_ALLOW_HELDOUT` unset;
  real data only for evaluations; no detector/threshold changes; no
  CLI default changes; guard suites, caps (47), liquidity (5 + 10),
  and the walk-forward capacity/monte_carlo/optimize subsets
  (42 / 16 / 15) must stay green.
