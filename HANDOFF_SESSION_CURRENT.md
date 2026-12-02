# Handoff — Session — SMA crossover benchmark-aware triple falsification test ADDED

## Prior assignment executed
The assigned task (HANDOFF_SESSION_NEXT: symmetric benchmark-aware triple falsification test for `sma_crossover`) is COMPLETE (this session).

## What changed
- Added `skills/quantitative-backtesting/tests/test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`.
  - New benchmark-aware walk-forward falsification test for `sma_crossover` on the committed triple panel (AAPL / MSFT / GOOGL) vs MSFT buy-and-hold, priced through `walk_forward_analysis` book mode.
  - Config: train 24 / test 12 months, step 12; pre-registered 2x2 grid (fast 20/30 x slow 50/80, N=12 trials); book panel pricing; 2 bps commission + 1 bps slippage; `apply_deflation=True`, `validate_pit=True`.
  - Mirrors the EMA test added last session (`test_walk_forward_ema_crossover_benchmark_aware_real_triple_aapl_msft_googl.py`). Now EMA and SMA both have benchmark-aware triple-panel tests; tsmom and dual_momentum already had them.
- Added a matching entry to the `### tests/` list in `SKILL.md`.
- No engine code touched. No `results/` churn.

## Verified (evidence)
- `python3 test_walk_forward_sma_crossover_benchmark_aware_real_triple_aapl_msft_googl.py` → `OK`.
- `pytest` new file + EMA triple file + existing SMA custom-harness triple file → 6 passed.
- `git status --porcelain` shows only the new test (untracked) + `SKILL.md` (modified).

## Honest result (pinned, NOT SUPPORTED)
- oos_sharpe = +0.2922, total_oos_return = +0.1897 vs benchmark_total_return = +0.3607 (raw total return does NOT beat buy-and-hold MSFT).
- deflated_sharpe p-value = 0.8915 (>= 0.10); benchmark alpha p-value = 0.8275 (>= 0.05).
- Verdict: NOT SUPPORTED — no criterion passes; no profitability claim; the test does not tune to force SUPPORT.
- Pinned metrics regression guard enforces the verdict never silently flips to SUPPORTED.

## Approaches that failed / scope notes (do not repeat blindly)
- Single-config grid (fast 20 / slow 50) yields n_trials=3; DSR p-value not usable for the aggregate correction. Used the 2x2 grid (n_trials=12) to match the EMA test and get a valid DSR p-value.
- `volatility_targeting` / `macd` / `bollinger_bands` cannot be priced on the triple panel via book mode (periods_with_position=0); engine work required, out of scope per prior session.

## One precise next task (bounded, evidence-based, this tree)
Add a positive-control / framework-validity test proving `walk_forward_analysis` book-mode benchmark-aware walk-forward CAN return SUPPORTED when a genuine edge exists, so the all-NOT-SUPPORTED body (EMA, SMA, tsmom, dual_momentum) is interpretable as evidence of no edge rather than an underpowered framework.
- Probe first: build a deterministic trending synthetic panel (alternating rising/falling drift regimes) and price a per-asset crossover signal via `walk_forward_analysis(panel_pricing="book", ...)`; assert SUPPORTED with effect present and NOT SUPPORTED with effect removed.
- Evidence/constraints: existing `scripts/generate_positive_control_data.py` documents a synthetic control construction but targets the `falsifiable_hypothesis_example` machinery, not walk_forward — adapt the idea, don't reuse the file directly. Offline; synthetic only; committed fixtures preferred; no engine changes; do not tune real-data tests to force SUPPORT.

## Constraints
- No commit unless the user explicitly asks. Offline; committed fixtures only.
- Do not modify engine code unless the root cause is in the library.
- Default `panel_warmup=False` must not change (190+ session artifacts).

(End of file)
