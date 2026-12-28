# Handoff — Panel warmup sweep (complete)

Session 440 (2026-12-28): completed the read-only warmup ON/OFF sweep for the
remaining families, independently verified the pinned regression test, and
recorded the one missing DMOM cell. No repo code, defaults, pins, or fixtures
were changed. Handoff file is uncommitted (no commit authorization).

## What was done

Read-only sweep on the committed triple panel
(`assets/example_data/real_market_data/{AAPL,MSFT,GOOGL}.csv`), `book` panel
pricing, 2 bps commission + 1 bps slippage, deflation on, PIT validation on,
`train24/test12/step12`:

- SMA crossover: `fast_period 20` / `slow_period 50` (the pinned SMA config).
  Note: the partial handoff's "lookback 126" is **not** a real SMA parameter;
  `SMACrossoverStrategy` ignores `lookback` and uses fast/slow. The sweep and
  the committed results both use fast/slow 20/50.
- Time-series momentum: `lookback ∈ {126, 189, 252}`, `allow_short False`.
- Dual momentum: `lookback ∈ {189, 252}`, `top_quantile 0.5`,
  `risk_free_rate 0.0`.
- Multi-pair z-score mean reversion: `period 20`, `entry_z 2.0`, `exit_z 0.5`.

Each family was run with `panel_warmup=False` (cold/default) and
`panel_warmup=True` (warm/CPCV-style). The script and raw output are in
`/tmp/warmup_sweep_remaining.py` and `/tmp/warmup_sweep_remaining.json`
(evidence outside the repo; numbers also below and in the locked test).

## Verified numbers (train24/test12/step12, cold → warm)

| Family | Cold Sharpe | Warm Sharpe | Δ Sharpe | Cold ret | Warm ret | Δ ret | Cold zeros | Warm zeros | Cold DSR p | Warm DSR p |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| SMA (20/50) | +0.03633 | -0.02600 | -0.06233 | +0.04628 | +0.01190 | -0.03438 | 259 | 158 | not captured | not captured |
| TSMOM (126/189/252) | -0.26966 | +0.14882 | +0.41848 | -0.02606 | +0.09638 | +0.12244 | 455 | 24 | 0.95212 | 0.94330 |
| DMOM (189/252) | +0.98437 | +0.39387 | -0.59050 | +0.24250 | +0.27397 | +0.03147 | 376 | 24 | 0.11305 | 0.89265 |
| Multi-pair z-score (period 20) | +0.17898 | +0.29863 | +0.11964 | +0.08498 | +0.10469 | +0.01971 | 56 | 0 | 0.81603 | 0.75630 |

All cells: `periods_with_position` 3/3 except DMOM cold 2/3 (warm 3/3); both
warmup settings have positions and finite Sharpe, so no cell is vacuous.

`zeros` = leading zero-return bars summed across OOS periods (cold-start
dilution). Δ zeros removed: SMA 101, TSMOM 431, DMOM 352, z-score 56.

## Sign flips and honest read

- **SMA**: cold +0.0363 → warm -0.0260 (positive → negative). Sign flip,
  already pinned. Not a profitability claim; both cells are far from the
  deflated-significance threshold.
- **TSMOM**: cold -0.2697 → warm +0.1488 (negative → positive). Sign flip,
  already pinned. DSR p stays ~0.95 both ways, so the sign flip is **not** a
  verdict flip (both NOT SUPPORTED).
- **DMOM**: cold +0.9844 → warm +0.3939 (both positive, but a large
  deterioration). This is the most consequential result: at train12/test12/step12
  the locked test pins ΔSharpe -0.20039 / Δret +0.48116; at train24 the Δ is
  -0.59050 / +0.03147 and the DSR p moves from 0.11305 (just above the 0.10
  bar) to 0.89265. Warmup turns a borderline near-miss into a clearly
  insignificant result while total return rises only slightly.
- **Multi-pair z-score**: cold +0.1790 → warm +0.2986 (both positive, modest
  improvement). DSR p 0.816 → 0.756, still not significant.

Conclusion: warmup is family- and window-dependent. It flips SMA and TSMOM
signs, materially hurts DMOM risk-adjusted performance (especially DMOM's
near-significant DSR at train12), and modestly helps z-score. No cell reaches
a deflated-significance threshold after warmup, so a blanket
`panel_warmup=True` default is **not** justified. The existing regression guard
already locks the default off and pins the deltas; do not flip without a full
repin plan.

## Verification evidence

