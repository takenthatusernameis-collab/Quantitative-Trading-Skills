Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 258 — verification of the orphan-landed Monte-Carlo slice)

- **No production code, test, doc, pin, or fixture changed this session.**
  The slice assigned in session 257's handoff (thread
  `regime_participation_rates` through the Monte-Carlo paths in
  `walk_forward.py`) was found **already landed in the tree with no
  handoff** — the orphan-commit pattern recorded in sessions 244–245
  (here the whole repo is the single squashed commit `bfa18b4` with an
  empty message, so there is no per-slice commit to inspect). Present
  and verified by inspection this session:
  - Addendum §9 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
    (probe finding, sweep-row and capacity-detail decisions, gaps,
    falsification criteria) — matches the 257 assignment exactly.
  - `_monte_carlo_sweep_coefficient` accepts `regime_participation_rates`
    next to `max_participation_rate` (`walk_forward.py:12179`) with the
    args-fallback (`:12241`-`12244`); forwarded to its
    `parameter_optimization` call (`:12274`, only when a `--param-grid`
    is searched) and to its whole-data `estimate_capacity` call
    (`:12412`); **not** forwarded into `_calculate_strategy_returns`
    (`:12307` keeps only the flat cap); sweep row surfaces neither key.
  - `run_monte_carlo` parses once via `_parse_regime_participation_rates`
    right after its `max_participation_rate` check (`:12523`), forwards
    at every `_monte_carlo_sweep_coefficient(` call site (impact
    `:12547`, borrow `:12590`, funding `:12630`, latency/fill-rate
    `:12670`, commission `:12709`, slippage `:12750` — the commission
    branch now gains both caps explicitly, per §9 item 2), at its
    `parameter_optimization` call (`:12805`, parsed variable replacing
    the inline `getattr` convention), and at the summary
    `estimate_capacity` (`:13030`); records
    `mc_results["summary"]["regime_participation_rates"]` (`:13064`)
    and the parsed mapping in the persisted config (`:13144`). The
    5-key `capacity_detail` subset is unchanged (§9 decision).
  - CLI `--regime-participation-rates` on the **monte-carlo subparser
    only** (`:14101`); the four existing helps now name all five
    subcommands (`:14074`, `:14086`, `:14117`, `:14143`).
  - 5 new tests in `tests/test_regime_participation_caps.py`
    (36 → 41; MC block at `:1359`-`1570`, CLI-scope test updated to
    presence-on-all-five at `:515`-`525`); module docstring session-258
    paragraph (`:37`-`44`).
  - `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 Monte-Carlo bullet
    (`:442`-`489`), closing with: threading through `run_backtest.py`
    and liquidity-event validation remain future work — accurate.
- **This session's only repo change is this handoff file.** No gap
  against §9 falsification criteria (a)–(e) was found (see Verified);
  nothing needed fixing. Probe kept outside the repo at
  `/home/runner/work/_temp/kilo-tmp/kilo/probe_258_verify.py`.
- Environment note: the venv prior sessions used
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`) did **not** exist in
  this fresh environment and system python lacks numpy. Recreated it
  this session from `skills/quantitative-backtesting/requirements.txt`
  + pytest: Python 3.14.4, numpy 2.5.4, pandas 3.1.1, pytest 9.2.0 —
  identical versions to prior sessions, so all numbers below are
  comparable. Recreate the same way if it vanishes again; do not fall
  back to system python.

## Verified (actually run)

- Independent probe first (`probe_258_verify.py`, outside repo):
  `_monte_carlo_sweep_coefficient` has the parameter;
  `_parse_regime_participation_rates('{"bear_low": 0}')` raises
  `ValueError` ("must be positive and finite"); on the synthetic
  500-bar fixture with uniform binding rate 0.0001 the sweep-row
  capacity recomputes **exactly** from raw bars as
  `min(impact, 0.0001 * ADV) / (1 + 0.03 * (1/252))` =
  64972.511094257265 (ADV 649802459.1701, last regime `bull_low`),
  uncapped row = impact/drag = 649725.1109425727, ratio exactly 0.1;
  neither key surfaced in the sweep row; `sharpe_ratio`/`total_return`
  identical capped vs unset (reporting-only).
