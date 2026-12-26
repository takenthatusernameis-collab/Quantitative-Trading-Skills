# Handoff — session 404 (2026-12-26): stale panel-warmup probe numbers corrected; full doc freshness guard added

## What changed
- Verified commit `70f51ae`'s new reproducibility guard:
  `skills/quantitative-backtesting/tests/test_panel_warmup_family_impact_reproducibility.py`
  → **2 passed in 140.53s**. The commit regenerated the stale `time_series_momentum`
  cells in `PANEL_WARMUP_FAMILY_IMPACT.json/.md` from the committed script; only
  TSMOM cells changed, delta arithmetic is consistent, and grep found no stale
  values outside the test's intentional rejection sentinel.
- Ran the read-only probe `skills/quantitative-backtesting/tests/_probe_panel_walk_forward_warmup_dilution.py`
  (~109s) and found `PANEL_WARMUP_DILUTION_PROBE.md` stale: the time-series
  keep/drop and pooled portfolio keep/drop values for all four protocols did not
  match the current probe output; CS/DM and warmup values did.
- Updated the doc's 8 portfolio rows and 4 TS per-strategy lines to the current
  probe output. Corrected interpretation points 3–4: the old text overgeneralized
  that zeros flattened all panel strategies, used old portfolio numbers
  (+0.14/+0.82), and wrongly attributed the 30/12/12 portfolio warmup decline to
  zeros preserving strong performance. In fact zeros improved TS/DM `drop`
  (TS 30/12/12 keep +0.8362 → drop +1.3235; DM keep +0.8238 → drop +1.2683),
  while the real warmup early signals were negative (TS warmup +0.5272,
  DM +0.4293), offsetting the zero-removal benefit in the equal-weight portfolio.
- Added
  `skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py`:
  a module-scoped full four-protocol probe (~111s) with 48 parametrized checks
  comparing every per-strategy and pooled Sharpe in the document. If the probe
  grids, fixtures, or `walk_forward.py` change, the doc and this test must be
  updated together. The probe is read-only and writes no `results/*.json`.

## What was actually verified (commands and results)
1. `python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py -q -p no:cacheprovider --tb=short`
   → **48 passed in 110.78s** (final; first full run 111.54s).
2. `python3 -m pytest skills/quantitative-backtesting/tests/test_panel_cold_start_dilution.py -q -p no:cacheprovider --tb=short`
   → **3 passed in 27.76s**.
3. `python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_family_impact_reproducibility.py -q -p no:cacheprovider --tb=short`
   → **2 passed in 140.53s** (from `70f51ae`; not re-run after the doc-only text edits, which the test does not parse).
4. `git diff --check` → exit 0. `git status --short` → `M PANEL_WARMUP_DILUTION_PROBE.md`,
   `?? skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py`.
   No commit was made (not authorized).
5. Grep for the old probe values (`-0.1591`, `+0.2127`, `+0.2291`, `+0.9683`,
   `-0.3848`, `+0.1438`, `+0.0695`, `+0.8245`) → no hits in docs; the only
   old TSMOM values left in the repo are the intentional stale-cell sentinel in
   `test_panel_warmup_family_impact_reproducibility.py`.

## What remains unresolved
- Full 2781-test gate not re-run (~2h deterministic blocker; deferred, low information).
- Carry remains data-blocked offline (Yahoo 429 / Stooq timeout); 64/64 NOT SUPPORTED;
  V65/V66 not authored (no data/pre-registration basis).
- Chronology-locked/blocked (do NOT reopen): resolution_floor code triage;
  §8.5 crypto funding-rate limitation; held-out `test_heldout_evaluation_top2_families.py`.
- The new test pins the document to the current probe output; if the probe itself
  changes, update both the doc and the test together. This is intended, not a defect.
- No other stale doc numbers found by the targeted grep; the probe doc's
  "Constraints honoured" now reflects the added test and does not claim pytest is unavailable.

## Next precise task (next agent)
1. Maintain the verified baseline. After any change, run the new doc test (expect
   48 passed, ~111s) and the cold-start test (expect 3 passed); check
   `git status`/`git diff --check`. Commit only if explicitly authorized.
2. Do NOT re-run the full 2781 gate unchanged; do not re-open carry sourcing offline,
   closed falsifications (64/64), V65/V66, resolution_floor/§8.5/held-out; do not
   flip `panel_warmup` or move thresholds/pins/fixtures/CLI defaults; do not weaken
   validation.
3. If real data access arrives (Yahoo 429 resolved or Stooq reachable): acquire real
   carry/ETF provenance with a documented source, point-in-time correctness, and
   survivorship controls; author a V66+ pre-registration with explicit falsification
   criteria, cost/slippage/borrow assumptions, and chronological train/validation/test
   separation BEFORE any code change; run only focused tests. Do not tune to force SUPPORT.
4. Optional follow-up only if desired: replace the hardcoded full table in the new test
   with a committed JSON snapshot of the probe output to reduce duplication. The
   current guard is sufficient and complete for the doc; this is not a blocker.

## Verification commands
```
git status --short && git diff --check
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_dilution_probe_doc_freshness.py -q -p no:cacheprovider --tb=short   # expect 48 passed, ~111 s
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_cold_start_dilution.py -q -p no:cacheprovider --tb=short   # expect 3 passed
python3 -m pytest skills/quantitative-backtesting/tests/test_panel_warmup_family_impact_reproducibility.py -q -p no:cacheprovider --tb=short   # expect 2 passed, ~141 s
```

## Constraints honored
No threshold/pin/fixture/CLI-default moves; no weakened validation; no full-gate
re-run unchanged; no carry sourcing offline; no reopening closed falsifications;
no committed-artifact regeneration beyond the already-committed `70f51ae`; serial
pytest only; commit only if explicitly authorized (not authorized); no fabricated task.