- Focused 67-test suite (same 10 files as sessions 424-439): **67 passed in
  57.67s** on HEAD `8d60e54`.
- `tests/test_panel_warmup_default_locked.py`: **3 passed in 55.22s**. It pins
  SMA, TSMOM, DMOM (train12), and multi-pair z-score warm-vs-cold deltas and
  asserts the default is off. My independent run reproduced the TSMOM
  (+0.41848057659781723 / +0.12243675908608809) and z-score
  (+0.11964441302697651 / +0.019705742960647976) deltas exactly; the test
  itself re-derives and pins the SMA and DMOM-train12 deltas.
- Extra DMOM train24 cell measured this session (not yet pinned in the test):
  ΔSharpe -0.5904968320540276, Δret +0.03146702086255804, zeros 376→24,
  DSR p 0.11305→0.89265.
- Carry probe was **not** re-run this session; prior sessions recorded
  `gap_confirmed: true` and the CRLF side effect/restore command.

## Evidence-quality issue (do not repeat blindly)

Commit `8d60e54` modified `skills/quantitative-backtesting/results/`
`walk_forward_summary.json` / `tear_sheet_summary.json` and rewrote
`HANDOFF_SESSION_WARMUP_SWEEP_PARTIAL.md`. The underlying metrics are the
triple-panel SMA fast/slow 20/50 **warmup ON** run (Sharpe -0.02600277543215756,
matching this session's cold/warm computation), but the commit relabeled the
params from `fast_period 20` / `slow_period 50` to `lookback 126` — a key
`SMACrossoverStrategy` ignores — and pointed `config.data` at the ephemeral
`/tmp/triple_panel.csv`. The file also carries `symbol: SPY` with
`multi_symbol: true`. `results/RESULTS_PROVENANCE.md` describes a CSMOM
`lookback ∈ {10,20}` run (Sharpe -0.7957) that does not match this SMA
artifact; that provenance may describe a different/older file and needs
reconciliation rather than blind editing.

Recommended correction (next agent, if authorized): revert the SMA param labels
to `fast_period 20` / `slow_period 50`, set `config.data` to the reproducible
committed-fixture path (or an explicit note that the triple panel is built from
those fixtures), and reconcile `RESULTS_PROVENANCE.md` against the actual file.
Do not silently leave `lookback 126` as if it were an SMA parameter.

## What remains unresolved

- The DMOM train24 cell is measured but not pinned; the locked test covers DMOM
  at train12 only.
- The results metadata/provenance mismatch above is uncorrected.
- The full 2781-test gate and the resolution_floor bisect remain deferred
  (shallow clone / time), as in prior handoffs.
- No default flip or repin was attempted; none is justified by this sweep alone.

## One precise next task

1. Correct the 8d60e54 results metadata: change the SMA
   `best_params_per_period` / `config.param_grid` / `diagnostics.param_stability`
   from `lookback 126` back to `fast_period 20` / `slow_period 50`, set
   `config.data` to the reproducible committed-fixture path or an explicit
   provenance note, and reconcile `RESULTS_PROVENANCE.md` with the actual
   artifact (state plainly if it is stale). Then re-run the focused 67-test
   suite and `tests/test_panel_warmup_default_locked.py` (expect 67 passed and
   3 passed).
2. Optionally add the DMOM train24/test12/step12 cell to
   `test_panel_warmup_default_locked.py` with the measured deltas above
   (-0.5904968320540276 Sharpe / +0.03146702086255804 ret, zeros 376→24,
   DSR p 0.11305→0.89265) and re-run the locked test.
3. Do **not** flip `panel_warmup` default or repin any published number without
   a full family/window repin plan and explicit authorization.

Interpreter: `/tmp/quant_venv/bin/python` (Python 3.14.4). Run tests foreground;
`background_process` does not see the repo.

## Approaches already failed / cautions (do not repeat)

- Sessions 431-439 repeated control-marker-only work (re-run the 67-test suite
  and carry probe, re-stage/restore the manifest) with no new research result.
  Do not repeat that loop; it is not progress.
- Do not overwrite canonical `results/*.json` with ephemeral `/tmp` runs without
  restoring/re-stating provenance; commit 8d60e54 is an example of a metadata
  mislabel that survived review.
- Do not pass `lookback` to `sma_crossover` and treat it as a real parameter;
  it is ignored (defaults fast 20 / slow 50 apply).
- Do not infer a universal warmup rule from one family/window; the sign flips
  and the DMOM DSR movement show the effect is family- and window-specific.