Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 268 — §18 panel-alignment fix)

Executed session 267's "One precise next task": pre-registered addendum
§18 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first, then fixed the Series×DataFrame alignment defect in
`_calculate_strategy_returns` (`skills/quantitative-backtesting/scripts/walk_forward.py`),
then added synthetic-data pins.

- Pre-registration §18 (appended): probe evidence, decision (b)
  broadcast-along-rows over (a) averaging per-asset scale factors
  (pre-existing intended semantics = mean across assets of per-asset
  `max_change`, already shipped in `run_backtest.py:571-575`),
  locked scope (exactly two blocks), falsification criteria 1–4,
  verification plan.
- `walk_forward.py` (3 lines, operand order preserved):
  - `max_impact` block: `adv_notional / equity` →
    `adv_notional.div(equity, axis=0)` (linear), and sqrt form →
    `(((max_impact / coeff) ** 2) * adv_notional).div(equity, axis=0)`.
    The multiplication is kept **outside** the division: writing
    `scalar * adv_notional.div(equity, axis=0)` reassociates the
    arithmetic and breaks single-asset byte-parity in the last ulp
    (probed: `.equals` False on single-asset sqrt; fixed by
    preserving `((scalar * adv) / equity)` evaluation order).
  - Participation block: `(_participation_rate_series * adv_notional)
    / equity` → `adv_notional.mul(_participation_rate_series,
    axis=0).div(equity, axis=0)`.
  - Panel `mean(axis=1)` reductions and `fillna(1.0)` unchanged. No
    signature/validation/detector/threshold/CLI-default changes.
- `tests/test_regime_participation_caps.py`: module docstring gains a
  session-268 paragraph (supersedes §17's panel-limitation sentence
  for the return calculator); four new §18 pins at end of file:
  1. `test_panel_flat_participation_cap_binds_independent_recomputation`
     — BBB-first dict panel (AAA at 0.1× volume so mean/min/first-column
     semantics all differ), flat 1e-5 binds and reproduces an
     independent per-bar recomputation (mean-across-assets
     `max_change`), with binding precondition asserted.
  2. `test_panel_regime_participation_cap_binds_and_equals_uniform_flat`
     — explicit causal `regime_series` (all `bear_low`, rate 1e-5)
     panel result `.equals` the flat-cap panel result, ≠ unset.
  3. `test_panel_max_impact_binds_independent_recomputation_both_models`
     — linear 1e-6 and sqrt 5e-4 both bind on the panel and reproduce
     independent recomputations (sqrt compared same-model).
  4. `test_panel_unset_parity_and_impact_disabled_gate` — panel
     omitted-vs-`None` parity; regime mapping with
     `impact_coefficient=0` leaves panel returns unchanged (flat cap
     with impact 0 raises by pre-existing validation at `:3803-3804`,
     so the gate pin uses the regime mapping).
