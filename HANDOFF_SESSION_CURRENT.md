# Handoff — Session — Real-data resolution measurement across AAPL/GOOGL/MSFT COMPLETE

## Prior assignment executed
The assigned task (extend real-data resolution measurement to GOOGL and MSFT to confirm the same resolution limit holds across all three single-asset fixtures) is COMPLETE (this session).

## What was verified

Resolution measurement (`scripts/measure_resolution_vs_sample_size.py`, offline, committed fixtures only, `panel_warmup=False` unchanged, output captured to terminal):

**GOOGL** (`--data assets/example_data/real_market_data/GOOGL.csv --sizes 500,1000,1500 --json`):
- At full 1,500-bar history: OOS `min_detectable_sharpe`=2.77 / WF=2.18 / CPCV=2.00 — OOS and WF **above** 2.0 plausibility bound; CPCV at the boundary
- `expected_max_sharpe` (floor) at 1,500 bars: OOS=1.64 / WF=1.48 / CPCV=0.80 — all **below** 2.0
- No rung has `min_detectable_sharpe` ≤ 2.0 for OOS or WF paths

**MSFT** (`--data assets/example_data/real_market_data/MSFT.csv --sizes 500,1000,1500 --json`):
- At full 1,500-bar history: OOS `min_detectable_sharpe`=2.71 / WF=2.06 / CPCV=1.61 — OOS and WF **above** 2.0; CPCV **below** 2.0 at largest size
- `expected_max_sharpe` (floor) at 1,500 bars: OOS=1.49 / WF=1.25 / CPCV=0.40 — all **below** 2.0
- No rung has `min_detectable_sharpe` ≤ 2.0 for OOS or WF paths

**Combined with prior AAPL result** (OOS=3.52 / WF=2.92 at 1,507 bars):
All three single-asset fixtures (~1.5k bars each) show the same pattern: **real single-asset history lacks the resolution to confirm a plausible effect** for out-of-sample and walk-forward evaluation paths. CPCV reaches the bound only at the largest size for GOOGL (2.00) and MSFT (1.61), but its `expected_max_sharpe` floor remains well below 2.0 (0.80 and 0.40 respectively), indicating the CPCV resolution gain comes from increased trials, not genuine signal resolution.

NOT SUPPORTED verdicts on single-asset walk-forward tests reflect limited sample resolution, not demonstrated absence of edge.

## Verdict semantics
Measurement only — no threshold, bound, criterion, or verdict was changed. The 2.0 plausibility bound remains a measurement reference, not a decision rule.

## Constraints honored
Offline; committed fixtures only (AAPL/GOOGL/MSFT.csv, 1,507 rows incl. header each); sizes ≤ 1500; no modifications to existing code/tests/fixtures; `panel_warmup=False` default unchanged; no commits. `git status` clean. Dependencies in /tmp/venv only (outside repo).

## What remains unresolved (background)
- `results/` stale omega regeneration (blocked offline).
- `panel_warmup` default change (needs regression-repin + user approval).
- Real-data resolution question across all three single-asset fixtures: **RESOLVED** — same limit confirmed.

## One precise next task (bounded, evidence-based, this tree)
Run the **borrow-cost realism audit** on the committed single-asset fixtures to quantify how realistic borrowing costs affect the NOT SUPPORTED walk-forward verdicts:

- `/tmp/venv/bin/python /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/test_root_simple_momentum_cost_real_aapl.py`
- `/tmp/venv/bin/python /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/test_root_simple_momentum_cost_real_googl.py`
- `/tmp/venv/bin/python /home/runner/work/Quantitative-Trading-Skills/Quantitative-Trading-Skills/test_root_simple_momentum_cost_real_msft.py`

(Each script runs the simple momentum strategy with realistic borrow costs on the respective real-data fixture. Expect exit 0; capture and compare net Sharpe/alpha vs. zero-cost baseline. This directly addresses the `AUDIT_BORROW_COST_REALISM.md` research question.)

Constraints: offline; committed fixtures only; no modifications to existing code; no commits unless asked; `panel_warmup=False` must not change.

(End of file)