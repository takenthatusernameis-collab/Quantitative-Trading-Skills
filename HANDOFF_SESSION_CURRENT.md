# Handoff — Session — Protocol-sensitivity walk-forward regression family verification COMPLETE

## Prior assignment executed
The assigned task (HANDOFF_SESSION_NEXT: run the protocol-sensitivity walk-forward
regression family for the same five signal families and confirm no regressions) is
COMPLETE (this session).

## What was verified
Ran all 5 protocol-sensitivity triple-panel walk-forward tests directly with
`python3 tests/<file>.py` from `skills/quantitative-backtesting`:
1. `test_walk_forward_sma_crossover_protocol_sensitivity_real_triple_aapl_msft_googl.py` → exit 0, 4/4 PASS (verdict_is_consistently_not_supported)
2. `test_walk_forward_cross_sectional_momentum_protocol_sensitivity_real_triple.py` → exit 0, 5/5 PASS (verdict_is_protocol_dependent)
3. `test_walk_forward_time_series_momentum_protocol_sensitivity_real_triple.py` → exit 0, 5/5 PASS (verdict_is_protocol_dependent)
4. `test_walk_forward_dual_momentum_protocol_sensitivity_real_triple_aapl_msft_googl.py` → exit 0, 4/4 PASS (verdict_is_consistently_not_supported)
5. `test_walk_forward_zscore_multi_pair_protocol_sensitivity_real_triple.py` → exit 0, 5/5 PASS (verdict_is_consistently_not_supported)

All module-level tests print PASS and exit 0. No cell flips to SUPPORTED:
every test asserts `no_cell_survives_protocol_multiplicity` (or
`sole_pass_does_not_survive_protocol_multiplicity`) and the protocol-dependent
tests assert `passing_cells == []` against the pre-registered falsification
criteria (OOS Sharpe > 0 AND OOS total return > 0 AND Deflated Sharpe p < 0.10).

## Verdict semantics (important nuance)
- SMA crossover, dual momentum, zscore: verdict_is_consistently_not_supported.
- Cross-sectional and time-series momentum: verdict_is_protocol_dependent — the
  panel-level OOS Sharpe sign flips across equally-valid protocols, so the single
  pinned NOT SUPPORTED verdict is protocol-conditional. This is NOT a SUPPORT
  claim: no cell passes all three pre-registered criteria, so no robust
  profitability claim is warranted in either direction.

## Constraints honored
Offline; committed fixtures only; no modifications to existing tests/fixtures/engine
code; `panel_warmup=False` default unchanged; no commits. `git status` clean.

## What remains unresolved (background)
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).

## One precise next task (bounded, evidence-based, this tree)
Run the remaining single-asset protocol-sensitivity walk-forward regression family
and confirm no regressions (completes protocol-sensitivity coverage beyond the
triple-panel families):
- `test_walk_forward_bollinger_bands_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_donchian_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_ema_crossover_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_kelly_criterion_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_macd_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_googl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_msft.py`

Run each with `python3 tests/<file>.py` from `skills/quantitative-backtesting`;
confirm all module-level tests print PASS / exit 0 and no cell flips to SUPPORTED
(no cell survives protocol multiplicity). Some tests are slow (~1-5 min each); use a
generous timeout (>=300000 ms) and run them one at a time.
Constraints: offline; committed fixtures only; no modifications to existing
tests/fixtures/engine code; no commits unless asked; `panel_warmup=False` default
must not change.

(End of file)