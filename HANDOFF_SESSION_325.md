# Handoff — Session 325 (2026-12-20): signed benchmark-alpha guard completed for the 2 crypto_real files + 3 new p-value-only files (17/17 green); next task: script-style NOHELPER batch

## Assignment executed
From `HANDOFF_SESSION_324.md`: complete the 2 `crypto_real` benchmark-aware files
(`test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py`,
`test_walk_forward_csmr_benchmark_aware_crypto_real.py`) by routing their
falsification criteria dict through `_falsification_criteria(summary, dsr)`
(the helpers/metrics routing/synthetic guards were already present from an
orphan commit `d9b4e5e`). Then continue the family-batch audit with the next
bounded batch of genuinely p-value-only / NOHELPER files:
- `test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py`
- `test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py`
- `test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py`

## What changed (5 files, all under `skills/quantitative-backtesting/tests/`)

1. `test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py` —
   replaced the inline 4-key criteria dict in the falsification test with
   `criteria = _falsification_criteria(summary, dsr)` (helpers/guard already
   present; no logic change, now single source of truth).
2. `test_walk_forward_csmr_benchmark_aware_crypto_real.py` — same criteria
   routing. No logic change.
3. `test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py` — verdict-
   neutral (alpha +0.02454, p 0.67510; 0/4, NOT SUPPORTED). Added
   `DSR_PVALUE_THRESHOLD`/`ALPHA_PVALUE_THRESHOLD`, `_benchmark_alpha_criterion_
   passes` (SIGNED), `_falsification_criteria`; routed the runs-test criteria
   list through the helper; added a signed composite verdict assertion to
   `metrics_pinned` (kept all metric pins); added
   `test_benchmark_alpha_criterion_requires_positive_alpha` (SYNTHETIC unit
   guard: neg+significant→False, pos+significant→True, pos+not-significant→False,
   missing→False); wired `__main__`.
4. `test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py` —
   verdict-neutral (alpha +0.02261, p 0.85902; 0/4, NOT SUPPORTED). Same edit
   set as #3 (constants, helpers, criteria list→helper, signed composite in
   metrics, synthetic guard, `__main__`).
5. `test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py`
   — script-only allowlisted file, verdict-neutral (alpha p 0.94889; NOT
   SUPPORTED). Added `_benchmark_alpha_criterion_passes` and routed the
   `__main__` verdict through it (also replaced hardcoded `0.10` with
   `DSR_PVALUE_THRESHOLD`). **Deliberately did NOT add a pytest test function
   or `_falsification_criteria`**: `test_anti_vacuous_collection_guard.py`
   allowlists this file as script-style and asserts allowlisted entries have
   no `test_` functions; adding one broke that invariant (2 guard failures).
   The synthetic unit guard for the helper is already covered by #3/#4/crypto.

No threshold/pin/JSON/CLI-default changes; no `scripts/walk_forward.py` edits;
no verdict changes (all remain NOT SUPPORTED); no commits (per constraint).
Working tree: 5 modified test files, UNCOMMITTED.

## What was actually verified (evidence)

- Environment: `/tmp/quantenv2/bin/python` (venv with `--system-site-packages`,
  pytest 9.2.0, numpy 2.5.5, pandas 3.1.2). The handoff-referenced
  `/tmp/quantenv/bin/python` did not exist; `/tmp/quantenv2` was created for
  this session. System `python3` has numpy/pandas but no pytest.
- Crypto 2 files after criteria routing:
  `env -u QUANT_ALLOW_HELDOUT /tmp/quantenv2/bin/python -m pytest
  tests/test_walk_forward_crypto_real_time_series_momentum_benchmark_aware.py
  tests/test_walk_forward_csmr_benchmark_aware_crypto_real.py -q -p
  no:cacheprovider` → **10 passed** in 103.25s.
- New 3-file batch after final edits:
  `... pytest tests/test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py
  tests/test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py
  tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py
  -q -p no:cacheprovider` → **6 passed** (zscore 3 incl. guard, cpcv 3 incl.
  guard; vmom is script-only and not pytest-collected) in 15.90s.
- Guards:
  `... pytest tests/test_anti_vacuous_collection_guard.py
  tests/test_falsification_chain_inventory_regression.py -q -p no:cacheprovider`
  → **8 passed** in 1.63s (after reverting the vmom test-function addition).
- CLIs:
  - `python tests/test_walk_forward_sector_etf_volatility_managed_momentum_benchmark_aware.py` →
    `Verdict: NOT SUPPORTED`, alpha p 0.9488887409231499, exits 0.
  - `python tests/test_walk_forward_zscore_benchmark_aware_real_aapl_googl.py` →
    `OK` (exit 0).
  - `python tests/test_cpcv_cross_sectional_momentum_benchmark_aware_real_aapl_googl.py`
    → `OK` (exit 0).
- `py_compile` clean on all 5 edited files; `git diff --check` clean.
- `git status --short -- skills/quantitative-backtesting/results/` → empty
  (NO JSON drift). Only the 5 intended test files modified.
- grep for inline p-value-only criteria in the 5 edited files → no matches
  (exit 1).

## Approaches already failed / avoided (do not repeat)

