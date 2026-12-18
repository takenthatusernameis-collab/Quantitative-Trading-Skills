---
name: next-direction-preregistration-resolution-floor-head-recapture
description: This skill should be used when a methodological pre-registration is needed BEFORE re-capturing the committed results/resolution_floor/ resolution-floor measurements at current HEAD, and when executing and comparing those recaptures against the October commits. It locks the grid, commands, seeds, cost regimes, series, walk-forward windows, plausibility bounds, and pass/fail criteria so the recapture cannot be tuned to the numbers it produces.
license: MIT
metadata:
  category: development
  author: kilo
  version: 1.0.0
---

# Methodological Pre-registration — `resolution_floor/` HEAD recapture

## Purpose

Re-capture the resolution-floor measurements at current HEAD (`eaba986`) using
`skills/quantitative-backtesting/scripts/capture_resolution_floor.py`, with the
same parameters as the two committed October captures:

- `results/resolution_floor/cost_sweep_2500_5000_10000.json` (measured 2026-10-23, script_commit `42e7ebda`)
- `results/resolution_floor/wf_window_sweep_real_504.json` (measured 2026-10-22, script_commit `6415fba`)

The October captures do not reproduce at current HEAD (187 differing leaves
reported in prior handoffs; `REGENERATION_PLAN.md` §18). This pre-registration
locks the grid and the pass/fail criteria BEFORE any measurement is run, so the
recapture is a reproduction check, not a search for a favorable number.

This is a measurement beside the verdict: no threshold, plausibility bound,
criterion, or verdict is changed by it. The falsification tally stays 64/64
NOT SUPPORTED; no V65.

## Frame: pre-registration, not an overwrite

- The existing October captures in `results/resolution_floor/` remain as
  historical reference. They are NOT modified, deleted, or overwritten.
- The new captures are written to a new, dated directory:
  `results/resolution_floor_HEAD_20261218/` (one file per committed capture,
  same base names).
- This document is locked before any measurement runs. If a criterion needs
  changing, that is a new pre-registration, not an edit to this one after the
  fact.

## Environment (recorded, not controlled)

Each capture records its own environment block (numpy, pandas, python) and
`script_commit` (current HEAD). The environment at the time of this
pre-registration:

- python 3.14.4, numpy 2.5.5, pandas 3.1.2 (repo working tree, HEAD `eaba986`)

The October captures were recorded under python 3.12.3, numpy 2.5.4, pandas
3.1.0. Small floating-point/environment-driven drift in the key metrics is
therefore expected and is NOT, by itself, evidence of a methodological change.
The pass/fail criteria below distinguish tolerated drift from a divergence that
warrants investigation.

## Locked commands

Run from the repository root with `QUANT_ALLOW_HELDOUT` unset (offline,
committed fixtures only, no live network):

**Capture 1 — cost-sweep ladder (same parameters as the committed
`cost_sweep_2500_5000_10000.json`):**

```
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
    --out results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json \
    --sizes 2500,5000,10000 \
    --seeds 7,1,2024 \
    --cost-regimes shipped,commissions_10bps:10:5,slippage_5bps:0:5,impact_0_0005:0:0:0.0005,borrow_200bps:0:0:0:200,funding_50bps:0:0:0:0:50 \
    --series both --json
```

**Capture 2 — walk-forward window sweep on real history (same parameters as
the committed `wf_window_sweep_real_504.json`):**

```
env -u QUANT_ALLOW_HELDOUT python3 skills/quantitative-backtesting/scripts/capture_resolution_floor.py \
    --out results/resolution_floor_HEAD_20261218/wf_window_sweep_real_504.json \
    --sizes 504 \
    --seeds 7 \
    --wf-windows 3:2,6:1,6:2,6:3,6:6,12:2,24:2 \
    --data skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv --json
```

Locks carried by both commands:

