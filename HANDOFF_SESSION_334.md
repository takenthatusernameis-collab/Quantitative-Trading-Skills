# Handoff — Session 334: HEAD cost-sweep determinism re-capture verified; resolution_floor triage narrowed to the October→40c48c2b interval

## What changed

No production code, thresholds, bounds, pins, fixtures, or committed artifacts were changed. Two durable, uncommitted verification artifacts were added:

- `results/resolution_floor_HEAD_20261221/cost_sweep_2500_5000_10000.json` — full HEAD re-capture (108 rungs) of the 2026-12-18 cost sweep, with the exact provenance command and a note recording the comparison result.
- `results/resolution_floor_HEAD_20261221/DETERMINISM_VERIFICATION.md` — method, tolerances, results, and interpretation.

Also: the previous session's commit task was already satisfied (the normalized TSMOM artifacts are in HEAD at `a674ca3`; the tree was clean before this session). An unrelated side effect of running the example/test — `skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json` regenerating with the new `MC_SEED=42` — was **reverted** to HEAD to preserve the baseline. It is recorded below as a small candidate follow-up, not applied.

Working tree now contains only the new untracked `results/resolution_floor_HEAD_20261221/` directory (plus this handoff and the CURRENT update, which are also uncommitted per the no-commit constraint).

## What was actually verified (evidence)

1. **Previous commit task already satisfied.** `git status` was clean at session start; the 18 regenerated TSMOM capacity directories are in HEAD (`a674ca3`), and `results_capacity/time_series_momentum/walk_forward_summary.json` carries the normalized `capacity_book = 9,547,472.25947056` (matches `capacity_sensitivity.json` coeff 1.0 and the REGENERATION_PLAN's expected $9,547,473). No commit was needed or made.

2. **Focused regeneration regression slice green.**
   - `test_cpcv_records_regime_analysis.py`, `test_cpcv_sma_crossover_real_aapl.py`, `test_reporting.py`, `test_root_simple_momentum_real_aapl.py`, `test_root_scripts_pit_bias_controls.py`, `test_resolution_floor_head_regression.py`: **83 passed, 11 skipped** (27.84s).
   - `test_panel_book_normalization_regression.py`, `test_committed_json_artifacts_strict.py`, `test_real_market_data_provenance.py`: **27 passed** (5.20s).
   - Full `test_walk_forward.py`: **269 passed, 483 warnings** (638.92s; only the expected flat-signal UserWarnings). Slower than the earlier 4:54 run, likely machine load; result is green.

3. **Full cost-sweep determinism re-capture.** Re-ran the exact provenance command at current HEAD `d09b5b8` with the same environment (python 3.14.4 / numpy 2.5.5 / pandas 3.1.2) and grid (3 sizes × 3 seeds × 2 series × 6 regimes × 3 paths = 108 rungs).
   - 108/108 rows matched on both sides; no missing/extra keys.
   - Max absolute scalar difference across all row and per-path metrics: **5.329070518200751e-15**.
   - Scalars differing by > 1e-9: **0**.
   - Pre-registration tolerance violations (Sharpe `max(0.05, 2% rel)`, alpha `max(0.005, 2% rel)`): **0**.
   - Only provenance fields differ: `description`, `measured_at_utc`, `script_commit`. `fixture_construction`, the `measured` grid, and `plausibility_bounds` are identical.
   - Worst difference: `effect / (2500, 1, borrow_200bps) / cpcv.observed_annualized_sharpe`, 5.07040765767401 vs 5.070407657674015 (last-bit float noise).

## What remains unresolved

- **Resolution-floor divergence from the October original is systematic and deterministic, not nondeterminism.** The HEAD re-capture reproduces the 2026-12-18 capture at `40c48c2b` to ~5e-15, so the measurement path is numerically invariant between `40c48c2b` and current HEAD for this cost sweep. The October `results/resolution_floor/` original still fails 0/324 rungs at the pre-registered tolerances. The change therefore lies in the interval **(October capture → `40c48c2b`)** for the cost sweep, not in commits after `40c48c2b`.
- The October-era commits (`42e7ebd` cost capture, `6415fba1` WF capture, and the capture commit) are absent from this squashed single-commit checkout (`git log --all` = `a674ca3` + small handoff commits; `git fsck --unreachable` empty). The in-repo diff cannot be performed. No regeneration decision can be made without them.
- The WF sweep had already been re-captured and confirmed deterministic modulo `script_commit` in a prior session; the same October→capture commit interval applies to its cause.
- `data_provenance.json` / `benchmark_provenance.json` still describe the dead 2010–2019 AAPL vintage (labelled; do not regenerate in place).
- The new dated capture and this handoff are **uncommitted** (constraint: no commits unless explicitly asked).

## Candidate small follow-up observed (not applied)

Running the trading-costs example/test regenerated
`skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json`
with the `MC_SEED=42` values added by commit `d09b5b8`; the committed copy is the unseeded output (e.g. baseline `mean_sharpe` −0.2417786613007223 → −0.1665659608595238, `probability_of_ruin` 0.045 → 0.02). The example is therefore not reproducible from its checked-in output. A bounded follow-up would regenerate that one JSON with the seeded example and add/verify a determinism guard. This is low value relative to the resolution-floor thread and was reverted to keep the baseline.

## Approaches already failed / avoided (do not repeat)

- Re-running the cost sweep expecting a different result — it is deterministic; the divergence is systematic.
- Assuming environment drift explains the October divergence — current-env re-capture matches the 2026-12-18 capture to 5e-15, so env drift between then and HEAD is not the explanation for that capture; the interval to bisect is October→`40c48c2b`.
- Editing `walk_forward.py` / `measure_resolution_vs_sample_size.py` or moving thresholds/bounds/pins/fixtures/CLI defaults — prohibited without a pre-registered restore experiment and the missing October-era code.
- Committing — not authorized; the tree is left with only the new verification artifacts and handoffs.

## One precise next task

**Obtain the October-era code and bisect the resolution-floor divergence.** Get a full clone or the upstream fork so the commits exist, then run:

```
git diff <october-cost-capture> 40c48c2b -- \
  skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
  skills/quantitative-backtesting/scripts/walk_forward.py
git diff <october-wf-capture> c23c1c0f -- \
  skills/quantitative-backtesting/scripts/walk_forward.py
```

(classify each metric-moving change as intentional / bug fix / regression with mechanism; the cost-sweep interval is October capture → `40c48c2b`, the WF interval is October capture → `c23c1c0f`). If a regression is found, implement the smallest restore in a separate change with its own pre-registration and focused tests; do not modify `results/resolution_floor/` originals.

If the October commits are unobtainable (offline/squashed), the line is **terminal**: HEAD captures are deterministic and reproducible (this session), the 2026-12-18 recapture stands as the current measurement, and the October originals remain the historical reference. Do not re-run the sweep. In that case select a new bounded quant task; the seeded example-output regeneration above is a small unblocked candidate, but prefer a task that improves hypothesis testing, out-of-sample evaluation, cost realism, or reproducibility of a committed measurement.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no threshold/bound/pin/fixture/CLI-default changes; no `panel_warmup` flip; no validation weakened; no commits unless explicitly asked.

(End of file)