- `tests/test_regime_participation_caps.py`: **41 passed** (26s) —
  covers §9 (a) binding sweep + summary recomputation, (b) unset
  parity including resampled metrics, (c) parse-time `ValueError`
  (CLI exit 1), (d) sweep-helper args-fallback + explicit override via
  monkeypatched `parameter_optimization` capture, (e) CLI scope
  presence-on-all-five.
- Guard suites (`test_run_backtest_capacity_optin_guard`,
  `test_run_backtest_max_impact_optin_guard`,
  `test_anti_vacuous_collection_guard`,
  `test_falsification_chain_inventory_regression`,
  `test_final_report_resolution_table_regression`,
  `test_regime_cost_multiplier`, `test_regime_detection`,
  `test_regime_conditioned_falsification`): **79 passed** — the same
  79 as sessions 255–257, so 41 + 79 = 120 with the caps file.
- `tests/test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed** (226 deselected, 108s); `-k "monte_carlo or
  monte-carlo"`: **16 passed**; `-k optimize`: **15 passed** — all
  identical to session 257's counts, confirming no published number
  moved.
- `test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py`:
  **2 passed**.
- CLI `--help` grep re-verified manually: `--regime-participation-rates`
  present on all five subcommands (walk-forward / cpcv / out-of-sample /
  optimize / monte-carlo). `QUANT_ALLOW_HELDOUT` unset (checked);
  working tree otherwise clean.

## Approaches tried / failed — do not repeat

