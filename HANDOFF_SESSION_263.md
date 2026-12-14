Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 263 — §13 function-level regime-aware participation scaling)

Executed session 262's "One precise next task": pre-registered addendum §13 first, probed `scripts/walk_forward.py:_calculate_strategy_returns`, then implemented the smallest opt-in slice — no caller threading, no CLI flag, no detector/threshold changes.

- `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md`: §13 addendum appended (locked definitions, gate decision, out-of-scope record, falsification criteria, verification plan).
- `skills/quantitative-backtesting/scripts/walk_forward.py:_calculate_strategy_returns`:
  - New parameter `regime_participation_rates: Optional[Dict[str, float]] = None` placed next to `max_participation_rate` (before `regime_series`).
  - Fail-fast entry validation (non-dict; mapped rates bool/non-numeric/non-finite/<= 0 → `ValueError`), before any regime detection and before the `impact_coefficient > 0` gate.
  - Regime source: caller-supplied `regime_series` reindexed to `raw_returns.index` when given, else causal `detect_combined_regime` on the first-asset close (the `estimate_capacity` convention); detection failure falls back to the flat cap for every period, or no cap when no flat rate is set.
  - Per-period rate series via `regime_participation_rate_series(regimes, regime_participation_rates, index=raw_returns.index, default=max_participation_rate)`: mapped regimes use the mapping, unmapped/NaN periods fall back to the flat rate when set and stay uncapped otherwise.
  - Gate decision (recorded explicitly): scaling activates when **either** `max_participation_rate` **or** `regime_participation_rates` is provided, under the existing `impact_coefficient > 0 and volume is not None` gate — a regime-only mapping is not a silent no-op; `max_change = (rate_series * adv_notional) / equity` per period, panel branch `.mean(axis=1)` as before; NaN rate → `scale_factor = 1.0` (no cap that period).
  - Docstring entry for the new parameter. With the parameter unset, every return/position/cost number is byte-identical (flat-cap path untouched; verified by test).
- `skills/quantitative-backtesting/tests/test_regime_participation_caps.py`: module docstring gained the session-263 paragraph; imports extended; 5 new synthetic-data pins: (a) binding per-period regime rate reproduced by an independent per-bar loop from raw bars (max_change cap, iterative position reconstruction, library cost engine), (b) unset/None parity — returns byte-identical (`.equals`), flat path unchanged, (c) invalid rates rejected fail-fast even with `impact_coefficient=0`, (d) monotonicity — a stricter rate weakly lowers every |position change| where both rates are defined, (e) regime-only mapping (no flat rate) changes returns (gate holds).
- No script, fixture, detector, threshold, or CLI changes. Changes are **uncommitted** in the working tree; commit only per repo convention/instruction.
- Environment: shared venv (`/home/runner/work/_temp/kilo-tmp/kilo/venv`), Python 3.14.4 / numpy 2.5.4 / pandas 3.1.1 / pytest 9.2.0 — same as sessions 254–262.

## Verified (actually run this session)

- New file `test_regime_participation_caps.py`: **52 passed** (47 pre-existing + 5 new).
- Liquidity files: `test_liquidity_event_capacity_validation_real_aapl.py` **5 passed**, `test_liquidity_event_capacity_validation_real_msft_googl.py` **10 passed**.
- Three guard suites (`test_anti_vacuous_collection_guard.py`, `test_falsification_chain_inventory_regression.py`, `test_final_report_resolution_table_regression.py`): **10 passed** (combined run 25 passed).
- `test_walk_forward.py -k "estimate_capacity or participation"`: **42 passed**; `-k "monte_carlo or monte-carlo"`: **16 passed**; `-k "optimize"`: **15 passed** — identical to prior counts, no published number moved.
- `test_strategy_cost_model.py` + `test_execution_warmup.py` (direct `_calculate_strategy_returns` users): **45 passed**.
- `git diff --check`: clean (no trailing-whitespace errors). `QUANT_ALLOW_HELDOUT` unset throughout.

## Approaches tried / failed — do not repeat

- (Sessions 242–262, carried forward) Build benchmark series on the panel index explicitly; do not hardcode split bars; do not combine CPCV-heavy suites in one 120s call; probe actual artifacts before asserting; do not let a falsification rest on a proxy asserted only for positivity; recreate/verify the venv before comparing numbers.
- (Session 263) Do not thread `regime_participation_rates` through `walk_forward_analysis` / CPCV / OOS / optimize / Monte-Carlo / `run_backtest.py` in this slice — §13 is function-level only; caller threading and CLI flags are the following slice (session 254's §5 staging pattern: add the parameter + fail-fast entry validation + summary recording + the walk-forward CLI flag first).
- Do not add `--regime-participation-rates` to the common parser in this slice (subcommands that don't consume it must not silently ignore a flag).
- `np.isfinite()` on a non-numeric rate raises `TypeError`, not `ValueError`: validate `isinstance(_rate, (int, float, np.integer, np.floating))` and non-bool **before** `np.isfinite`, mirroring `walk_forward_analysis` at `:860-873`.

## What remains unresolved

- §13 continuation (carried forward): thread `regime_participation_rates` through `walk_forward_analysis` (entry validation + summary key + both `estimate_capacity` calls), then CPCV, out-of-sample, optimize, Monte-Carlo, and `run_backtest.py`, each with its CLI flag on the owning subparser only, following sessions 254–259 conventions. With the parameter unset every number must stay byte-identical.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding rates; `PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains open; borrow-cost audit detail is RESOLVED & VERIFIED for the short-capable TSMOM triple. Do not re-open chronology-locked final-report lines.
- Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset.

## One precise next task

**§14 (new addendum) — walk-forward threading of `regime_participation_rates`**: pre-register addendum §14 in `METHODOLOGICAL_PREREGISTRATION_REGIME_PARTICIPATION_CAPS.md` first (lock: parameter next to `max_participation_rate` in `walk_forward_analysis`, fail-fast entry validation, `summary["regime_participation_rates"]` recorded next to `summary["max_participation_rate"]`, forwarding to both `estimate_capacity` calls, CLI `--regime-participation-rates` on the walk-forward subparser only via `_parse_regime_participation_rates`, forwarding in `run_walk_forward`, recorded in the persisted summary config), then probe, then implement the smallest slice. Pins: synthetic-data tests in `tests/test_regime_participation_caps.py` (session-264 docstring paragraph) — binding last-regime rate recomputes walk-forward summary capacity independently as `min(impact_capacity, rate_last * binding_ADV) / drag`; unset parity leaves every capacity number unchanged; invalid rates fail fast; sweep helper args-fallback parity. Constraints: do not author V65; keep `QUANT_ALLOW_HELDOUT` unset; real data only for evaluations; no detector/threshold or CLI default changes; caps (52), liquidity (5 + 10), guard suites, and walk-forward capacity/monte_carlo/optimize subsets (42 / 16 / 15) must stay green.