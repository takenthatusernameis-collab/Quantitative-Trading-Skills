# Handoff — Session — regime-impact probe false failure fixed

## Prior assignment executed
The prior handoff's assigned task — add a one-line test-coverage entry for
`test_warmup_asymmetry_documented_numbers.py` to the Test Coverage section of
`skills/quantitative-backtesting/SKILL.md` — was already committed (0799158,
line 778) before this session. Working tree was clean at session start.

## What I changed (this session)
Fixed a deterministic false failure in `_probe_regime_impact.py` (regime-aware
sqrt market-impact closed-form probe). The BOOK sqrt expected value was `nan`
at row 0 because `held_book.diff()` yields NaN on the first bar (no prior
position). The library correctly returns `0.0` there
(`participation.fillna(0)`, `skills/quantitative-backtesting/scripts/utils.py:869`).
Changed the probe's book expected computation to `.fillna(0)`, matching the
library's documented no-trade-on-first-bar semantics. Engine code untouched.

## What I verified (hard evidence)
- `_probe_regime_impact.py`: all six regime-aware sqrt cases now `match: True`
  (PANEL default, PANEL notional-weighted, BOOK default, BOOK notional-weighted,
  SINGLE-ASSET default, SINGLE-ASSET notional-weighted). Previously BOOK default
  and BOOK notional-weighted reported `match: False`.
- `verify_end_to_end.py` (benchmark_cost_is_periodic end-to-end): prints
  `VERIFICATION PASSED`, exit 0.
- Working tree has exactly one change: `M _probe_regime_impact.py`. No commit
  made (user did not ask).

## Constraints honored
- No commit. Offline; the probe uses synthetic in-memory data only.
- Did not modify engine code — only the probe's expected-value computation.
- `pytest` not on PATH; direct `python3 <file>` convention.
- `background_process` uses a separate FS namespace — foreground `python3` only.

## What remains unresolved
- `_probe_simple_momentum_triple.py` still fails deterministically:
  `Loaded 0 rows x 5 columns ... Data is empty` — the probe builds a triple
  panel (AAPL/MSFT/GOOGL) then runs `run_backtest.py --symbol SPY`, and no row
  matches symbol SPY. Scratch probe; design decision needed (fix symbol/panel
  handling vs. retire).

## Approaches already failed / cautions (do not repeat)
- `_probe_simple_momentum_triple.py`: running it as-is reproducibly fails (0
  rows). Root cause is the symbol mismatch; do not re-run unchanged.
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.
- Default `panel_warmup=False` must not be changed (190+ session artifacts
  would change).

## One precise next task
Decide the fate of `_probe_simple_momentum_triple.py` (root scratch probe, reproducibly fails with
"Loaded 0 rows / Data is empty" because it filters a triple panel by
`--symbol SPY` which no row matches). Either (a) fix the probe so it runs the
falsifiable SMA-crossover hypothesis test on the triple panel correctly
(evidence: probe script +
`skills/quantitative-backtesting/examples/simple_momentum_hypothesis.py`
`run_benchmark_aware_hypothesis_test`), or (b) confirm it's scratch and leave
it. If fixed, verify it prints a `verdict` and exits 0. Do NOT commit unless
the user explicitly asks.

(End of file)
