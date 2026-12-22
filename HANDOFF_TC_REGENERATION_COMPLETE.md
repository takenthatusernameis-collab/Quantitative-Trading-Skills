# Handoff — trading_costs_sensitivity.json regeneration (complete)

## What changed
Regenerated the stale committed measurement
`skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
from a fresh deterministic run of
`skills/quantitative-backtesting/examples/trading_costs_robustness_example.py`
(synthetic data seed=42, `MC_SEED=42`, default CLI, exit 0).

Only this 1 file is modified (`git status --short` shows a single `M`);
the rest of the working tree is clean. The change is **left UNCOMMITTED** —
no commit authorization was given (repo constraint: no commits unless
explicitly asked).

Original committed bytes backed up at `/tmp/tc_regen/committed_backup.json`
(reversible; /tmp is ephemeral).

## What was actually verified
- `python3 .../trading_costs_robustness_example.py --output /tmp/tc_regen/run1.json` → **EXIT 0**.
- Second run to `/tmp/tc_regen/run2.json`: **byte-identical** to run1 (`cmp`) → determinism confirmed for this environment.
- Regenerated output **differs from committed bytes** (first diff at byte 858 / line 30), confined to the `commission_slippage_sweeps.monte_carlo` float reprs, e.g. baseline `mean_sharpe` -0.11778190223295365 → -0.11778190223295489, `probability_of_ruin` 0.05 unchanged. Stale committed measurement replaced.
- Focused slice:
  `python3 -m pytest skills/quantitative-backtesting/tests/test_capacity_normalization_all_artifacts_regression.py skills/quantitative-backtesting/tests/test_trading_costs_robustness_example.py -q -p no:cacheprovider --tb=short` → **10 passed** (116.99s): 4/4 capacity-normalization regression + 6/6 trading-costs-robustness regression.

## What remains unresolved
- The modified JSON is uncommitted. Commit only if explicitly authorized; otherwise leave for the next agent to decide.
- No broader quant gate re-run this session (per prior constraints); only the focused slice above is green.

## Approaches already failed / avoided (do not repeat)
- None this session; regeneration ran clean on the first attempt.

## One precise next task
1. If authorized to commit: commit
   `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
   with a concise message (e.g. "Regenerate stale trading_costs_sensitivity.json from deterministic seed=42/MC_SEED=42 run"); verify persistence with `git status`/`git log`.
2. If not authorized, or after committing: proceed to the open §8.5 task in `HANDOFF_NEXT.md` — add
   `test_cpcv_list_real_split_benchmark_common_recomputes_from_helper` to
   `skills/quantitative-backtesting/tests/test_walk_forward_benchmark_common_window.py`.
   Construction guidance is in HANDOFF_NEXT.md (build split benchmark on
   `data.index`, derive median split bar in-test after a plain run — do not
   hardcode bar 234 — plus a plain second benchmark, `_run_cpcv` with both
   plus a single-benchmark reference, assert per-benchmark COMMON_KEYS
   totals `2·1.01^n−1` / `1.01^n−1`, paired `2·1.01^250−1` / `1.01^250−1`,
   `len(oos_returns) < n_helper`). Probe independently first at
   `/home/runner/work/_temp/kilo-tmp/kilo/probe_246_next.py`; pin only what
   reproduces; if the list branch diverges from the single-benchmark path,
   stop and report the root cause.

## Constraints (preserve)
`QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network;
no V65; no validation weakened; no `panel_warmup` flip; no threshold/pin/
fixture/CLI-default changes; no commits unless explicitly asked; all
regression guards remain green.
