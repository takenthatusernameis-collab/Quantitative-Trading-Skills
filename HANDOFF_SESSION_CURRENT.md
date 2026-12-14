Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 270 — §20 run_backtest threading + §19 fixture fix)

Executed session 268's recorded next task sequence: HEAD (790211c,
session 269) had already shipped the §19 Monte Carlo slice without a
handoff and with one broken pin, so this session first verified/fixed
§19, then executed §19's recorded out-of-scope item as §20.

- **§19 verification/fix (test-only):** HEAD's
  `test_run_monte_carlo_direct_call_forwards_mapping` failed with
  `AttributeError: 'types.SimpleNamespace' object has no attribute
  'output'` — `run_monte_carlo` reaches `_run_latency_fill_rate_sweep`
  (`walk_forward.py:12869`, `Path(args.output)` at `:210`) before the
  direct call, and the pin's `_args` helper never set `output`
  (production CLI always does). Fix: `ns.output = str(tmp_path)` in
  the pin's helper. No production change. After the fix the caps
  file passed 72/72, verifying the shipped §19 slice.
- **Pre-registration §20** (appended to
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
  before implementation): probe evidence, locked scope,
  falsification criteria 1–5, verification plan. Supersedes three
  §10 reporting-only pins (named in the addendum).
- **`run_backtest.py`** (57 lines):
  - Import `regime_participation_rate_series` from `utils`.
  - After the fail-fast mapping parse (`:449`), engage causal
    regimes when the mapping is non-empty and `regimes is None`
    (first-asset close, `detect_combined_regime`, reindexed to
    `raw_returns.index` — the `:400-408` convention; reused when
    already detected, so impact/cost legs unchanged).
  - Participation scaling block after the `max_impact` block,
    mirroring the calculator block (`walk_forward.py:3998-4020`)
    verbatim incl. post-§18 `axis=0` broadcasts and panel
    `mean(axis=1)`. Gated on: mapping series built via
    `regime_participation_rate_series(regimes, mapping,
    index=raw_returns.index, default=max_participation_rate)`,
    `impact_coefficient > 0`, `volume is not None`,
    `held_book is None` (net-exposure only). Flat-only remains
    reporting-only on this path (recorded out-of-scope).
  - `--regime-participation-rates` help amended (this parser only).
    No signature/validation/detector/threshold/result-key/default
    changes. Sweep paths inherit scaling via existing
    `run_backtest()` calls.
- **`tests/test_regime_participation_caps.py`**: docstring gains a
  session-270 paragraph; three §10 pins superseded (return-parity
  assertions → binding assertions; capacity/config/recording
  assertions unchanged): `..._unset_regime_rates_leave_capacities_
  unchanged`, `..._direct_records_config_and_trend`,
  `..._sweep_propagates_regime_participation_rates`. Three new §20
  pins: direct single-asset binding with full independent pipeline
  recomputation (`.equals`, binding precondition asserted);
  dict-panel + MultiIndex-panel binding (400 bars); unset
  omitted-vs-`None`-vs-`{}` parity + impact-0 gate. Plus the §19
  fixture fix above. Caps file: 75 tests (72 + 3 new).

## Verified (actually run this session)

- **§20 probe pre-change**: uniform 1e-4 / 1e-5 / last-only 1e-4 all
  bind capacity 10x (64980.2 vs 649802.5) with returns `.equals`
  unset. Post-change: all three differ (uniform 1e-4 total
  −0.0464 vs −0.0247 unset); capacity values unchanged; impact-0
  mapped `.equals` impact-0 unset.
- **Byte-parity vs archived HEAD** (`git archive HEAD` run_backtest,
  loaded side-by-side): unset returns `.equals` True, capacity
  identical (649802.4591700656); impact-0 mapped returns `.equals`
  True (capacity None both).
