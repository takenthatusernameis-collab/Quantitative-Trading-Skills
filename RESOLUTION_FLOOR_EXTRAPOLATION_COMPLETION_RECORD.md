# Resolution Floor Extrapolation — Completion Record (§8.1)

**Date:** 2026-12-10 (implemented session 226, verified/fixed session 227)
**Pre-registration:** `METHODOLOGICAL_PREREGISTRATION_RESOLUTION_FLOOR_EXTRAPOLATION.md`
(locked before any extrapolation run; form `mde(T) = a + c / sqrt(T)`, fitting
range 2,500–50,000 bars, 30% relative-error accuracy tolerance).
**Artifact:** `results/resolution_floor/extrapolation_20261210.json`
**Code:** `--extrapolate` mode in
`skills/quantitative-backtesting/scripts/measure_resolution_vs_sample_size.py`
**Tests:** `skills/quantitative-backtesting/tests/test_resolution_extrapolation.py`
(8 tests, added session 227)

## What was delivered (session 226)

Additive `--extrapolate` extension fitting the locked form per path
(out_of_sample, walk_forward, cpcv) per criterion (2 Sharpe bound 2.0,
5 alpha bound 0.10), with min/max-draw band fits, the two locked accuracy
checks, and the dated JSON artifact. No bound, threshold, criterion, or
verdict changed; tally stays **64/64 NOT SUPPORTED**; no V65.

## Verified / fixed (session 227)

Baseline first: inventory guard 4/4; the committed artifact reproduced
**exactly** from committed code + ladder (`extrapolate_ladder(rows) ==
artifact["extrapolation"]`). Two deviations from the locked
pre-registration were then found and fixed minimally:

1. **Status exclusion missing.** The pre-registration (§2–§3) locks that
   draws whose criterion could not be priced (`sharpe_status` /
   `alpha_status` != "resolvable") carry placeholder floors and are
   excluded from fits. `_rung_values` ignored the status fields. It now
   excludes per criterion via the existing `_sharpe_floor_measured` /
   `_alpha_floor_measured` helpers (legacy blocks with no status still
   count as measured, mirroring the summary code). All 90 blocks in the
   committed ladder are resolvable, so **no published number moved**.
2. **Provenance defects.** The artifact recorded an absolute runner path
   for the ladder, and always recorded the default ladder even when the
   CLI was pointed at a different capture. Provenance now records the
   repository-relative path of the ladder actually read
   (`extrapolation_artifact(rows, ladder_path=...)`, CLI passes its path).

The artifact was regenerated after the fixes; the diff is provenance-only
(script_commit + ladder path, 2 lines). The `extrapolation` payload is
byte-identical in values to the session-226 artifact.

## Published results (unchanged, now test-pinned)

| Path | Criterion 2 Sharpe (bound 2.0) | Criterion 5 alpha (bound 0.10) |
|---|---|---|
| out_of_sample | crossing 4,897 bars (band 3,369–8,136); accuracy **FAIL** (worst rel. err 0.311) | crossing 3,396 bars (band 3,082–4,598); accuracy **FAIL** (0.942) |
| walk_forward | crossing 2,431 bars (band 1,945–3,582); accuracy pass (0.189) | **no crossing** — non-positive decay coefficient (−0.01178); band fits 115 / 26,058; accuracy pass (0.084) |
| cpcv | crossing 1,311 bars (band 1,239–2,340); accuracy pass (0.041) | crossing 9,609 bars (band 2,476–15,277); accuracy **FAIL** (3.237) |

Honest reading (per the pre-registration): three of six path/criterion
accuracy checks failed their locked 30% tolerance on held-out rungs, so
those crossing estimates are directional only. Walk-forward criterion 5
has no point-fit crossing at all. All crossings except CPCV criterion 5
fall *inside* the measured 2,500–50,000 range — the resolution already
crosses those bounds on the ladder; the printed header's "beyond the
largest measured rung" wording is loose (noted for a future wording fix,
no numbers affected).

## Verification actually run (session 227)

- `test_resolution_extrapolation.py`: **8/8 passed** (direct runner and pytest).
- `test_falsification_chain_inventory_regression.py`: **4/4 passed** (12/12 combined).
- Artifact reproduction check: exact match before and after the fixes.
- `py_compile` clean on the measurement script. The 13-minute
  `test_resolution_vs_sample_size.py` suite was **not** re-run: its tests
  do not call the extrapolation functions (grep-verified), and the changes
  are confined to `_rung_values` callers/`extrapolation_artifact`.