| Parameter | Capture 1 value | Capture 2 value |
|-----------|-----------------|-----------------|
| `--sizes` | 2500,5000,10000 | 504 |
| `--seeds` | 7,1,2024 | 7 |
| `--series` | both | real_history_prefix (via `--data`) |
| `--cost-regimes` | shipped, commissions_10bps:10:5, slippage_5bps:0:5, impact_0_0005:0:0:0.0005, borrow_200bps:0:0:0:200, funding_50bps:0:0:0:0:50 | n/a (shipped costs only, real data) |
| `--wf-windows` | n/a (ladder uses shipped WF config) | 3:2,6:1,6:2,6:3,6:6,12:2,24:2 |
| `--data` | n/a (synthetic control fixture) | skills/quantitative-backtesting/assets/example_data/sample_ohlcv.csv |
| `--paths` | default (out_of_sample, walk_forward, cpcv) | walk_forward only (the sweep measures one path) |
| `--json` | yes | yes |

Measured quantities (read from each capture, per rung and per path):

- `min_detectable_sharpe` (criterion 2 resolution)
- `expected_max_sharpe` (deflation benchmark SR*, the floor)
- `min_detectable_alpha` (criterion 5 resolution)
- `expected_max_alpha` (deflation benchmark alpha*, the floor)
- `sharpe_beyond_plausible_bound` / `alpha_beyond_plausible_bound`
- `sharpe_status` / `alpha_status` (measured vs placeholder)
- plausibility bounds: `plausible_max_annualized_sharpe = 2.0`,
  `plausible_max_annualized_alpha = 0.10` (framework's own, read from
  `walk_forward.PLAUSIBLE_MAX_ANNUALIZED_SHARPE / ...ALPHA`)

## Pass / fail criteria (locked before measurement)

A recaptured rung "reproduces" the committed rung when ALL of the following
hold for the corresponding series/seed/rung/path:

1. **Decision-relevant agreement:** For each of `min_detectable_sharpe`,
   `min_detectable_alpha`, `expected_max_sharpe`, `expected_max_alpha` that is
   finite in both the committed and the recaptured value, the relative
   difference is at most **5%**:
   `|recaptured - committed| / max(1e-9, |committed|) <= 0.05`.

   Rationale: the environment changed between October and now (numpy,
   pandas, python), so small numeric drift is expected. A 5% relative
   tolerance absorbs that drift while flagging anything that looks like a
   real methodological change.

2. **Bound agreement:** Whenever the committed value of `min_detectable_sharpe`
   (resp. `min_detectable_alpha`) is at or below the plausibility bound
   (2.0 Sharpe / 0.10 alpha), the recaptured value must also be at or below
   the bound; and whenever it is above the bound, the recaptured value must
   also be above the bound. The side of the bound is the decision-relevant
   fact (can the criterion confirm a plausible effect at this sample size?),
   so it must not flip.

3. **Measured-status agreement:** `sharpe_status` / `alpha_status` must agree
   between committed and recaptured (both "resolvable" or both not), so a
   placeholder floor is never read as a measured floor.

**Pass:** every compared rung satisfies criteria 1–3.

**Fail (investigate, do not auto-reject):** any compared rung violates
criterion 1 by more than 5% relative, or violates criterion 2 (bound flip),
or violates criterion 3 (status change). A failure is reported honestly with
the exact rung, metric, committed value, recaptured value, and relative
difference; it is NOT treated as evidence the framework is broken until the
divergence is traced to a code change rather than environment drift.

**Not scored:** `script_commit` (expected to differ — that is the point of the
recapture), `measured_at_utc` (expected to differ), absolute environment
versions (expected to differ), and any rung whose committed value is null /
not measured (nothing to compare).

## Exclusions

- No overwrite of `results/resolution_floor/*`.
- No modification of `data_provenance.json` / `benchmark_provenance.json`
  (dead vintage, labelled per REGENERATION_PLAN.md §18).
- No change to thresholds, plausibility bounds, pins, fixtures, or CLI
  defaults.
- No held-out evaluation: `QUANT_ALLOW_HELDOUT` stays unset.
- No V65; falsification tally stays 64/64.
- No commits unless explicitly asked.

## Evidence to preserve

Both captures are written to `results/resolution_floor_HEAD_20261218/` (scratch
until committed). The comparison (committed vs recaptured, per rung, with
relative differences and pass/fail per criterion 1–3) is recorded in the
session handoff so the next agent can inspect the evidence rather than
re-running the captures.
