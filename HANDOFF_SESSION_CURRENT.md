# HANDOFF_SESSION_CURRENT.md — Session 219 (2026-12-09)

Supersedes `HANDOFF_SESSION_CURRENT.md` content from session 218 (V59;
preserved in `HANDOFF_SESSION_218.md`). Read this file first.

## What happened this session

Two things, in order:

1. **V60 was already executed** before this session (commit `b87dfb7`):
   `sma_crossover` on `crypto_real_expanded`, NOT SUPPORTED (1/4), with the
   anomalous headline metrics Sharpe +0.4321 / total return −100% / beta 4.02 /
   volatility 297%. The final report and handoffs still said 59/59 / "next: V60".

2. **Root cause found and fixed: panel-book normalization defect.**
   Per-asset strategies (sma, ema, macd, bollinger, rsi, donchian, tsmom,
   carry, fx_carry, vol-targeting, vol-managed) returned raw per-asset
   positions (+1/0/−1 units) from `generate_target_weights`, while their
   scalar signal is the cross-sectional **mean** of those positions. Book
   pricing sums `w_i * r_i`, so every affected panel backtest was leveraged
   up to N× (10× on crypto_real_expanded), violating the documented
   `StrategyBase` contract (`sum(w)` == signal, `sum(|w|) <= 1`). This
   explains the −100% totals (a single ≤−100% leveraged day pins compounded
   wealth at ~0 while mean returns stay positive), beta ≈ 4, and vol ≈ 297%.

## What changed

- `skills/quantitative-backtesting/scripts/strategy_builder.py`:
  - New `StrategyBase._equal_weighted_portfolio_book()` divides per-asset
    positions by `n_assets`; applied in all 11 affected strategies (dict and
    MultiIndex branches).
  - Removed a dead-code crash in `CarryStrategy._panel_positions`
    (`pd.DataFrame(0.0, index=None, ...)` raised on the dict-panel path).
  - Untouched by design: cross-sectional (csm/cslv/csmr, already normalized),
    dual_momentum (documented fully-invested book), pairs books.
- `tests/test_panel_book_normalization_regression.py` (new): pins
  `sum(w) == signal` for all 11 strategies + gross caps. **Failed 11/11
  before the fix; passes 11/11 after.**
- Re-pinned all affected tests: 42 test files (direct measured re-pin via
  each module's `_run()` + the project's `regenerate_pins.py` for
  tolerance-format pins; 4 files also needed criteria-pattern flips where a
  pass/fail bit genuinely changed — verdicts unchanged). Warmup documented
  numbers re-measured and updated in `WARMUP_ASYMMETRY_ANALYSIS.md` and
  `SKILL.md` (TSMOM cold/warm return +139.04%/+167.23% →
  +37.11%/+54.18%, Sharpe +0.898/+0.673 → +0.722/+0.587).
- Records corrected: `V59_COMPLETION_RECORD.md`, `V60_COMPLETION_RECORD.md`
  (full metric updates + §12 correction addenda); correction addenda
  appended to V8, V16, V17, V43, V44, V45, V47, V48, V49, V52.
- `FALSIFICATION_CHAIN_FINAL_REPORT.md`: 59/59 → **60/60**, V60 rows added,
  crypto coverage 3/7 classes tested (4 untested), §13 correction section.
- `HANDOFF_NEXT.md`: repointed here.

## Verification (actually run this session)

- New invariant guard: 11 failed pre-fix → **11 passed** post-fix.
- Post-fix audit of all 17 strategies: `sum(w) == signal` holds for every
  strategy except documented dual_momentum exception; multi_pair gross = 24
  remains (net matches signal; open question, not in chain scope).
- Scoped affected set (106 book-priced files mentioning affected
  strategies): 629 passed / 22 failed initially → all fixed except one
  pre-existing failure (below). Re-ran fixed subsets individually (7 inline
  pin files, 2 hypothesis files, 4 criteria-pattern files, warmup ×3 +
  capacity invariance: 12 passed).
- V60 corrected: Sharpe +0.3714, vol 0.2968, total +0.2828 (was −1.0000),
  beta 0.4016 (was 4.016), DSR p 0.7138, alpha p 0.9465 → **NOT SUPPORTED
  1/4, unchanged**. V59 corrected: Sharpe −0.0629, total −0.1210 (was
  −1.0000), beta 0.4142 → **NOT SUPPORTED 0/4, unchanged**. All other
  affected V-records: DSR and alpha criteria still fail → verdicts unchanged.
