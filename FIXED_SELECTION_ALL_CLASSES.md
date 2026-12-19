# Fixed-selection diagnostic, all six classes — commodity c1 failure is selection-induced

**Status:** corrected diagnostic, re-run, and verified. The committed original
(`df8dace3`) used a framework code path that was not equivalent to the grid
search; that defect is fixed, the result JSON is regenerated, and a permanent
guard enforces the equivalence. No locked audit grid, threshold, pin, fixture,
or committed historical result was changed.

**Scope:** diagnostic sensitivity only. Not a SUPPORTED / NOT SUPPORTED
profitability evaluation. No profitability claim is made.

## What changed

- `audit_fixed_selection_all_classes.py` (sha256 `5586a400ceea26a06f324c93d176283f87aabbd1d0d8376d671abae5b32c1113`)
  - added `_assert_fixed_baseline_matches_free`, which requires the fixed 0.00
    run to reproduce the free 0.00 run exactly on Sharpe, total return,
    per-period parameters, position counts, period count, PIT status, and
    exposure counts;
  - added `fixed_baseline_matches_free` to each class record;
  - docstring records the equivalence requirement and the DSR/alpha caveat.
- `skills/quantitative-backtesting/scripts/walk_forward.py` (sha256
  `66152ea1109d2bf4d16856ddebb47bcae3b1cd3d3a94f338ad4b894f0c0ec2c6`)
  - removed the divergent fixed-params branch; a pinned combination is now
    evaluated through the same grid-search code path (single-element combo
    iterator), including the flat/degenerate guards, deflation trial tracking,
    and test-return computation.
- `results/fixed_selection_all_classes.json` (sha256
  `2297e08ce04ccc91f31bd0987bbcc4cfe93ef5c0094afb5e281bdfe3578ffdf1`) —
  regenerated with the corrected path.
- `test_root_fixed_selection_all_classes.py` — 5 regression guards (baseline
  equivalence, commodity flip, other-class robustness, c2/no-significance,
  summary/locked grid).

The original commit `df8dace3` added the first version of the script and JSON.
The corrections above are working-tree changes, not yet committed (standing
constraint: no commits unless explicitly asked).

## Defect found and fixed

The original diagnostic passed 0-based per-period parameters via
`fixed_params_per_period`. The keys were indexed correctly (0-based keys
reproduced the free per-period parameters; 1-based keys shifted them by one),
but the framework's fixed-params branch was a **second implementation** that
did not produce the same test returns as the grid search for identical
parameters. Concrete evidence before the patch, futures at 0.00:

| Run | Sharpe | Total return | Periods with position | Per-period params |
|-----|--------|--------------|----------------------|-------------------|
| free | 0.40328169456269536 | 0.26792387431189857 | 6/6 | `[63,63,126,126,126,126]` |
| fixed (old) | 0.3873448405180377 | — | 5/6 | `[63,63,126,126,126,126]` |

Identical parameters, different results. Every "fixed" row in the original JSON
was therefore contaminated by the implementation difference, not solely by
selection freezing. The patch routes the pinned combination through the
grid-search path and the runner asserts the 0.00 baseline equality, so this
cannot recur silently.

After the patch, futures 0.00 fixed == free exactly (Sharpe `0.40328169456269536`,
return `0.26792387431189857`, 6/6 positions, identical per-period params), and
all six classes pass the guard.

## Design and locked grid

Pre-registration on record:
`NEXT_DIRECTION_PREREGISTRATION_METHODOLOGICAL_COST_REALISM.md`,
sha256 `80500a88fc16eb1e5922c46e8a53cb3e9a659bb8b76a61ae10593699e1702922`.

Locked grid (recorded in the JSON): TSMOM, `allow_short=true`, lookback
`[63,126,252]`, 24/12/12 train/test/step months, `panel_pricing=book`,
commission 2 bp, slippage 1 bp, borrow and funding levels
`{0.00, 0.01, 0.03, 0.05}` applied to both, deflation on, PIT validation on,
`panel_warmup=false`, `held_out_start=null`.

For each of six classes: run free selection at all four levels; capture the
frictionless 0.00 per-period selection; re-run all four levels with those
parameters frozen per period. c1 = Sharpe non-increasing across adjacent cost
levels; c2 = total return non-increasing. A flip is a change in the c1/c2
verdict. The runner requires the fixed 0.00 run to equal the free 0.00 run
before any fixed row is trusted.

## Corrected results

