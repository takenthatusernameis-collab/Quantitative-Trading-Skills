Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 272 — §21 verification + test-only fixture fix)

Executed session 270's recorded next task sequence: HEAD
(1e3913c, session 271) had already shipped the §21 flat-cap
`run_backtest` scaling slice without a handoff and with one broken
pin, so this session first verified/fixed §21 (mirroring session
270's §19-verification pattern). No production change this session.

- **§21 shipped at HEAD (1e3913c, verified here, not authored here):**
  pre-registration §21 in
  `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`;
  calculator-fallback block in `run_backtest.py` (`:661-666`: when no
  mapped series was built — mapping absent or detection failed — but
  flat `max_participation_rate` is set, build constant flat series on
  `raw_returns.index`, activating the §20 scaling block under the
  same gates); `--max-participation-rate` help amended (this parser
  only); 4 new pins (`flat_cap_binds_independent_recomputation`,
  `flat_fallback_when_mapping_detection_fails`,
  `flat_unset_parity_and_impact_zero_gate`,
  `flat_invalid_rate_rejected`). Caps count 75 → 79.
- **§21 defect found + fixed (test-only, 1 line):**
  `test_run_backtest_flat_cap_binds_independent_recomputation` failed
  with `NameError: name '_annualization_factor' is not defined` —
  the §21 helper `_expected_run_backtest_flat_capped_returns` called
  the bare name (`:3236`) instead of `wf_module._annualization_factor`
  (the convention at `:2460`/`:2601`; `walk_forward` imported as
  `wf_module` at `:194`). Fix: qualified the call. No production
  change, no pin weakened — the recomputation (incl. borrow/funding
  via the corrected term) now runs to the `.equals` assertion.

## Verified (actually run this session)

- **Caps file**: pre-fix 78 passed / 1 failed (the NameError above,
  raised inside the recomputation before its rebinding assertion);
  post-fix **79 passed**.
- **§21 probe (separate processes, archived parent `cf643d5` vs
  HEAD, `_walk_forward_data`, SHA256 of returns CSV):**
  - unset: byte-identical hash `3d981e5b…`, capacity identical
    (649802.4591700656 both);
  - flat-only 1e-4 / 1e-5: parent returns `.equals` unset (hash
    `3d981e5b…`, capacity binds 64980.25 / 6498.02); HEAD returns
    differ and **equal the uniform-mapped hash `5da46ab6…`**
    (flat ≡ uniform mapping, cross-path check); capacities
    unchanged from parent in every case;
  - impact-0 flat: byte-identical hash `798f594a…`, capacity None
    both (gate holds);
  - flat+funding (0.03): HEAD binds exactly as flat-only.
- **Regression suites**: liquidity files (AAPL + MSFT/GOOGL) +
  adjustment/PIT guards + both run_backtest opt-in guards +
  `test_run_backtest.py` = **162 passed** combined (132 + 30,
  identical split to session 270). Walk-forward subsets
  `test_walk_forward.py -k`: `estimate_capacity or participation`
  **42**, `monte_carlo` **16**, `optimize` **15** — identical to
  sessions 268/270 counts.
- `git diff --check` clean. `QUANT_ALLOW_HELDOUT` unset (verified
  via env). Diff confined to the one test line above (+ handoffs).

## Approaches tried / failed — do not repeat

- (Sessions 242–271, carried forward) Build benchmark series on the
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
  `impact_coefficient=0` in the calculator (validation raises);
  do not ship a slice whose new pins were never run (§§19, §21);
  presence of a capacity bind is not a returns bind.
- (Session 272) **In-process side-by-side loading of two
  `run_backtest` versions is unreliable**: loading archived-parent
  and current modules in one process, then running flat-only on the
  current module, returned parent-identical (unset-equal) returns —
  a false "§21 does not bind" result. The same inputs in separate
  processes bind correctly and equal the uniform-mapped hash.
  Mechanism not pinned down (shared imported-module/data state);
  do not diagnose from the in-process probe. Use separate-process
  probes (or fresh module state) for cross-version parity.
- (Session 272) System `python3` has no pandas — use the temp venv
  (`/home/runner/work/_temp/kilo-tmp/kilo/venv`, pandas 3.1.2 /
  numpy 2.5.5 / pytest 9.2.0; slight drift from requirements pins,
  all counts above reproduced under it).

## What remains unresolved

- **Book-mode participation scaling** (recorded out-of-scope §§20,
  §21): neither entry point scales `held_book` for participation
  caps. Evidence corrected/extended this session: in the
  *calculator* (`walk_forward.py`), the participation block
  (`:3998-4020`) scales net `positions` only, and `held_book` is
  built afterwards from unscaled `book_weights` (`:4033-4047`) —
  and the calculator does not scale `held_book` for `max_impact`
  either (its max-impact block `:3883-3945` is net-only). Only
  `run_backtest.py` scales `held_book` for `max_impact`
  (`:620-641`, per-asset weight-change reconstruction); its
  participation block is gated `held_book is None`. So book-mode
  caps are a two-entry-point asymmetry, not one.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks
  funding rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents
  it) remains open; borrow-cost audit detail is RESOLVED &
  VERIFIED for the short-capable TSMOM triple. Do not re-open
  chronology-locked final-report lines.
- Note: §21 changed opted-in `run_backtest()` numbers whenever a
  flat rate is set without a mapping, as pre-registered. No
  published real-data number in this repo used that configuration
  on this path (all §21 pins are synthetic), and every unset
  number is byte-identical (verified above).
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Book-mode participation scaling in `run_backtest.py` first (§22)**:
pre-register addendum §22 in
`METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first
(probe first: book-pricing panel data — e.g. cross-sectional
momentum with `--panel-pricing book` semantics via
`_run_backtest_direct_args(panel_pricing="book")` on dict-panel
fixtures — with a binding flat rate and a binding uniform mapping:
book returns `.equals` unset under both caps while
`max_impact`-capped book returns differ; mirror the §20/§21 probes,
separate processes for any cross-version parity). Then extend the
§20/§21 block: when `held_book is not None`, scale held-book
per-asset weight changes under the same series/gates (impact > 0,
volume present), mirroring this file's own `max_impact` book block
(`:620-641`): per-asset `max_dw = rate(t) * ADV_notional_i(t) /
equity(t)` (`axis=0` broadcast of the rate series), scale factor
`clip(upper=1).fillna(1)`, direction-preserving reconstruction
seeded at the first valid held-book row, placed after the
`max_impact` book scaling (calculator order). Amend only the
participation help text in `run_backtest.py` if needed. Watch
spillover: search the caps file + `test_run_backtest.py` + book-mode
suites for pins asserting book-mode return parity under caps;
pre-register every superseded pin before editing. Calculator
book-mode scaling is the follow-on slice (§23), not this one —
its blast radius (all walk-forward book consumers, held_book built
after net scaling at `walk_forward.py:4033`) is larger.
Constraints: anchor edits on the §20/§21 block; check `git diff`
hunk headers; unset-everything **and** net-exposure byte-parity vs
archived HEAD required (separate-process probe); do not author
V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for
evaluations; existing counts must stay green or be explicitly
superseded in the addendum (caps 79, run_backtest 132,
liquidity+guards 30, walk-forward subsets 42/16/15); **run the new
pins before shipping** (the §§19/§21 lesson).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken
validation, flip `panel_warmup=True`, move thresholds/pins/fixtures,
or change any CLI default; real data only for evaluations; tally
stays 64/64.
