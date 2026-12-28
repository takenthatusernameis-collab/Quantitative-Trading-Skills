# Results provenance — `skills/quantitative-backtesting/results/`

Audited 2026-12-11 (session 233) by re-running each generator into a temp
directory and diffing against the committed copies. No committed number was
changed this session: reproduced files are unchanged, and non-reproducing
files are labelled dated snapshots below rather than regenerated in place
(regeneration at HEAD would falsify their embedded provenance/companion
fixtures). Status per file:

| Artifact | Status |
|---|---|
| `walk_forward_summary.json`, `tear_sheet_summary.json` | REPRODUCIBLE (numbers exact; schema superseded — see normalized fields) |
| `metrics.json`, `survivorship_bias.json`, `report.txt`, `tear_sheet.html`, `equity_curve.png`, `returns_distribution.png`, `walk_forward_equity_curve.png` | REPRODUCIBLE (byte-identical) |
| `single_asset_power_assessment.json` | REPRODUCIBLE (byte-identical) |
| `data_provenance.json`, `benchmark_provenance.json` | DATED SNAPSHOT (input vintage no longer in repo) |
| `resolution_floor/wf_window_sweep_real_504.json` | DATED CAPTURE (does not reproduce at HEAD) |
| `resolution_floor/cost_sweep_2500_5000_10000.json` | DATED CAPTURE (self-provenanced; not rerun — compute) |

Excluded from this audit (already regenerated in sessions 231–232):
`protocol_soundness_probe.json`, `walk_forward_cross_family_comparison.json`,
`walk_forward_cross_family_comparison_extended_oos.json`.
The repo-root `results/` directory has its own audit (`results/RESULTS_AUDIT.md`,
2026-10-23); copies there are referenced only where noted.

## 1. Walk-forward group — REPRODUCIBLE

Generator: `scripts/walk_forward.py` `walk-forward` subcommand
(`run_walk_forward`), which writes `walk_forward_summary.json` +
`survivorship_bias.json` and then `metrics.json`/`report.txt`
(`generate_report`) and `tear_sheet_summary.json`/`tear_sheet.html`/PNGs
(`generate_tear_sheet`) from the same in-memory run. All committed files in
this group share one run: SMA crossover (fast_period 20 / slow_period 50) on the\nAAPL/GOOGL/MSFT panel, train 24 / test 12 / step 12 months, book panel pricing,\n2 bps commission + 1 bp slippage, panel_warmup=True (warmup convention\nwalk_forward_drop_undefined, 2 execution warmup bars), pooled OOS Sharpe\n−0.026002775432157444 (total return 0.011896416474446836) over 747 observations\n(3 periods ending 2025-01-02). In-sample Sharpe per period: 1.4365 / 0.4053 /\n0.5562. Pooled OOS result is negative (NOT SUPPORTED vs zero; p=0.5179).\nNote: a prior version of this section mislabelled the artifact as cross-sectional\nmomentum lookback {10, 20} with Sharpe −0.7956966106824311; the committed\nmetrics are the SMA fast/slow 20/50 warmup-ON run above.

Exact reproduction command (from repo root):

```
# `triple_panel_pre20250103.csv` is the committed input vintage: an exact
# prefix of `triple_panel.csv` containing rows with date < 2025-01-03. The
# full fixture extends to 2025-12-30 and would add a 4th test window
# (2025-01-02 -> 2026-01-02); the truncated vintage has 3777 rows and
# reproduces the committed 747-observation OOS sample.
python3 skills/quantitative-backtesting/scripts/walk_forward.py walk-forward \
  --data skills/quantitative-backtesting/assets/example_data/real_market_data/triple_panel_pre20250103.csv \
  --strategy sma_crossover \
  --symbol SPY --multi-symbol --train-months 24 --test-months 12 --step-months 12 \
  --param-grid '{"fast_period": [20], "slow_period": [50]}' \
  --panel-pricing book --panel-warmup --output /tmp/wf_out
```