| Class | Symbols | Free Sharpe (0.00→0.05) | Fixed Sharpe (0.00→0.05) | c1 free→fixed | c2 free→fixed | Selection changes (free) |
|-------|---------|-------------------------|--------------------------|---------------|---------------|--------------------------|
| futures | 17 | 0.403282, 0.372892, 0.312111, 0.251329 | identical | true→true | true→true | no |
| fx | 10 | −0.296997, −0.419734, −0.665074, −0.910198 | identical | true→true | true→true | no |
| commodity | 6 | −0.283425, **−0.275137**, −0.343533, −0.411919 | −0.283425, −0.319151, −0.390592, −0.462018 | **false→true** | true→true | yes |
| sector_etf | 9 | −0.793461, −0.822922, −0.881815, −0.940668 | identical | true→true | true→true | no |
| index_etf | 6 | −0.023751, −0.051778, −0.107821, −0.163847 | identical | true→true | true→true | no |
| largecap_single_name | 10 | 0.685381, 0.666638, 0.629150, 0.591659 | identical | true→true | true→true | no |

For the five selection-stable classes the corrected fixed rows equal the free
rows exactly (frozen parameters are the free parameters and the path is now
equivalent). For commodity, the 0.00→0.01 Sharpe uptick
(−0.283425 → −0.275137) disappears under frozen selection
(−0.283425 → −0.319151), and the remaining adjacent pairs decline. Total
return declines at every step in both modes for every class.

Commodity per-period frictionless selection: lookback 63 for folds 0–1, 126
for folds 2–7; the free 0.01 selection switches fold 3 to 63, which is the
selection change the diagnostic isolates.

## Classification

- **Commodity's locked criterion-1 failure is selection-induced, not a direct
  cost-model violation.** Free selection changes fold-3 parameters at ≥0.01
  and coincides with the apparent Sharpe improvement; freezing the frictionless
  selection removes the uptick and restores monotone cost degradation. The
  underlying cost sensitivity (Sharpe and return decline with cost) is real.
- **Criterion 2 is robust to fixed selection for all six classes.**
- **The other five classes' directional claims are robust** to fixed selection;
  they have no cost-level selection changes.
- **No significance/profitability claim.** Across all 48 free/fixed rows, the
  minimum DSR p-value is 0.502839 and the minimum benchmark-alpha p-value is
  0.089973; none meets the audit's c4 (<0.10) or c5 (<0.05) thresholds.
- **The locked historical result is unchanged.** The pre-registered audit used
  free selection, so commodity still fails c1 there. This diagnostic is a
  sensitivity annotation, not a re-evaluation; it does not rewrite the locked
  grid or results. Any statement that the locked commodity c1 FAIL is
  selection-induced should cite this report and the corrected JSON.

## DSR/alpha caveat

Freezing selection changes the effective number of trials, so the deflation
correction is not comparable across modes. At 0.00 for futures, the
benchmark-alpha p-value matches exactly (0.12599907193537163) but the DSR
p-value differs (free 0.9632688989396954 vs fixed 0.9227377953015685) because
the fixed run evaluates one combo per period instead of nine. The classification
uses only Sharpe and total return (c1/c2); DSR/alpha are recorded for context,
not compared across modes.

## Limitations

- Frozen frictionless selection is a diagnostic, not a deployable strategy; it
  isolates the selection mechanism, not a realizable portfolio.
- Six classes × four cost levels; no multiple-testing adjustment across the
  diagnostic itself.
- The only pre-registration artifact on record is the cost-realism
  pre-registration (sha above); the fixed-selection design, guard, and criteria
  are documented in the script and this report. Any follow-up variant (e.g.,
  fold-3-only freezing) should have its own dated pre-registration.
- The diagnostic does not recompute the locked audit's c3–c5 verdicts and does
  not alter the 64/64 falsification tally.

## Reproduction and verification

```
python3 audit_fixed_selection_all_classes.py \
    --output results/fixed_selection_all_classes.json
```

- Runtime ~54 s for 48 walk-forwards (6 classes × 8 runs).
- Determinism: a second full run to `/tmp/fs_all_fixed2.json` is identical to
  the committed JSON excluding per-row `elapsed_s`.
- The runner raises if any class's fixed 0.00 baseline differs from its free
  0.00 baseline on the eight invariant fields.
- `test_root_fixed_selection_all_classes.py`: 5 passed.
- Core walk-forward regression slice after the framework patch:
  `test_walk_forward.py`, `test_walk_forward_benchmark_common_window.py`,
  `test_walk_forward_cold_start_dilution.py`,
  `test_point_in_time_strict_cli_walk_forward.py` → **306 passed** (483
  pre-existing warnings, unchanged in kind).

## Follow-ups (not done here)

1. Fold-3-only frozen commodity variant, to confirm the fold-3 switch
   (index 3) is sufficient to remove the uptick rather than requiring all
   periods frozen.
2. A short non-retroactive addendum to
   `AUDIT_CROSS_ASSET_BORROW_COST_REALISM.md` §6 referencing this corrected
   report, without altering its historical table.
3. The separate `resolution_floor/` disposition (see
   `RESOLUTION_FLOOR_DISPOSITION.md`).