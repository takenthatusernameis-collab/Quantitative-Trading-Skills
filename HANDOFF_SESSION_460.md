# Handoff — session 460: post-regeneration broad-suite verification complete; hash watcher found 4 example-output artifact writers

## What changed
- Ran the post-regeneration broad suite (per HANDOFF_SESSION_459 next task) alone, 4 slow files ignored: **2867 passed, 18 skipped, 0 failed** in 11807.86s (3:16:47).
- Tracked-file hash watcher detected 4 example-output artifacts rewritten during the run:
  - skills/quantitative-backtesting/examples/example_output/trading_costs_robustness/trading_costs_sensitivity.json
  - skills/quantitative-backtesting/examples/example_reproducible_output/data_provenance.json
  - skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet.html
  - skills/quantitative-backtesting/examples/example_reproducible_output/tear_sheet_summary.json
- Reverted those 4 files to restore baseline; git status clean except new results/gate_serial_459/.
- Recorded results/gate_serial_459/SUMMARY.md, manifest.tsv, broad_suite.log.

## What was verified
- Broad suite green (2867 passed / 18 skipped), no failures or errors.
- V69 sha unchanged: 6dd50e3be5ec743c852f82fe13bc05c40a9ed4e5fa6bb91bd21b2494820e0ac4
- git diff --check exit 0.

## What remains unresolved
- 4 example-output tracked files are rewritten by tests during a broad run; identify the writing tests and redirect to temp paths or untrack the artifacts, so the hash watcher is clean.
- Standing blockers unchanged (carry data, held-out gate, V65/V66, V70, resolution_floor).

## One precise next task
Find which tests write the 4 example-output files above (grep for the file paths / output dirs in tests/ and scripts/), then make those tests write to a temp/scratchpad directory (or mark the artifacts as generated/untracked) so a future broad run leaves tracked files byte-identical. Do not weaken tests or hide artifact writes. Verify with the hash-watcher recipe.
