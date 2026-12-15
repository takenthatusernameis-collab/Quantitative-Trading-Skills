Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 273 — §22 verification + pre-registration update)

Verified that §22 (book-mode participation scaling in `run_backtest.py`) is already implemented and all tests pass. Updated the pre-registration document to reflect implementation status.

- **§22 status changed:** from "NOT YET IMPLEMENTED" to "IMPLEMENTED AND VERIFIED" in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`.
- **Verification record added:** §22 verification record documenting probe reproduction, 4 new pinned tests, and unchanged regression suites.
- **Test counts verified:**
  - Caps file: **83 passed** (79 pre-existing + 4 new §22 pins)
  - `test_run_backtest.py`: **132 passed**
  - Liquidity files: **15 passed** (5 AAPL + 10 MSFT/GOOGL)
  - Guard suites: **10 passed** (3 guard suites + 2 run_backtest opt-in guards)
  - Walk-forward capacity/participation: **42 passed**
  - Walk-forward monte_carlo: **16 passed**
  - Walk-forward optimize: **15 passed**
- **No production code changes** — only documentation update to the pre-registration.

## Approaches tried / failed — do not repeat

- (Sessions 242–272, carried forward) Build benchmark series on the panel index explicitly; do not hardcode split bars; do not combine CPCV-heavy suites in one 120s call; probe actual artifacts before asserting; do not let a falsification rest on a proxy asserted only for positivity; recreate/verify the venv before comparing numbers; grep/probe the actual gap before trusting handoff wording; engage the causal full-history `regime_series` for the mapping alone or short windows silently no-op; do not amend other subparsers' help until their slices land; anchor every multi-site edit on the assignment line + first positional args, then check `git diff` hunk headers before running tests; do not reassociate the sqrt max_impact formula (breaks byte-parity in the last ulp); do not probe sqrt vs a linear control; flat-cap gates cannot use `impact_coefficient=0` in the calculator (validation raises); do not ship a slice whose new pins were never run (§§19, §21); presence of a capacity bind is not a returns bind.
- (Session 272) **In-process side-by-side loading of two `run_backtest` versions is unreliable**: loading archived-parent and current modules in one process, then running flat-only on the current module, returned parent-identical (unset-equal) returns — a false "§21 does not bind" result. The same inputs in separate processes bind correctly and equal the uniform-mapped hash. Mechanism not pinned down (shared imported-module/data state); do not diagnose from the in-process probe. Use separate-process probes (or fresh module state) for cross-version parity.
- (Session 272) System `python3` has no pandas — use the temp venv (`/home/runner/work/_temp/kilo-tmp/kilo/venv`, pandas 3.1.2 / numpy 2.5.5 / pytest 9.2.0; slight drift from requirements pins, all counts above reproduced under it).

## What remains unresolved

- **Calculator book-mode participation scaling (§23)**: the calculator (`walk_forward.py`) participation block (`:3998-4020`) scales net `positions` only, and `held_book` is built afterwards from unscaled `book_weights` (`:4033-4047`). The calculator does not scale `held_book` for `max_impact` either (its max-impact block `:3883-3945` is net-only). This is the follow-on slice with a larger blast radius (all walk-forward book consumers).
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains open; borrow-cost audit detail is RESOLVED & VERIFIED for the short-capable TSMOM triple. Do not re-open chronology-locked final-report lines.
- Note: §21 changed opted-in `run_backtest()` numbers whenever a flat rate is set without a mapping, as pre-registered. No published real-data number in this repo used that configuration on this path (all §21 pins are synthetic), and every unset number is byte-identical (verified above).
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Calculator book-mode participation scaling in `walk_forward.py` (§23)**:
Pre-register addendum §23 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first (probe first: book-pricing panel data — cross-sectional momentum with `panel_pricing="book"` via `_calculate_strategy_returns` on dict-panel fixtures — with a binding flat rate and a binding uniform mapping: book returns `.equals` unset under both caps while `max_impact`-capped book returns differ; mirror the §22 probes, separate processes for cross-version parity). Then extend the participation block in `_calculate_strategy_returns` (`walk_forward.py:3998-4020`): when `held_book is not None` (i.e., the book path is active), scale held-book per-asset weight changes under the same series/gates (impact > 0, volume present), mirroring the `max_impact` book logic that would be needed there (the calculator currently has NO max_impact book block — its max_impact block is net-only at `:3883-3945`). Since the calculator builds `held_book` AFTER the net scaling blocks (`:4033-4047`), the participation scaling for book mode must either: (a) scale `book_weights` before building `held_book`, or (b) scale `held_book` after it's built (mirroring `run_backtest.py`'s approach). Option (b) is preferred for consistency with `run_backtest.py`. The block should be placed after the net-exposure participation block and after `held_book` is constructed, using the same `_participation_rate_series` (mapped or flat fallback), `axis=0` broadcast against `adv_notional`, direction-preserving reconstruction seeded at the first valid held-book row. Amend only the docstring for `_calculate_strategy_returns` to note book-mode scaling. Watch spillover: search the caps file + `test_walk_forward.py` + book-mode suites for pins asserting book-mode return parity under caps; pre-register every superseded pin before editing. This slice affects all walk-forward book consumers (walk-forward, CPCV, out-of-sample, optimize, Monte-Carlo direct calls).
Constraints: anchor edits on the participation block; check `git diff` hunk headers; unset-everything **and** net-exposure byte-parity vs archived HEAD required (separate-process probe); do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; existing counts must stay green or be explicitly superseded in the addendum (caps 83, run_backtest 132, liquidity+guards 25, walk-forward subsets 42/16/15); **run the new pins before shipping** (the §§19/§21 lesson).

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.