- **Tests**: caps file + `test_run_backtest.py` **207 passed**
  (caps 75 collected). Walk-forward subsets with prior expressions:
  `estimate_capacity or participation` **42**, `monte_carlo` **16**,
  `optimize` **15** — identical to session-268 counts. Liquidity
  files (AAPL + MSFT/GOOGL) + adjustment/PIT guards + both
  run_backtest opt-in guards: **30 passed** combined.
- `git diff --check` clean. `QUANT_ALLOW_HELDOUT` unset (verified
  via env). Diff confined to the three files above.

## Approaches tried / failed — do not repeat

- (Sessions 242–269, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not combine
  CPCV-heavy suites in one 120s call; probe actual artifacts before
  asserting; do not let a falsification rest on a proxy asserted only
  for positivity; recreate/verify the venv before comparing numbers;
  grep/probe the actual gap before trusting handoff wording; engage
  the causal full-history `regime_series` for the mapping alone or
  short windows silently no-op; do not amend other subparsers' help
  until their slices land; anchor every multi-site edit on the
  assignment line + first positional args, then check `git diff`
  hunk headers before running tests; do not reassociate the sqrt
  max_impact formula (breaks byte-parity in the last ulp); do not
  probe sqrt vs a linear control; flat-cap gates cannot use
  `impact_coefficient=0` in the calculator (validation raises).
- (Session 270) **Do not ship a slice whose new pins were never run**:
  HEAD's §19 pin failed on a missing `args.output` attribute because
  `run_monte_carlo` touches it (latency/fill sweep) before the direct
  call under test. When a pin drives a full CLI-entry function,
  mirror every attribute that function touches on the way to the
  assertion point, not just the ones the slice added — `_mc_sweep_args`
  was built for the sweep helper, which never reads `output`.
- (Session 270) Presence of a capacity bind is not a returns bind:
  capacity is frame-only (`estimate_capacity` never sees positions),
  so §10's capacity pins stayed green while returns were
  reporting-only. Probe returns directly before asserting parity.

## What remains unresolved

- **Flat-only `max_participation_rate` in `run_backtest.py` remains
  reporting-only** (capacity-only), while the calculator scales
  positions for the flat cap (`walk_forward.py:3991-3996` fallback
  series). Recorded §20 out-of-scope asymmetry. Own slice (§21).
- **Book-mode participation scaling**: neither entry point scales
  `held_book` for participation caps (both scale it for
  `max_impact`). Unchanged; larger design question, not a slice.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Note: §20 changed opted-in `run_backtest()` numbers (returns,
  metrics, trades, sweep rows) whenever a mapping is set, as
  pre-registered. No published real-data number in this repo used
  the mapping on this path (all §10 pins are synthetic), and every
  unset number is byte-identical (verified above).
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Flat-cap run_backtest scaling slice (§21)**: pre-register addendum
§21 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
first (probe first: flat `--max-participation-rate` alone on
`_walk_forward_data` binds run_backtest capacity but leaves returns
`.equals` unset, while `_calculate_strategy_returns` with the same
flat rate scales — mirror the §20 probe). Extend the §20 block's
series construction with the calculator fallback (`:3991-3996`): when
no mapping is present but the flat rate is set, build the constant
flat series on `raw_returns.index` and scale under the same gates
(impact > 0, volume present, `held_book is None`); detection-failure
with mapping+flat should likewise fall back to the flat series
(calculator semantics). Amend only `run_backtest.py`'s
`--max-participation-rate` help. Watch spillover: search
`test_run_backtest.py` and the caps file for pins that set a flat
rate on the run_backtest path and assert return parity (the
opt-in guard suites passed this session but may pin capacity-only
behaviour); pre-register every superseded pin before editing.
Constraints: anchor edits on the §20 block; check `git diff` hunk
headers; unset-everything byte-parity vs archived HEAD required;
do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only
for evaluations; existing counts must stay green or be explicitly
superseded in the addendum (caps 75, walk-forward subsets 42/16/15,
liquidity+guards 30).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures,
or change any CLI default; real data only for evaluations; tally
stays 64/64.
