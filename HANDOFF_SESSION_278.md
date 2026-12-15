Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 278 — §27 sqrt parity under nonzero costs, test-only; non-uniform sub-case stopped on evidence)

Executed session 277's recorded next task (§27), split on its own
locked precondition. **No production-code change this session.** Two
files changed:

- **Pre-registration §27** in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`,
  written after the probe and before the pin (probe first, decision
  rule locked, mirroring §26): the non-uniform sub-case precondition
  failure with mechanism and longer-panel label counts, the sqrt
  probe evidence, falsification criteria, and the branch rule.
  Verification-completion paragraph appended after the runs below.
- **One sibling pin**
  `test_cross_entry_point_book_parity_sqrt_nonzero_costs` in
  `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`
  (+ session-278 module-docstring paragraph): same `_panel_dict()`
  panel in dict and `wf_module._dict_to_multiindex(panel)` forms, same
  cross-sectional-momentum target book (`strategy_target_weights`),
  aligned nonzero economics (commission 2e-4, slippage 1e-4, borrow
  0.03, funding 0.03, `impact_coefficient=0.1`, `adv_window=20`,
  capital 100000, `impact_aggregation="panel"`, latency 0, fill 1.0,
  leverage 1.0) through both `run_backtest()`
  (`_run_backtest_direct_args(panel_pricing="book", …)`) and
  `_calculator_book_run(…, book_weights=…)` under (a) unset,
  (e) sqrt `max_impact=5e-4` with `impact_model="sqrt"`,
  (f) sqrt-model-only uncapped control. Per form × case: aligned
  `.equals` + `sum|Δ| == 0`, raw index relation pinned (exactly one
  extra leading `run_backtest` bar, 0.0); sqrt-capped != unset and
  != sqrt-model-only within each entry point.

**Non-uniform sub-case — stopped, not forced:** the §27 precondition
failed on `_panel_dict()`. `detect_combined_regime` on the first
asset (`BBB`) emits `unknown` on all 120 bars / all 118 aligned bars
in both forms. Mechanism (code-inspected): `RegimeConfig` defaults
`trend_ma_long=200`, `vol_window=63` — over 120 bars the trend leg
never leaves `unknown`, and combined labels require both legs known.
Any mapping varying only across unemitted labels collapses to the
flat rate for `unknown` on every aligned bar (mapped == flat), the
vacuous outcome the precondition exists to exclude. Longer-panel
evidence for the follow-on (full-history first-asset counts,
`_panel_dict(n=…)`): n=250 `unknown` 199 + `bear_low` 51; n=300
`unknown` 199 + `bear_low` 52 + `bull_high` 27 + `sideways_high` 16
+ `bear_high` 6; n=400 `unknown` 199 + `bull_high` 70 + `bear_low` 52
+ `bear_high` 47 + `sideways_high` 32. The 199-bar `unknown` warmup
is the MA-long detector warmup at every n.

## Verified (actually run this session)

- **Probes (separate scripts in temp, re-probed — §26 numbers not
  trusted blindly):** labels as above (dict and MultiIndex first-asset
  emission agree: only `unknown` at n=120). Sqrt cases parity-exact on
  the aligned intersection (118 bars) in *both* forms (`sum|Δ| = 0.0`;
  identical SHA-256 per entry-point pair and across forms: unset
  `e39d430341231785…` — matching §26 — sqrt capped
  `d50736161078de9f…`, sqrt-model-only `11d43158540f3ce6…`). Raw index
  relation unchanged in both forms (`run_backtest` 119 = calculator
  118 + one leading 0.0 bar). Discrimination non-vacuous in both
  forms/entry points: sqrt-capped-vs-unset aligned `sum|Δ|` 0.373854;
  sqrt-capped-vs-sqrt-model-only 0.378074 (isolates the cap from the
  cost-model change).
- **New pin:** passed first run (2.20s). **Caps file: 91 passed**
  (90 + 1, superseding the session-277 count explicitly). Combined
  `test_run_backtest.py` + both liquidity files + adjustment/PIT
  guards + both run_backtest opt-in guards = **162 passed**
  (unchanged; exact file set re-derived by collect-only count).
  Walk-forward subsets on `test_walk_forward.py`, each in its own
  call with a raised timeout: `estimate_capacity or participation`
  **42**, `monte_carlo` **16**, `optimize` **15**, `-k book` **21**
  (all unchanged). `git diff --check` clean. Venv: repo `./venv`
  (Python 3.14.4). `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–277, carried forward) Build benchmark series on the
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
  §25 at zero costs and §27 under nonzero costs); flat-cap gates
  cannot use `impact_coefficient=0` in the calculator (validation
  raises); do not ship a slice whose new pins were never run (§§19,
  §21); presence of a capacity bind is not a returns bind; in-process
  side-by-side loading of two module versions is unreliable — use
  separate processes; do not re-implement a slice HEAD already
  shipped (`git show --stat HEAD` + grep first); the two book caps'
  bounds have constant ratio, so combined probes cannot make both
  bite independently; raw `.equals` across entry points is wrong
  (1-bar warmup lead by design — align on intersection, pin the index
  relation); aligning economics is mandatory for a cross-entry probe
  (harness defaults differ), otherwise divergence measures harness
  defaults, not cap mirroring; chaining several walk-forward subsets
  in one default 120s bash call times out (session 277).
