Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 276 — §25 cross-entry-point parity pin, test-only)

Executed session 275's recorded next task (§25). **No production-code
change this session.** Two files changed:

- **Pre-registration §25** in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`,
  written before any fix (probe first, decision rule locked):
  cross-entry book-parity probe + `_window_book_capacity` audit,
  falsification criteria, and the branch rule (parity holds → pin
  test-only; diverges → document first diverging bar/asset and
  differing term, fix only the smaller side, require unset
  byte-parity vs archived HEAD in separate processes).
- **One pin** `test_cross_entry_point_book_parity_unset_and_caps` in
  `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`
  (+ session-276 module-docstring paragraph): same `_panel_dict()`
  panel, same cross-sectional-momentum target book
  (`strategy_target_weights`), aligned economics (commission/
  slippage/borrow/funding 0, `impact_coefficient=0.1`, `adv_window=20`,
  capital 100000, `impact_aggregation="panel"`, latency 0, fill 1.0)
  through both `run_backtest()` (`_run_backtest_direct_args(
  panel_pricing="book", …)`) and `_calculator_book_run(…,
  book_weights=…)` under (a) unset, (b) linear `max_impact=1e-6`,
  (c) sqrt `max_impact=5e-4`, (d) flat participation 1e-4,
  (e) combined. Per case: aligned `.equals` + `sum|Δ| == 0`, raw
  index relation pinned (exactly one extra leading `run_backtest`
  bar, 0.0 on this fixture), capped-vs-unset discrimination on both
  entry points, combined == linear-mi-only and != flat-only, plus
  the `_window_book_capacity` audit assertions.

## Verified (actually run this session)

- **Probe (pre-registration evidence, separate script in temp):**
  all five cases parity-exact on the aligned intersection (118 bars,
  2023-01-04…2023-06-16, `sum|Δ| = 0.0`, identical SHA-256 per
  entry-point pair: unset `cd6d0772…`, linear/combined `d1671b82…`,
  sqrt `c60b06c0…`, flat `184b437c…`). Raw `.equals` false in every
  case solely from the intentional warmup lead: `run_backtest`
  zero-warmup held book + `fillna(0).iloc[1:]`
  (`run_backtest.py:857-859`, 119 bars) vs calculator
  `warmup="nan"` (`walk_forward.py:4055`) + positions reindex/dropna
  (`:4255-4264`, 118 bars). Discrimination non-vacuous: capped-vs-
  unset aligned `sum|Δ|` 0.377811 (linear/combined), 0.373389
  (sqrt), 0.354577 (flat) on both entry points.
- **`_window_book_capacity` audit:** no `max_participation_rate`
  parameter exists in its signature; its held book is the uncapped
  target book (`_window_held_book`, `walk_forward.py:4831-4863`)
  feeding `book_capacity_estimate` only — an estimate input, not a
  returns path (sole calculator `book_return_from_held` site remains
  `:4255`). Its own `max_impact` threshold scales the estimate
  exactly (linear 127415.195 @5e-4 → 254.830 @1e-6, ratio 500;
  sqrt ratio 250000). No change made or needed.
- **New pin:** passed first run (2.44s). **Caps file: 89 passed**
  (88 + 1, superseding the session-275 count explicitly).
  Combined `test_run_backtest.py` + both liquidity files +
  adjustment/PIT guards + both run_backtest opt-in guards =
  **162 passed** (unchanged). Walk-forward subsets on
  `test_walk_forward.py`: `estimate_capacity or participation`
  **42**, `monte_carlo` **16**, `optimize` **15**, `-k book` **21**
  (all unchanged). `git diff --check` clean. Venv: repo `./venv`
  (Python 3.14.4). `QUANT_ALLOW_HELDOUT` unset throughout.
- **§26 quick probe (not pinned, evidence for next task):** same
  fixture with nonzero aligned economics (commission 2e-4,
  slippage 1e-4, borrow/funding 0.03) and a uniform detected regime
  mapping: all cases (unset/flat/uniform-mapped/linear-mi/combined)
  parity-exact on the aligned index (`sum|Δ| = 0.0`), uniform ==
  flat within each entry point, flat-vs-unset `sum|Δ|` 0.354901.

## Approaches tried / failed — do not repeat

- (Sessions 242–275, carried forward) Build benchmark series on the
  panel index explicitly; do not hardcode split bars; do not combine
  CPCV-heavy suites in one 120s call; probe actual artifacts before
  asserting; do not let a falsification rest on a proxy asserted only
  for positivity; recreate/verify the venv before comparing numbers;
  grep/probe the actual gap before trusting handoff wording; engage
  the causal full-history `regime_series` for the mapping alone or
  short windows silently no-op; anchor every multi-site edit on the
  assignment line + first positional args, then check `git diff`
  hunk headers before running tests; do not reassociate the sqrt
  max_impact formula; do not probe sqrt vs a linear control (sqrt
  changes the market-impact *cost model* itself — cross-entry
  sqrt-vs-sqrt equality is the discriminating assertion, as pinned
  here); flat-cap gates cannot use `impact_coefficient=0` in the
  calculator (validation raises); do not ship a slice whose new pins
  were never run (§§19, §21); presence of a capacity bind is not a
  returns bind; in-process side-by-side loading of two module
  versions is unreliable — use separate processes; do not
  re-implement a slice HEAD already shipped (`git show --stat HEAD`
  + grep first); the two book caps' bounds have constant ratio, so
  combined probes cannot make both bite independently.
- (Session 276) Raw `.equals` across entry points is the wrong
  parity assertion: the 1-bar warmup lead differs by design on both
  paths (zero vs NaN held-book warmup). Align on the intersection
  index and pin the index relation explicitly — done in §25. Also:
  aligning economics is mandatory for a cross-entry probe (the two
  harnesses' defaults differ: calculator coef 0.1/zero costs vs
  direct-args coef 0.5/commission+slippage), otherwise divergence
  measures harness defaults, not cap mirroring.

## What remains unresolved

- **§25 coverage limits (scoped as §26 below):** parity pinned only
  at zero aligned costs, flat caps only, dict panel only.
  Nonzero-cost and uniform-detected-mapping parity quick-probed
  exact (above) but unpinned; MultiIndex-form cross-entry parity
  unprobed (each entry point's MultiIndex form is pinned against
  its own recomputation in §§22–23, never against each other).
- Non-uniform regime mappings cross-entry: by construction the two
  entry points detect regimes on the first asset the same way, but
  no cross-entry pin exercises a mapping whose rate varies by bar
  (calculator explicit `regime_series` has no `run_backtest`
  counterpart input, so only the detected form is comparable).
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**§26 — cross-entry parity pin under nonzero book costs and a
regime-mapped cap (dict + MultiIndex forms)**: probe first on
`_panel_dict()` with cross-sectional-momentum book and aligned
nonzero economics (commission 2e-4, slippage 1e-4, borrow 0.03,
funding 0.03, `impact_coefficient=0.1`, `adv_window=20`, capital
100000; session-276 quick probe already showed aligned parity-exact
for unset/flat/uniform-detected/linear-mi/combined on the dict form
— re-probe, do not trust it blindly, per the standing rule). Pre-
register §26 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
*before* any fix: cases (a) unset, (b) flat 1e-4, (c) uniform
detected mapping (`_ALL_REGIME_LABELS` at 1e-4; calculator
detected form, no `regime_series`), (d) linear `max_impact=1e-6`,
(e) combined, on both the dict panel and its
`wf_module._dict_to_multiindex(panel)` form (MultiIndex cross-entry
is unprobed — if it diverges, document the first diverging bar and
differing term before changing code; fix only the smaller side,
re-probe, require unset byte-parity vs archived HEAD in separate
processes). If parity holds everywhere, deliverable is a test-only
pin extending `test_cross_entry_point_book_parity_unset_and_caps`'s
pattern (or a sibling pin) asserting aligned `.equals`/`sum|Δ|==0`,
the 1-bar warmup index relation, mapped == flat within each entry
point, and capped-vs-unset discrimination. Constraints: anchor on
`_run_backtest_direct_args(panel_pricing="book", …)` +
`_calculator_book_run` + `strategy_target_weights` book; check
`git diff` hunk headers; separate processes for cross-version
comparisons; do not author V65; keep `QUANT_ALLOW_HELDOUT` unset;
synthetic pins only; existing counts must stay green or be
explicitly superseded in the addendum (caps 89, combined
run_backtest/liquidity/guards 162, walk-forward subsets 42/16/15,
book subset 21); **run new pins before shipping**.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or
change any CLI default; real data only for evaluations; tally stays 64/64.
