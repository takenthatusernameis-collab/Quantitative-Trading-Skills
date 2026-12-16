Chain tally: 64/64 NOT SUPPORTED (V1–V64), chain closed. No held-out evaluation run (`QUANT_ALLOW_HELDOUT` unset throughout; no SUPPORTED verdict exists).

## What changed (this session, 283 — stale non-finite artifacts decided and repaired)

Executed the session-282 assigned task: decide on the stale `Infinity` artifacts. **Decision: repair in place, token-only — do not re-run the walks, and do not leave them invalid.** Re-running (option b) risked unrelated drift in every finite value; leaving them (option a) would have left strict-JSON consumers unable to read 114 committed artifacts and required a permanent exception list in any guard. The repair applies exactly the conventions the current producers already use on disk, so it is the serialization those runs would produce today, with every finite historical number byte-untouched.

### Corrections to session 282's census (verified this session)

- **114 files, not 50**: 38 `metrics.json` + 38 `tear_sheet_summary.json` + 38 `walk_forward_summary.json`, across `results_capacity/`, `results_capacity_at_scale/`, `results_capacity_impact_cost/`, `results_cross_sectional_book/`, `results_dual_momentum/`, `results_tsmom/` (282 counted only metrics/tear-sheet in two dirs).
- **628 non-finite tokens total**: `tail_ratio: Infinity` ×76 (38 top-level in metrics.json, 38 under `metrics/` in tear_sheet_summary.json); regime-block `"skewness": NaN` ×276 and `"kurtosis": NaN` ×276 (all under `summary/regime_analysis/`: `trend_regime_performance/sideways`, `combined_regime_performance/{sideways_high,sideways_low,bear_low}`, and `regime_periods[]/metrics`). No other field or file is affected; all 114 failures were exactly these tokens (104 other committed JSON files already strict-parse).
- 282's "walk_forward never emitted it" needs narrowing: the NaN came from `regime_detection.compute_regime_performance` (pre-fix), serialized through the walk-forward summary dump. The producer is now hardened (`regime_detection.py:1046-1056`: degenerate moments defined as 0.0), so 282's probe result and this repair are consistent.

### Repair mapping (mirrors current code, not invented)

- `"tail_ratio": Infinity` → `null` — `performance._json_safe` (`performance.py:39-62`) maps non-finite floats to `None` on disk (`generate_report`, `performance.py:856-861`); `reporting` does the same for the tear-sheet summary.
- `"skewness": NaN` / `"kurtosis": NaN` (regime blocks) → `0.0` — `compute_regime_performance` (`regime_detection.py:1051-1056`) defines non-finite skew/kurtosis as 0.0, mirroring `calculate_metrics` (`performance.py:449-461`). Every repaired site sits in a constant-signal regime bucket whose other fields are already 0.0, confirming the degenerate case.

Textual token substitution only (no re-serialization, no reformatting): `git diff` = 114 files, 628 insertions / 628 deletions, every changed line is one of the three token substitutions above.

### New guard

`skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` (stdlib-only, standalone-runner pattern): strict-parses (`parse_constant` rejection) every committed `*.json` under the skill, asserts no `Infinity`/`NaN` token, asserts every float in the corpus is finite, and asserts the repaired conventions hold (`tail_ratio` finite-or-null; regime moments finite; both repairs still exercised by the corpus so the test cannot pass vacuously).

## Verified (actually run this session)

- Repair script asserted, per file, semantic equality between permissive-parse(original) with the mapping applied and strict-parse(repaired) — all 114 files equal; 628 replacements (tail=76, skew=276, kurt=276).
- Post-repair census: 218/218 committed JSON files under `skills/quantitative-backtesting/` strict-parse clean, zero `Infinity`/`NaN` tokens.
- `python3 skills/quantitative-backtesting/tests/test_committed_json_artifacts_strict.py` → 3/3 PASS, exit 0.
- `git diff` inspected: token-only (628+/628− across 114 JSON files); `git diff --check` clean. No `.py` producer code changed.
- **Not run:** the numpy/pandas suites (`test_performance.py` etc.) — this environment has no numpy/pandas and no pytest (`python3.14` present, deps absent). No code paths changed, so no regression risk from this diff itself; the new guard is stdlib-only by design.

## What remains unresolved

- The repair proves the artifacts now match current *serializers*, not that a full re-run today reproduces their finite values. Drift since those runs (e.g. the full-history regime fix, panel-warmup measurements) may make a regeneration differ — that is exactly what the next task measures on one bounded directory before anyone considers touching the other 113.
- §8.5: the crypto funding-rate limitation (Yahoo spot lacks funding rates; `skills/quantitative-backtesting/assets/example_data/real_market_data/crypto_real_expanded/PROVENANCE_CRYPTO_REAL_EXPANDED.json` documents it) remains open. Do not re-open chronology-locked final-report lines. Do not author V65; keep `QUANT_ALLOW_HELDOUT` unset. Tally stays 64/64.

## Approaches already considered/rejected (do not repeat unchanged)

- Leave-as-historical (282 option a): rejected — 114 unreadable-by-strict-parsers artifacts is a reproducibility defect, and an exception list would institutionalize it.
- Full regeneration of all 114 (282 option b): rejected for now — mechanical churn across 38 runs with unknown drift; the token repair achieves strict validity with zero finite-value risk. Revisit only if the one-directory regeneration check below shows reproducibility.

## One precise next task

**One-directory regeneration check.** Pick `skills/quantitative-backtesting/results_capacity/cross_sectional_momentum/` (smallest capacity dir; config recorded in its `walk_forward_summary.json`: strategy `cross_sectional_momentum`, train 12 / test 6 / step 6 months, commission 0.0002, slippage 0.0001, impact_coefficient 1.0, adv_window 20, grid lookback [20,60,120] × top_quantile 0.4 × bottom_quantile 0.2, `multi_symbol: true`; `survivorship_bias.json` names the AAPL/GOOGL/MSFT panel). Re-run that single walk-forward with the recorded config on the committed panel data into a scratch directory (do not overwrite the committed artifact), strict-parse all outputs, and diff finite-valued fields against the repaired committed `walk_forward_summary.json` / `metrics.json`. Report exactly which fields match and which drift (with magnitudes). Constraints unchanged: `QUANT_ALLOW_HELDOUT` unset, no V65, no threshold/pin/fixture moves, no CLI-default changes, tally stays 64/64. If the panel data path for that run cannot be identified from committed provenance, stop and record that instead of guessing a data source.

## Constraints (unchanged)

`QUANT_ALLOW_HELDOUT` stays unset; do not author V65; do not weaken validation, flip `panel_warmup=True`, move thresholds/pins/fixtures, or change any CLI default; real data only for evaluations; tally stays 64/64.
