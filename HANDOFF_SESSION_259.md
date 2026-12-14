Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset, verified this session; no SUPPORTED verdict exists).

## What changed (this session, 259 — verification + repair of the orphan-landed run_backtest slice)

The slice assigned in session 258's handoff (thread
`regime_participation_rates` through `run_backtest.py`, addendum §10)
was found already landed in the tree as commit `c4cdae8` with **no
handoff** — the orphan-commit pattern (sessions 244–245, 258). Unlike
session 258's slice, this one had **never passed its own tests**:
probe-verified defects, all fixed this session:

- **Production bug (regression):** the csv block in `main()`
  referenced bare `regime_participation_rates`
  (`run_backtest.py:1864`), a local of `run_backtest()` — so
  `--output-format csv` crashed with `NameError` on **every** run
  (probe: rc=1, csv mode, capped and unset alike). Fixed by deriving
  the parsed mapping from `results["config"]` (the pattern already
  used at `:1596`/`:1619` in the same function). Also corrected the
  CLI help's recording claim ("summary config" → results config + csv
  row; the tear-sheet JSON has no config object).
- **Tests assumed artifacts that do not exist:** the landed tests
  asserted `artifact["config"]` (tear-sheet JSON has only
  symbol/strategy/metrics/...), `metrics["capacity"]` as a breakdown
  dict (it is the scalar cost-adjusted capacity from
  `results["capacity"]`), `metrics["capacity_trend"]` (dict metrics
  are scalar-filtered out of the tear sheet), and `artifact["impact_sweep"]`
  rows with `config`/`capacity` (sweeps write a separate
  `run_backtest_impact_sweep.json` → `{"results": [...]}` whose rows
  surface only return metrics). All rewritten to the actual artifacts
  (see Verified). The landed `_run_backtest_cli` helper also wrote
  every run into one shared `tmp_path/out`, so multi-run tests read
  the last run's artifact — now each call gets a unique subdirectory.
- `tests/test_run_backtest.py`: exact CSV-column pin updated (+1
  additive column `regime_participation_rates`); that test was failing
  at HEAD on both the crash and the column set.
- `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`:
  §10 verification record appended (parser decision, recording
  decisions, sweep convention, the NameError defect, trend pinning).
- `FALSIFICATION_CHAIN_FINAL_REPORT.md` §8.3: session-259 bullet added
  (session-258 bullet's closing line kept as history; the new bullet
  supersedes it in its own terms).
- Test module docstring: session-259 paragraph.
- Core threading verified correct as landed (probe, before any fix):
  binding uniform rate 0.0001, leverage 2.0, funding 0.03 →
  `metrics.capacity` = 64972.511094257265, exactly the independent
  recomputation `min(impact, rate_last*ADV)/(1+0.03/252)`; invalid
  mappings fail fast with `ValueError` from the imported parser.
- Environment: the shared venv
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`) existed this session
  with the same versions as sessions 254–258 (Python 3.14.4, numpy
  2.5.4, pandas 3.1.1, pytest 9.2.0). System python differs slightly
  (numpy 2.5.5/pandas 3.1.2) — use the venv.
- Changes are **uncommitted** in the working tree (5 files modified +
  this handoff); commit only per repo convention/instruction.

## Verified (actually run)

- Independent probe first (outside-repo snippets via the test module's
  own helpers): core binding recomputes exactly (above); csv mode
  rc=1 `NameError` at `run_backtest.py:1864`; sweep artifact shape and
  row keys as described above; invalid rate rc=1 `ValueError: Regime
  participation rate for 'bear_low' must be positive and finite`;
  CLI string `"null"` is **rejected** by the shared parser
  (`regime_participation_rates must be a JSON object, got NoneType`) —
  unset means omitting the flag, on every path sharing this parser.
- `tests/test_regime_participation_caps.py -k run_backtest`:
  **6 passed** — CLI binding (scalar capacity recomputed from raw
  bars with drag denominator), unset parity (returns/Sharpe identical
  capped vs unset; capacity at impact value; csv recording empty),
  fail-fast invalid loop (0/negative/inf/nan/str/bool + non-object,
  actual parser wording), sweep raw-string capture at the
  `run_backtest` boundary + CLI sweep return-parity, csv recording
  with capacity **and** `trend_last_capacity` both binding at the
  recomputed value, function-level `results["config"]` copy / trend
  last / returns-parity pin.
- Full caps file + guard suites + the two `test_run_backtest.py`
  pins (`test_cli_run_backtest_output_format_csv_writes_capacity_rows`,
  `test_cli_run_backtest_impact_sweep`): **128 passed** = 47 caps
  (41 + 6) + 79 guards (identical count to sessions 255–258) + 2.
- `test_walk_forward.py -k "estimate_capacity or participation"`:
  **42 passed**; `-k "monte_carlo or monte-carlo"`: **16 passed**;
  `-k optimize`: **15 passed** — all identical to prior counts, so no
  published number moved (walk-forward sources untouched).
- `git diff --check`: clean. `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–258, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not describe
  realized-vs-helper window-length differences as boundary asymmetry;
  do not combine CPCV-heavy suites in one 120s call; do not surface
  summary-only keys in sweep rows; do not thread a new parameter
  through every path/CLI in one slice (stage it); do not put a
  partially-consumed flag on the common CLI parser; probe before
  assuming forwarding exists; recreate the venv from
  `requirements.txt` if it vanishes and verify versions before
  comparing numbers.
