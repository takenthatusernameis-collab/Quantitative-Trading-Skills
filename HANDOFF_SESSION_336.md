# Handoff — Session 336: session-335 slow whole-artifact determinism guard verified complete; byte identity confirmed

## What changed
- No production code, thresholds, bounds, pins, fixtures, committed artifacts, or guards were modified. Working tree is clean at HEAD `0b8862f`.
- The session-335 assignment (slow whole-artifact determinism guard) was already present and committed at `2c2d1c7` in this checkout; this session verified it instead of duplicating it.
- Verified a fresh default regeneration is byte-identical (`cmp`) to the committed JSON, not merely JSON-equal.
- Checkout note: this is a later/squashed snapshot. `caa4a9c` and `a674ca3` (cited by sessions 334/335) are not resolvable (`git cat-file -t` fails); their content is present. The fast guard is tracked from `a307908`; the slow guard from `2c2d1c7`. Do not chase the missing hashes.

## What was actually verified (evidence)
1. Fast MC/CLI-defaults guard — `python3 skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_reproducible.py` → **2/2 passed** (~1.5s).
2. Slow whole-artifact determinism guard (committed `2c2d1c7`) — standalone **1/1 passed, 42.28s**; under `pytest` **1 passed, 42.33s**. Regenerates the full example to a temp path and deep-equals the entire committed JSON.
3. Focused session-335 slice — `pytest test_capacity_normalization_all_artifacts_regression.py test_trading_costs_robustness_example.py test_trading_costs_sensitivity_json_reproducible.py -q` → **12 passed in 66.44s**.
4. Newest HEAD falsifiable cost-sweep determinism guard (commit `0b8862f`) — standalone **1/1 passed**.
5. Byte check — fresh `trading_costs_robustness_example.py --output /tmp/...` → **BYTE-IDENTICAL** to the committed JSON (`cmp`, exit 0).
6. `git status --short` empty; branch `main` at `0b8862f` tracking `origin/main`.

## What remains unresolved
- Resolution-floor divergence from the October original is **terminal in this checkout**: October commits are absent and the current-env re-capture matches the 2026-12-18 capture (`40c48c2b`) to ~5e-15. Do not reopen without a pre-registered restore experiment.
- No other guard gaps found: the capacity guard covers 42/42 with a deep glob and a pinned count; the cost fast+slow guards are green; the falsifiable cross-run determinism guard is green.
- The committed slow guard locks parsed-JSON equality, not serialization/formatting. A fresh run is byte-identical (verified above), but that is not asserted in the committed test.

## Approaches already failed / avoided (do not repeat)
- Re-running the cost sweep expecting a different result — it is deterministic; not useful.
- Re-extending the capacity glob — already done (deep glob, 42 pinned); would duplicate.
- Speculative `walk_forward.py` / `measure_resolution_vs_sample_size.py` edits — prohibited and the October commits are absent.
- Committing — not authorized; the tree is left clean.

## One precise next task
Strengthen the slow whole-artifact determinism guard with a **byte-identity assertion** (one small edit), because the committed test locks parsed-JSON equality but not serialization/formatting; a fresh regeneration is already byte-identical (verified above). Concretely:
1. In `skills/quantitative-backtesting/tests/test_trading_costs_sensitivity_json_whole_artifact_determinism.py`, make `_regenerate_to_tmp` return the raw bytes and assert `regenerated_bytes == COMMITTED_JSON.read_bytes()` in addition to the JSON deep equality; update the docstring.
2. Run the guard standalone (~42s) → expect **1/1**.
3. Mutation-check the byte assertion non-vacuously in `/tmp` only: reformat a copy of the committed JSON (e.g. `json.dumps(d, indent=4)`) so it is JSON-equal but byte-different; confirm a byte-only check fails while the JSON check passes. Do **not** modify the committed artifact.
4. Re-run the fast focused slice (capacity guard + full cost example test + fast guard) → expect **12 passed** (~66s).
5. Leave uncommitted unless explicitly authorized; report the exact diff. Do not run the full quant gate, reopen `resolution_floor`/held-out/§8.5/V65, or change thresholds/bounds/pins/fixtures/CLI defaults, `panel_warmup`, or validation.

Constraints preserved: `QUANT_ALLOW_HELDOUT` unset; offline/committed fixtures only; no live network; no V65; falsification tally 64/64; no commits unless explicitly asked.

(End of file)