- **Adding a `test_` function to the allowlisted script-only vmom file** broke
  `test_anti_vacuous_collection_guard.py` (2 failures: allowlisted file has
  test functions; allowlist count 22 != derived 21). Reverted the guard function
  and `__main__` call; vmom is script-only again with the signed verdict
  routing. For future script-only allowlisted files, do NOT add `test_`
  functions; route the `__main__` verdict through the helper and, if a synthetic
  guard is wanted, put it in a separate non-allowlisted pytest file or remove
  the file from ALLOWLIST (documented trade-off).
- Integration guard (real-run alpha<0) on verdict-neutral files would FAIL;
  these 3 new files are all verdict-neutral → SYNTHETIC unit guards.
- Re-opening the 64/64 tally, authoring V65, re-opening held-out/§8.5 — closed/
  chronology-locked; not touched.
- Flipping `panel_warmup`, moving thresholds/pins/fixtures/CLI defaults,
  weakening validation — not done.
- No commits unless explicitly asked (currently uncommitted).

## What remains unresolved

- Authoritative remaining NOHELPER `test_walk_forward_*_benchmark_aware*.py`
  list (21 script-style files), all with a p-value-only `__main__` verdict of
  the form `... and summary['alpha_pvalue'] < 0.05 ...`:
  crypto_carry, crypto_cross_sectional_momentum, crypto_macro_regime_allocation,
  crypto_time_series_momentum, crypto_volatility_risk_premium,
  etf_carry, etf_cross_sectional_momentum, etf_macro_regime_allocation,
  etf_time_series_momentum, etf_volatility_risk_premium,
  futures_carry, futures_cross_sectional_momentum, futures_macro_regime_allocation,
  futures_time_series_momentum, futures_volatility_risk_premium,
  fx_carry, fx_cross_sectional_momentum, fx_macro_regime_allocation,
  fx_time_series_momentum, fx_volatility_risk_premium,
  sector_etf_time_series_momentum.
- The 6-file p-value-only grep list is now clean of genuine criteria bugs:
  the 5 non-heldout hits are intentional integration guards/pins on
  significant-negative files (`..._largecap_single_name_cross_sectional_mean_
  reversion...`, `..._cross_sectional_mean_reversion...largecap_single_name_real`,
  `cslv_benchmark_aware_fx_real`, `csmr_benchmark_aware_commodity_real`,
  `csmr_benchmark_aware_futures_real`) — do NOT "fix" these per the standing
  handoff. `test_heldout_evaluation_top2_families.py` is a held-out harness,
  out of scope unless re-scoped.
- Resolution-floor provenance gap accepted (not fixable in-repo); DIVERGED gate
  stands; §8.5 crypto funding chronology-locked.

## One precise next task for the next agent

**Continue the family-batch audit with the next bounded batch of 3 script-style
NOHELPER files**, applying the vmom pattern (SIGNED helper routed into the
`__main__` verdict; no `test_` functions because they are allowlisted):

1. `test_walk_forward_crypto_time_series_momentum_benchmark_aware.py`
2. `test_walk_forward_fx_carry_benchmark_aware.py`
3. `test_walk_forward_sector_etf_time_series_momentum_benchmark_aware.py`

For each: read the actual alpha/alpha_pvalue by running the `__main__` (all are
expected verdict-neutral, but confirm per file — do not assume); add
`_benchmark_alpha_criterion_passes` and route the `__main__` SUPPORTED condition
through it (replace the literal `alpha_pvalue` / `0.05` comparisons); replace
hardcoded `0.10` with `DSR_PVALUE_THRESHOLD` if not already defined; do NOT add
`test_` functions (allowlist invariant). If a synthetic unit guard is required,
create a separate non-allowlisted pytest file (e.g. a shared guard helper test)
or remove the file from `ALLOWLIST` in `tests/test_anti_vacuous_collection_guard.py`
— do not add `test_` to an allowlisted script-only file. Run pytest under
`/tmp/quantenv2/bin/python`, confirm green + allowlist guards green + no JSON
drift + only intended edits. Then continue with the rest of the 21-file list in
batches of 3.

Reference template: this session's vmom file (script-only signed verdict
routing) and the zscore/cpcv files (pytest + synthetic guard pattern). Guard
template for significant-negative integration cases: V36 futures CSMR /
commodity CSMR (commits e1c720e / a30f2ae1).

Constraints: offline/committed fixtures only, `QUANT_ALLOW_HELDOUT` unset, no
V65, no validation weakening, no threshold/pin/JSON/CLI-default changes, no
`scripts/walk_forward.py` edits, no commits unless explicitly asked. Keep the
64/64 tally and V65 closed. Use `/tmp/quantenv2/bin/python` (or recreate the
venv; `/tmp/quantenv` does not exist).

## Relevant files
- This session's 5 modified files (listed above); helpers at ~lines 136–170
  (zscore), ~line 100 (cpcv), ~line 150 (vmom, helper only), crypto ~line 173.
- Allowlist invariant: `tests/test_anti_vacuous_collection_guard.py`
  (`ALLOWLIST` dict + `test_allowlist_entries_exist_and_are_script_style` and
  `test_allowlist_count_matches_derived_script_style_suites`).
- Templates: zscore/cpcv (pytest + synthetic guard), vmom (script-only verdict
  routing), V36/commodity CSMR (integration-guard form for significant-negative).

(End of file)