- (Session 259) Do not trust an orphan-landed slice because its code
  "looks right": this one's core threading was correct but its csv
  path crashed unconditionally and **none of its 5 tests had ever
  passed** (they asserted a tear-sheet `config` object, a capacity
  breakdown dict, and sweep-row capacity/config that this codebase
  does not emit). Probe the actual artifacts (rc, keys, scalar-vs-dict)
  before writing assertions against them.
- Do not assume CLI `"null"` spells unset: the shared parser rejects
  it fail-fast. And do not reuse one output directory across compared
  CLI runs in a test — the second run overwrites the first artifact.

## What remains unresolved

- §8.3: regime-participation threading is now complete on **every**
  capacity-reporting path (walk-forward, CPCV, out-of-sample,
  optimize, monte-carlo, run_backtest). The only remaining §8.3 item
  is liquidity-event validation: "no such validation exists in the
  scripts" (§8.3), and no event dataset is committed as such — but
  committed real fixtures DO span a dated liquidity-stress episode
  (see next task).
- §8.5: borrow-cost realism audit detail (`AUDIT_BORROW_COST_REALISM.md`
  itself is RESOLVED & VERIFIED for the short-capable TSMOM triple)
  and the crypto funding-rate limitation (Yahoo spot lacks funding
  rates) remain open. The §8.5 real-split pin series is complete in
  the tree on all three aggregate paths, single + list branches
  (incl. `test_oos_list_real_split_benchmark_common_recomputes_from_helper`);
  the final report's session-247 "remains the follow-on" line is
  chronology-locked history, superseded in the tree — do not re-open.
- Backtest-loop participation scaling still uses only the flat
  `max_participation_rate`; regime caps affect the reported capacity
  estimate only (unchanged in every slice, sessions 253–259).

## One precise next task

**§8.3 liquidity-event validation on committed real fixtures —
pre-register addendum §11 first, probe, then pin arithmetic only.**
Evidence from this session's probe (re-derive before editing; do not
hardcode my numbers into tests):

- No event dataset is committed, but
  `skills/quantitative-backtesting/assets/example_data/real_market_data/AAPL.csv`
  (and MSFT/GOOGL) spans 2020-01-02..2025-12-30 (1507 bars) — including
  the dated COVID-19 liquidity-stress window. Probe (impact 0.5,
  adv_window 20, flat 0.10 + regime caps bear_high 0.01/bear_low 0.02):
  `estimate_capacity` trend aggregates = min 8344844.14, median
  11789353.26, max 25517328.37, last 11614740.39, `n_periods` 1507;
  the trend dict carries **aggregates only** (no per-period series) —
  probe how per-period capacity is exposed on the walk-forward path
  (per-period capacity records) before promising an interior-window
  pin; do not assume a series key exists.
- Two probe findings the pre-registration must confront honestly:
  (1) causal detector labels **all 24 bars** of 2020-02-19..2020-03-23
  `unknown` on AAPL close (regime caps therefore cannot bind via
  bear labels in that window — record, don't fix the detector here);
  (2) median daily volume **more than doubled** in-window
  (286,017,400 vs 124,333,400 pre-window 2020-01-01..02-18), so an
  ADV-based participation capacity is procyclical here — it likely
  *rises* during the stress window. The falsifiable hypothesis for
  §11 is therefore two-sided: state it as "ADV-based capacity
  contracts during a dated liquidity-stress window" and let the
  committed fixture falsify or support it; pin only the arithmetic
  (independent recomputation from raw fixture bars), never the
  direction.
- Scope locked in §11 before measurement: single-name AAPL fixture,
  window 2020-02-19 (pre-crash peak) .. 2020-03-23 (trough), impact
  coefficient and adv_window as in existing capacity pins, flat-only
  vs regime-capped readings side by side; synthetic-data tests only
  where they pin machinery (e.g. a synthetic volume-collapse
  construction may complement, clearly labelled synthetic — it does
  not substitute for the real-fixture window). Place pins in
  `tests/test_regime_participation_caps.py` (extend docstring) or a
  dedicated `test_liquidity_event_capacity_validation_real_aapl.py`
  following the committed-fixture pattern (`ASSETS_DIR` under
  `assets/example_data/real_market_data`, cf.
  `test_walk_forward_capacity_participation_rate_trend_real_triple_aapl_msft_googl.py:52`).
  Update final-report §8.3 with the result bullet either way —
  a falsified "capacity contracts in stress" hypothesis, honestly
  recorded, is a successful outcome of this task.
- Constraints: do not author V65; keep `QUANT_ALLOW_HELDOUT` unset;
  real data only for evaluations; no detector/threshold changes in
  this slice; no CLI default changes; guard suites and the walk-forward
  capacity/monte_carlo/optimize subsets (79 / 42 / 16 / 15) plus the
  47 caps tests must stay green.