Verified 2026-12-11: `metrics.json`, `survivorship_bias.json`, `report.txt`,
`tear_sheet.html` and all three PNGs are **byte-identical** to the committed
copies (the stationary-bootstrap Sharpe CI is seeded/deterministic — it also
reproduced exactly). Every numeric leaf of the two summaries is identical.

Re-verified 2026-12-28 from the committed fixture: all 577 leaves of
`walk_forward_summary.json` reproduce exactly (the only prior difference was
the ephemeral `config.data` path, now updated to the committed fixture), and
`metrics.json` is byte-identical. The truncated fixture is guarded to be the
exact `date < 2025-01-03` prefix of the full `triple_panel.csv`, and
`test_walk_forward_sma_provenance.py` reruns the CLI from the committed file
and compares the artifact leaves.

Normalized fields (the only differences; keys added to the schema after the
committed capture, all carrying their unset defaults):

- `walk_forward_summary.json`: `config.data` (committed
  `triple_panel_pre20250103.csv`), `config.impact_aggregation` (`panel`),
  `config.max_impact` (`null`), `config.panel_pricing` (`book`),
  `config.regime_cost_multipliers` (`null`),
  `config.regime_impact_coefficients` (`null`),
  `summary.max_impact` (`null`), `summary.regime_cost_multipliers` (`null`),
  `summary.regime_impact_coefficients` (`null`).
- `tear_sheet_summary.json`: the same three `summary.*` additions nested
  under `walk_forward.summary`.

Caveat for future reruns: running the command above on the *current*
(untruncated) `triple_panel.csv` yields a 4th test period
(2025-01-02 → 2026-01-02) and different pooled numbers. That is an input
extension, not engine drift.

## 2. `single_asset_power_assessment.json` — REPRODUCIBLE (byte-identical)

Generator: `scripts/assess_single_asset_power.py` (schema:
`file/oos_sharpe/total_oos_return/deflated_sharpe_pvalue/test_resolution`).
It imports each of the 15 single-asset walk-forward test modules, patches
`walk_forward_analysis` to capture the summary, calls each `*_runs` runner,
and writes this file (hardcoded output path). The pair z-score file has no
`*_runs` runner, so its row is all-null — that matches the committed file.

```
python3 skills/quantitative-backtesting/scripts/assess_single_asset_power.py
```

Verified 2026-12-11: regenerated file is byte-identical to the committed
copy (md5 `a609f967c714d62809a0ce2f1e335efe` before and after).

Trap to avoid: `scripts/single_asset_power_assessment.py` is a *different*
generator (label/class schema, also writes a `.md`). Its output is the
repo-root `results/single_asset_power_assessment.json`, not this file.

## 3. `data_provenance.json` / `benchmark_provenance.json` — DATED SNAPSHOT (dead input)

Generators: `scripts/run_backtest.py` CLI — `data_provenance.json` from the
loaded data provenance (`load_data(..., symbol="AAPL", return_provenance=True)`)
and `benchmark_provenance.json` from the benchmark load of the same file
(no symbol filter, `name="AAPL"`). The two committed files differ only in
`symbol_filter` (`"AAPL"` vs `null`) and `name` (`null` vs `"AAPL"`), and
share one `load_timestamp` (`2026-11-03T08:40:31.400340Z`) — the run_backtest
CLI rewrites `load_timestamp` to the source file's mtime, so both mtimes
were necessarily the same file.

They describe an AAPL vintage that is **no longer in the repository**:
2,515 rows, 2010-01-04 → 2019-12-30, 118,482 bytes, checksum
`3a4067b48208db2b`. The current
`assets/example_data/real_market_data/AAPL.csv` is 1,507 rows,
2020-01-02 → 2025-12-30, 137,660 bytes, checksum `98a93b7b3f6a1201`
(measured via `load_data(..., return_provenance=True)` 2026-12-11; no other
`AAPL*.csv` vintage exists in the repo). The current loader also emits an
`adjustment_integrity` key absent from the committed schema.