- Environment: shared venv
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`), Python 3.14.4.

## Verified (actually run this session)

- **Defect probed pre-change**: on a synthetic BBB-first dict panel
  (120 bars, block signal), flat 1e-5, linear `max_impact=1e-6`, and
  sqrt `max_impact` (same-model control) capped series all `.equals`
  unset; identical caps bind on single-asset. Pandas shapes probed:
  Series×DataFrame and DataFrame/Series NaN fraction 1.0;
  `.div(axis=0)` 0.0.
- **Byte-parity vs pre-change code** (§18 criteria 1–2, stronger than
  omitted-vs-None): archived HEAD scripts (`git archive HEAD` →
  `/tmp/pre268`), loaded side-by-side. Results (`.equals`):
  panel unset **True**, single unset **True**, single flat **True**,
  single regime **True**, single max_impact linear **True**, single
  max_impact sqrt **True** (after the operand-order fix above),
  panel impact-0 regime **True**. Panel capped paths now differ from
  old (intended): flat/regime/linear totals −0.0644 (unset) → +0.0112;
  sqrt → −0.0114; all four bind vs new unset; panel regime == panel
  flat (new code).
- **Tests**: new §18 pins 4/4 passed (`-k panel`: 5 passed incl. the
  pre-existing panel capacity pin). Full caps file: **68 passed**
  (64 pre-existing + 4 new). Liquidity files: AAPL+MSFT/GOOGL **15
  passed** (5 + 10); three guard suites **10 passed** (25 combined).
  `run_backtest` max_impact/capacity opt-in guards: **2 passed**.
  Walk-forward subsets: `estimate_capacity or participation` **42
  passed**, `monte_carlo` **16 passed**, `optimize` **15 passed** —
  identical to session-267 counts, no published number moved.
- `git diff --check`: clean (one EOF blank line in the prereg fixed).
  `QUANT_ALLOW_HELDOUT` unset throughout. Diff hunks confined to the
  two §18 blocks in `walk_forward.py`, the §18 addendum, and the
  §18 test section/docstring.

## Approaches tried / failed — do not repeat

- (Sessions 242–267, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not combine
  CPCV-heavy suites in one 120s call; probe actual artifacts before
  asserting; do not let a falsification rest on a proxy asserted only
  for positivity; recreate/verify the venv before comparing numbers;
  grep/probe the actual gap before trusting handoff wording; engage
  the causal full-history `regime_series` for the mapping alone or
  short windows silently no-op; do not amend other subparsers' help
  until their slices land; anchor every multi-site edit on the
  assignment line + first positional args, then check `git diff` hunk
  headers before running tests.
- (Session 268) **Do not reassociate the sqrt max_impact formula**:
  `scalar * adv.div(equity, axis=0)` vs `(scalar * adv).div(equity,
  axis=0)` differ in the last ulp and break single-asset `.equals`
  byte-parity (probed False → True after restoring evaluation
  order). Presence of near-identical floats is not byte-parity.
- (Session 268) **Do not probe sqrt vs a linear unset control**: the
  impact *cost* model differs, so capped≠unset proves nothing about
  scaling. Always compare same-model (probed: sqrt capped `.equals`
  sqrt unset pre-fix).
- (Session 268) Flat-cap / max_impact gate parity cannot use
  `impact_coefficient=0` — validation raises (`:3798-3804`,
  pre-existing). Use the regime mapping for gate pins (it validates
  rates fail-fast, then the scaling block skips at impact 0).

## What remains unresolved

- **Monte Carlo direct return calls remain reporting-only**:
  `_monte_carlo_sweep_coefficient` (`walk_forward.py:12468`) and
  `run_monte_carlo` (`:13003`) forward `max_participation_rate=` and
  `max_impact=` but not `regime_participation_rates=`/`regime_series=`
  into their base-return `_calculate_strategy_returns` calls (verified
  by reading both call sites this session; their internal
  `parameter_optimization` calls already scale since §17, and panel
  caps now bind there since §18). Own staged slice (§19) next.
- **`run_backtest.py`**: return calculation remains reporting-only
  (its capacity estimate already consumes the mapping, §10).
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Note: §18 changed opted-in **panel** numbers on every
  already-threaded path (§§13–17) at once, as pre-registered. No
  published real-data panel number in this repo used those caps, and
  all unset/single-asset numbers are byte-identical (verified above).
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Monte Carlo direct-call threading slice (§19)**: pre-register
addendum §19 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first (probe first: a whole-data `_calculate_strategy_returns` base
call with the mapping forwarded binds on single-asset whole data and,
post-§18, on panels — mirroring the §17 probe; both MC call sites are
whole-data calls, so no short-window rescue is needed, but confirm
what `_monte_carlo_sweep_coefficient`'s `data` is at `:12468` vs
`run_monte_carlo`'s at `:13003` before writing scope). Forward
`regime_participation_rates=` and engage the causal full-history
`regime_series` (computed once per call site, gated on the mapping
being non-empty, exactly as §§14–17) in both direct calls; amend only
the monte-carlo subparser's `--regime-participation-rates` help.
Smallest slice with its own falsification criteria and synthetic pins
in `test_regime_participation_caps.py` (MC base returns bind when
opted in; unset byte-identical incl. a `git archive HEAD` check;
impact-0 gate parity via the regime mapping). Watch spillover: the
sweep coefficient's base returns feed DSR/resampling, so opted-in MC
summaries will move — pre-register that. Constraints: anchor edits on
the assignment lines (`returns = _calculate_strategy_returns(data,
signals, commission, ...` at `:12468`; `... args.commission ...` at
`:13003`), check `git diff` hunk headers; do not author V65; keep
`QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; existing
counts must stay green or be explicitly superseded in the addendum
(caps 68, liquidity 5+10, guards 10, walk-forward subsets 42/16/15 —
the monte_carlo subset pins may need §19-superseding updates; probe
which assertions assume reporting-only base returns before editing).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures,
or change any CLI default; real data only for evaluations; tally
stays 64/64.
