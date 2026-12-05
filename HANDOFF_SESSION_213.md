# Handoff — Session 213: Added regression guard for SMA crossover cold-start dilution

## What changed

- Added committed regression guard `skills/quantitative-backtesting/tests/test_walk_forward_cold_start_dilution.py`
  (direct `python3` runnable, offline, committed fixtures only, writes nothing).
  This test pins the methodological findings from `_probe_walk_forward_warmup_dilution.py`
  so they cannot drift silently.

## What was actually verified

`python3 tests/test_walk_forward_cold_start_dilution.py` → **4/4 passed**:

1. `test_dilution_fraction_pinned`: Cold-start dilution is ~19.5% (49/250 bars)
   across all 4 tested protocols and all 3 assets (AAPL/MSFT/GOOGL).
   Range pinned to [0.190, 0.200].

2. `test_warmup_sharpe_delta_pinned`: Warmup fix (prepending training history)
   **lowers** portfolio OOS Sharpe in all 4 protocols (delta < 0), matching
   probe snapshots within tolerance:
   - (24,12,12): delta -0.062
   - (36,12,12): delta -0.087
   - (18,12,12): delta -0.201
   - (30,12,12): delta -0.521

3. `test_drop_raises_sharpe_marginally`: Removing cold-start zeros (`drop`)
   raises Sharpe marginally vs published convention (`keep`), confirming the
   dilution is a small positive bias in the published numbers.

4. `test_warmup_below_keep_in_majority`: At least 1 of 3 assets per protocol
   has warmup Sharpe < keep Sharpe (probe found 2–3), confirming real early
   returns are negative on average.

All existing regression guards still pass:
- `test_panel_warmup_default_locked_regression.py` (3/3)
- `test_protocol_c_24_12_12_warmup_true_regression.py` (5/5)
- `test_warmup_asymmetry_documented_numbers.py` (OK)
- `test_cpcv_protocol_c_cross_family_comparison.py` (8/8)

`git status --short` shows only the new test file; no existing logic or
published numbers modified; `panel_warmup` default NOT flipped.

## What remains unresolved

- The cold-start dilution (~19.5% of every OOS window for SMA crossover)
  remains in the published walk-forward convention (`panel_warmup=False`).
  This is by design — the default preserves byte-identical reproduction of
  all prior artifacts.
- The warmup fix is a **methodological correctness improvement** (removes the
  cold-start artifact) but does **not** rescue any verdict: every SMA crossover
  cell remains NOT SUPPORTED under warmup (Sharpe stays low or goes negative).
- No profitability/capacity claim; all committed verdicts remain NOT SUPPORTED.

## Approaches already tried / failed

- None this session; test implemented correctly on first attempt by adapting
  the probe's measurement logic into assertions with pinned snapshots.

## One precise next task

None required for this guard — it is complete and verified. Future sessions
should reference the pinned dilution fraction (~19.5%) and the negative
warmup Sharpe deltas when evaluating any `panel_warmup` protocol change,
and must not claim the warmup fix "rescues" SMA crossover without re-running
this guard and observing the deltas.

## Constraints for next session

- Do not commit unless explicitly asked.
- Do not weaken existing `try/except` or CLI validation.
- Run foreground with `python3`; `background_process` repo not visible.
- Do not flip `panel_warmup=True` by default (evidence: TSMOM 24/12/12 sign flip
  from session 211; SMA crossover warmup lowers Sharpe from this guard).
