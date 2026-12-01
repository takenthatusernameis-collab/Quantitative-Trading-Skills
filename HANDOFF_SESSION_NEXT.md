# Handoff — Next Session

## Prior assignment executed (this session)
Fixed a deterministic false failure in `_probe_regime_impact.py`: the BOOK
sqrt regime-aware impact expected value was `nan` at row 0 (from
`held_book.diff()` on the first bar) while the library returns `0.0`
(no prior position -> no trade, `utils.py:869`). Changed the probe's book
expected computation to `.fillna(0)`, matching the library semantics. All six
regime-aware sqrt cases now `match: True`; `verify_end_to_end.py` also passes.
No commit made.

## One precise next task (bounded, evidence-based, this tree)
Decide the fate of `_probe_simple_momentum_triple.py`, which reproducibly
fails with `Loaded 0 rows x 5 columns ... Data is empty`: it builds a triple
panel (AAPL/MSFT/GOOGL) then runs `run_backtest.py --symbol SPY`, and no row
matches SPY. Either (a) fix the probe so the falsifiable SMA-crossover
hypothesis test runs on the triple panel correctly (evidence: the probe script
and `skills/quantitative-backtesting/examples/simple_momentum_hypothesis.py`,
`run_benchmark_aware_hypothesis_test`) and verify it prints a `verdict` and
exits 0, or (b) confirm it is scratch and leave it.

## Constraints
- Do not commit unless the user explicitly asks. Offline; committed fixtures
  only for the hypothesis path; the regime probe uses synthetic in-memory data.
- Do not modify engine code unless the root cause is in the library, not the
  probe (the regime probe fix confirmed the library is correct).
- `pytest` not on PATH; use direct `python3 <file>`.
- `background_process` uses a separate FS namespace — foreground `python3`
  only.
- `results/` stale omega (1.3748) — BLOCKED offline. Do NOT retry offline.

## What remains unresolved (background, not this task)
- `_probe_simple_momentum_triple.py` "0 rows" symbol mismatch (the next task).
- Default `panel_warmup=False` change needs a full regression-repin plan +
  user approval.

(End of file)
