# Handoff — Session 191 — `capacity_book` regime-awareness: verified fixed + regression test + doc corrected

## Prior assignment executed
The prior handoff (`HANDOFF_SESSION_190.md`) left one precise next task: *make
`capacity_book` regime-aware, add a focused test asserting an all-regimes-high
coefficient LOWERS `capacity_book`, and repin affected artifacts.*

**Finding on inspection: the code fix was ALREADY implemented** in a prior
session — `_window_book_capacity` (`scripts/walk_forward.py:4414`) now derives an
ADV-weighted effective coefficient via `_effective_impact_coefficient`
(`walk_forward.py:4361`) and passes it to `utils.book_capacity_estimate`. The
basket-capacity half was already pinned by
`tests/test_regime_aware_capacity_real_triple_aapl_msft_googl.py` (passing).

What was MISSING: (1) no executable test pinning `capacity_book` regime-awareness
in **book** pricing mode, and (2) `results_capacity_impact_cost/comparison.md`
Finding 2 still claimed `capacity_book` is NOT regime-aware (stale/contradictory
with the code). This session closed both gaps. **No code/defaults changed.**

## What changed
- **New test** `tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py`
  (book pricing, committed triple panel): asserts default `None` and empty `{}`
  leave `capacity_book` byte-identical to the pinned flat value, and an
  all-labels-`0.5` regime dict LOWERS `capacity_book` to exactly 20% of flat
  (material-drop guard + exact pin).
- **Corrected** `results_capacity_impact_cost/comparison.md` Finding 2: now
  documents the fix as implemented+verified, with an evidence table, the
  label-scheme caveat, and a repin note. Closing note updated to record the new
  test (no existing pinned test changed; default numbers byte-identical).

## Verified (exact, book pricing, triple panel AAPL/MSFT/GOOGL, impact 0.1)
| regime-impacts JSON | `capacity_book` | ratio |
|---|---:|---:|
| `None` (default) | $70,135,726.87 | 1.0000 |
| `{}` (empty) | $70,135,726.87 | 1.0000 |
| all labels `0.5` | **$14,027,145.37** | **0.2000** |
- `pytest tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py
  tests/test_regime_aware_capacity_real_triple_aapl_msft_googl.py
  tests/test_cross_method_capacity_pricing_invariance_real_triple_aapl_msft_googl.py
  tests/test_run_backtest_regime_impact_capacity_forwarding.py` → **6 passed** (146 s).
- Basket capacity also regime-aware (separate path): all-1000 dict → $14.6M→$167k.

## Critical label-scheme finding (do not repeat the trap)
There are TWO regime-label schemes and they are NOT interchangeable:
- **Capacity paths** (basket `estimate_capacity` AND book `_window_book_capacity`)
  key off `detect_combined_regime`, which emits **non-`_vol`** labels:
  `bull_low, bull_high, bear_low, bear_high, sideways_low, sideways_high, unknown`.
  Non-`_vol` names bind FULLY (all-0.5 → exactly 0.2x).
- **Returns path** (`book_market_impact_cost`) uses a series with **`_vol`**
  labels (`bull_low_vol`, …). `_vol` names are required there.
- Using `_vol` names for a *capacity* run binds only PARTIALLY (unmapped bars fall
  back to base coeff; all-`_vol`-0.5 gave 0.245x, not 0.2x). The Session-190
  handoff's "`_vol` required" warning is correct **for the returns path only**.
- The Part (b) table in comparison.md used the returns path, so its `*_vol` names
  are correct there.

## What remains unresolved
- The committed `results_capacity_impact_cost/*_regimeimpact/` artifacts were
  generated BEFORE the `capacity_book` fix, so their `capacity_book` reflects the
  old flat behaviour. Left as-is (regime-impact is opt-in; default runs
  unaffected). Regenerate only if a regime-aware book capacity is needed for those
  specific artifacts.
- Deeper (pre-existing, not addressed): no strategy shows a confirmed edge (all
  Deflated Sharpe p>0.10); impact never binds at coefficient ~1.0 for this
  high-ADV / $100k setup, so "does edge survive realistic impact?" is still not
  answered by a binding cost.

## Approaches already failed / cautions (do not repeat)
- Do NOT use `detect_combined_regime` (non-`_vol`) labels for the returns path, and
  do NOT use `_vol` labels for a capacity run expecting full binding.
- `--panel-pricing book` is required to get `capacity_book`; net-exposure reports
  `capacity_book=None`.
- `background_process` runs in a separate FS namespace — run foreground `python3`.
- `pytest` is available; run `python3 -m pytest` from the skill dir. The bash
  `timeout` param is in **milliseconds** (a value like `700` = 0.7 s and will kill
  the run); use e.g. `900000`.
- Invalid regime names silently no-op (fall back to base coeff) — always verify the
  labels occur in the data (the new test does this).

## One precise next task for the next agent
**Regenerate the three `results_capacity_impact_cost/*_regimeimpact/` artifacts with
the fixed code so their `capacity_book` is regime-aware, then diff against the
committed versions and document the delta in `comparison.md`.** Concretely: re-run
the same Part (b) commands (cross_sectional_momentum, dual_momentum,
time_series_momentum; `--panel-pricing book --impact-coefficient 1.0
--regime-impact-coefficients '{"bull_low_vol":0.5,"bear_high_vol":1.0}'` — note the
RETURNS path uses `*_vol` names) and confirm `capacity_book` now moves off $11.2M
(it should drop modestly since the dict only raises two of the regimes). Keep all
non-regime baselines byte-identical. Evidence: this handoff + comparison.md Finding 2.
Constraints: do not change defaults; keep a clean tree; commit only if the user asks.

## Working tree
Uncommitted (per no-commit-without-request rule): modified
`results_capacity_impact_cost/comparison.md`; new
`tests/test_capacity_book_regime_aware_real_triple_aapl_msft_googl.py`. No
secrets/caches. Next agent: inspect `git status` before checkpointing.