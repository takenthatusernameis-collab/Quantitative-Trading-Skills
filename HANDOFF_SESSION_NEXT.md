# Handoff — Next Session

## Prior assignment executed (this session)
Protocol-sensitivity walk-forward regression family verification COMPLETE:
- All 5 protocol-sensitivity triple-panel tests pass (SMA, cross-sectional momentum,
  time-series momentum, dual momentum, zscore multi-pair), exit 0, all module-level
  tests PASS.
- No cell flips to SUPPORTED: every test asserts no_cell_survives_protocol_multiplicity;
  protocol-dependent tests assert passing_cells == [] against pre-registered criteria.
- Verdicts: SMA/dual/zscore consistently NOT SUPPORTED; cross-sectional & time-series
  momentum protocol-dependent (Sharpe sign flips across protocols, no cell passes).
- Offline, committed fixtures only, no modifications, `panel_warmup=False` unchanged,
  `git status` clean.
See `HANDOFF_SESSION_CURRENT.md` for full details.

## One precise next task (bounded, evidence-based, this tree)
Run the remaining single-asset protocol-sensitivity walk-forward regression family
and confirm no regressions:
- `test_walk_forward_bollinger_bands_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_donchian_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_ema_crossover_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_kelly_criterion_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_macd_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_aapl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_googl.py`
- `test_walk_forward_volatility_targeting_protocol_sensitivity_real_msft.py`

Run each with `python3 tests/<file>.py` from `skills/quantitative-backtesting`;
confirm all module-level tests print PASS / exit 0 and no cell flips to SUPPORTED.
Some tests are slow (~1-5 min each); use a generous timeout (>=300000 ms) and run
them one at a time.
Constraints: offline; committed fixtures only; no modifications to existing
tests/fixtures/engine code; no commits unless asked; `panel_warmup=False` default
must not change.

## What remains unresolved (background)
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).

(End of file)