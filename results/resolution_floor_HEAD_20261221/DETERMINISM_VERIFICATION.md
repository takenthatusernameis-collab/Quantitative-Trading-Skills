# Determinism verification — HEAD cost-sweep re-capture (2026-12-21)

## Purpose

Close the last open reproducibility item from the resolution-floor recapture
thread: re-measure the full cost sweep at current HEAD and prove it reproduces
the 2026-12-18 HEAD capture, so the remaining divergence from the October
`results/resolution_floor/` original can be attributed to the October-era code
environment rather than run-to-run nondeterminism.

## Sources

- Reference: `results/resolution_floor_HEAD_20261218/cost_sweep_2500_5000_10000.json`
  - provenance `script_commit`: `40c48c2b3145782ee3c69b67ba5afaf25c611738`
  - `measured_at_utc`: 2026-12-18T18:35:34Z
  - environment: python 3.14.4 / numpy 2.5.5 / pandas 3.1.2
  - grid: sizes 2500/5000/10000 × seeds 7/1/2024 × series no_effect/effect ×
    cost regimes shipped, commissions_10bps, slippage_5bps, impact_0_0005,
    borrow_200bps, funding_50bps × paths out_of_sample/walk_forward/cpcv
    (108 rungs, 324 measurable path metrics)
- Re-capture: current HEAD `d09b5b8`, same environment, exact provenance
  command, written to `results/resolution_floor_HEAD_20261221/`.

## Comparison method

- Matched rows by `(bars, seed, cost_regime)` within each series; both sides
  have 54 rows per series (108 total).
- Compared all 10 scalar row metrics plus every metric inside each of the 3
  per-path blocks (`min_detectable_sharpe`, `min_detectable_alpha`,
  `expected_max_sharpe`, `expected_max_alpha`,
  `observed_annualized_sharpe`, `observed_annualized_alpha`).
- Determinism threshold: any difference > 1e-9 is a nondeterminism signal.
- Pre-registration tolerance (from
  `NEXT_DIRECTION_PREREGISTRATION_RESOLUTION_FLOOR_HEAD_RECAPTURE.md`):
  Sharpe `max(0.05, 2% relative)`, alpha `max(0.005, 2% relative)`.

## Result

| Check | Result |
|---|---|
| Rows present on both sides | 108/108, no missing/extra keys |
| Maximum absolute scalar difference | **5.329070518200751e-15** |
| Scalars differing by > 1e-9 | **0** |
| Pre-registration tolerance violations | **0** |
| `fixture_construction` identical | yes |
| `measured` grid identical | yes |
| `plausibility_bounds` identical | yes |
| Differing provenance fields | `description`, `measured_at_utc`, `script_commit` only |

Worst observed difference: `effect / (2500, 1, borrow_200bps) /
cpcv.observed_annualized_sharpe`, 5.07040765767401 vs 5.070407657674015
(5.3e-15, floating-point last-bit noise).

## Interpretation

1. The HEAD resolution-floor measurement is deterministic and bit-stable: the
   full 108-rung cost sweep reproduces the 2026-12-18 capture to ~5e-15.
2. The current measurement scripts reproduce the 2026-12-18 capture at
   `40c48c2b` despite the current HEAD being `d09b5b8`. For this cost sweep,
   the measurement path is numerically invariant between those commits.
3. Therefore the divergence from the **October** `results/resolution_floor/`
   original (0/324 rungs passing the pre-registered tolerances) is a systematic
   difference between the October capture and the `40c48c2b`-era measurement,
   not run-to-run nondeterminism and not a change between `40c48c2b` and HEAD.
   The code/environment interval to bisect for the cost sweep is
   (October capture → `40c48c2b`), not the later commits.
4. This does not by itself identify the cause. The October-era commits
   (`42e7ebd`, `6415fba1`, and the capture commit) are absent from this
   single-commit/squashed checkout, so the diff cannot be performed in-repo.
   Obtaining them (full clone or upstream fork) is required to classify each
   metric-moving change as intentional / bug fix / regression.

## Constraints preserved

- No committed artifact, threshold, bound, pin, fixture, or CLI default changed.
- `results/resolution_floor/` originals untouched.
- `QUANT_ALLOW_HELDOUT` unset; no held-out evaluation; no V65; falsification
  tally 64/64 unchanged.
- This directory is a scratch verification capture and is **not committed**.
- No live network; offline/committed fixtures only.