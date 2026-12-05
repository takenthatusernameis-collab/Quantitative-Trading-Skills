# Handoff — CURRENT POINTER

Latest authoritative handoff: `HANDOFF_SESSION_213.md`.

Summary: Added regression guard
`skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py`
pins SMA crossover cold-start dilution (~19.5% of every OOS window) and the
negative warmup Sharpe deltas across 4 protocols (warmup LOWERS Sharpe in all
cells). 4/4 tests pass. All existing regression guards still pass (panel_warmup
default locked, Protocol C non-vacuous, warmup asymmetry documented). Working
tree has only the new test file. `panel_warmup` default NOT flipped; no
existing logic or published numbers modified.

(End of file - total 12 lines)