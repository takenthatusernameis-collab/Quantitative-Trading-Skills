Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 277 — §26 cross-entry parity under nonzero costs + mapped cap, dict + MultiIndex, test-only)

Executed session 276's recorded next task (§26). **No production-code
change this session.** Two files changed:

- **Pre-registration §26** in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`,
  written before the pin (probe first, decision rule locked):
  nonzero aligned economics, uniform detected mapping, both panel
  forms, falsification criteria, branch rule (parity holds → pin
  test-only; diverges → document first diverging bar/term, fix only
  the smaller side, require unset byte-parity vs archived HEAD in
  separate processes). Verification-completion paragraph appended
  after the runs below.
- **One sibling pin**
  `test_cross_entry_point_book_parity_nonzero_costs_mapped_caps` in
  `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`
  (+ session-277 module-docstring paragraph): same `_panel_dict()`
  panel in dict and `wf_module._dict_to_multiindex(panel)` forms, same
  cross-sectional-momentum target book (`strategy_target_weights`),
  aligned nonzero economics (commission 2e-4, slippage 1e-4, borrow
  0.03, funding 0.03, `impact_coefficient=0.1`, `adv_window=20`,
  capital 100000, `impact_aggregation="panel"`, latency 0, fill 1.0,
  leverage 1.0) through both `run_backtest()`
  (`_run_backtest_direct_args(panel_pricing="book", …)`) and
  `_calculator_book_run(…, book_weights=…)` under (a) unset,
  (b) flat participation 1e-4, (c) uniform detected mapping
  (`_ALL_REGIME_LABELS` at 1e-4; rb JSON-dumped, calculator detected
  form with no `regime_series`), (d) linear `max_impact=1e-6`,
  (e) combined. Per form × case: aligned `.equals` + `sum|Δ| == 0`,
  raw index relation pinned (exactly one extra leading `run_backtest`
  bar, 0.0), mapped == flat within each entry point, combined ==
  linear-only and != flat-only, capped-vs-unset discrimination on
  both entry points.

## Verified (actually run this session)

- **Probe (pre-registration evidence, separate script in temp,
  re-probed — session-276 quick probe not trusted blindly):** all five
  cases parity-exact on the aligned intersection (118 bars) in *both*
  forms (`sum|Δ| = 0.0`; identical SHA-256 per entry-point pair and
  identical across forms: unset `e39d43034123…`, flat/mapped
  `38bab79ad2bd…`, linear/combined `a9a93ef8934e…`). Raw index
  relation unchanged in both forms (`run_backtest` 119 = calculator
  118 + one leading 0.0 bar). Discrimination non-vacuous in both
  forms/entry points: capped-vs-unset aligned `sum|Δ|` 0.354901
  (flat, mapped), 0.378264 (linear, combined); mapped == flat within
  each entry point; combined == linear-only, combined-vs-flat
  `sum|Δ|` 0.032131.
- **New pin:** passed first run (3.53s). **Caps file: 90 passed**
  (89 + 1, superseding the session-276 count explicitly). Combined
  `test_run_backtest.py` + both liquidity files + adjustment/PIT
  guards + both run_backtest opt-in guards = **162 passed**
  (unchanged). Walk-forward subsets on `test_walk_forward.py`:
  `estimate_capacity or participation` **42**, `monte_carlo` **16**,
  `optimize` **15**, `-k book` **21** (all unchanged). `git diff
  --check` clean. Venv: repo `./venv` (Python 3.14.4).
  `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–276, carried forward) Build benchmark series on the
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
  sqrt-vs-sqrt equality is the discriminating assertion, as pinned in
  §25 at zero costs); flat-cap gates cannot use
  `impact_coefficient=0` in the calculator (validation raises); do
  not ship a slice whose new pins were never run (§§19, §21);
  presence of a capacity bind is not a returns bind; in-process
  side-by-side loading of two module versions is unreliable — use
  separate processes; do not re-implement a slice HEAD already
  shipped (`git show --stat HEAD` + grep first); the two book caps'
  bounds have constant ratio, so combined probes cannot make both
  bite independently; raw `.equals` across entry points is wrong
  (1-bar warmup lead by design — align on intersection, pin the index
  relation); aligning economics is mandatory for a cross-entry probe
  (harness defaults differ), otherwise divergence measures harness
  defaults, not cap mirroring.
- (Session 277) Chaining several walk-forward subsets in one default
  120s bash call times out mid-suite (the 42-test subset alone took
  ~107s); run each subset in its own call with a raised timeout.
  Also: appending to the end of the preregistration doc needs enough
  unique anchor context — the §25/§26 verification-plan tails are
  near-identical, so anchor on the session-specific pin-name line.

## What remains unresolved

- **Cross-entry coverage limits (scoped as §27 below):** parity now
  pinned at nonzero costs but only for *uniform* mappings; sqrt
  `max_impact` cross-entry parity is pinned only at zero aligned
  costs (§25, dict form). Non-uniform detected mappings cross-entry:
  by construction the two entry points detect regimes on the first
  asset the same way, but no cross-entry pin exercises a mapping
  whose rate varies by bar (calculator explicit `regime_series` has
  no `run_backtest` counterpart input, so only the detected form is
  comparable).
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**§27 — cross-entry parity for a non-uniform detected mapping and the
sqrt case under nonzero costs (dict + MultiIndex forms)**: probe
first on `_panel_dict()` with the cross-sectional-momentum book and
the §26 aligned nonzero economics (commission 2e-4, slippage 1e-4,
borrow 0.03, funding 0.03, `impact_coefficient=0.1`, `adv_window=20`,
capital 100000; re-probe, do not trust §26 numbers blindly). First
establish which combined-regime labels the detector actually emits
on this fixture's first asset over the aligned bars, and build a
non-uniform mapping that varies across *emitted* bars (e.g. alternate
rates per emitted label, precondition: ≥2 distinct rates on aligned
bars and the mapped series differs from both flat-at-each-rate
controls — if the fixture emits only one label, stop and record that
evidence instead of forcing a vacuous pin; a longer/different
synthetic panel is a separate pre-registered decision). Pre-register
§27 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
*before* any fix: cases (a) unset, (b) non-uniform detected mapping
(rb JSON-dumped; calculator detected form, no `regime_series`),
(c) flat at the mapping's low rate, (d) flat at its high rate,
(e) sqrt `max_impact=5e-4` with `impact_model="sqrt"` under the
nonzero economics, on both the dict panel and its
`wf_module._dict_to_multiindex(panel)` form (if parity diverges,
document the first diverging bar and differing term before changing
code; fix only the smaller side, re-probe, require unset byte-parity
vs archived HEAD in separate processes). If parity holds everywhere,
deliverable is a test-only sibling pin extending the §26 pin's
pattern asserting aligned `.equals`/`sum|Δ|==0`, the 1-bar warmup
index relation, mapped != both flat controls within each entry
point, and capped-vs-unset discrimination. Constraints: anchor on
`_run_backtest_direct_args(panel_pricing="book", …)` +
`_calculator_book_run` + `strategy_target_weights` book; check
`git diff` hunk headers; separate processes for cross-version
comparisons; do not author V65; keep `QUANT_ALLOW_HELDOUT` unset;
synthetic pins only; existing counts must stay green or be
explicitly superseded in the addendum (caps 90, combined
run_backtest/liquidity/guards 162, walk-forward subsets 42/16/15,
book subset 21); **run new pins before shipping**; run walk-forward
subsets in separate calls with raised timeouts.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or
change any CLI default; real data only for evaluations; tally stays 64/64.
