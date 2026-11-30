# Handoff — Session 192 — Regime-aware impact/capacity is INERT at 6-month windows (audit + test + doc correction)

## Prior assignment executed (and why it was redirected)
`HANDOFF_SESSION_191.md` asked to *regenerate the three `results_capacity_impact_cost/*_regimeimpact/`
artifacts with the fixed code so their `capacity_book` is regime-aware, then diff and document.*

On inspection the assignment rests on **false premises** (see below), so a faithful
regeneration would have propagated a wrong "fixed" claim rather than achieve its goal.
Per the reliability rules (investigate root cause; change approach when evidence shows the
current one is not working), I redirected to an evidence-based audit + a pinning test + doc
correction. **No defaults, no pinned numbers, no committed artifact values changed.**

## What changed
- **New test** `tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`
  (4 tests, ~36 s): pins that at the published 6-month config a non-`_vol` regime dict
  leaves `capacity_book` and `total_oos_return` byte-identical to flat, while the basket
  `impact_capacity` moves (14,609,278 → 20,610). Fast unit pins prove the root cause
  (125-row window → all-`unknown`; `_effective_impact_coefficient` returns base on short
  windows, binds on the full series).
- **New audit** `results_capacity_impact_cost/REGIME_AWARE_IMPACT_AUDIT.md`: full evidence,
  reproduction commands, and the precise fix.
- **Corrected** `results_capacity_impact_cost/comparison.md` Finding 2 + closing note, and
  `results_capacity_impact_cost/README.md` findings — the "capacity_book fixed & verified"
  and "detector emits `_vol`" claims were wrong/backwards.

## Root cause (verified)
`detect_combined_regime` (regime_detection.py) needs **>200 trading days** (200-day trend
MA + 63-day vol window). The `*_regimeimpact/` artifacts use `--test-months 6` (~125-day
windows) → detector returns all-`unknown` → not a dict key → `fillna(base)` → regime dict
binds nothing. Only the **basket** capacity (full-series detection) responds. The returns
path (`book_market_impact_cost`, utils.py:863) and book capacity path
(`_effective_impact_coefficient`, walk_forward.py:4388) both key off the same non-`_vol`
`detect_combined_regime` output — one label scheme, not two.

## Verified (exact)
- `pytest tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py
  tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py` → **5 passed** (99 s).
  (12-month test binds & passes; 6-month test is flat & passes — together they pin the
  window-length dependency.)
- Integration print: `capacity_book flat=$5,601,223 regime=$5,601,223 | return
  flat=-0.0637060221 regime=-0.0637060221 | basket impact_capacity flat=14,609,278 regime=20,610`.
- `detect_combined_regime(AAPL.close[:125])` → `['unknown']`; full series → real labels.

## Approaches already failed / cautions (do not repeat)
- Do NOT regenerate the `*_regimeimpact/` artifacts with `_vol` names expecting a change —
  `_vol` matches no label (double no-op). Do NOT use non-`_vol` names expecting
  `capacity_book` to move at 6-month windows — the short-window bug keeps it flat.
- The existing `test_capacity_book_regime_aware_...` uses `TEST_MONTHS=12` and passes; it
  does NOT cover the 6-month artifact config. Do not treat its pass as proof for 6 months.
- comparison.md Finding 1 ("`_vol` required") is backwards; the detector emits non-`_vol`.
- `background_process` runs in a separate FS namespace — run foreground `python3`.
- bash `timeout` is in **milliseconds** (e.g. `900000`); `pytest` via `python3 -m pytest`.

## What remains unresolved
- The actual **fix** is not implemented (specified in the audit): detect regimes on the full
  point-in-time history for the book-capacity and returns paths so they bind at 6-month
  windows. Default (`None`) path must stay byte-identical.
- Deeper (pre-existing): no strategy shows a confirmed edge (all Deflated Sharpe p>0.10);
  impact never binds at coeff ~1.0 for this high-ADV / $100k setup.

## One precise next task for the next agent
**Implement the full-history regime detection fix** in `walk_forward.py`: (1) in
`walk_forward_analysis` (line 617) compute the full-series regime once from `data` when
`regime_impact_coefficients` is non-empty; (2) thread it via a new optional `regime_series`
arg into `_window_book_capacity` (line 4414) → `_effective_impact_coefficient` (line 4356),
using `regime_series.reindex(close.index)` instead of re-detecting on the short window;
(3) do the same for `_calculate_strategy_returns` (line 3387, the `detect_combined_regime`
call ~3580). Then **flip** `test_capacity_book_flat_at_6m_while_basket_capacity_binds` to
assert `capacity_book` DROPS (and returns move) at 6 months, and update `comparison.md`
Finding 2. Verify the default path is byte-identical (run
`test_capacity_book_regime_aware_...` + the new test). Evidence: this handoff +
`REGIME_AWARE_IMPACT_AUDIT.md`. Constraints: do not change defaults; keep a clean tree;
commit only if the user asks.

## Working tree
Uncommitted (per no-commit-without-request rule): modified
`results_capacity_impact_cost/{README.md,comparison.md}`; new
`results_capacity_impact_cost/REGIME_AWARE_IMPACT_AUDIT.md` and
`tests/test_regime_impact_inert_short_window_real_triple_aapl_msft_googl.py`. No
secrets/caches. Next agent: inspect `git status` before checkpointing.