- (Sessions 242–257, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not describe
  realized-vs-helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call; do not surface
  Monte-Carlo summary-only keys in sweep rows; do not thread a new
  parameter through every path/CLI in one slice (stage it); do not put
  a partially-consumed flag on the common CLI parser; probe before
  assuming forwarding exists (254: it did; 255/256/257/258: it did
  not — `**kwargs` silently swallowed it, or `TypeError` here).
- (Session 258, this session) Do not assume a landed slice with no
  handoff is correct **or** re-implement it blindly: the MC slice was
  used as pre-registered, probed independently, and only then trusted.
  Do not assume the shared venv path persists across environments —
  recreate from `requirements.txt` if missing, and verify versions
  match prior sessions before comparing numbers.

## What remains unresolved

- §8.3: threading through `run_backtest.py` (the last consumer) and
  validation against a known liquidity event (no event dataset
  committed) remain future work. After the `run_backtest.py` slice,
  every capacity-reporting path in the skill consumes the flag.
- §8.5: borrow-cost realism audit detail and the crypto funding-rate
  limitation (Yahoo spot lacks funding rates) remain open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only (unchanged in every slice).

## One precise next task

Thread `regime_participation_rates` through **`run_backtest.py`** —
the last §8.3 consumer — exactly as `max_participation_rate` is
threaded there today; addendum §10 to
`METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first
(scope locked before implementation, probe-verified findings
recorded). Evidence from this session's inspection (line numbers
current as of this handoff; re-derive before editing):

- `run_backtest.py` has **no** `--regime-participation-rates` flag and
  no such parameter anywhere (grep: zero hits). Its single
  `estimate_capacity` call is at `:976`-`983` (whole-window `_cap_frame`,
  single-asset and panel branches), forwarding today only
  `max_participation_rate` (validated fail-fast at `:432`-`438`,
  reporting-only — the backtest loop's own position scaling is a
  separate path and stays untouched, as in every prior slice).
  `results["capacity"]` / `results["capacity_trend"]` come from that
  one call (`:984`, `:990`); there is **no** `capacity_detail` subset
  dict in this file, so no detail-dict decision is needed.
- Probe first (synthetic 500-bar fixture, uniform binding rate 0.0001
  over every detector label, impact coefficient 0.5, mirroring
  `probe_258_verify.py`): passing `--regime-participation-rates` to the
  CLI/parser today must fail as unrecognized (or, if set on an args
  namespace by hand, be silently ignored with capacity at the uncapped
  impact value and no recorded key) — record whichever the probe
  actually shows; do not assume. A direct `estimate_capacity` call
  with the same rates is the binding cross-check.
- **Parser decision (explicit, probe + record in §10):** the walk-forward
  JSON parser `_parse_regime_participation_rates` lives in
  `walk_forward.py` (`:11012`), which `run_backtest.py` already imports
  from (`:55`-`62`: `estimate_capacity` etc.), so importing it is
  available. But this file's local regime-dict convention parses
  `regime_impact_coefficients` / `regime_cost_multipliers` inline at
  `:383`-`397` with errors **silenced to `None`**, unlike the
  fail-fast (§8.3 slices) behaviour. Decide explicitly which governs:
  fail-fast via the imported parser (consistent with sessions
  253–258 and with this file's own `--max-participation-rate`
  validation at `:432`-`438`, which fails loudly precisely so a
  misconfigured run cannot silently report no cap) is the recommended
  default — record the decision and rationale in §10 either way; do
  not silently inherit the silencing convention.
- Gaps to close: (1) CLI `--regime-participation-rates` (JSON string)
  next to `--max-participation-rate` (`:86`), help naming the
  run_backtest path and the fallback-to-flat semantics, opt-in /
  unset-unchanged wording in the established style; (2) parse once in
  `run_backtest()` right after the `max_participation_rate` validation
  (`:438`), forwarded to the single `estimate_capacity` call
  (`:976`); (3) sweep propagation: `_run_backtest_sweep_coefficient`
  (`:1120`) builds `SweepArgs` by copying `base.__dict__` (`:1147`-`1158`)
  and calls `run_backtest` at `:1161`, so the raw CLI string propagates
  automatically — verify by probe/test that every sweep point binds,
  rather than adding a parameter there (no args-fallback helper is
  needed if the copy carries it; record what the probe shows);
  (4) recording: the parsed mapping next to **every**
  `max_participation_rate` recording in this file — the results config
  dict at `:892` and the CSV summary row at `:1848` (dict copy or
  `None` when unset/empty) — and decide explicitly (record in §10)
  whether a top-level `results["regime_participation_rates"]` key is
  added next to `results["capacity"]`; default to adding it only if a
  probe shows the results dict is the artifact consumers read for the
  flat cap today (it is not recorded top-level today — verify).
- Pin with synthetic-data tests in
  `tests/test_regime_participation_caps.py` (extend the module
  docstring with a session-259 paragraph) asserting: (a) with a binding
  uniform rate, the reported capacity (and trend last point) recompute
  independently from the raw bars as `min(impact_capacity, rate_last *
  binding_ADV) / (1 + cost_drag * holding_period_years)` for the
  fixture's leverage/funding pins (whole-window call, as sessions
  254–258); (b) with the parameter unset, capacity/trend and every
  return/metric are unchanged and recorded keys are `None`; (c) an
  invalid mapping is rejected with the §10-decided behaviour (pin
  whichever the probe shows); (d) CLI end-to-end artifact check
  (config/CSV recording, capacity binds) following the existing
  `_run_monte_carlo_cli` pattern, plus a sweep-point binding check if
  item (3)'s probe shows sweeps consume it. Update
  `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3 with the session-259
  bullet (and adjust the session-258 bullet's closing "remain future
  work" line only in the new bullet's terms — do not rewrite history).
  Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only
  for evaluations; do not weaken validation or change any CLI default;
  reporting-only (returns/positions identical with and without the
  parameter — assert in the unset-parity test); guard suites
  (`test_run_backtest_capacity_optin_guard`,
  `test_run_backtest_max_impact_optin_guard`, anti-vacuous +
  inventory + resolution-table regressions, regime suites) and the
  `test_walk_forward.py` capacity monte_carlo/optimize subsets must
  continue to pass at their current counts (79 / 42 / 16 / 15).
  After this slice, the only remaining §8.3 item is liquidity-event
  validation (no event dataset committed — do not fabricate one).
