# Handoff — Next Session: correct §8.3 stale capacity prose

Chain tally: **64/64 NOT SUPPORTED (V1–V64), chain closed** per
`FALSIFICATION_CHAIN_FINAL_REPORT.md` (now §18). No held-out evaluation was
run (`QUANT_ALLOW_HELDOUT` never set; no SUPPORTED verdict exists).

## What changed (session 233)

- Audited regeneration provenance of `skills/quantitative-backtesting/results/*.json`
  by re-running generators to temp dirs and diffing (full record:
  `results/RESULTS_PROVENANCE.md`; summary §18 of the final report).
  No committed number changed.
- Walk-forward group + `single_asset_power_assessment.json`: reproduced
  (7 artifacts byte-identical; summaries identical modulo 8 added schema
  keys). Commands recorded in `RESULTS_PROVENANCE.md` — note the
  `<2025-01-03` truncation of `triple_panel.csv` needed to match the
  committed vintage; untruncated current input adds a 4th window.
- `data_provenance.json`/`benchmark_provenance.json`: dated snapshots of a
  dead 2010–2019 AAPL vintage (absent from repo). Labelled, kept unchanged.
- `resolution_floor/*.json` (skill copies): dated October captures.
  The 504-bar sweep does not reproduce at HEAD (rerun twice; path variants
  exhausted — do not retry); the cost sweep is byte-identical to the
  repo-root capture and feeds `tests/fixtures/` — do not overwrite.
- Core guards: **35 passed, 2 skipped** (held-out gate intact).

## One precise next task

**Correct §8.3's stale capacity prose against the shipped opt-in**
(documentation-only; no code/default/pin changes):

1. Verify by inspection: `--impact-aggregation {panel,notional-weighted}`
   in `run_backtest.py`/`walk_forward.py` parsers, implementation in
   `utils.py`, `capacity_notional_weighted*` summary fields; confirm the
   default stays `panel` in both CLIs.
2. Rewrite §8.3 in `FALSIFICATION_CHAIN_FINAL_REPORT.md`: aggregation =
   implemented opt-in (default unchanged); liquidity-event validation and
   regime-dependent participation remain future work. Keep §13 locked
   text verbatim.
3. Verify: no remaining future-work claim that aggregation is
   equal-weighted-only; core guards 35 passed + 2 skipped;
   `git diff --check` clean.

Constraints: do not run held-out (no SUPPORTED verdict); do not author V65;
do not weaken validation, flip `panel_warmup=True`, move thresholds, or
change any CLI default.
