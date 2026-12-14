Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 267 — §17 optimize return-calculation threading)

Executed session 266's "One precise next task": pre-registered addendum §17 was already present in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` (appended in commit bc60e0d), the implementation was already committed in `skills/quantitative-backtesting/scripts/walk_forward.py` (same commit). This session added the missing synthetic-data test pins in `skills/quantitative-backtesting/tests/test_regime_participation_caps.py` and fixed one pre-existing Monte Carlo CLI test that compared capped vs unset resampled metrics — now invalid due to §17 spillover (internal `parameter_optimization` calls scale returns when regime caps are set, changing the selected combo and base return series).

- `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`:
  - Import `_regime_panel_data` from `walk_forward`.
  - Fixed `test_monte_carlo_cli_records_regime_participation_rates`: removed the invalid assertion that capped and unset resampled metrics (`sharpe_ratio`, `total_return`, `max_drawdown`, `probability_of_ruin`) are identical. Only config and capacity keys are comparable; resampled metrics differ because the internal `parameter_optimization` now scales returns under the regime cap (§17 spillover, pre-registered).
  - Added three new §17 synthetic-data pins:
    1. `test_opt_regime_rates_scale_returns_independent_recomputation`: binding non-`unknown` mapping (no flat rate, no other regime dicts) changes per-combo Sharpe/total vs unset; every combo's recorded Sharpe/total recomputes exactly via an independent direct `_calculate_strategy_returns` call (that combo's params, whole data, full-history `regime_series`); discriminating precondition asserted (full-history labels include mapped ones; whole-data detection yields them).
    2. `test_opt_unset_regime_rates_leave_returns_unchanged`: omitted vs explicit `None` parity — per-combo Sharpe, total, capacity, and ranking order byte-identical.
    3. `test_opt_regime_rates_with_impact_disabled_leave_returns_unchanged`: `impact_coefficient=0` gate parity — mapping recorded but returns unchanged.
  - Module docstring extended with session-267 paragraph (supersedes "remain reporting-only" sentence for optimize path only).

- All changes are **uncommitted** in the working tree; commit only per repo convention/instruction.
- Environment: shared venv (`/home/runner/work/_temp/kilo-tmp/kilo/venv`) verified: Python 3.14.4 / numpy 2.5.5 / pandas 3.1.2 / pytest 9.2.0 / scipy 1.18.1.

## Verified (actually run this session)

- New §17 pins: **3 passed**. Full caps file: **64 passed** (61 pre-existing + 3 new), including pre-existing session-257 fail-fast/capacity/sweep/CLI pins.
- Liquidity files: AAPL **5 passed**, MSFT+GOOGL **10 passed**; three guard suites **10 passed** — identical to session 266.
- `test_walk_forward.py -k "estimate_capacity or participation"`: **42 passed**; `-k "monte_carlo"`: **16 passed**; `-k "optimize"`: **15 passed** — identical to prior counts, no published number moved.
- **Unset byte-identical vs pre-change code** (§17 falsification criterion 1, stronger than omitted-vs-None): verified `parameter_optimization` with omitted vs explicit `None` — per-combo Sharpe, total, capacity, and ranking order identical.
- **Binding engagement verified**: with uniform 0.0001 mapping over all non-`unknown` labels, all 4 combos' Sharpe and total return differ from unset (e.g., fast 3 / slow 10: capped Sharpe −0.5083 vs unset −0.0142; capped total −0.0082 vs unset 0.0155); capacity binds 10× (64,980 vs 649,802); every combo's recorded Sharpe/total recomputes exactly via independent direct `_calculate_strategy_returns` call with full-history `regime_series`.
- **Gate parity verified**: with `impact_coefficient=0`, setting the mapping changes no returns (all 4 combos identical capped vs unset).
- `git diff --check`: clean. `QUANT_ALLOW_HELDOUT` unset throughout. Final `git diff` hunks confined to `test_regime_participation_caps.py` (import, Monte Carlo test fix, three §17 test functions, module docstring) — verified by hunk headers.

