Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 275 — §24 verification pass + combined-caps pin)

HEAD (`efb2e0f`, empty commit message) had already shipped the §24 slice
(session 274's recorded next task) without a handoff — the §21 pattern
(session 272). This session therefore **verified** §24 rather than
re-implementing it, and closed one verification gap test-only. **No
production-code change this session.**

- **§24 as shipped at HEAD (verified here, not authored here):**
  pre-registration §24 in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`; book
  max_impact branch in `_calculate_strategy_returns`
  (`walk_forward.py:4058-4099`, after `held_book` construction, before the
  §23 participation branch; linear/sqrt per `run_backtest.py:605-641`
  verbatim incl. the un-reassociated sqrt expression); docstring amended;
  gap pin superseded in-place by
  `test_calculator_book_max_impact_binds_linear_and_sqrt_independent_recomputation`
  (linear + sqrt binds + independent recomputation + net control).
- **Gap found + closed (test-only, +111 lines in the caps file):** §24's
  own falsification criterion 3 (both caps together, max_impact first) had
  no pin. Added `test_calculator_book_combined_max_impact_then_participation_order`
  + helper `_expected_calculator_book_mi_then_participation_returns`:
  combined (max_impact=1e-6 + flat 1e-4) equals the sequential independent
  recomputation, differs from participation-only (pre-§24 combined equalled
  participation-only) and from unset, equals max_impact-only at these
  magnitudes (cap ratio is constant across assets/bars); also pins
  `max_impact` + `impact_coefficient=0` raising (§24 criterion 5 gate side).
- **Preregistration:** appended a "Verification completion (session 275)"
  paragraph to §24 recording the above; criterion 3 was already
  pre-registered there, so the pin fulfils the addendum, no new scope.

## Verified (actually run this session)

- **Caps file:** 87 passed before the new pin; new pin passed first run;
  **88 passed** after (full file re-run).
- **Separate-process parity vs parent `a843fc8`** (rotating book,
  SHA256 of returns CSV): book unset, book flat-participation, net unset
  and net `max_impact=1e-6` hashes **identical** pre/post
  (`d6092014…`, `5f4b5b77…`, `33f2867f…`, `1fa4f782…`); book linear
  `max_impact` parent == unset (the §24 gap, re-confirmed), HEAD binds
  (`sum|Δ|≈0.856`); book sqrt binds post-slice. Pre-§24 combined
  (mi+flat) == flat-only; post-§24 combined == mi-only.
- **Regressions:** `test_run_backtest.py` + both liquidity files +
  adjustment/PIT guards + both run_backtest opt-in guards = **162 passed**;
  walk-forward subsets `estimate_capacity or participation` **42**,
  `monte_carlo` **16**, `optimize` **15**, book subset (`-k book`, incl.
  `test_walk_forward_book_pricing_with_max_impact_cap_keeps_returns`)
  **21 passed**. `git diff --check` clean. Venv: repo `./venv`
  (Python 3.14.4 / pandas 3.1.1 / numpy 2.5.4 / pytest 9.2.0).
  `QUANT_ALLOW_HELDOUT` unset throughout.
- **Returns-path coverage check:** exactly one `book_return_from_held`
  call site exists in `walk_forward.py` (:4255, inside the calculator),
  so every returns-reporting book path funnels through §23/§24.
  `_window_book_capacity` (:4935) reads the uncapped held book only for
  the capacity *estimate* — plausibly by design (it estimates the equity
  at which impact would bind), flagged as the audit question below, not
  asserted as a defect.

## Approaches tried / failed — do not repeat

- (Sessions 242–274, carried forward) Build benchmark series on the panel
  index explicitly; do not hardcode split bars; do not combine CPCV-heavy
  suites in one 120s call; probe actual artifacts before asserting; do not
  let a falsification rest on a proxy asserted only for positivity;
  recreate/verify the venv before comparing numbers; grep/probe the actual
  gap before trusting handoff wording; engage the causal full-history
  `regime_series` for the mapping alone or short windows silently no-op;
  anchor every multi-site edit on the assignment line + first positional
  args, then check `git diff` hunk headers before running tests; do not
  reassociate the sqrt max_impact formula; do not probe sqrt vs a linear
  control (sqrt changes the market-impact *cost model* itself, so
  sqrt-vs-unset differs even with no scaling — §24's sqrt pin discriminates
  via its independent recomputation, not the vs-unset assertion); flat-cap
  gates cannot use `impact_coefficient=0` in the calculator (validation
  raises); do not ship a slice whose new pins were never run (§§19, §21);
  presence of a capacity bind is not a returns bind; in-process side-by-side
  loading of two module versions is unreliable — use separate processes.
- (Session 275) **Do not re-implement a slice HEAD already shipped:**
  `git show --stat HEAD` + grep for the §-branch before coding (session
  274's handoff lagged HEAD by one slice, as in §21/session 272). Also:
  the two book caps' per-bar bounds have a constant ratio
  (`max_impact / (coef × rate)`), so combined-caps probes cannot make
  both caps bite independently — pin combined behaviour via sequential
  recomputation + vs-each-cap-alone assertions, as done here.

## What remains unresolved

- **Cross-entry-point book parity is asserted by construction, never
  probed end-to-end:** §§22–24 mirror `run_backtest.py` ↔ calculator
  scaling, each entry point pinned against its own recomputation, but no
  test runs the same panel/strategy through both entry points with book
  pricing + caps and compares returns. See next task.
- `_window_book_capacity` capacity-estimate semantics under opted-in caps
  (uncapped held book by construction) — audit question bundled into the
  next task's probe; do not change without pre-registration.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding
  rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains
  open; borrow-cost audit detail is RESOLVED & VERIFIED for the
  short-capable TSMOM triple. Do not re-open chronology-locked
  final-report lines.
- Note: §24 changed opted-in calculator book numbers whenever
  `max_impact` binds under book pricing, as pre-registered. No published
  real-data number used that configuration (all §24 pins synthetic), and
  every unset number is byte-identical (verified above).
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Cross-entry-point book-pricing parity probe (§§22–24 mirroring claim)**:
probe first, in separate processes where versions differ — run one panel
(e.g. `_panel_dict()` via the caps-file fixtures, or
`_walk_forward_data`) with a cross-sectional-momentum book through BOTH
`run_backtest.py` (`_run_backtest_direct_args(panel_pricing="book", …)`,
the harness already used at `test_regime_participation_caps.py:3600`) and
the calculator (`_calculate_strategy_returns(..., panel_pricing="book",
book_weights=…)` with the same target book), under (a) unset, (b) linear
`max_impact=1e-6`, (c) sqrt `max_impact`, (d) flat participation 1e-4,
(e) combined. Compare return series (`.equals` after index alignment;
record SHA256 + sum|Δ|). Pre-register §25 in
`METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` *before*
any fix, stating: if parity holds everywhere, the deliverable is the
probe + a pin in the caps file asserting it (test-only); if a case
diverges, document the first diverging bar/asset and the differing term
before changing code — fix only the smaller side, re-probe, and require
unset byte-parity vs archived HEAD. In the same probe, record whether
`_window_book_capacity`'s reported capacity changes when caps are opted
in (audit only; change only via §25 if evidence shows a *returns* path,
not an estimate, reads the uncapped book).
Constraints: anchor on existing direct-args harness + `_calculator_book_run`;
check `git diff` hunk headers; separate processes for cross-version
comparisons; do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; synthetic
pins only (real data only for evaluations); synthetic-data equality claims
must use independent recomputation or the other entry point, never
positivity; existing counts must stay green or be explicitly superseded
in the addendum (caps 88, combined run_backtest/liquidity/guards 162,
walk-forward subsets 42/16/15, book subset 21); **run new pins before
shipping**.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or
change any CLI default; real data only for evaluations; tally stays 64/64.