- (Session 278) Do not attempt a non-uniform detected mapping on the
  120-bar `_panel_dict()`: the detector emits only `unknown` there
  (`trend_ma_long=200` > fixture length), so any such pin is vacuous
  by construction. Also: appending to the §26/§27 preregistration
  tails needs unique-anchor context (verification-plan tails are
  near-identical), and a trailing blank line at EOF fails
  `git diff --check` — trim to exactly one final newline.

## What remains unresolved

- **Non-uniform detected mapping cross-entry (scoped as §28 below):**
  still unpinned. The blocker is fixture length, not wiring: by
  construction both entry points detect regimes on the first asset
  the same way, §26 pinned uniform mappings, and longer panels emit
  several known labels (evidence above). What is missing is a
  cross-entry pin on a panel long enough for the detector to emit ≥2
  labels on aligned bars, with a mapping that varies across emitted
  bars and differs from both flat controls.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**§28 — non-uniform detected mapping cross-entry parity on a longer
panel (separate pre-registered decision)**: first pre-register the
fixture decision in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`
*before* any pin/fix, choosing the smallest change that satisfies the
§27 precondition. Candidate (probe first, do not trust blindly):
`_panel_dict(n=300)` (same helper/seed, only the length parameter
changes; full-history first-asset emission `unknown` 199 + `bear_low`
52 + `bull_high` 27 + `sideways_high` 16 + `bear_high` 6), reusing the
§26/§27 aligned nonzero economics (commission 2e-4, slippage 1e-4,
borrow 0.03, funding 0.03, `impact_coefficient=0.1`, `adv_window=20`,
capital 100000, `impact_aggregation="panel"`, latency 0, fill 1.0,
leverage 1.0) and the cross-sectional-momentum book
(`strategy_target_weights`) through `_run_backtest_direct_args(panel_pricing="book", …)`
+ `_calculator_book_run(…, book_weights=…)`. Probe requirements
before locking §28: establish emitted labels on the *aligned*
calculator bars in both dict and `wf_module._dict_to_multiindex`
forms (first-asset detection must agree across forms); build a
mapping varying across *emitted* labels with precondition ≥2
distinct rates on aligned bars AND mapped != flat-at-each-rate
controls within each entry point (if n=300 fails either, stop and
record evidence — try n=400 counts above before inventing a new
fixture); cases (a) unset, (b) non-uniform detected mapping (rb
JSON-dumped; calculator detected form, no `regime_series`),
(c) flat at low rate, (d) flat at high rate. If parity diverges,
document the first diverging bar/term before changing code; fix only
the smaller side, re-probe, require unset byte-parity vs archived
HEAD in separate processes. If parity holds, deliverable is a
test-only sibling pin extending the §26/§27 pattern asserting aligned
`.equals`/`sum|Δ|==0`, the 1-bar warmup index relation, mapped !=
both flat controls within each entry point, and capped-vs-unset
discrimination. Constraints: anchor on
`_run_backtest_direct_args(panel_pricing="book", …)` +
`_calculator_book_run` + `strategy_target_weights` book; check
`git diff` hunk headers; the 199-bar detector warmup contains only
`unknown`, so rate variation binds only after it — assert the
precondition numbers, not just parities; do not author V65; keep
`QUANT_ALLOW_HELDOUT` unset; synthetic pins only; existing counts
must stay green or be explicitly superseded in the addendum (caps
91, combined run_backtest/liquidity/guards 162, walk-forward subsets
42/16/15, book subset 21); **run new pins before shipping**; run
walk-forward subsets in separate calls with raised timeouts; n=300
book runs are slower — budget timeouts accordingly and do not chain
slow subsets in one call.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or
change any CLI default; real data only for evaluations; tally stays 64/64.