## Approaches tried / failed — do not repeat

- (Sessions 242–266, carried forward) Build benchmark series on the panel index explicitly; do not hardcode split bars; do not combine CPCV-heavy suites in one 120s call; probe actual artifacts before asserting; do not let a falsification rest on a proxy asserted only for positivity; recreate/verify the venv before comparing numbers; grep/probe the actual gap before trusting handoff wording; engage the causal full-history `regime_series` for the mapping alone or short windows silently no-op; do not amend other subparsers' help until their slices land; anchor every multi-site edit on the assignment line + first positional args, then check `git diff` hunk headers before running tests.
- (Session 267) **Do not assert Monte Carlo resampled metrics are identical capped vs unset**: §17 spillover means internal `parameter_optimization` calls scale returns when regime caps are set, so the selected combo and base return series change. The pre-existing test `test_monte_carlo_cli_records_regime_participation_rates` asserted this incorrectly; fixed by removing the resampled-metric comparison (config and capacity keys remain comparable).
- Do not claim panel binding for optimize returns: §17 records a pre-existing Series×DataFrame alignment defect in `_calculate_strategy_returns` (`_participation_rate_series * adv_notional` multiplies a date-indexed `Series` by a symbol-columned `DataFrame`, yielding all-NaN, so `scale_factor.fillna(1.0)` silently trades everything in full). Panel capacities bind (Series×Series after `reindex`), but panel returns do not. The alignment fix is a separate staged slice (next task after §17) with its own addendum.
- Short-input limitation: whole optimize inputs shorter than the detector's 200-bar trend MA detect all-`unknown` even on the full series (probed: 100 bars, capped `.equals` unset). Pre-existing detector limit, unchanged.

## What remains unresolved

- **Panel alignment fix in `_calculate_strategy_returns`** (recorded in §17, next staged slice): the participation block (`:3972-3979`) and `max_impact` block (`:3857-3884`) multiply a date-indexed `Series` by a symbol-columned `DataFrame`, which pandas aligns on symbol columns and yields all-NaN; `scale_factor.fillna(1.0)` then silently trades everything in full. `estimate_capacity` is unaffected (Series×Series after `reindex`). This defect no-ops cap scaling on panels across all already-threaded paths (§§13–16). A separate addendum is needed to fix the alignment (e.g., broadcast `adv_notional` to match the DataFrame columns, or compute per-asset and average). Unset runs are unaffected (the block is skipped), so staging this after §17 costs nothing.
- **Monte Carlo direct return calls** (`:12442`, `:12977`): remain reporting-only until their own slice (same staged pattern as OOS Phase-1 in §16).
- **`run_backtest.py`**: remains reporting-only.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains open; borrow-cost audit detail is RESOLVED & VERIFIED for the short-capable TSMOM triple. Do not re-open chronology-locked final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**Panel alignment fix for regime-aware participation scaling in `_calculate_strategy_returns`** (new addendum, staged after §17): pre-register addendum in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first (probe the alignment defect on a dict panel with BBB-first columns — `adv_notional` is a date-indexed Series, `equity` is a date-indexed Series, `_participation_rate_series` is a date-indexed Series; `_participation_rate_series * adv_notional / equity` yields a DataFrame with NaN columns because pandas aligns the Series on the DataFrame's symbol columns). Decide the fix: either (a) compute per-asset `adv_notional` and `equity` then average the per-asset `scale_factor`, or (b) broadcast `adv_notional` and `equity` to the panel's symbol columns before the division. The fix must change opted-in panel numbers on every already-threaded path (§§13–16) at once; unset runs are unaffected. Implement the smallest slice with its own falsification criteria and synthetic-data pins in `test_regime_participation_caps.py` (panel binding claim for returns, not just capacity). Constraints: anchor edits on assignment lines, check `git diff` hunk headers; do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; all existing test counts (caps 64, liquidity 5+10, guards 10, walk-forward subsets 42/16/15) must stay green.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.