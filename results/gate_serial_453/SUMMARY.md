# Fresh gate evidence — negative-control re-confirmation (gate 453)

## What this is

`results/gate_serial_453/manifest.tsv` records the green baseline matrix from
`HANDOFF_SESSION_453.md`: 36 / 24 / 10 / 6 / 9 / 7 / 116 passed across the
baseline guard sets, with the isolation guard run alone (879.43s).

## What was actually verified

- Four-guard set (committed JSON nondeterminism, held-out training precondition,
  held-out durable verdicts, benchmark alpha sign): 36 passed.
- Regression guards + 2026 OOS SMA: 24 passed.
- Dimension-attribution guard: 10 passed.
- Negative-control guard: 6 passed (combined dimension + negative-control: 16).
- Decomposition guard: 9 passed.
- Isolation artifacts guard: 7 passed (879.43s, run alone under `/tmp/quant_venv`).
- Broader 2026 OOS + data-loader set (6 files): 116 passed.
- `git diff --check`: exit 0.
- Combined run of the quick guard sets in this session: 196 passed.

## State correction

Commits `ef07c6e` (negative-control handoff + classify_dimension_attribution
refactor + negative-control test) and `a0eefbf` (example-output regeneration at
floating-point last-digit precision) landed; working tree is clean. No history
rewrite or revert performed.

## Result

Negative-control validation complete. Baseline green. No bounded research task
available under current constraints (carry sourcing blocked; held-out gated;
no V65/V66 authorization).

No commit was made (not authorized).
