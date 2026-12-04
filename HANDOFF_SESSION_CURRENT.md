# Handoff — Session (current)

## What changed
- Added two capacity sensitivity sweep tests for the committed triple panel (AAPL/MSFT/GOOGL), filling gaps for mean-reversion families:
  - `skills/quantitative-backtesting/tests/test_rsi_mean_reversion_capacity_sensitivity_real_triple_aapl_msft_googl.py`
  - `skills/quantitative-backtesting/tests/test_bollinger_bands_capacity_sensitivity_real_triple_aapl_msft_googl.py`
- Both follow the established pattern from `test_cross_sectional_momentum_capacity_sensitivity_real_triple_aapl_msft_googl.py`:
  - Sweep `impact_coefficient = [0.0, 0.05, 0.1, 0.2]` at 3 bps round-trip (2 bp comm + 1 bp slip)
  - `panel_pricing="book"`, `apply_deflation=True`, `validate_pit=True`
  - 12/12/12 walk-forward windows; pre-registered single-combo grids (RSI: period=14/os=30/ob=70/neutral=50; Bollinger: period=20/std_dev=2.0)
  - Assertions: impact-disabled level reports `capacity=None`/`capacity_book=None`; capacity falls monotonically as impact rises; no flat-signal warnings; `periods_with_position > 0` at every level
- Both tests pass (direct python3 and pytest); verdicts are execution-side controls, no profitability claims.

## What was actually verified
- `python3 tests/test_rsi_mean_reversion_capacity_sensitivity_real_triple_aapl_msft_googl.py` → OK
- `python3 tests/test_bollinger_bands_capacity_sensitivity_real_triple_aapl_msft_googl.py` → OK
- `python3 -m pytest tests/test_rsi_mean_reversion_capacity_sensitivity_real_triple_aapl_msft_googl.py tests/test_bollinger_bands_capacity_sensitivity_real_triple_aapl_msft_googl.py -q` → 2 passed
- Existing RSI/Bollinger hypothesis and walk-forward tests still pass (no regressions)
- `git status` shows only the two new untracked test files

## What remains unresolved (background, not this task)
- Other families without triple-panel capacity sensitivity tests: `macd`, `donchian_breakout`, `zscore_mean_reversion`, `dual_momentum`, `volatility_targeting` (lower priority)
- `results/` stale omega regeneration (blocked offline)
- `panel_warmup` default change (needs regression-repin + user approval)
- Pre-existing `test_reporting.py` skips (matplotlib unavailable in this env)
- Root scratch probes (`debug_*.py`, `_probe_*.py`) duplicate committed tests; retirement is cosmetic/deferred

## Approaches already failed / avoided
- Did NOT modify shared engine/utils or existing tests (kept changes additive and reversible)
- Did NOT add placeholder metrics — ran tests first and captured real behavior
- Used `build_strategy("rsi_mean_reversion", ...)` and `build_strategy("bollinger_bands", ...)` directly rather than custom strategy classes (simpler, consistent with cross-sectional pattern)

## One precise next task for the next agent
**Add capacity sensitivity sweep tests for MACD and Donchian Breakout on the committed triple panel (AAPL/MSFT/GOOGL)** — the next two base families lacking execution-side capacity controls:
- Mirror the RSI/Bollinger pattern: `test_macd_capacity_sensitivity_real_triple_aapl_msft_googl.py` and `test_donchian_breakout_capacity_sensitivity_real_triple_aapl_msft_googl.py`
- Use `build_strategy("macd", ...)` with pre-registered grid `{"fast_period":[12],"slow_period":[26],"signal_period":[9]}` and `build_strategy("donchian_breakout", ...)` with `{"period":[20]}` (matching existing hypothesis test defaults)
- 12/12/12 walk-forward, `panel_pricing="book"`, 3 bps costs, `apply_deflation=True`, `validate_pit=True`
- Assert monotonic capacity fall, impact-disabled = None, no flat-signal warnings
- Verify: direct python3 and pytest pass; existing MACD/Donchian tests stay green
- Do NOT commit unless user explicitly asks

Constraints: offline; committed fixtures only; no modifications to engine/existing tests; `panel_warmup=False` unchanged.

(End of file - total 100 lines)