Disposition: keep as dated snapshots evidencing a retired input. Do not
regenerate against the current `AAPL.csv` under these filenames — that would
silently re-target the provenance at a different data vintage. No test
asserts on these two files.

## 4. `resolution_floor/wf_window_sweep_real_504.json` — DATED CAPTURE (does not reproduce at HEAD)

Self-provenanced capture (via `scripts/capture_resolution_floor.py`):
`measured_at_utc` 2026-10-22T02:43Z, environment numpy 2.5.4 / pandas 3.0.6 /
python 3.12.3, `script_commit` `6415fba193513fc7890ef14dede858937bd69271` —
a commit **absent from this repository's history** (`git cat-file` fails).
Recorded command:

```
python3 skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py \
  --sizes 504 --seeds 7 --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
  --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

Rerun at HEAD on 2026-12-11 (twice: relative and absolute `--data` path;
identical modulo the recorded `source` path): the payload does **not**
reproduce — 187 differing leaves, e.g. window 3:2 `n_test_observations`
415 (capture) vs 332 (HEAD), `n_parameter_trials` 91 vs 30,
`periods_with_position` 10 vs 8; window 6:1 positions 14 vs 0. The repo-root
capture of the same sweep (`results/resolution_floor/wf_window_sweep_real_504.json`,
2026-10-22T02:55Z) carries a different `sweeps` schema
(`{real_history_prefix: ...}` vs this file's `{series, rows, sweep}`) despite
the same provenance stamp, so the two captures were produced by different
tool emissions. Disposition: dated snapshot of the October machinery;
the pinned copy for tests is the repo-root capture / `tests/fixtures/` trim
(see `test_resolution_vs_sample_size.py`), not this file. A HEAD recapture,
if wanted, must go through `capture_resolution_floor.py` as its own task —
not an in-place overwrite.

## 5. `resolution_floor/cost_sweep_2500_5000_10000.json` — DATED CAPTURE (self-provenanced, not rerun)

Self-provenanced capture: `measured_at_utc` 2026-10-23T04:02:01Z,
environment numpy 2.5.4 / pandas 3.1.0 / python 3.12.3, `script_commit`
`42e7ebda6f5c78582e9cb066c85ae61d6064c2dc` (also absent from this repo's
history). Byte-identical to the repo-root capture
(`results/resolution_floor/cost_sweep_2500_5000_10000.json`, md5
`ffc940ce3a908353e61c5f29435d3cf9` in both locations); the trimmed
`tests/fixtures/cost_sweep_2500_5000_10000.json` is derived from this file
by `scripts/regenerate_cost_sweep_fixture.py`, so it must not be overwritten
without regenerating that fixture. Not rerun this session: the recorded
command (sizes 2500/5000/10000 × seeds 7,1,2024 × six cost regimes × both
series × three paths) is a multi-hour-class sweep, and §4 shows the October
captures predate measurable engine changes, so a HEAD rerun would produce a
new capture, not a verification of this one.

## Verification (this audit, 2026-12-11)

- Walk-forward regeneration: pooled Sharpe/return/volatility and all 747
  OOS observations reproduced exactly; 7 co-generated artifacts byte-identical.
- `assess_single_asset_power.py`: byte-identical regeneration (15 rows).
- Provenance pair: current-loader measurement of the current `AAPL.csv`
  confirms the committed pair describes a dead vintage (row count, dates,
  size, checksum all differ).
- `wf_window_sweep_real_504`: documented command rerun twice at HEAD;
  does not reproduce (see §4). No held-out data was evaluated: the
  walk-forward reproduction truncates before 2025 returns (see §1), and the
  gated `test_heldout_evaluation_top2_families.py` was not run with
  `QUANT_ALLOW_HELDOUT` set.