- Full suite (`tests/ -n 4`, 53 min): **2278 passed, 3 failed** — the
  pre-existing registry-sync failure (below), one pre-existing stale CSMR
  pin (`test_walk_forward_csmr_benchmark_aware_commodity_real.py`, fails
  identically with this session's fix stashed), and one RSI triple pin
  outside the original scoped list (fixed and re-verified green). No other
  failures: the normalization blast radius is fully contained.

## Unresolved (pre-existing, NOT caused by this session)

1. `test_run_backtest.py::test_run_backtest_trade_ledger_valid_for_all_registered_strategies`
   fails at HEAD: `_AUDIT_PARAMS` is missing 5 registered strategies
   (carry, cross_sectional_low_volatility, cross_sectional_mean_reversion,
   fx_carry_mean_reversion, volatility_managed_momentum). Verified present
   at HEAD via `git show` (registry has them, audit params don't; this
   session touched neither set).
2. `test_walk_forward_csmr_benchmark_aware_commodity_real.py` pins
   `oos_sharpe=+0.3966` but the unmodified code produces −1.0789 (verified
   with this session's fix stashed). CSMR was not touched by the fix; the pin
   went stale independently. Needs a measured re-pin + verdict re-check
   (record V10? — check which V-record owns this test before re-pinning).
3. V8's guard file `test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py`
   contains **zero test functions** (153 lines, helpers only) — collects
   vacuously. V8 metrics are superseded and must be re-pinned once rebuilt.
4. `multi_pair_zscore_mean_reversion` book gross exposure = 24 on a 10-asset
   panel (net = signal = 0). Whether pairs books should be gross-normalized
   is undecided; not part of the V-chain.
5. `dual_momentum` book is deliberately more invested than its scalar signal
   (gross 1.0 vs signal = n_selected/N). Documented in its docstring; left
   as a design decision, flagged here.
6. 29 V-numbers (V1–V5, V9, V20–V42) still have no completion records;
   inventory in `FALSIFICATION_CHAIN_FINAL_REPORT.md` §2 flags this.

## Approaches tried that failed (do not repeat unchanged)

- **Full-suite `regenerate_pins.py`**: stopped after ~18 min — pass 1 of 498
  files never finished; each pass re-runs everything and fixes only the first
  failing key per test (~17 passes needed for 17-key dicts). Replaced with a
  direct measured re-pin (call each module's `_run()` once, rewrite
  `_EXPECTED` from measured values) + scoped `regenerate_pins.py` for
  tolerance-format files. The direct repinner is a one-off script (not
  committed); recreate the pattern from `regenerate_pins._update_flat_dict`
  if needed again.
- Background-process `$(cat file)` argument expansion mangled the file list
  (regeneration ran with zero targets). Use `xargs -a file` instead.

## One precise next task

**V61: `ema_crossover` on `crypto_real_expanded`** — only if the next agent
judges the search space not exhausted (see final report §12). Bounded steps:

1. Author `NEXT_DIRECTION_PREREGISTRATION_V61.md` mirroring V60's
   (`NEXT_DIRECTION_PREREGISTRATION_V60.md`): same universe/protocol/costs,
   fast/slow grid locked *before* seeing results (V60 used `fast_period=[20]`,
   `slow_period=[50]` for SMA; use the analogous EMA grid in the existing
   EMA benchmark-aware tests and lock it in the pre-registration).
2. Execute via the V60 template test
   (`test_walk_forward_sma_crossover_benchmark_aware_crypto_real_expanded.py`
   → EMA analog): book pricing (now correctly normalized — gross ≤ 1),
   held-out 2024-12-31..2025-12-31 excluded, DSR + PIT on.
3. Pin `_EXPECTED` from the measured run (direct `_run()` re-pin pattern),
   record verdict honestly (expected NOT SUPPORTED; do not tune),
   write `V61_COMPLETION_RECORD.md`.
4. Update the tally everywhere it appears: `FALSIFICATION_CHAIN_FINAL_REPORT.md`
   (60/60 → 61/61, §2.1/§2.2 rows, §2.3/§10 crypto coverage 4/7),
   `HANDOFF_SESSION_CURRENT.md`, `HANDOFF_NEXT.md`, and
   `tests/test_falsification_chain_inventory_regression.py` (it will fail
   until the counts are bumped — that is its job).
5. Keep green: `test_panel_book_normalization_regression.py`, the V54–V60
   benchmark-aware tests, `test_walk_forward.py`, warmup guards.

Constraints (unchanged): do not run held-out unless SUPPORTED; do not weaken
validation, flip `panel_warmup=True`, or move thresholds; real data only;
funding-rate limitation on Yahoo crypto spot stays documented. If instead
the next agent judges the space exhausted, the alternative bounded task is
final-report §8.1 (resolution-floor extrapolation) — but pick one, not both.
